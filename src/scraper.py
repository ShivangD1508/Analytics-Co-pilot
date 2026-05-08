"""PostHog handbook scraper.

BFS-crawls every page under https://posthog.com/handbook/, respecting
robots.txt, throttled at one request per second. Each page is written
to `data/raw_pages/{slug}.html`. The crawler is idempotent: cached
pages on disk are not re-fetched, but their links are still traversed
so a partial run can be resumed.

Run via `scripts/1_scrape.py`.
"""

from __future__ import annotations

import time
import urllib.robotparser
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from src.config import (
    HANDBOOK_ROOT_URL,
    RAW_PAGES_DIR,
    SCRAPER_PAGE_CAP,
    SCRAPER_REQUEST_DELAY_SECONDS,
    SCRAPER_USER_AGENT,
)

_HANDBOOK_HOST: str = "posthog.com"
_HANDBOOK_PATH_PREFIX: str = "/handbook"
_REQUEST_TIMEOUT_SECONDS: int = 30


@dataclass
class ScrapeStats:
    """Aggregate counters from a single scrape run."""

    pages_fetched: int = 0
    pages_from_cache: int = 0
    pages_skipped_robots: int = 0
    pages_failed: int = 0
    failed_urls: list[str] = field(default_factory=list)

    @property
    def pages_total(self) -> int:
        """Total pages visited (fetched plus loaded from cache)."""
        return self.pages_fetched + self.pages_from_cache


def _canonicalize(url: str) -> str:
    """Drop fragment and trailing slash; lowercase host.

    Args:
        url: A fully-qualified URL.

    Returns:
        A canonical form suitable for deduplication.
    """
    url, _ = urldefrag(url)
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme}://{parsed.netloc.lower()}{path}"


def _is_handbook_url(url: str) -> bool:
    """Return True if `url` points to a handbook page on posthog.com."""
    parsed = urlparse(url)
    if parsed.netloc.lower() != _HANDBOOK_HOST:
        return False
    return parsed.path == _HANDBOOK_PATH_PREFIX or parsed.path.startswith(
        _HANDBOOK_PATH_PREFIX + "/"
    )


def _url_to_slug(url: str) -> str:
    """Convert a handbook URL to a safe filesystem slug.

    Examples:
        https://posthog.com/handbook        -> _index
        https://posthog.com/handbook/people -> people
        https://posthog.com/handbook/engineering/feature-flags
            -> engineering__feature-flags

    Args:
        url: A canonical handbook URL.

    Returns:
        A slug (no extension) safe for use as a filename on Windows.
    """
    path = urlparse(url).path.rstrip("/")
    relative = path[len(_HANDBOOK_PATH_PREFIX) :].lstrip("/")
    if not relative:
        return "_index"
    return relative.replace("/", "__")


def _build_robot_parser() -> urllib.robotparser.RobotFileParser:
    """Fetch and parse posthog.com/robots.txt.

    Returns:
        A `RobotFileParser` whose state has already been populated.

    Raises:
        requests.RequestException: If robots.txt cannot be reached.
    """
    parser = urllib.robotparser.RobotFileParser()
    robots_url = f"https://{_HANDBOOK_HOST}/robots.txt"
    response = requests.get(
        robots_url,
        headers={"User-Agent": SCRAPER_USER_AGENT},
        timeout=_REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    parser.parse(response.text.splitlines())
    return parser


def _extract_handbook_links(html: str, base_url: str) -> list[str]:
    """Pull every internal handbook link out of an HTML page.

    Args:
        html: Raw HTML of a handbook page.
        base_url: The URL the HTML was fetched from (for resolving
            relative `href` values).

    Returns:
        A deduplicated list of canonical handbook URLs found in the page.
    """
    soup = BeautifulSoup(html, "html.parser")
    found: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(base_url, href)
        canonical = _canonicalize(absolute)
        if _is_handbook_url(canonical):
            found.add(canonical)
    return sorted(found)


def _fetch(url: str, session: requests.Session) -> str:
    """GET `url` with the project User-Agent and standard timeout.

    Args:
        url: The URL to fetch.
        session: A `requests.Session` with the User-Agent header preset.

    Returns:
        The decoded response body.

    Raises:
        requests.RequestException: On any network or HTTP error. The
            caller is responsible for deciding whether to continue.
    """
    response = session.get(url, timeout=_REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.text


def scrape_handbook(
    max_pages: int = SCRAPER_PAGE_CAP,
    raw_pages_dir: Path = RAW_PAGES_DIR,
    progress_every: int = 10,
) -> ScrapeStats:
    """Crawl the PostHog handbook.

    BFS from `HANDBOOK_ROOT_URL`. Pages are saved as
    `{raw_pages_dir}/{slug}.html`. Pages already on disk are read from
    cache (the link graph is still traversed) so partial runs can be
    resumed safely.

    Args:
        max_pages: Hard cap on pages visited this run. Defaults to
            `SCRAPER_PAGE_CAP` from config.
        raw_pages_dir: Where to write/read HTML.
        progress_every: How often (in pages visited) to print progress.

    Returns:
        A populated `ScrapeStats` instance.

    Raises:
        requests.RequestException: If robots.txt cannot be loaded.
    """
    raw_pages_dir.mkdir(parents=True, exist_ok=True)

    robot_parser = _build_robot_parser()
    print(f"robots.txt loaded from https://{_HANDBOOK_HOST}/robots.txt")

    session = requests.Session()
    session.headers.update({"User-Agent": SCRAPER_USER_AGENT})

    stats = ScrapeStats()
    seen: set[str] = set()
    queue: list[str] = [_canonicalize(HANDBOOK_ROOT_URL)]

    while queue and stats.pages_total < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)

        if not robot_parser.can_fetch(SCRAPER_USER_AGENT, url):
            stats.pages_skipped_robots += 1
            continue

        slug = _url_to_slug(url)
        page_path = raw_pages_dir / f"{slug}.html"

        if page_path.exists():
            html = page_path.read_text(encoding="utf-8")
            stats.pages_from_cache += 1
        else:
            time.sleep(SCRAPER_REQUEST_DELAY_SECONDS)
            try:
                html = _fetch(url, session)
            except requests.RequestException as exc:
                stats.pages_failed += 1
                stats.failed_urls.append(url)
                print(f"  FAIL {url}: {exc}")
                continue
            page_path.write_text(html, encoding="utf-8")
            stats.pages_fetched += 1

        for link in _extract_handbook_links(html, url):
            if link not in seen:
                queue.append(link)

        if stats.pages_total % progress_every == 0:
            print(
                f"  visited={stats.pages_total} "
                f"fetched={stats.pages_fetched} "
                f"cached={stats.pages_from_cache} "
                f"failed={stats.pages_failed} "
                f"queued={len(queue)}"
            )

    print(
        f"done: visited={stats.pages_total} "
        f"fetched={stats.pages_fetched} "
        f"cached={stats.pages_from_cache} "
        f"failed={stats.pages_failed} "
        f"skipped_by_robots={stats.pages_skipped_robots}"
    )
    return stats
