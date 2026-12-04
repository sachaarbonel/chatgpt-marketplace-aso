# chatgpt-marketplace-aso

A cross-agent skill for auditing and improving rankings in **OpenAI's ChatGPT Apps / Plugin Marketplace** (and MCP tool routing) using live read-only SERP checks, field-weighted BM25 analysis, competitor feature teardowns, and store/MCP metadata optimization.

Works with **Antigravity**, **Codex**, **Claude Code**, **Cursor**, **OpenCode**, and any Agent Skills compatible tool.

## Install

```sh
npx skills add sachaarbonel/chatgpt-marketplace-aso
```

Or copy `.agents/skills/chatgpt-marketplace-aso/` into your agent's skills directory.

## What the skill does

1. **Extracts all searchable surfaces** for your app: marketplace title, subtitle, main description, starter prompts, embedded app copy, skill description, and local MCP server `instructions` + tool `title`/`description`.
2. **Checks live rankings** across a 4-tier query battery (brand, morphological variants like `parse`/`parser`/`parsing`, input-to-output pairs, and workflow long-tails) in a strictly read-only browser session.
3. **Runs field-weighted BM25 gap analysis** (`scripts/bm25_audit.py`, Python 3 stdlib only) to surface:
   - Missing exact tokens (where weak or absent stemming causes `0.0` matches)
   - High-weight subtitle gaps
   - Description length-normalization dilution (`dl / avgdl`)
   - Stale or contradictory limits across listing surfaces
4. **Builds a competitor feature & pricing teardown** from the apps actually outranking you.
5. **Produces verified copy & MCP metadata diffs** and validates before/after BM25 lift before you publish.

## Quick try (zero dependencies)

```sh
python3 .agents/skills/chatgpt-marketplace-aso/scripts/bm25_audit.py \
  --input .agents/skills/chatgpt-marketplace-aso/examples/sample-audit.json \
  --format markdown
```

## Run tests

```sh
python3 -m unittest discover -s tests
```

## License

MIT
