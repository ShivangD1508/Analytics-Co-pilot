"""Entrypoint: crawl the PostHog handbook into data/raw_pages/.

Usage:
    python scripts/1_scrape.py                  # full crawl, capped at SCRAPER_PAGE_CAP
    python scripts/1_scrape.py --max-pages 5    # smoke run
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import SCRAPER_PAGE_CAP
from src.scraper import scrape_handbook


def main() -> None:
    """Parse CLI args and invoke the scraper."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--max-pages",
        type=int,
        default=SCRAPER_PAGE_CAP,
        help=f"Hard cap on pages this run (default: {SCRAPER_PAGE_CAP}).",
    )
    args = parser.parse_args()
    scrape_handbook(max_pages=args.max_pages)


if __name__ == "__main__":
    main()
