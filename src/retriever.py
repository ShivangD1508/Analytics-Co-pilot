"""Query to top-k chunks via ChromaDB similarity search.

Embeds the query with `text-embedding-3-small` (same model used at
index time), runs a similarity query against the persistent
`posthog_handbook` collection, and optionally re-ranks the top
candidates with a small page-title-keyword boost.

Distance metric note: the collection uses ChromaDB's default L2
distance. OpenAI's text-embedding-3 family returns unit vectors, and
for unit vectors L2-squared distance and cosine similarity are
monotonically related (||a-b||^2 = 2 - 2*cos(a,b)) — so L2 ranking
is identical to cosine ranking. We expose `similarity = 1 - dist/2`
for human-readable scores in [0, 1].
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from chromadb import PersistentClient
from openai import OpenAI

from src.config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
)

_TITLE_BOOST: float = 0.05
_FETCH_MULTIPLIER: int = 3

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being",
        "but", "by", "could", "did", "do", "does", "for", "from",
        "had", "has", "have", "he", "her", "his", "how", "i", "in",
        "is", "it", "its", "may", "might", "must", "my", "no", "not",
        "of", "on", "or", "our", "s", "she", "should", "so", "than",
        "that", "the", "their", "them", "these", "they", "this",
        "those", "to", "was", "we", "were", "what", "when", "where",
        "which", "who", "whose", "why", "will", "with", "would",
        "you", "your", "yes",
    }
)


@dataclass
class RetrievedChunk:
    """One result from a `retrieve()` call.

    Attributes:
        id: ChromaDB ID (sha256(text)[:16] from the embedder).
        text: The chunk content.
        metadata: source_url, page_title, section_header, etc.
        distance: Raw distance from ChromaDB (lower is closer).
        similarity: Normalized [0, 1] cosine-similarity-equivalent.
            If `title_boosted` is True, this score has had
            `_TITLE_BOOST` added to it.
        title_boosted: Whether the title-keyword boost fired.
    """

    id: str
    text: str
    metadata: dict[str, Any]
    distance: float
    similarity: float
    title_boosted: bool


def _query_keywords(query: str) -> set[str]:
    """Lowercased content tokens from the query, stopwords removed.

    Args:
        query: Raw user question.

    Returns:
        A set of single-word keywords (length >= 2, stopwords removed).
    """
    tokens = re.findall(r"[a-z0-9]+", query.lower())
    return {t for t in tokens if len(t) >= 2 and t not in _STOPWORDS}


def _title_words(title: str) -> set[str]:
    """Lowercased word tokens from a page title, no stopword filter."""
    return set(re.findall(r"[a-z0-9]+", title.lower()))


def _distance_to_similarity(distance: float) -> float:
    """Map ChromaDB L2-squared distance on unit vectors to cosine similarity.

    For unit vectors `a`, `b`: ||a - b||^2 = 2 - 2 * (a . b), so the
    cosine similarity is 1 - dist/2. Result is clamped to [0, 1].
    """
    return max(0.0, min(1.0, 1.0 - distance / 2.0))


def _embed_query(client: OpenAI, query: str) -> list[float]:
    """Single-input embedding call. Raises on API failure.

    Args:
        client: An authenticated OpenAI client.
        query: The user query.

    Returns:
        A 1536-dim embedding vector.

    Raises:
        RuntimeError: If the OpenAI API call fails.
    """
    try:
        resp = client.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL, input=query
        )
    except Exception as exc:
        raise RuntimeError(
            f"OpenAI embedding call failed for query {query!r}: {exc}"
        ) from exc
    return resp.data[0].embedding


def retrieve(
    query: str,
    k: int = 5,
    boost_title_keywords: bool = True,
) -> list[RetrievedChunk]:
    """Embed `query` and return the top-k matching chunks from the handbook.

    When `boost_title_keywords` is True, the function fetches `k *
    _FETCH_MULTIPLIER` candidates from ChromaDB, applies a +0.05
    boost to any candidate whose `page_title` shares a word with the
    query's content keywords, re-sorts, and trims to `k`. This nudges
    on-topic pages above marginally-closer-but-off-topic matches
    without overruling clear semantic winners.

    Args:
        query: Natural-language question.
        k: Number of chunks to return.
        boost_title_keywords: Toggle the title-keyword re-ranking.

    Returns:
        Ordered list of `RetrievedChunk` (best first), length <= k.
    """
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")

    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    chroma_client = PersistentClient(path=str(CHROMA_PERSIST_DIR))
    collection = chroma_client.get_collection(name=CHROMA_COLLECTION_NAME)

    query_vec = _embed_query(openai_client, query)
    keywords = _query_keywords(query) if boost_title_keywords else set()
    fetch_n = k * _FETCH_MULTIPLIER if boost_title_keywords else k

    raw = collection.query(query_embeddings=[query_vec], n_results=fetch_n)

    ids = raw["ids"][0]
    docs = raw["documents"][0]
    metas = raw["metadatas"][0]
    dists = raw["distances"][0]

    results: list[RetrievedChunk] = []
    for i, chunk_id in enumerate(ids):
        meta = metas[i]
        sim = _distance_to_similarity(dists[i])
        boosted = bool(
            keywords
            and (keywords & _title_words(meta.get("page_title", "")))
        )
        if boosted:
            sim = min(1.0, sim + _TITLE_BOOST)
        results.append(
            RetrievedChunk(
                id=chunk_id,
                text=docs[i],
                metadata=meta,
                distance=dists[i],
                similarity=sim,
                title_boosted=boosted,
            )
        )

    results.sort(key=lambda r: r.similarity, reverse=True)
    return results[:k]
