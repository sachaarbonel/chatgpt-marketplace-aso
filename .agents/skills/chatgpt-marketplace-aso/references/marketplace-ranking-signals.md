# Marketplace Ranking & BM25 Retrieval Signals

Observations from auditing live AI app and plugin directories where lexical full-text retrieval (BM25 / BM25F) drives search ranking alongside semantic tool routing.

## 1. Exact Morphological Matching (Weak or Absent Stemming)

Many app-directory search indexes do not aggressively stem technical terms. As a result, closely related words can return completely different search results:

- Verb vs noun vs agent: `vectorize` vs `vectorization` vs `vectorizer`; `compress` vs `compression` vs `compressor`; `transcribe` vs `transcription` vs `transcriber`.
- Singular vs plural: `logo` vs `logos`; `image` vs `images`.
- Format aliases: `jpg` vs `jpeg`.

**Rule:** Include the real morphological forms users actually search for naturally across your subtitle, description, and tool metadata rather than assuming one stem covers all of them.

## 2. Field Weighting (Title > Subtitle > Description > Tools)

In BM25F-style multi-field search:

- **Title** carries the highest weight, followed closely by **Subtitle / Tagline**.
- Putting your core output format and primary action in the subtitle (e.g., `Vectorize PNG, JPG & logo to SVG` instead of `Turn logos into vector files`) produces a large lift on head queries.
- **Direct input-to-output pairs** (`PNG to SVG`, `JPG to SVG`, `PDF to CSV`) outperform listing inputs in one paragraph and outputs in another.

## 3. Length-Normalization Dilution (`dl / avgdl`)

Standard BM25 penalizes long documents via `1 - b + b * (dl / avgdl)` (typically `b = 0.75`).

- A 180-word description padded with repeated caveats and edge-case disclaimers scores lower per matched keyword than a crisp 80-to-100-word competitor listing.
- Keep required honesty/limit notes concise and place them at the end of the description rather than repeating them across paragraphs.

## 4. Multi-Surface Consistency

OpenAI's marketplace listing can display multiple metadata blocks at once:

1. Main plugin title, subtitle, description, and starter prompts.
2. Embedded app description (`Apps -> <App>`).
3. Skill description (`Skills -> <skill>`).
4. Live MCP server `instructions` and tool `title`/`description`/`inputSchema` strings.

Stale embedded-app copy (for example advertising an old pixel or file-size limit) creates user confusion and misses newer formats or capabilities. Reconcile every surface in the same release.

## 5. Measuring Real Lift

BM25 simulation is a diagnostic model, not a guarantee of live marketplace position (which can also incorporate installs, usage, click-through rate, and semantic embeddings). Always re-run the exact same query battery in a live read-only browser check after publishing listing updates.
