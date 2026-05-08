"""Retriever + generator orchestration with stage-level latency logging.

`ask(query)` runs the full RAG flow and returns a single `AskResult`
containing the answer, the chunks it was grounded on, and a
breakdown of wall-clock seconds for retrieve and generate stages.
Callers (CLI, eval harness, Streamlit) can pull whichever fields
they need; the pipeline does not print or log on its own.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from src.generator import AnswerResult, generate_answer
from src.retriever import RetrievedChunk, retrieve


@dataclass
class StageLatency:
    """Wall-clock seconds for each pipeline stage."""

    retrieve_seconds: float
    generate_seconds: float
    total_seconds: float


@dataclass
class AskResult:
    """Output of `ask`.

    Attributes:
        query: The user's question, verbatim.
        answer: The generator's answer, sources, and token count.
        chunks: The exact chunks passed to the generator. Order
            matches the citation indices in `answer.answer`.
        latency: Per-stage timings.
    """

    query: str
    answer: AnswerResult
    chunks: list[RetrievedChunk]
    latency: StageLatency


def ask(query: str, k: int = 5) -> AskResult:
    """Run the full RAG pipeline for one query.

    Stages:
        1. `retrieve(query, k=k)` — embed + similarity search + boost
        2. `generate_answer(query, chunks)` — grounded LLM completion

    Args:
        query: Natural-language question.
        k: Number of chunks to retrieve.

    Returns:
        An `AskResult` with answer, source chunks, and per-stage
        latencies measured by `time.perf_counter`.

    Raises:
        ValueError: If `query` is empty / whitespace-only.
        RuntimeError: Propagated from retriever / generator on
            OpenAI or ChromaDB errors.
    """
    if not query.strip():
        raise ValueError("query must be non-empty")

    t0 = time.perf_counter()
    chunks = retrieve(query, k=k)
    t1 = time.perf_counter()
    answer = generate_answer(query, chunks)
    t2 = time.perf_counter()

    latency = StageLatency(
        retrieve_seconds=t1 - t0,
        generate_seconds=t2 - t1,
        total_seconds=t2 - t0,
    )
    return AskResult(
        query=query,
        answer=answer,
        chunks=chunks,
        latency=latency,
    )
