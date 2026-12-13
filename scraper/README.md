# Electrokit scraper

A small, one-off scraper used to seed the warehouse database with product data
from [electrokit.com](https://www.electrokit.com). It is kept for reference and
is no longer part of the running application.

## Pipeline

1. **`extract_locs.py`** – downloads the product sitemaps and writes every
   product URL to `electrokit_urls.txt`.
2. **`scrape_electrokit.py`** – visits each URL and writes one row per product
   to `electrokit_products.csv`, with the price already stripped to a plain
   number (e.g. `13725`) so it can be loaded straight into the database.

## Files

| File | Description |
| --- | --- |
| `extract_locs.py` | Step 1 – collect product URLs from the sitemaps. |
| `scrape_electrokit.py` | Step 2 – scrape product pages into the final CSV. |
| `electrokit_urls.txt` | Input for step 2: ~4,000 product URLs. |
| `electrokit_products.csv` | Final, database-ready product data. |
| `null-products.txt` | Products that had no stock value when scraped. |
| `backup/` | Ignored, stale copies of the data files. |

## Running

Run the steps in order, from this folder:

```sh
python extract_locs.py
python scrape_electrokit.py
```

Requires `requests` and `beautifulsoup4`, which are already listed in the
project's `pyproject.toml`.

## LLM usage
LLMs (Deepseek via openrouter) had write privileges to the scraper. The exact [HTML elements](./scrape_electrokit.py#L69-L75) used 
were gathered by me using the advanced mode in [Web Scraper](https://webscraper.io). Overall structure and 
final refactoring where completely made by LLMs. While I adjusted things as needed.
