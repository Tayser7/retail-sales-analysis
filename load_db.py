"""Build retail.db from the CSVs in data/.

The database is disposable: delete retail.db and run this again. Every column
is stored as text or a number exactly as it appears in the source files, so a
query can be checked against the CSV by eye.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB = ROOT / "retail.db"
SCHEMA = ROOT / "sql" / "00_schema.sql"

TABLES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


def build(db_path: Path = DB) -> Path:
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    for table, filename in TABLES.items():
        frame = pd.read_csv(DATA / filename, dtype=str)
        frame.to_sql(table, con, if_exists="append", index=False)
        print(f"{table:<20} {len(frame):>7,} rows")
    con.execute("ANALYZE")
    con.commit()
    con.close()
    return db_path


if __name__ == "__main__":
    path = build()
    print(f"database -> {path}")
