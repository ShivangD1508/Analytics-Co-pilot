"""Retrieved chunks plus query to grounded LLM answer.

Sends a fixed system prompt that constrains the model to ONLY use the
numbered context excerpts, to abstain when they don't cover the
question, to cite inline with [n] tags, and to keep replies under 250
words. Calls `gpt-4o-mini` at low temperature (0.1) for stability.

Two entry points:
    `generate_answer(query, chunks)`        - blocking, returns AnswerResult
    `stream_answer(query, chunks)`          - returns StreamingAnswer; iterate
                                              for content deltas, then read
                                              .full_text / .tokens_used.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

from openai import OpenAI, OpenAIError

from src.config import OPENAI_API_KEY, OPENAI_LLM_MODEL
from src.retriever import RetrievedChunk

_TEMPERATURE: float = 0.1
_MAX_OUTPUT_TOKENS: int = 600
_SYSTEM_PROMPT: str = (
    "You answer questions about PostHog's company handbook using ONLY the "
    "numbered context excerpts provided. Follow these rules strictly:\n"
    "\n"
    "1. Use ONLY information from the excerpts. Do not draw on outside "
    "knowledge.\n"
    "2. If the excerpts don't contain enough information to answer, say so "
    "plainly. Do not guess or fill gaps.\n"
    "3. Cite every factual claim inline with bracketed numbers that match "
    "the excerpt numbers, e.g. [1], [2]. Multiple citations per claim are "
    "fine.\n"
    "4. Keep answers under 250 words.\n"
    "5. Be direct and concrete. No marketing voice, no filler, no headers."
)


@dataclass
class Source:
    """One citation entry used by an answer.

    Attributes:
        index: 1-based citation number, matches the [n] tags in the answer.
        page_title: Page title from chunk metadata.
        section_header: Section path from chunk metadata, may be empty.
        source_url: Permalink to the original handbook page.
    """

    index: int
    page_title: str
    section_header: str
    source_url: str


@dataclass
class AnswerResult:
    """Output of `generate_answer`.

    Attributes:
        answer: The model's answer text, with inline [n] citations.
        sources: Ordered list of `Source` records the model could cite.
        tokens_used: Total prompt + completion tokens for the call.
    """

    answer: str
    sources: list[Source]
    tokens_used: int


def _build_user_message(query: str, chunks: list[RetrievedChunk]) -> str:
    """Render the user-side prompt with numbered context excerpts.

    Args:
        query: The user's question.
        chunks: Ordered retrieved chunks; index in this list becomes
            the [n] citation tag.

    Returns:
        A multiline string with the question followed by numbered
        excerpts. If `chunks` is empty, the model is told so directly
        so it can abstain.
    """
    if not chunks:
        return f"Question: {query}\n\nContext excerpts: (none provided)"

    parts: list[str] = [f"Question: {query}", "", "Context excerpts:"]
    for i, chunk in enumerate(chunks, start=1):
        title = chunk.metadata.get("page_title", "")
        section = chunk.metadata.get("section_header", "")
        header = f'[{i}] from "{title}"'
        if section:
            header += f' — section "{section}"'
        header += ":"
        parts.append(header)
        parts.append(chunk.text)
        parts.append("")
    return "\n".join(parts).rstrip()


def generate_answer(
    query: str, chunks: list[RetrievedChunk]
) -> AnswerResult:
    """Generate a grounded answer for `query` from `chunks`.

    Args:
        query: The user's natural-language question.
        chunks: Retrieved chunks (output of `retriever.retrieve`).
            Order matters: index `i` in this list is what the
            model will cite as [i+1].

    Returns:
        An `AnswerResult` with the model's text, the citation
        directory, and total tokens used by the call.

    Raises:
        ValueError: If `query` is empty / whitespace-only.
        RuntimeError: If the OpenAI API call fails.
    """
    if not query.strip():
        raise ValueError("query must be non-empty")

    user_message = _build_user_message(query, chunks)
    client = OpenAI(api_key=OPENAI_API_KEY)
    try:
        resp = client.chat.completions.create(
            model=OPENAI_LLM_MODEL,
            temperature=_TEMPERATURE,
            max_tokens=_MAX_OUTPUT_TOKENS,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
    except OpenAIError as exc:
        raise RuntimeError(
            f"OpenAI chat completion failed for query {query!r}: {exc}"
        ) from exc

    answer_text = (resp.choices[0].message.content or "").strip()
    return AnswerResult(
        answer=answer_text,
        sources=_build_sources(chunks),
        tokens_used=resp.usage.total_tokens,
    )


def _build_sources(chunks: list[RetrievedChunk]) -> list[Source]:
    """Project retrieved chunks down to their citation directory."""
    return [
        Source(
            index=i,
            page_title=c.metadata.get("page_title", ""),
            section_header=c.metadata.get("section_header", ""),
            source_url=c.metadata.get("source_url", ""),
        )
        for i, c in enumerate(chunks, start=1)
    ]


@dataclass
class StreamingAnswer:
    """Iterable wrapper around a streamed chat completion.

    Iterating the instance yields content deltas (strings) as the
    model produces them. After iteration finishes, `full_text` holds
    the assembled answer and `tokens_used` holds the total token
    count reported by the API. `sources` is populated up-front from
    the chunks passed in.

    Streamlit usage:
        streamer = stream_answer(query, chunks)
        full_text = st.write_stream(streamer)
        # streamer.tokens_used now reflects the call
    """

    query: str
    chunks: list[RetrievedChunk]
    sources: list[Source] = field(init=False)
    full_text: str = field(default="", init=False)
    tokens_used: int = field(default=0, init=False)
    _exhausted: bool = field(default=False, init=False, repr=False)

    def __post_init__(self) -> None:
        self.sources = _build_sources(self.chunks)

    def __iter__(self) -> Iterator[str]:
        client = OpenAI(api_key=OPENAI_API_KEY)
        try:
            stream = client.chat.completions.create(
                model=OPENAI_LLM_MODEL,
                temperature=_TEMPERATURE,
                max_tokens=_MAX_OUTPUT_TOKENS,
                stream=True,
                stream_options={"include_usage": True},
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": _build_user_message(self.query, self.chunks),
                    },
                ],
            )
        except OpenAIError as exc:
            raise RuntimeError(
                f"OpenAI streaming chat completion failed for query "
                f"{self.query!r}: {exc}"
            ) from exc

        for event in stream:
            if event.usage is not None:
                self.tokens_used = event.usage.total_tokens
            if not event.choices:
                continue
            delta = event.choices[0].delta.content or ""
            if delta:
                self.full_text += delta
                yield delta
        self._exhausted = True

    def to_result(self) -> AnswerResult:
        """Build an `AnswerResult` from the consumed stream.

        Raises:
            RuntimeError: If the stream has not been iterated yet.
        """
        if not self._exhausted:
            raise RuntimeError(
                "StreamingAnswer.to_result() called before stream was consumed"
            )
        return AnswerResult(
            answer=self.full_text.strip(),
            sources=self.sources,
            tokens_used=self.tokens_used,
        )


def stream_answer(query: str, chunks: list[RetrievedChunk]) -> StreamingAnswer:
    """Build a `StreamingAnswer` for `query` over `chunks`.

    Args:
        query: User question.
        chunks: Retrieved context (output of `retriever.retrieve`).

    Returns:
        A `StreamingAnswer` ready to iterate.

    Raises:
        ValueError: If `query` is empty / whitespace-only.
    """
    if not query.strip():
        raise ValueError("query must be non-empty")
    return StreamingAnswer(query=query, chunks=chunks)
