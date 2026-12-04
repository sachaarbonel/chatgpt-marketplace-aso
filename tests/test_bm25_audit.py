import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".agents/skills/chatgpt-marketplace-aso/scripts/bm25_audit.py"
SAMPLE = ROOT / ".agents/skills/chatgpt-marketplace-aso/examples/sample-audit.json"

sys.path.insert(0, str(SCRIPT.parent))
import bm25_audit  # noqa: E402


class Bm25AuditTests(unittest.TestCase):
    def test_sample_candidate_improves_coverage_and_scores(self) -> None:
        payload = json.loads(SAMPLE.read_text(encoding="utf-8"))
        report = bm25_audit.run_audit(payload)
        self.assertLess(report["current"]["queries_covered"], report["candidate"]["queries_covered"])
        self.assertEqual(report["candidate"]["queries_covered"], len(payload["queries"]))
        self.assertIn("csv", report["current"]["missing_token_counts"])
        self.assertEqual(report["candidate"]["missing_token_counts"], {})

    def test_morphological_variants_are_checked_independently(self) -> None:
        payload = {
            "queries": ["parse", "parser", "parsing"],
            "target": {"name": "App", "title": "App", "subtitle": "Parse files", "description": "Parse PDF."},
            "competitors": [
                {"name": "Other", "title": "Other", "subtitle": "PDF parser for parsing", "description": "Fast parsing."}
            ],
        }
        report = bm25_audit.run_audit(payload)
        by_q = {row["query"]: row for row in report["current"]["results"]}
        self.assertIsNotNone(by_q["parse"]["target_rank"])
        self.assertIsNone(by_q["parser"]["target_rank"])
        self.assertIsNone(by_q["parsing"]["target_rank"])

    def test_shorter_dense_description_outscores_bloated_description(self) -> None:
        filler = " ".join(["disclaimer"] * 180)
        queries = ["pdf to csv"]
        competitors = [
            {"name": "Rival", "title": "Rival", "subtitle": "PDF to CSV", "description": "Convert PDF to CSV."}
        ]
        dense = bm25_audit.score_corpus(
            {"name": "Target", "title": "Target", "subtitle": "PDF to CSV", "description": "Convert PDF to CSV."},
            competitors,
            queries,
        )
        bloated = bm25_audit.score_corpus(
            {"name": "Target", "title": "Target", "subtitle": "PDF to CSV", "description": f"Convert PDF to CSV. {filler}"},
            competitors,
            queries,
        )
        self.assertGreater(dense["results"][0]["target_score"], bloated["results"][0]["target_score"])

    def test_cli_outputs_markdown_and_json(self) -> None:
        md = subprocess.check_output(
            [sys.executable, str(SCRIPT), "--input", str(SAMPLE), "--format", "markdown"],
            text=True,
        )
        self.assertIn("# Marketplace BM25 Audit: LedgerParse", md)
        self.assertIn("## Query Comparison (Current vs Candidate)", md)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.json"
            subprocess.check_call(
                [sys.executable, str(SCRIPT), "--input", str(SAMPLE), "--format", "json", "--output", str(out)]
            )
            parsed = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(parsed["candidate"]["queries_covered"], 9)


if __name__ == "__main__":
    unittest.main()
