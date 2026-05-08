# Architecture

One-page design rationale for each component. For high-level summary and run instructions, see [README.md](README.md).

## Data flow

```
posthog.com/handbook
        |
        v   (1) BFS scrape, 1 req/s, robots-aware
data/raw_pages/*.html          157 pages, 124 MB on disk
        |
        v   (2) <article> extract, walk H2/H3/H4 hierarchy
data/processed/chunks.jsonl    2,681 chunks, 265k tokens
        |
        v   (3) batch embed (100/call), sha256 IDs
chroma_db/                     2,554 unique vectors (127 dedupes)
        ^
        |
   query embed
        |
        v   (4) top-5 + title-keyword boost
   retrieved chunks
        |
        v   (5) grounded prompt, gpt-4o-mini, temp 0.1
   streamed answer + [n] citations -> Streamlit UI
```

## Components

### `src/scraper.py` — BFS crawler

- Starts at `HANDBOOK_ROOT_URL`, BFS over internal `/handbook/*` links.
- Reads `robots.txt` once at startup, calls `RobotFileParser.can_fetch` per URL.
- Throttle: `time.sleep(1.0)` between fetches. User-Agent identifies the project.
- **Idempotent on disk.** Cached pages are read from `raw_pages/`; their links are still traversed. Resume after interruption is a free no-op.
- 4 dead links produce loud `FAIL` log entries, not silent drops.

**Why BFS instead of the sitemap?** The sitemap (`/sitemap-index.xml`) would catch ~5-10× more pages. BFS was chosen to keep the demo tight and the corpus auditable; the trade-off is documented in `eval/report.md`.

### `src/chunker.py` — hierarchical splitting

- `BeautifulSoup` to find `<article>`; drop nav/footer/script/style/svg in-place.
- Recursive walk through `<article>` descendants. Maintain a header stack on H2/H3/H4. Body text accumulates under the active stack until the next header, at which point the buffer flushes.
- For each `(header_stack, body)` section, run `RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100, separators=["\n\n", "\n", ". ", " "])`. **Splitter never crosses a header boundary**, so each chunk's `section_header` metadata is genuinely the surrounding section.
- Output: `chunks.jsonl`, one record per chunk, with `id`, `text`, and metadata (`source_url`, `page_title`, `section_header`, `chunk_index`, `token_count`).

**Why not Markdown-aware splitting?** Per-element walk is enough for PostHog's HTML and avoids the Markdown round-trip. If the corpus grows to include other shapes (e.g., tables, code blocks), the walker is the place to extend.

### `src/embedder.py` — batch embed + ChromaDB

- ID = `sha256(text)[:16]`. Effects:
  - Idempotent: re-running with no chunks.jsonl changes is an O(1) no-op.
  - Free deduplication: 127/2,681 chunks turned out to be byte-identical (shared boilerplate across pages); they collapse into 2,554 unique vectors.
- Batches of 100 chunks/call. OpenAI's API supports up to 2,048; 100 keeps each call small enough that a transient failure costs cents to retry.
- **Pre-filter step:** before each batch, `collection.get(ids=[...], include=[])` returns the subset already in the DB; we only embed the complement. Lets `embed_chunks()` resume from a partial run for free.

**Why ChromaDB 1.x and not 0.5?** Chosen for the cp39-abi3 wheel: a single binary that works on every Python ≥ 3.9 with no compile step. ChromaDB 0.5 pulls in `chroma-hnswlib` (no wheels for any Python ≥ 3.13), which would have required MSVC to source-build.

**Why no `metadata={"hnsw:space": "cosine"}`?** OpenAI v3 embeddings are unit-normalized, so for our usage cosine and L2 produce identical rankings. Documented in `retriever.py`. The next index rebuild should switch to explicit cosine for clarity.

### `src/retriever.py` — top-k + title boost

- Embeds the query with the same model used at index time.
- Fetches `k * 3` candidates from ChromaDB.
- **Title-keyword boost:** if any non-stopword query token also appears in a candidate's `page_title`, add `+0.05` to its similarity. Re-rank, trim to `k`.
- Distance → similarity conversion: for unit vectors, `||a - b||² = 2 - 2·cos(a, b)`, so `similarity = 1 - distance/2`. Clamped to `[0, 1]` for display.

**Why a small (+0.05) boost?** Large enough to break ties when retrieval finds adjacent off-topic pages with marginally closer text, small enough that it never overrules a clear semantic winner. Eval shows the boost helped on Q2 and Q3 of the manual smoke tests; it added noise on Q1 ("posthog" matches every PostHog title). A corpus-specific stopword list for the boost (`{"posthog"}`) would tighten this.

### `src/generator.py` — grounded LLM

- System prompt enforces five rules: only the excerpts as evidence, abstain on insufficient context, inline `[n]` citations, ≤250 words, no marketing voice.
- Temperature 0.1. `gpt-4o-mini`.
- Two entry points:
  - `generate_answer(query, chunks)` — blocking, returns `AnswerResult`.
  - `stream_answer(query, chunks)` — returns `StreamingAnswer`, an iterable yielding content deltas. After exhaustion, `tokens_used` and `full_text` are populated.
