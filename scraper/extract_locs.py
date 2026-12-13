"""Collect every product URL from the electrokit.com sitemaps.

Writes one URL per line to ``electrokit_urls.txt``, which is the input for
``scrape_electrokit.py``.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import requests

HERE = Path(__file__).parent
OUTPUT_FILE = HERE / "electrokit_urls.txt"

SITEMAPS = [
    "https://www.electrokit.com/sitemap_products_1.xml",
    "https://www.electrokit.com/sitemap_products_2.xml",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def fetch(url: str, retries: int = 3) -> str:
    """Download ``url``, retrying a few times on failure."""
    for attempt in range(1, retries + 1):
        try:
            print(f"  Downloading {url} (attempt {attempt}, timeout 120s)...")
            response = requests.get(url, headers=HEADERS, timeout=120)
            response.raise_for_status()
            print(f"  OK: {len(response.text):,} characters")
            return response.text
        except requests.RequestException as error:
            print(f"  Failed: {error}")
            if attempt < retries:
                print("  Waiting 30s before retry...")
                time.sleep(30)
    raise RuntimeError(f"Could not download {url}")


def extract_urls(xml: str) -> list[str]:
    """Return every <loc> value, ignoring <image:loc> entries."""
    # The negative lookbehind ensures the tag is exactly "<loc>", not
    # "<image:loc>".
    pattern = re.compile(r"(?<![\w:])<loc>\s*(.*?)\s*</loc>", re.DOTALL)
    return pattern.findall(xml)


def main() -> None:
    all_urls: list[str] = []
    for sitemap in SITEMAPS:
        urls = extract_urls(fetch(sitemap))
        print(f"  Extracted {len(urls)} URLs")
        all_urls.extend(urls)

    # Deduplicate while preserving order.
    unique = list(dict.fromkeys(all_urls))

    OUTPUT_FILE.write_text("\n".join(unique) + "\n", encoding="utf-8")
    print(f"\nDone. {len(unique)} unique URLs written to {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()
