# Analytics Co-pilot

A RAG system over PostHog's public handbook (~160 pages, 2,554 source-cited chunks). Ask natural-language questions about how a real public-facing tech company actually operates and get grounded answers with inline citations to the original handbook pages.

> Built as a portfolio piece to demonstrate end-to-end RAG: scrape, chunk, embed, retrieve, generate, evaluate.

## What it does

A Streamlit UI in front of a retrieval-augmented generation pipeline:

1. **Scrape** — BFS-crawl posthog.com/handbook, respecting robots.txt, 1 req/s, idempotent on disk.
2. **Chunk** — extract `<article>` content, walk the H2/H3/H4 hierarchy, split with `RecursiveCharacterTextSplitter` (chunk_size=800, overlap=100) so chunks never cross a header boundary.
3. **Embed** — batch (100/call) into OpenAI `text-embedding-3-small`, store in a local persistent ChromaDB. Idempotent on `sha256(text)`.
4. **Retrieve** — embed the query with the same model, top-5 by similarity, optional title-keyword re-ranking.
5. **Generate** — pass numbered context to `gpt-4o-mini` (temp 0.1) under a strict source-grounding system prompt: cite every claim, abstain if context is thin, ≤250 words.
6. **Stream** — answer renders word-by-word; sources expander shows similarity scores and clickable URLs.

## Try it

Four example questions (each lives as a clickable chip in the UI):
- "How does PostHog handle feature flag cleanup?"
- "What's the company's approach to remote work?"
- "How do they structure engineering teams?"
- "What's their compensation philosophy?"

## Run it locally

Requires Python 3.14 on Windows (other platforms should work; pin versions chosen for 3.14 wheel availability) and an OpenAI API key.

```bash
# 1. Clone and create a venv
python -m venv .venv
.venv\Scripts\activate.bat        # Windows cmd
# .\.venv\Scripts\Activate.ps1    # Windows PowerShell
# source .venv/bin/activate       # macOS/Linux

# 2. Install
pip install -r requirements.txt

# 3. Add your OpenAI key
copy .env.example .env
# edit .env, replace sk-replace-me with a real key

# 4. Build the index (one-time, ~$0.005)
python scripts/1_scrape.py              # ~3 min, 124 MB on disk
python scripts/2_chunk_and_embed.py     # ~30 sec

# 5. Launch the UI
streamlit run app/streamlit_app.py
```

## Architecture

```mermaid
flowchart LR
    HB[posthog.com/handbook] -->|BFS scrape, robots-aware| RAW[data/raw_pages/*.html]
    RAW -->|article extract<br/>H2/H3 hierarchy<br/>800-char chunks| CHK[chunks.jsonl]
    CHK -->|text-embedding-3-small<br/>batch=100, sha256 IDs| DB[(ChromaDB<br/>2,554 vectors)]

    Q[user query] -->|embed query| RET[retrieve top-5<br/>+ title-keyword boost]
    DB --> RET
    RET -->|grounded prompt<br/>gpt-4o-mini, temp 0.1| GEN[answer with inline citations]
    GEN -->|stream tokens| UI[Streamlit UI]
```

See [architecture.md](architecture.md) for the design rationale on each component.

## Evaluation

Twenty hand-curated questions across eight categories (values, engineering, product, ops, compensation, remote work, hiring, tooling). The harness scores three things and writes [eval/report.md](eval/report.md) on every run.

| Metric | Value |
|---|---|
| Retrieval hit rate | **70%** (14/20 expected sources in top-5) |
| Mean topic coverage | **85%** |
| Latency p50 | 4.76 s |
| Latency p95 | 5.94 s |
| Errors | 0 |

**Per-category strength:** compensation, ops, remote work, people, and tooling are 100% on retrieval and topic coverage. The retrieval misses cluster on **canonical top-level handbook pages** (`why-does-posthog-exist`, `world-class-engineering`, `low-prices`, `wide-company`, `making-users-happy`) — short, summary-style pages that get out-ranked by deeper sub-pages discussing the same topic. The system still produces correct answers in those cases (mean topic coverage on retrieval-misses was 83%), but the canonical page itself doesn't surface. Future work would add a URL-depth or page-length boost to lift them.

