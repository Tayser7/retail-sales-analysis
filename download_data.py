"""Download the eight Olist CSVs into data/.

The files are the tables Olist published for its public e-commerce dataset,
hosted in Olist's own GitHub repository. Roughly 60 MB in total, so they are
not committed; this script fetches them and load_db.py builds the database.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"
DATA = Path(__file__).resolve().parent / "data"

FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        target = DATA / name
        if target.exists() and target.stat().st_size > 1000:
            print(f"cached  {name}")
            continue
        with urllib.request.urlopen(f"{BASE}/{name}", timeout=120) as resp:
            target.write_bytes(resp.read())
        print(f"fetched {name}  {target.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