- Streaming uses OpenAI's `stream_options={"include_usage": True}` so the final stream event carries the usage object.

**Why two entry points?** The eval harness wants a clean total-tokens number per call (blocking is simpler). The Streamlit UI wants `st.write_stream` (streaming). Sharing a `_build_user_message` and `_SYSTEM_PROMPT` keeps the contract identical.

### `src/pipeline.py` — orchestrator

- Single `ask(query, k=5) -> AskResult`.
- Wall-clock latency per stage (`time.perf_counter`) returned alongside answer + chunks.
- No printing or logging. Callers (CLI, eval, Streamlit) pull only what they need.

### `app/streamlit_app.py` — UI

- `st.session_state` keyed on `active_query`. Re-renders on sidebar/expander interactions don't re-trigger the LLM (results are cached per query).
- Chips and free-form input both funnel through `_trigger_query`, which idempotently sets the active query.
- `@st.cache_resource` for the ChromaDB collection handle (one per process).
- `@st.cache_data(ttl=60)` for `_index_stats()` so the sidebar doesn't hit Chroma on every interaction.

## Design decisions, in one place

| Decision | Why |
|---|---|
| BFS scrape (not sitemap) | Tight, auditable, demo-shaped. ~10× smaller corpus is the trade-off, documented. |
| Chunk = 800 chars, 100 overlap | Standard RAG starting point. Avg actual chunk is 99 tokens, well under the embedding model's 8k limit. |
| Hierarchy-aware chunking | Section header is genuine evidence about the chunk's topic; useful in metadata, useful for the title-keyword boost. |
| `sha256(text)` IDs | Free idempotency + free dedup. Simpler than maintaining a chunk-version index. |
| ChromaDB 1.5 (local, persistent) | Single abi3 wheel installs cleanly on Python 3.14 with no compiler. Local file = no infra. |
| `text-embedding-3-small` | Cheap (~$0.02/M), 1,536-dim is enough at this scale, unit-normalized so cosine == L2. |
| `gpt-4o-mini`, temp 0.1 | Cheapest model that follows source-grounding instructions reliably; low temp for stable citations. |
| Title-keyword boost (+0.05) | Cheap nudge that helps on-topic pages without overruling clear semantic winners. |
| Streaming UI | Cuts perceived latency from ~5s to ~2s (time-to-first-token). Total wall-clock is unchanged. |

## What's not implemented (and why not)

- **Cross-encoder re-ranker.** Would likely lift retrieval hit rate from 70% to 80%+. Skipped because it adds a second model dep and ~50ms per query; out of scope for a portfolio piece.
- **Per-query caching.** A repeat query re-embeds the question. Trivial Streamlit-side fix; not worth the complexity for a demo.
- **Sitemap-based scraping.** Would 5-10× the corpus. The BFS path was chosen and locked in early; switching is a 30-line patch in `scraper.py` if needed later.
- **Chunk-level metadata filters.** `collection.query(where={...})` would let users filter by section or page. Not exposed in the UI.
- **Per-run cumulative cost tracking.** Streamlit shows a session estimate; nothing persists across processes. A `data/processed/build_stats.json` written by the embedder would solve this cleanly.
- **Rate limit / API error backoff.** Single try, loud raise. Fine for a demo where every call is one of < 100 in a session.

## Failure modes seen in the eval

`eval/report.md` contains the per-question breakdown. Three failure-mode buckets:

1. **Retrieval miss, correct answer** (5/6 of the misses). Canonical top-level summary page is out-ranked by deeper sub-pages discussing the same topic; deeper pages still produce a correct answer. Suggests a future page-length or URL-depth boost.
2. **Retrieval miss, off-topic answer** (1 case: "Why does PostHog exist?"). The expected page wasn't in top-5 and the system pulled framing from open-source-sponsorship and culture pages instead. Topic coverage was 0% but the answer is technically coherent.
3. **Low topic coverage with retrieval hit** (rare). Usually a question-design issue rather than a system bug — e.g., "How did PostHog get started?" got the right Story page but the model didn't say "Y Combinator" verbatim, even though the answer was correct.

## What I'd build next

Ranked roughly by ROI:

1. **Sitemap-based scraping.** ~10× corpus, 30-line patch.
2. **Cross-encoder re-ranker.** +~10pp retrieval hit rate, ~50ms/query.
3. **Top-level page boost.** Specific to the failure pattern above; lifts canonical pages back into top-5.
4. **Per-corpus boost stopwords.** Drop `"posthog"` from boost-keywords; reduce noise.
5. **Persistent build stats.** `data/processed/build_stats.json` for accurate sidebar lifetime cost.
6. **Streaming-aware eval.** Currently the eval harness uses blocking `ask`, so it doesn't measure time-to-first-token. Worth adding for fair UX comparisons.
