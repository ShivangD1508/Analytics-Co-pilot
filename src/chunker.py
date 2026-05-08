"""HTML to text to chunks.

Reads each cached page in `data/raw_pages/`, extracts the `<article>`
element, walks it to recover a hierarchical (h2 > h3 > h4) section
structure, then runs `RecursiveCharacterTextSplitter` per section so
that no chunk crosses a header boundary. Output is a JSONL file at
`data/processed/chunks.jsonl`, one record per chunk.

Run via `scripts/2_chunk_and_embed.py`.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import tiktoken
from bs4 import BeautifulSoup, Tag
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    CHUNKS_PATH,
    HANDBOOK_ROOT_URL,
    RAW_PAGES_DIR,
)

_TIKTOKEN_ENCODING: str = "cl100k_base"
_DROP_TAGS: tuple[str, ...] = (
    "nav",
    "footer",
    "aside",
    "script",
    "style",
    "noscript",
    "form",
    "button",
    "svg",
)
_TEXT_TAGS: tuple[str, ...] = ("p", "li", "blockquote", "pre", "td", "th")

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " "],
)
_encoder = tiktoken.get_encoding(_TIKTOKEN_ENCODING)


@dataclass
class ChunkStats:
    """Aggregate counters from a chunking run."""

    pages_processed: int = 0
    pages_skipped: int = 0
    total_chunks: int = 0
    total_tokens: int = 0
    skipped_slugs: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.skipped_slugs is None:
            self.skipped_slugs = []


def _slug_to_url(slug: str) -> str:
    """Reverse of `_url_to_slug` in scraper.py.

    Args:
        slug: Filename stem from `data/raw_pages/`.

    Returns:
        The original handbook URL.
    """
    if slug == "_index":
        return HANDBOOK_ROOT_URL
    return f"{HANDBOOK_ROOT_URL}/{slug.replace('__', '/')}"


def _normalize_whitespace(text: str) -> str:
    """Collapse all whitespace runs into a single space and strip."""
    return re.sub(r"\s+", " ", text).strip()


def _extract_article(html: str) -> Tag | None:
    """Return the cleaned `<article>` element, or None if absent.

    Drops nav/footer/script/etc. in-place before returning so the
    caller can walk the result without filtering each visit.
    """
    soup = BeautifulSoup(html, "html.parser")
    article = soup.find("article")
    if article is None:
        return None
    for drop in article.find_all(_DROP_TAGS):
        drop.decompose()
    return article


def _extract_sections(article: Tag) -> tuple[str, list[tuple[list[str], str]]]:
    """Walk an article and recover (page_title, [(header_stack, body_text)]).

    Recurses through container tags so that headers nested inside
    `<section>` / `<div>` wrappers still update the header stack.
    Headers (h1-h4) act as flush points: any body text accumulated
    under the previous header is emitted before the new header takes
    effect. h1 sets the page title and resets the h2/h3/h4 stack.

    Args:
        article: A BeautifulSoup `Tag` for the cleaned `<article>`.

    Returns:
        A tuple of (page title, list of (header_stack, body_text)
        pairs). `header_stack` is a list of h2-h4 header strings in
        descending depth; an empty stack means the body text sits
        directly under h1 with no subsection.
    """
    title_holder: list[str] = []
    header_stack: list[str] = []
    sections: list[tuple[list[str], str]] = []
    pending: list[str] = []

    def flush() -> None:
        if not pending:
            return
        joined = "\n\n".join(pending).strip()
        pending.clear()
        if joined:
            sections.append((header_stack.copy(), joined))

    def walk(node: Tag) -> None:
        for child in node.children:
            if not isinstance(child, Tag):
                continue
            name = child.name
            if name in _DROP_TAGS:
                continue
            if name == "h1":
                text = _normalize_whitespace(child.get_text(" "))
                if text and not title_holder:
                    title_holder.append(text)
                flush()
                header_stack.clear()
                continue
            if name in ("h2", "h3", "h4"):
                level = int(name[1])
                text = _normalize_whitespace(child.get_text(" "))
                flush()
                del header_stack[level - 2 :]
                if text:
                    header_stack.append(text)
                continue
            if name in _TEXT_TAGS:
                text = _normalize_whitespace(child.get_text(" "))
                if text:
                    pending.append(text)
                continue
            walk(child)

    walk(article)
    flush()
    title = title_holder[0] if title_holder else ""
    return title, sections


def chunk_page(html: str, slug: str) -> list[dict]:
    """Chunk one page's HTML into a list of records ready for JSONL.

    Args:
        html: Raw HTML string.
        slug: Filename stem (used to build deterministic chunk IDs and
            to reconstruct the source URL).

    Returns:
        A list of dicts. Each dict has keys:
            - id: `{slug}-{chunk_index}`
            - text: the chunk content
            - metadata: source_url, page_title, section_header,
              chunk_index, token_count
        An empty list means the page had no extractable content.
    """
    article = _extract_article(html)
    if article is None:
        return []
    title, sections = _extract_sections(article)
    if not sections:
        return []

    source_url = _slug_to_url(slug)
    out: list[dict] = []
    chunk_index = 0
    for header_stack, body_text in sections:
        section_header = " > ".join(header_stack)
        for piece in _splitter.split_text(body_text):
            piece = piece.strip()
            if not piece:
                continue
            out.append(
                {
                    "id": f"{slug}-{chunk_index}",
                    "text": piece,
                    "metadata": {
                        "source_url": source_url,
                        "page_title": title,
                        "section_header": section_header,
                        "chunk_index": chunk_index,
                        "token_count": len(_encoder.encode(piece)),
                    },
                }
            )
            chunk_index += 1
    return out


def chunk_all_pages(
    raw_pages_dir: Path = RAW_PAGES_DIR,
    output_path: Path = CHUNKS_PATH,
) -> ChunkStats:
    """Process every HTML file in `raw_pages_dir` and write chunks.jsonl.

    Args:
        raw_pages_dir: Directory containing `*.html` files written by
            the scraper.
        output_path: Path for the JSONL file (one chunk per line).

    Returns:
        A populated `ChunkStats` instance.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    stats = ChunkStats()

    with output_path.open("w", encoding="utf-8") as out_file:
        for html_path in sorted(raw_pages_dir.glob("*.html")):
            slug = html_path.stem
            html = html_path.read_text(encoding="utf-8")
            chunks = chunk_page(html, slug)
            if not chunks:
                stats.pages_skipped += 1
                stats.skipped_slugs.append(slug)
                continue
            stats.pages_processed += 1
            for chunk in chunks:
                out_file.write(json.dumps(chunk, ensure_ascii=False) + "\n")
                stats.total_chunks += 1
                stats.total_tokens += chunk["metadata"]["token_count"]

    avg_chunks_per_page = (
        stats.total_chunks / stats.pages_processed if stats.pages_processed else 0.0
    )
    avg_tokens_per_chunk = (
        stats.total_tokens / stats.total_chunks if stats.total_chunks else 0.0
    )
    print(
        f"pages: processed={stats.pages_processed} skipped={stats.pages_skipped}"
    )
    print(
        f"chunks: total={stats.total_chunks} "
        f"avg/page={avg_chunks_per_page:.1f}"
    )
    print(
        f"tokens: total={stats.total_tokens} "
        f"avg/chunk={avg_tokens_per_chunk:.1f}"
    )
    if stats.skipped_slugs:
        print(f"skipped (no <article>): {stats.skipped_slugs}")
    return stats
