---
name: chatgpt-marketplace-aso
description: Audit and optimize app and MCP server rankings in OpenAI's ChatGPT App/Plugin Marketplace using live read-only SERP scraping, field-weighted BM25 gap analysis, exact-token coverage, competitor feature teardowns, and MCP tool metadata optimization. Use when improving ChatGPT Plugin/App visibility, diagnosing why an app is missing from marketplace searches, or tuning store copy and MCP tool descriptions.
---

# ChatGPT Marketplace ASO (App Store & BM25 Ranking Optimization)

Use this skill to audit how an app or MCP server ranks inside OpenAI's ChatGPT Apps/Plugin Marketplace, diagnose why competitors outrank it under full-text BM25 retrieval, and produce verified store copy, MCP tool metadata, and product feature recommendations.

All scripts use Python 3 standard library only (no `pip install` required).

## Operating Rules

1. **Strictly read-only during marketplace checks.** Never install, uninstall, connect, disconnect, submit, or modify listings automatically unless the user explicitly asks you to edit local code or open a draft.
2. **Never bypass login walls, 2FA, CAPTCHAs, or anti-bot challenges.** If the browser is signed out or blocked by Cloudflare/CAPTCHA/2FA, stop immediately and report the exact URL and screen.
3. **Never fabricate claims or stuff irrelevant keywords.** Every format, limit, capability, and pricing claim in optimized store copy or MCP tool descriptions must match verified product facts in the repository.
4. **Separate account-specific observations from anonymous truth.** If the signed-in Chrome session includes owner-only test or draft plugins, exclude them from the public app's rank and note that caveat in the report.

## 6-Step Workflow

### Step 1: Collect Current Live Listing & Local MCP Metadata

Gather every searchable text surface for the target app:

- **Marketplace listing fields:** Title, subtitle/tagline, category, version, main description, starter prompts, embedded app description (`Apps -> <App>`), and skill description (`Skills -> <skill>`).
- **Local MCP / OpenAPI metadata:** Server `instructions`, every registered tool's `name`, `title`, `description`, and key parameter `.describe(...)` strings.
- **Consistency check:** Flag any contradictions between the main store description, embedded app description, skill description, and local MCP server (for example stale pixel/file-size limits, missing output formats, or outdated plan rules).

### Step 2: Build a 12-to-15 Query Keyword Battery

Group target queries into four tiers so you explicitly test weak/absent stemming and multi-word phrase matching:

1. **Brand:** exact app name.
2. **Core head terms + morphological variants:** test verb, noun, and agent forms separately (for example `vectorize`, `vectorization`, `vectorizer`, or `transcribe`, `transcription`, `transcriber`). Marketplace full-text indexes often treat these as distinct tokens.
3. **Direct input-to-output / job phrases:** concrete user searches (`png to svg`, `jpg to svg`, `image to svg`, `pdf to csv`, `svg converter`).
4. **Workflow & niche high-intent terms:** specific downstream formats or tools (`vector pdf`, `dxf`, `cricut`, `invoice parser`).

### Step 3: Scrape Live Marketplace Rankings & Direct Competitors

Using a browser or computer-use tool against `https://chatgpt.com/plugins` (or `https://chatgpt.com/apps`, which redirects to `/plugins`):

1. Open the target app's live listing URL and transcribe all displayed fields verbatim.
2. Search each query in the battery one by one.
3. For every query, record:
   - The target app's exact public rank (`#1` to `#10`, or `Not shown in top 10`).
   - Total result count when sparse (for example "Only 1 result shown" signals an uncontested exact-token gap).
   - Top 3 to 5 competing apps: exact name, exact subtitle/tagline, and listing URL.
4. Open the top 2 to 3 direct competitors' full listings and record their descriptions, features, pricing model, and starter prompts.

### Step 4: Run Field-Weighted BM25 & Token-Gap Analysis

Write the scraped snapshot to a JSON file following [examples/sample-audit.json](examples/sample-audit.json), then run:

```sh
python3 scripts/bm25_audit.py --input audit.json --format markdown
```

Review the output for four high-leverage signals (see [references/marketplace-ranking-signals.md](references/marketplace-ranking-signals.md)):

- **Zero-hit morphological gaps:** high-value query tokens completely absent from the target's title, subtitle, or description.
- **High-weight subtitle omissions:** core category nouns or output formats missing from the short subtitle/tagline.
- **BM25 length-normalization dilution (`dl / avgdl`):** overly long descriptions padded with defensive disclaimers that shrink term-frequency scores compared to concise competitors.
- **Tool-routing blind spots:** local MCP `instructions` and primary tool `title`/`description` missing the natural words users type in chat.

### Step 5: Direct Competitor Feature & Pricing Teardown

Compare the target product against the top 3 to 5 direct competitors (both inside the ChatGPT Marketplace and external category leaders). Produce a prioritized gap table covering:

- **Core engine/capability gaps** (e.g. missing modes, formats, presets, editing tools).
- **In-chat UX gaps** (interactive previews, starter prompts, attachment handling, follow-up actions).
- **Packaging & monetization friction** (e.g. free trial count, test mode, whether personal web plans work inside interactive chats vs requiring a separate API tier).

### Step 6: Draft Verified Copy, Re-Score with BM25, and Plan Re-Audit

Draft updated, factual, natural-reading copy for:

1. **Marketplace Subtitle** (~30 to 45 characters packing the highest-value action + input/output noun).
2. **Marketplace Main Description** (~75 to 110 words: dense with real input-to-output pairs and exact morphological variants, keeping necessary limits/caveats concise at the end).
3. **Embedded App Description & Skill Description** (reconciled to current limits and formats).
4. **3 to 4 Starter Prompts** (covering top workflows + downstream formats).
5. **Local MCP Server Metadata** (`instructions` and tool `title`/`description` updates, preserving all security, idempotency, and billing rules).

Add the draft as `candidate` in `audit.json` and re-run `scripts/bm25_audit.py --input audit.json` to confirm before/after BM25 rank and score improvements across every query. After publishing the updated listing, repeat the exact same 12-query browser check to measure real ranking movement.