```bash
python eval/run_eval.py     # runs all 20, overwrites eval/report.md
```

## Cost

| Step | Tokens | USD |
|---|---|---|
| Index build (one-time) | 253,071 | **$0.0051** |
| One query (embed + LLM) | ~800 | ~$0.0002 |
| Full 20-question eval | 17,855 | $0.0036 |

The corpus is small enough that the entire system, end-to-end, is sub-cent. Scaling 10× larger keeps it under $0.10.

## Tech stack

| | |
|---|---|
| Language | Python 3.14 |
| Scraping | `requests` + `beautifulsoup4`, robots.txt-aware, BFS, 1 req/s |
| Chunking | `langchain-text-splitters` `RecursiveCharacterTextSplitter` |
| Embeddings | OpenAI `text-embedding-3-small` (1,536-dim, ~$0.02/M tokens) |
| Vector store | ChromaDB 1.5 (local, persistent, single-file abi3 wheel) |
| LLM | OpenAI `gpt-4o-mini` (temp 0.1, streaming with `stream_options={"include_usage": True}`) |
| UI | Streamlit 1.40 with `st.write_stream` |
| Tokenization | `tiktoken` (`cl100k_base`) for token counts |
| Style | Type hints, Google-style docstrings, `pathlib.Path`, no global state outside `src/config.py` |

## Limitations

Honest list, kept short:

- **Coverage gap.** BFS scrape from the handbook root yields ~160 pages because PostHog's full nav is hydrated client-side. The full handbook is closer to 1,200 pages. A sitemap-driven scraper (`https://posthog.com/sitemap/sitemap-index.xml`) would 5–10× the corpus. Decision was logged in `eval/report.md`.
- **Brand-name boost noise.** The title-keyword boost fires on `"posthog"` for almost every query, which adds little signal in a PostHog-only corpus. A per-corpus stopword list for the boost would be cheap to add.
- **Single distance metric.** Collection uses ChromaDB's default L2; OpenAI v3 embeddings are unit-normalized so L2 ranking is identical to cosine, but the next person to read the code shouldn't have to derive that — switching to explicit `hnsw:space: cosine` is a one-line fix on the next index rebuild.
- **No re-ranking model.** Top-5 candidates aren't re-scored with a cross-encoder. Adding `bge-reranker` would likely lift retrieval hit rate at the cost of ~50ms per query.
- **No caching.** Every query re-embeds the question, even repeats. Trivial fix in the Streamlit layer.

## Repository layout

```
Analytics-Co-pilot/
├── CLAUDE.md                       project rules
├── README.md                       you are here
├── architecture.md                 design notes per component
├── requirements.txt
├── .env.example
├── data/
│   ├── raw_pages/                  scraped HTML (gitignored, regenerable)
│   └── processed/
│       └── chunks.jsonl            committed
├── src/
│   ├── config.py                   constants and env loading
│   ├── scraper.py                  BFS crawler, robots-aware
│   ├── chunker.py                  HTML to hierarchical chunks
│   ├── embedder.py                 OpenAI batch embed + ChromaDB
│   ├── retriever.py                top-k similarity + boost
│   ├── generator.py                grounded LLM, blocking + streaming
│   └── pipeline.py                 retriever + generator orchestrator
├── eval/
│   ├── eval_questions.json         20 hand-curated Q/A pairs
│   ├── run_eval.py                 harness
│   └── report.md                   latest run output
├── app/
│   └── streamlit_app.py            UI
└── scripts/
    ├── 1_scrape.py
    ├── 2_chunk_and_embed.py
    └── 3_run_app.py
```

## Author

Built by [Shivaang Dayavarshetty](mailto:shivaang.dayavarshetty@gmail.com).

Code: <https://github.com/ShivangD1508/Analytics-Co-pilot>
