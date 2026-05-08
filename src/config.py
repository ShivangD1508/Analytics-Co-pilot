"""Central configuration: paths, model names, chunking parameters, and secrets.

This is the only module allowed to hold global state. Everything else imports
from here. Loading the API key is loud: if `OPENAI_API_KEY` is missing or still
the placeholder, importing this module raises `RuntimeError`.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_PAGES_DIR: Path = DATA_DIR / "raw_pages"
PROCESSED_DIR: Path = DATA_DIR / "processed"
CHUNKS_PATH: Path = PROCESSED_DIR / "chunks.jsonl"
CHROMA_PERSIST_DIR: Path = PROJECT_ROOT / "chroma_db"

CHROMA_COLLECTION_NAME: str = "posthog_handbook"

OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
OPENAI_LLM_MODEL: str = "gpt-4o-mini"

CHUNK_SIZE: int = 800
CHUNK_OVERLAP: int = 100

HANDBOOK_ROOT_URL: str = "https://posthog.com/handbook"
SCRAPER_USER_AGENT: str = (
    "PostHogHandbookRAG/1.0 "
    "(educational portfolio project; contact: shivaang.dayavarshetty@gmail.com)"
)
SCRAPER_REQUEST_DELAY_SECONDS: float = 1.0
SCRAPER_PAGE_CAP: int = 1500


def load_openai_api_key() -> str:
    """Load and validate the OpenAI API key from `.env`.

    Loads `.env` via python-dotenv (no-op if it doesn't exist), then reads
    `OPENAI_API_KEY` from the environment. Raises if the key is missing,
    empty, or still the placeholder from `.env.example`.

    Returns:
        The validated OpenAI API key.

    Raises:
        RuntimeError: If `OPENAI_API_KEY` is missing, empty, or set to the
            placeholder value `sk-replace-me`.
    """
    load_dotenv(PROJECT_ROOT / ".env")
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Copy .env.example to .env "
            "and fill in a real key from https://platform.openai.com/api-keys."
        )
    if key == "sk-replace-me":
        raise RuntimeError(
            "OPENAI_API_KEY is still the placeholder value. "
            "Edit .env and replace sk-replace-me with a real key."
        )
    return key


OPENAI_API_KEY: str = load_openai_api_key()
