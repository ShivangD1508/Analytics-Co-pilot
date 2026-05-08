"""Streamlit demo UI.

Layout:
    - Header (title + subtitle)
    - 4 example-question chips and a free-form input
    - Streamed answer with inline citations
    - Sources expander (similarity scores + clickable URLs)
    - Sidebar with index stats and session-level cost estimate
    - Footer

Run with:
    streamlit run app/streamlit_app.py

The first import of `src.pipeline` triggers the API-key validation
in `src.config`. If `.env` is missing or holds the placeholder value,
this app will fail loudly on startup.
"""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st
from chromadb import PersistentClient

from src.config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    OPENAI_EMBEDDING_MODEL,
    OPENAI_LLM_MODEL,
)
from src.generator import stream_answer
from src.retriever import RetrievedChunk, retrieve

# Index build numbers from Step 5's embed run. Hardcoded because we
# don't persist per-run stats anywhere; if you re-embed from scratch,
# update these.
_INDEX_BUILD_TOKENS: int = 253_071
_INDEX_BUILD_COST_USD: float = 0.0051

# Rough all-in price per million tokens for gpt-4o-mini, weighted
# 80/20 input/output (typical for RAG with long context, short answer).
_GPT_4O_MINI_BLENDED_USD_PER_1M: float = 0.24

_GITHUB_REPO_URL: str = (
    "https://github.com/ShivangD1508/Analytics-Co-pilot"
)
_GITHUB_FOOTER_TEXT: str = (
    f"Built by Shivaang Dayavarshetty &middot; "
    f"`{_GITHUB_REPO_URL}`"
)

_EXAMPLE_QUERIES: list[str] = [
    "How does PostHog handle feature flag cleanup?",
    "What's the company's approach to remote work?",
    "How do they structure engineering teams?",
    "What's their compensation philosophy?",
]


@st.cache_resource(show_spinner=False)
def _collection() -> object:
    """Cached ChromaDB collection handle (one per Streamlit process)."""
    client = PersistentClient(path=str(CHROMA_PERSIST_DIR))
    return client.get_collection(name=CHROMA_COLLECTION_NAME)


@st.cache_data(ttl=60, show_spinner=False)
def _index_stats() -> tuple[int, str]:
    """Total vectors and a human-readable last-modified timestamp.

    Returns:
        (vector_count, last_modified_iso_string)
    """
    count = _collection().count()
    files = [p for p in CHROMA_PERSIST_DIR.rglob("*") if p.is_file()]
    latest = max((p.stat().st_mtime for p in files), default=0.0)
    if latest == 0.0:
        last_mod = "—"
    else:
        last_mod = datetime.fromtimestamp(latest).strftime("%Y-%m-%d %H:%M")
    return count, last_mod


def _estimate_cost(tokens: int) -> float:
    """Blended cost estimate at gpt-4o-mini pricing."""
    return tokens / 1_000_000 * _GPT_4O_MINI_BLENDED_USD_PER_1M


def _trigger_query(query: str) -> None:
    """Set the active query, clear any cached result, request a run."""
    query = query.strip()
    if not query:
        return
    if query == st.session_state.get("active_query"):
        return
    st.session_state.active_query = query
    st.session_state.result = None


def _render_sources(chunks: list[RetrievedChunk]) -> None:
    """Render the retrieved-source list inside an expander."""
    with st.expander(f"Sources ({len(chunks)})", expanded=False):
        for i, chunk in enumerate(chunks, start=1):
            title = chunk.metadata.get("page_title", "")
            section = chunk.metadata.get("section_header", "")
            url = chunk.metadata.get("source_url", "")
            boost = " &middot; *boosted*" if chunk.title_boosted else ""
            section_md = f" &middot; {section}" if section else ""
            st.markdown(
                f"**[{i}] [{title}]({url})**{section_md}  \n"
                f"similarity {chunk.similarity:.3f}{boost}"
            )
            preview = chunk.text.replace("\n", " ")
            if len(preview) > 280:
                preview = preview[:280] + "..."
            st.caption(preview)


