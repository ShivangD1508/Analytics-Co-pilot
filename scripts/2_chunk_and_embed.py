"""Entrypoint: chunk raw_pages and embed chunks into ChromaDB.

Both steps are idempotent. Re-chunking is fast and overwrites
`data/processed/chunks.jsonl`; embedding skips any chunk whose text
hash is already in the collection.

Usage:
    python scripts/2_chunk_and_embed.py
    python scripts/2_chunk_and_embed.py --skip-chunk     # only re-embed
    python scripts/2_chunk_and_embed.py --skip-embed     # only re-chunk
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chunker import chunk_all_pages
from src.embedder import embed_chunks


def main() -> None:
    """Run chunker and/or embedder."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-chunk",
        action="store_true",
        help="Skip the chunking step (use existing chunks.jsonl).",
    )
    parser.add_argument(
        "--skip-embed",
        action="store_true",
        help="Skip the embedding step.",
    )
    args = parser.parse_args()

    if not args.skip_chunk:
        print("=== chunking ===")
        chunk_all_pages()
        print()
    if not args.skip_embed:
        print("=== embedding ===")
        embed_chunks()


if __name__ == "__main__":
    main()
