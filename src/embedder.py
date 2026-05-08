"""Chunks to OpenAI embeddings into ChromaDB.

Reads `data/processed/chunks.jsonl`, embeds each chunk with
`text-embedding-3-small` in batches of 100, and stores the vectors in
a persistent ChromaDB collection at `./chroma_db/`.

The collection ID for each chunk is `sha256(chunk.text)[:16]` so the
embed step is idempotent: re-running skips any chunk whose text hash
is already in the collection. This also means a content change to a
chunk re-embeds it under a new ID, while a re-run with no changes is
a no-op.

Run via `scripts/2_chunk_and_embed.py`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from chromadb import PersistentClient
from openai import OpenAI, OpenAIError

from src.config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    CHUNKS_PATH,
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
)

_DEFAULT_BATCH_SIZE: int = 100
_EMBEDDING_PRICE_PER_1M_TOKENS_USD: float = 0.02


@dataclass
class EmbedStats:
    """Aggregate counters from an embed run."""

    chunks_in_jsonl: int = 0
    chunks_already_in_db: int = 0
    chunks_deduped_in_run: int = 0
    chunks_embedded: int = 0
    api_calls: int = 0
    tokens_used: int = 0

    @property
    def estimated_cost_usd(self) -> float:
        """Estimated cost of this run at the public OpenAI list price."""
        return (
            self.tokens_used
            / 1_000_000
            * _EMBEDDING_PRICE_PER_1M_TOKENS_USD
        )


def _hash_id(text: str) -> str:
    """First 16 hex chars of sha256(text). 64 bits is plenty for 2,681 chunks."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _load_chunks(path: Path) -> list[dict[str, Any]]:
    """Read the chunks JSONL file into memory.

    Args:
        path: Path to chunks.jsonl.

    Returns:
        A list of chunk dicts as written by `chunker.chunk_all_pages`.

    Raises:
        FileNotFoundError: If `path` does not exist.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"chunks file not found at {path}. Run the chunker first."
        )
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _dedupe_by_hash(
    pairs: list[tuple[str, dict[str, Any]]],
) -> tuple[list[tuple[str, dict[str, Any]]], int]:
    """Drop duplicate hashes, first-occurrence wins.

    Two chunks with byte-identical text will hash the same; we can't
    add them under the same ChromaDB ID, so we keep the first.

    Returns:
        (deduplicated list, number of dropped duplicates)
    """
    seen: set[str] = set()
    out: list[tuple[str, dict[str, Any]]] = []
    for chunk_hash, chunk in pairs:
        if chunk_hash in seen:
            continue
        seen.add(chunk_hash)
        out.append((chunk_hash, chunk))
    return out, len(pairs) - len(out)


def _filter_already_in_db(
    collection: Any,
    pairs: list[tuple[str, dict[str, Any]]],
) -> list[tuple[str, dict[str, Any]]]:
    """Return pairs whose hash is not yet stored in the collection.

    Args:
        collection: A ChromaDB collection.
        pairs: List of (hash, chunk) tuples to check.

    Returns:
        Subset of `pairs` whose hash is missing from `collection`.
    """
    if not pairs:
        return []
    ids_to_check = [h for h, _ in pairs]
    existing = set(collection.get(ids=ids_to_check, include=[])["ids"])
    return [(h, c) for h, c in pairs if h not in existing]


def _embed_batch(
    client: OpenAI, texts: list[str]
) -> tuple[list[list[float]], int]:
    """One OpenAI embedding API call.

    Args:
        client: An authenticated `OpenAI` client.
        texts: Up to 100 chunk texts to embed in this call.

    Returns:
        (list of embedding vectors, total tokens billed for this call).

    Raises:
        RuntimeError: If the OpenAI API returned an error.
    """
    try:
        resp = client.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL, input=texts
        )
    except OpenAIError as exc:
        raise RuntimeError(
            f"OpenAI embedding call failed for batch of {len(texts)}: {exc}"
        ) from exc
    return [item.embedding for item in resp.data], resp.usage.total_tokens


def embed_chunks(
    chunks_path: Path = CHUNKS_PATH,
    persist_dir: Path = CHROMA_PERSIST_DIR,
    collection_name: str = CHROMA_COLLECTION_NAME,
    batch_size: int = _DEFAULT_BATCH_SIZE,
) -> EmbedStats:
    """Embed every chunk in `chunks_path` into a persistent ChromaDB collection.

    Idempotent on chunk-text hash: re-running with no chunks.jsonl
    changes is a no-op. Partial runs can resume safely.

    Args:
        chunks_path: Path to chunks.jsonl produced by the chunker.
        persist_dir: Directory where ChromaDB will store its files.
        collection_name: Name of the ChromaDB collection.
        batch_size: Number of chunks per OpenAI API call (max 2048
            per the API; 100 keeps each call small enough to retry
            cheaply on failure).

    Returns:
        A populated `EmbedStats` instance.
    """
    chunks = _load_chunks(chunks_path)
    stats = EmbedStats(chunks_in_jsonl=len(chunks))

    persist_dir.mkdir(parents=True, exist_ok=True)
    client = PersistentClient(path=str(persist_dir))
    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=None,
    )
    openai_client = OpenAI(api_key=OPENAI_API_KEY)

    hashed: list[tuple[str, dict[str, Any]]] = [
        (_hash_id(c["text"]), c) for c in chunks
    ]
    deduped, dupes_dropped = _dedupe_by_hash(hashed)
    stats.chunks_deduped_in_run = dupes_dropped

    new_pairs = _filter_already_in_db(collection, deduped)
    stats.chunks_already_in_db = len(deduped) - len(new_pairs)

    print(f"chunks in jsonl:      {stats.chunks_in_jsonl}")
    print(f"deduped within run:   {stats.chunks_deduped_in_run}")
    print(f"already in chromadb:  {stats.chunks_already_in_db}")
    print(f"to embed this run:    {len(new_pairs)}")
    if not new_pairs:
        print("nothing to do")
        return stats

    print(f"batch size:           {batch_size}")
    print()

    for batch_start in range(0, len(new_pairs), batch_size):
        batch = new_pairs[batch_start : batch_start + batch_size]
        ids = [h for h, _ in batch]
        texts = [c["text"] for _, c in batch]
        metadatas = [
            {**c["metadata"], "chunk_hash": h, "chunk_id": c["id"]}
            for h, c in batch
        ]

        embeddings, tokens = _embed_batch(openai_client, texts)
        stats.api_calls += 1
        stats.tokens_used += tokens
        stats.chunks_embedded += len(batch)

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

        batch_num = batch_start // batch_size + 1
        total_batches = (len(new_pairs) + batch_size - 1) // batch_size
        print(
            f"  batch {batch_num}/{total_batches}: "
            f"+{len(batch)} chunks  "
            f"running={stats.chunks_embedded}/{len(new_pairs)}  "
            f"tokens={stats.tokens_used}"
        )

    print()
    print(
        f"done: embedded={stats.chunks_embedded}  "
        f"api_calls={stats.api_calls}  "
        f"tokens={stats.tokens_used}  "
        f"cost=${stats.estimated_cost_usd:.4f}"
    )
    return stats
