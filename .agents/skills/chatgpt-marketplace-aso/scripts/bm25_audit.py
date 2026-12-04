#!/usr/bin/env python3
"""Zero-dependency BM25 audit and ranking simulator for AI app marketplaces.

Scores a target app's current listing (and optional candidate rewrite) against
scraped marketplace competitors across a query battery using field-weighted
BM25, flags missing exact morphological tokens, and reports length-dilution
diagnostics.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[a-z0-9]+")
DEFAULT_STOPWORDS = frozenset({"to", "a", "an", "the", "and", "or", "for", "of", "in", "on", "with", "from", "into"})
DEFAULT_WEIGHTS = {
    "title": 4,
    "subtitle": 3,
    "description": 1,
    "embedded_description": 1,
    "skill_description": 1,
    "tool_text": 1,
}


def tokenize(text: str, stopwords: frozenset[str] = frozenset()) -> list[str]:
    return [tok for tok in TOKEN_RE.findall((text or "").lower()) if tok not in stopwords]


def build_weighted_tokens(doc: dict[str, Any], weights: dict[str, int]) -> list[str]:
    tokens: list[str] = []
    for field, weight in weights.items():
        if weight <= 0:
            continue
        raw = doc.get(field, "")
        if isinstance(raw, list):
            raw = " ".join(str(x) for x in raw)
        field_tokens = tokenize(str(raw))
        if field_tokens:
            tokens.extend(field_tokens * weight)
    return tokens


def score_corpus(
    target_doc: dict[str, Any],
    competitors: list[dict[str, Any]],
    queries: list[str],
    *,
    weights: dict[str, int] | None = None,
    k1: float = 1.5,
    b: float = 0.75,
    stopwords: frozenset[str] = DEFAULT_STOPWORDS,
) -> dict[str, Any]:
    active_weights = dict(DEFAULT_WEIGHTS)
    if weights:
        active_weights.update(weights)

    target_name = str(target_doc.get("name") or target_doc.get("title") or "Target")
    entries = [{"_is_target": True, "_label": target_name, **target_doc}] + [
        {"_is_target": False, "_label": str(c.get("name") or c.get("title") or f"Competitor {i + 1}"), **c}
        for i, c in enumerate(competitors)
    ]

    indexed = []
    for entry in entries:
        toks = build_weighted_tokens(entry, active_weights)
        indexed.append({
            "label": entry["_label"],
            "is_target": entry["_is_target"],
            "tf": Counter(toks),
            "dl": len(toks),
            "raw_word_count": len(tokenize(str(entry.get("description", "")))),
            "subtitle_chars": len(str(entry.get("subtitle", ""))),
            "title_tokens": set(tokenize(str(entry.get("title", "")))),
            "subtitle_tokens": set(tokenize(str(entry.get("subtitle", "")))),
            "all_tokens": set(toks),
        })

    n_docs = len(indexed)
    avgdl = sum(d["dl"] for d in indexed) / max(1, n_docs)
    target_idx = indexed[0]

    per_query = []
    all_missing_tokens: Counter[str] = Counter()

    for query in queries:
        q_tokens = tokenize(query, stopwords=stopwords)
        if not q_tokens:
            q_tokens = tokenize(query)

        ranked = []
        for doc in indexed:
            score = 0.0
            matched = []
            for qt in q_tokens:
                df = sum(1 for item in indexed if item["tf"][qt] > 0)
                tf = doc["tf"][qt]
                if df == 0 or tf == 0:
                    continue
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                denom = tf + k1 * (1.0 - b + b * (doc["dl"] / max(1.0, avgdl)))
                score += idf * (tf * (k1 + 1.0)) / denom
                matched.append(qt)
            ranked.append((score, doc["is_target"], doc["label"], matched))

        ranked.sort(key=lambda row: (-row[0], not row[1], row[2].lower()))
        target_row = next(row for row in ranked if row[1])
        target_score = target_row[0]
        target_rank = (
            next(i + 1 for i, row in enumerate(ranked) if row[1]) if target_score > 0 else None
        )
        missing = [qt for qt in q_tokens if qt not in target_idx["all_tokens"]]
        for tok in missing:
            all_missing_tokens[tok] += 1

        top_comp = next((row[2] for row in ranked if not row[1] and row[0] > 0), None)
        per_query.append({
            "query": query,
            "query_tokens": q_tokens,
            "target_rank": target_rank,
            "target_score": round(target_score, 3),
            "matched_tokens": target_row[3],
            "missing_tokens": missing,
            "top_competitor": top_comp,
            "top_result": ranked[0][2] if ranked and ranked[0][0] > 0 else None,
        })

    covered = sum(1 for row in per_query if row["target_rank"] is not None)
    top3 = sum(1 for row in per_query if row["target_rank"] is not None and row["target_rank"] <= 3)

    return {
        "target_name": target_name,
        "corpus_size": n_docs,
        "avg_weighted_length": round(avgdl, 1),
        "target_weighted_length": target_idx["dl"],
        "length_ratio": round(target_idx["dl"] / max(1.0, avgdl), 2),
        "description_words": target_idx["raw_word_count"],
        "subtitle_chars": target_idx["subtitle_chars"],
        "queries_total": len(queries),
        "queries_covered": covered,
        "queries_top3": top3,
        "missing_token_counts": dict(all_missing_tokens.most_common()),
        "results": per_query,
    }


def render_markdown(current: dict[str, Any], candidate: dict[str, Any] | None = None) -> str:
    lines = [f"# Marketplace BM25 Audit: {current['target_name']}", ""]
    lines.append("## Summary")
    lines.append(
        f"- Current coverage: **{current['queries_covered']}/{current['queries_total']}** queries "
        f"(Top 3: **{current['queries_top3']}**, description: **{current['description_words']} words**, "
        f"subtitle: **{current['subtitle_chars']} chars**, `dl/avgdl`: **{current['length_ratio']}**)"
    )
    if candidate:
        lines.append(
            f"- Candidate coverage: **{candidate['queries_covered']}/{candidate['queries_total']}** queries "
            f"(Top 3: **{candidate['queries_top3']}**, description: **{candidate['description_words']} words**, "
            f"subtitle: **{candidate['subtitle_chars']} chars**, `dl/avgdl`: **{candidate['length_ratio']}**)"
        )
    lines.append("")

    if candidate:
        lines.append("## Query Comparison (Current vs Candidate)")
        lines.append("| Query | Current Rank (BM25) | Candidate Rank (BM25) | Current Missing Tokens | Top Competitor |")
        lines.append("| --- | --- | --- | --- | --- |")
        for cur, cand in zip(current["results"], candidate["results"]):
            cur_cell = f"#{cur['target_rank']} ({cur['target_score']:.2f})" if cur["target_rank"] else "miss (0.00)"
            cand_cell = f"#{cand['target_rank']} ({cand['target_score']:.2f})" if cand["target_rank"] else "miss (0.00)"
            miss = ", ".join(cur["missing_tokens"]) or "none"
            top_c = cur["top_competitor"] or "none"
            lines.append(f"| `{cur['query']}` | {cur_cell} | {cand_cell} | {miss} | {top_c} |")
    else:
        lines.append("## Query Scores")
        lines.append("| Query | Rank (BM25) | Missing Tokens | Top Competitor |")
        lines.append("| --- | --- | --- | --- |")
        for cur in current["results"]:
            cur_cell = f"#{cur['target_rank']} ({cur['target_score']:.2f})" if cur["target_rank"] else "miss (0.00)"
            miss = ", ".join(cur["missing_tokens"]) or "none"
            top_c = cur["top_competitor"] or "none"
            lines.append(f"| `{cur['query']}` | {cur_cell} | {miss} | {top_c} |")

    if current["missing_token_counts"]:
        lines.append("")
        lines.append("## Missing Exact Tokens in Current Listing")
        for token, count in current["missing_token_counts"].items():
            lines.append(f"- `{token}` (needed by {count} {'query' if count == 1 else 'queries'})")

    if current["length_ratio"] > 1.5:
        lines.append("")
        lines.append(
            f"> Length dilution warning: current weighted length ratio `dl/avgdl` is **{current['length_ratio']}**. "
            "Trimming repetitive disclaimers can lift BM25 scores across all queries."
        )

    return "\n".join(lines) + "\n"


def run_audit(payload: dict[str, Any]) -> dict[str, Any]:
    queries = payload.get("queries") or []
    target = payload.get("target")
    competitors = payload.get("competitors") or []
    if not queries or not isinstance(target, dict):
        raise ValueError("Input JSON requires non-empty 'queries' list and 'target' object.")

    weights = payload.get("weights")
    k1 = float(payload.get("k1", 1.5))
    b = float(payload.get("b", 0.75))

    current = score_corpus(target, competitors, queries, weights=weights, k1=k1, b=b)
    candidate = None
    if isinstance(payload.get("candidate"), dict):
        candidate = score_corpus(payload["candidate"], competitors, queries, weights=weights, k1=k1, b=b)

    return {"current": current, "candidate": candidate}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Score marketplace listings with field-weighted BM25 and find exact-token gaps."
    )
    parser.add_argument("--input", required=True, help="Path to audit JSON file.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    parser.add_argument("--output", help="Optional output file path.")
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = run_audit(payload)

    rendered = (
        json.dumps(report, indent=2) + "\n"
        if args.format == "json"
        else render_markdown(report["current"], report["candidate"])
    )

    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
