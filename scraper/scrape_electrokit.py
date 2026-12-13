"""Scrape product data from electrokit.com into a CSV file.

Reads the product URLs from ``electrokit_urls.txt`` (produced by
``extract_locs.py``) and writes one row per product to
``electrokit_products.csv`` with the columns:

    product_name, model, price, article_number, stock

The price is stored as a plain number (e.g. "13725"), ready to load into the
warehouse database.
"""

from __future__ import annotations

import csv
import re
import time
from pathlib import Path
from random import randint

import requests
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
URLS_FILE = HERE / "electrokit_urls.txt"
OUT_FILE = HERE / "electrokit_products.csv"

FIELDNAMES = ["product_name", "model", "price", "article_number", "stock"]

# Rotated per request so a single user agent is not hammering the server.
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 27_0_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/156.0.8078.54 Mobile/15E148 Safari/604.1",
]


def parse_stock(raw: str) -> str:
    """Turn a stock string into a plain number, or "NULL" when unknown.

    Examples:
        "Lagervara, 64 st." -> "64"
        "Slut i lager"      -> "0"
        ""                  -> "NULL"
    """
    raw = (raw or "").strip()
    if not raw:
        return "NULL"
    if "slut i lager" in raw.lower():
        return "0"
    match = re.match(r"Lagervara,\s*(\d+)", raw)
    return match.group(1) if match else "NULL"


def parse_price(raw: str) -> str:
    """Turn a price string such as "13 725 SEK" into a plain number "13725"."""
    return re.sub(r"[^0-9.]", "", raw)


def parse_product(html: str) -> dict[str, str]:
    """Extract the fields we care about from a product page."""
    soup = BeautifulSoup(html, "html.parser")

    def text(selector: str) -> str:
        element = soup.select_one(selector)
        return element.get_text(strip=True) if element else ""

    return {
        "product_name": text("h1"),
        "model": text("#productManufacturer div.manufacturerData"),
        "price": parse_price(text("span#updPrice")),
        "article_number": text("span#o_prodno"),
        "stock": parse_stock(text("[itemprop='offers'] div.stockStatus")),
    }


def scrape(url: str) -> dict[str, str]:
    """Fetch a single product page and parse it."""
    agent = USER_AGENTS[randint(0, len(USER_AGENTS) - 1)]
    print(f"Scraping: {url} as {agent}")
    response = requests.get(url, headers={"User-Agent": agent}, timeout=15)
    response.raise_for_status()
    return parse_product(response.text)


def main() -> None:
    urls = [
        line.strip()
        for line in URLS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    with OUT_FILE.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        for url in urls:
            try:
                writer.writerow(scrape(url))
                file.flush()
            except requests.RequestException as error:
                print(f"  -> Error: {error}")
            time.sleep(randint(1, 5))  # Be polite to the server.

    print(f"\nDone. Saved records to {OUT_FILE.name}")


if __name__ == "__main__":
    main()
