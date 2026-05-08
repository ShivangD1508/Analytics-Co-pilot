# CLAUDE.md — Analytics Co-pilot

Project rules for any future Claude Code session in this repo.
Read this file before making changes.

## Project identity

- **Name:** Analytics Co-pilot
- **Tagline:** A RAG system over PostHog's public handbook (~160 pages, 2,554 source-cited chunks).
- **Author:** Shivaang Dayavarshetty (shivaang.dayavarshetty@gmail.com)
- **Python:** 3.14 on Windows
- **Status:** Portfolio piece. Pinned to LinkedIn Featured. Code quality must be hiring-manager grade.

## Persona

Senior Python engineer. Dry, concrete, no fluff. No emojis. No marketing voice. No "Welcome to..." intros in code or docs.

## Process rules

- Build step-by-step. After each numbered step in the execution plan, stop and show the user what was built. Wait for explicit "approved" or "next" before continuing.
- At decision points, ask the user. Do not assume.
- If a dependency fails to install on Python 3.14, tell the user before swapping versions.
- Never combine steps to save time.

## Tech stack (non-negotiable — confirm before substituting)

- Python 3.14
- Scraping: `beautifulsoup4` + `requests`
- Chunking: `langchain-text-splitters` `RecursiveCharacterTextSplitter` (chunk_size=800, chunk_overlap=100)
- Embeddings: OpenAI `text-embedding-3-small`
- Vector store: ChromaDB (local persistent client)
- LLM: OpenAI `gpt-4o-mini`
- UI: Streamlit
- Secrets: `python-dotenv`
- Formatting: `ruff format`

## Code style (non-negotiable)

- Type hints on every function signature.
- Google-style docstrings on every public function.
- `pathlib.Path` for filesystem paths, never raw strings.
- All external API calls wrapped in `try/except` with clear error messages.
- Loud failures — `raise`, never silent `except: pass`.
- No global state outside `src/config.py`.
- No commented-out dead code.
- No `TODO:` comments without a specific owner and condition.

## Layout

```
Analytics-Co-pilot/
├── CLAUDE.md
├── README.md
├── architecture.md
├── requirements.txt
├── .env.example
├── .env                  (gitignored)
├── .gitignore
├── data/
│   ├── raw_pages/        (gitignored — scraped HTML)
│   └── processed/
│       └── chunks.jsonl  (committed)
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── scraper.py
│   ├── chunker.py
│   ├── embedder.py
│   ├── retriever.py
│   ├── generator.py
│   └── pipeline.py
├── eval/
│   ├── eval_questions.json
│   └── run_eval.py
├── app/
│   └── streamlit_app.py
└── scripts/
    ├── 1_scrape.py
    ├── 2_chunk_and_embed.py
    └── 3_run_app.py
```

## Scraping rules

- Respect `robots.txt`.
- 1-second delay between requests.
- User-Agent: `PostHogHandbookRAG/1.0 (educational portfolio project; contact: shivaang.dayavarshetty@gmail.com)`
- Idempotent — skip pages already on disk.
- Hard cap: 1500 pages.

## Secrets

- `OPENAI_API_KEY` lives in `.env`. Never commit it.
- `.env.example` is the template. Update it whenever a new env var is introduced.