def _render_sidebar() -> None:
    """Render the sidebar: index stats, costs, footer."""
    st.sidebar.subheader("Index")
    count, last_mod = _index_stats()
    st.sidebar.markdown(
        f"- **{count:,}** chunks indexed  \n"
        f"- 1,536-dim embeddings  \n"
        f"- model: `{OPENAI_EMBEDDING_MODEL}`  \n"
        f"- last build: {last_mod}"
    )

    st.sidebar.subheader("Costs")
    session_tokens = st.session_state.get("session_tokens", 0)
    session_queries = st.session_state.get("session_queries", 0)
    st.sidebar.markdown(
        f"- index build (one-time): **${_INDEX_BUILD_COST_USD:.4f}** "
        f"({_INDEX_BUILD_TOKENS:,} tokens)  \n"
        f"- this session: **{session_queries}** queries, "
        f"**{session_tokens:,}** tokens, "
        f"**~${_estimate_cost(session_tokens):.4f}**"
    )
    st.sidebar.caption(
        f"LLM: `{OPENAI_LLM_MODEL}` &middot; session cost is an estimate "
        "based on a blended input/output rate."
    )

    st.sidebar.divider()
    st.sidebar.caption(_GITHUB_FOOTER_TEXT)


def _render_input_block() -> None:
    """Render example chips and the free-form input form."""
    st.markdown("**Try one of these:**")
    cols = st.columns(2)
    for i, example in enumerate(_EXAMPLE_QUERIES):
        cols[i % 2].button(
            example,
            key=f"chip_{i}",
            on_click=_trigger_query,
            args=(example,),
            use_container_width=True,
        )

    with st.form("ask_form", clear_on_submit=False):
        typed = st.text_input(
            "Or ask your own:",
            placeholder="e.g. What is PostHog's approach to onboarding?",
            label_visibility="visible",
        )
        if st.form_submit_button("Ask", type="primary"):
            _trigger_query(typed)


def _render_results() -> None:
    """Render either a fresh streaming run or a cached result."""
    query = st.session_state.get("active_query")
    if not query:
        return

    st.divider()
    st.markdown(f"**Q:** {query}")

    cached = st.session_state.get("result")
    if cached is not None:
        st.markdown(cached["answer"])
        _render_sources(cached["chunks"])
        return

    t_retrieve_start = time.perf_counter()
    with st.spinner("Searching the handbook..."):
        try:
            chunks = retrieve(query, k=5)
        except RuntimeError as exc:
            st.error(f"Retrieval failed: {exc}")
            st.session_state.active_query = None
            return
    t_retrieve = time.perf_counter() - t_retrieve_start

    placeholder = st.empty()
    streamer = stream_answer(query, chunks)
    try:
        full_text = placeholder.write_stream(streamer)
    except RuntimeError as exc:
        st.error(f"Generation failed: {exc}")
        st.session_state.active_query = None
        return
    t_total = time.perf_counter() - t_retrieve_start

    st.session_state.result = {"answer": full_text, "chunks": chunks}
    st.session_state.session_queries = (
        st.session_state.get("session_queries", 0) + 1
    )
    st.session_state.session_tokens = (
        st.session_state.get("session_tokens", 0) + streamer.tokens_used
    )
    st.caption(
        f"retrieve {t_retrieve * 1000:.0f} ms &middot; "
        f"total {t_total * 1000:.0f} ms &middot; "
        f"{streamer.tokens_used} tokens"
    )
    _render_sources(chunks)


def main() -> None:
    """Streamlit entrypoint."""
    st.set_page_config(
        page_title="Analytics Co-pilot",
        page_icon=None,
        layout="centered",
    )

    st.session_state.setdefault("active_query", None)
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("session_queries", 0)
    st.session_state.setdefault("session_tokens", 0)

    st.title("Analytics Co-pilot")
    st.caption("Ask anything about how PostHog operates.")

    _render_sidebar()
    _render_input_block()
    _render_results()


main()
