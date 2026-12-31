"""Run the business questions against retail.db and write the outputs.

Every number in the report and in the dashboard comes from output/summary.json,
which this script writes. The SQL lives in sql/, one file per question, and is
read from there rather than pasted in here, so the queries can be run on their
own with any SQLite client.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
DB = ROOT / "retail.db"
SQL = ROOT / "sql"
CHARTS = ROOT / "charts"
OUTPUT = ROOT / "output"

GOLD = "#B8860B"
DARK = "#1f2a37"
BLUE = "#1f4e79"
POS = "#2E7D32"
NEG = "#C62828"
GREY = "#8a8a8a"

plt.rcParams.update(
    {
        "figure.dpi": 160,
        "savefig.dpi": 160,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)

# Months with a full month of trading. September 2016 has a handful of orders
# and the file ends in August 2018, so a growth figure over the raw ends of the
# series would describe the calendar, not the business.
FULL_START = "2017-01"
FULL_END = "2018-08"

# The file carries a two-order month at each end (September 2016 and September
# 2018). Months below this threshold are left out of the monthly series, and the
# excluded months are listed in the summary so the choice is visible.
MIN_ORDERS_PER_MONTH = 100

CATEGORY_LABELS = {
    "health_beauty": "Health & beauty",
    "bed_bath_table": "Bed, bath & table",
    "watches_gifts": "Watches & gifts",
    "sports_leisure": "Sports & leisure",
    "furniture_decor": "Furniture & decor",
    "computers_accessories": "Computers & accessories",
    "housewares": "Housewares",
    "cool_stuff": "Cool stuff",
    "garden_tools": "Garden tools",
    "auto": "Auto",
    "toys": "Toys",
    "baby": "Baby",
    "perfumery": "Perfumery",
    "telephony": "Telephony",
    "office_furniture": "Office furniture",
}


def payment_label(methods: str) -> str:
    """Readable label for a payment_methods string such as 'credit_card,voucher'."""
    if not isinstance(methods, str):
        return "unknown"
    return " + ".join(part.replace("_", " ").capitalize() for part in methods.split(","))


def display_category(name: str) -> str:
    """Readable label for a category name from the dataset."""
    if not isinstance(name, str):
        return "unknown"
    if name in CATEGORY_LABELS:
        return CATEGORY_LABELS[name]
    return name.replace("_", " ").capitalize()


def connect(path: Path = DB) -> sqlite3.Connection:
    return sqlite3.connect(path)


def read_sql(name: str, con: sqlite3.Connection | None = None) -> pd.DataFrame:
    close = con is None
    con = con or connect()
    try:
        return pd.read_sql_query((SQL / name).read_text(encoding="utf-8"), con)
    finally:
        if close:
            con.close()


# --------------------------------------------------------------------------- #
# Measures. Kept as plain functions so the tests can call them directly.
# --------------------------------------------------------------------------- #
def delivery_days(purchase: str | None, delivered: str | None) -> float | None:
    """Calendar days from the purchase to the delivery, or None if not delivered."""
    if not purchase or not delivered:
        return None
    start = pd.Timestamp(purchase)
    end = pd.Timestamp(delivered)
    return round((end - start).total_seconds() / 86400, 1)


def on_time_rate(delivered: pd.DataFrame) -> float:
    """Share of delivered orders that arrived on or before the promised date."""
    known = delivered[delivered["late"].notna()]
    if known.empty:
        return float("nan")
    return float((1 - known["late"].mean()) * 100)


def repeat_rate(per_customer: pd.Series) -> float:
    """Share of customers with more than one order."""
    if len(per_customer) == 0:
        return float("nan")
    return float((per_customer > 1).mean() * 100)


def aov(total: float, orders: int) -> float:
    """Average order value, guarded against an empty selection."""
    return float(total) / int(orders) if orders else float("nan")


def month_growth(first: float, last: float, months: int) -> float:
    """Annualised growth from the first to the last month of a monthly series."""
    if months <= 1 or first <= 0:
        return float("nan")
    return float(((last / first) ** (12 / (months - 1)) - 1) * 100)


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
def _save(fig, name: str) -> Path:
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _month_label(key: str) -> str:
    return pd.Timestamp(key + "-01").strftime("%B %Y")


def chart_monthly(monthly: pd.DataFrame) -> Path:
    data = monthly.copy()
    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    ax.bar(data["month"], data["revenue"] / 1000, color=GOLD, width=0.75)
    ax.set_ylabel("revenue, thousand BRL")
    ax.set_title(f"Monthly revenue, {_month_label(data['month'].iloc[0])} to {_month_label(data['month'].iloc[-1])}")
    labels = [m if m.endswith(("-01", "-04", "-07", "-10")) else "" for m in data["month"]]
    ax.set_xticks(range(len(data)))
    ax.set_xticklabels(labels, rotation=0, fontsize=8)
    peak = data.loc[data["revenue"].idxmax()]
    ax.annotate(f"{peak['month']}: {peak['revenue'] / 1000:,.0f}k",
                xy=(list(data["month"]).index(peak["month"]), peak["revenue"] / 1000),
                xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8.5)
    ax.margins(y=0.16)
    return _save(fig, "chart_01_monthly_revenue.png")


def chart_categories(categories: pd.DataFrame) -> Path:
    top = categories.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    ax.barh(top["category"], top["revenue"] / 1000, color=GOLD)
    ax.set_xlabel("revenue, thousand BRL")
    ax.set_title("Revenue by product category, top 12")
    for y, (value, share) in enumerate(zip(top["revenue"] / 1000, top["revenue_share_pct"])):
        ax.text(value + 20, y, f"{share:.1f}%", va="center", fontsize=8.5, color=DARK)
    ax.margins(x=0.12)
    return _save(fig, "chart_02_top_categories.png")


def chart_repeat(repeat: pd.DataFrame) -> Path:
    data = repeat[repeat["orders_per_customer"] <= 5].copy()
    fig, ax = plt.subplots(figsize=(7.6, 4.0))
    ax.bar(data["orders_per_customer"].astype(str), data["customers"], color=BLUE)
    ax.set_xlabel("orders placed by the same customer")
    ax.set_ylabel("customers")
    ax.set_title("How many orders a customer places")
    for x, (count, share) in enumerate(zip(data["customers"], data["share_pct"])):
        ax.text(x, count, f"{share:.1f}%", ha="center", va="bottom", fontsize=8.5)
    ax.margins(y=0.15)
    return _save(fig, "chart_03_repeat_customers.png")


def chart_delivery(delivery: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    ax.bar(delivery["bucket"], delivery["avg_review"], color=POS)
    ax.set_ylabel("average review score, 1 to 5")
    ax.set_ylim(1, 5)
    ax.set_title("Review score against delivery time")
    for x, (score, n) in enumerate(zip(delivery["avg_review"], delivery["orders"])):
        ax.text(x, score, f"{score:.2f}\n{n:,} orders", ha="center", va="bottom", fontsize=8)
    ax.margins(y=0.18)
    return _save(fig, "chart_04_delivery_vs_reviews.png")


def chart_payments(payments: pd.DataFrame) -> Path:
    data = payments.iloc[::-1]
    labels = data.get("payment_label", data["payment_methods"])
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    ax.barh(labels, data["paid_total"] / 1e6, color=GOLD)
    ax.set_xlabel("value paid, million BRL")
    ax.set_title("Payment methods by value")
    for y, (value, avg) in enumerate(zip(data["paid_total"] / 1e6, data["avg_paid"])):
        ax.text(value + 0.15, y, f"{avg:,.0f} avg", va="center", fontsize=8.5, color=DARK)
    ax.margins(x=0.14)
    return _save(fig, "chart_05_payments.png")


def chart_regions(regions: pd.DataFrame) -> Path:
    top = regions.head(10)
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    ax.bar(top["state"], top["revenue"] / 1e6, color=BLUE)
    ax.set_ylabel("revenue, million BRL")
    ax.set_title("Revenue by customer state, top 10")
    ax2 = ax.twinx()
    ax2.plot(top["state"], top["avg_delivery_days"], color=NEG, marker="o", lw=1.4)
    ax2.set_ylabel("average delivery days", color=NEG)
    ax2.grid(False)
    return _save(fig, "chart_06_states.png")


# --------------------------------------------------------------------------- #
def build_summary() -> dict:
    con = connect()
    monthly_all = read_sql("01_revenue_by_month.sql", con)
    monthly = monthly_all[monthly_all["orders"] >= MIN_ORDERS_PER_MONTH].reset_index(drop=True)
    categories = read_sql("02_top_categories.sql", con)
    repeat = read_sql("03_repeat_customers.sql", con)
    delivery = read_sql("04_delivery_and_reviews.sql", con)
    payments = read_sql("05_payments.sql", con)
    regions = read_sql("06_regions.sql", con)

    orders = pd.read_sql_query(
        """SELECT order_id, order_status, customer_unique_id, purchase_month,
                  order_total, freight, item_revenue, review_score, late,
                  delivery_days, payment_methods, installments, category, customer_state
           FROM v_orders""",
        con,
    )
    con.close()

    # An order with no items has no revenue and no category, so it is out of the
    # revenue and review figures; keeping it would put a zero in the average and
    # an extra unit in the denominator.
    valid = orders[
        ~orders["order_status"].isin(["canceled", "unavailable"]) & orders["order_total"].notna()
    ]
    reviewed = valid["review_score"].dropna()
    delivered = orders[(orders["order_status"] == "delivered") & orders["delivery_days"].notna()]
    per_customer = valid.groupby("customer_unique_id").size()

    full = monthly[(monthly["month"] >= FULL_START) & (monthly["month"] <= FULL_END)]
    first_full = full.iloc[0]
    last_full = full.iloc[-1]

    top10_share = float(categories.head(10)["revenue_share_pct"].sum())
    top3_states = float(regions.head(3)["revenue"].sum() / regions["revenue"].sum() * 100)

    summary = {
        "source": {
            "name": "Olist Brazilian e-commerce public dataset",
            "url": "https://github.com/olist/work-at-olist-data",
            "tables": {
                "orders": int(len(orders)),
                "order_items": int(len(pd.read_csv(ROOT / "data" / "olist_order_items_dataset.csv"))),
                "payments": int(len(pd.read_csv(ROOT / "data" / "olist_order_payments_dataset.csv"))),
                "reviews": int(len(pd.read_csv(ROOT / "data" / "olist_order_reviews_dataset.csv"))),
                "customers": int(len(pd.read_csv(ROOT / "data" / "olist_customers_dataset.csv"))),
                "products": int(len(pd.read_csv(ROOT / "data" / "olist_products_dataset.csv"))),
            },
        },
        "coverage": {
            "first_month": str(monthly["month"].iloc[0]),
            "last_month": str(monthly["month"].iloc[-1]),
            "first_month_label": _month_label(str(monthly["month"].iloc[0])),
            "last_month_label": _month_label(str(monthly["month"].iloc[-1])),
            "full_window": [FULL_START, FULL_END],
            "min_orders_per_month": MIN_ORDERS_PER_MONTH,
            "excluded_months": [
                {"month": str(r["month"]), "orders": int(r["orders"])}
                for _, r in monthly_all[monthly_all["orders"] < MIN_ORDERS_PER_MONTH].iterrows()
            ],
        },
        "kpis": {
            "orders": int(len(orders)),
            "valid_orders": int(len(valid)),
            "revenue": round(float(valid["order_total"].sum()), 2),
            "goods_revenue": round(float(valid["item_revenue"].sum()), 2),
            "freight_revenue": round(float(valid["freight"].sum()), 2),
            "aov": round(aov(valid["order_total"].sum(), len(valid)), 2),
            "cancel_rate_pct": round(float((orders["order_status"].isin(["canceled", "unavailable"])).mean() * 100), 2),
            "customers": int(per_customer.size),
            "repeat_rate_pct": round(repeat_rate(per_customer), 2),
            "on_time_pct": round(on_time_rate(delivered), 2),
            "avg_delivery_days": round(float(delivered["delivery_days"].mean()), 1),
            "late_avg_delivery_days": round(float(delivered[delivered["late"] == 1]["delivery_days"].mean()), 1),
            "avg_review": round(float(reviewed.mean()), 2),
            "reviewed_orders": int(reviewed.size),
            "share_one_or_two_star_pct": round(float((reviewed <= 2).mean() * 100), 1),
            "freight_share_pct": round(float(valid["freight"].sum() / valid["item_revenue"].sum() * 100), 1),
        },
        "monthly": monthly.to_dict(orient="records"),
        "full_window_growth": {
            "months": int(len(full)),
            "first_month": str(first_full["month"]),
            "last_month": str(last_full["month"]),
            "first_revenue": float(first_full["revenue"]),
            "last_revenue": float(last_full["revenue"]),
            "growth_pct": round(float((last_full["revenue"] / first_full["revenue"] - 1) * 100), 1),
            "annualised_growth_pct": round(month_growth(first_full["revenue"], last_full["revenue"], len(full)), 1),
            "peak_month": str(monthly.loc[monthly["revenue"].idxmax(), "month"]),
            "peak_revenue": float(monthly["revenue"].max()),
        },
        "categories": [
            {**row, "category_label": display_category(row["category"])}
            for row in categories.head(15).to_dict(orient="records")
        ],
        "categories_count": int(len(categories)),
        "top10_category_share_pct": round(top10_share, 1),
        "repeat": repeat.to_dict(orient="records"),
        "delivery": delivery.to_dict(orient="records"),
        "payments": [
            {**row, "payment_label": payment_label(row["payment_methods"])}
            for row in payments.to_dict(orient="records")
        ],
        "regions": regions.head(12).to_dict(orient="records"),
        "top3_state_share_pct": round(top3_states, 1),
        "states_count": int(len(regions)),
    }

    monthly.to_csv(OUTPUT / "monthly_revenue.csv", index=False)
    categories.to_csv(OUTPUT / "categories.csv", index=False)
    regions.to_csv(OUTPUT / "regions.csv", index=False)
    (OUTPUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> None:
    CHARTS.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    summary = build_summary()
    monthly = pd.DataFrame(summary["monthly"])
    categories = pd.DataFrame(summary["categories"])
    repeat = pd.DataFrame(summary["repeat"])
    delivery = pd.DataFrame(summary["delivery"])
    payments = pd.DataFrame(summary["payments"])
    regions = pd.DataFrame(summary["regions"])

    chart_monthly(monthly)
    chart_categories(categories)
    chart_repeat(repeat)
    chart_delivery(delivery)
    chart_payments(payments)
    chart_regions(regions)

    k = summary["kpis"]
    print(f"orders {k['orders']:,}  revenue {k['revenue']:,.0f}  aov {k['aov']:,.0f}")
    print(f"repeat {k['repeat_rate_pct']}%  on time {k['on_time_pct']}%  review {k['avg_review']}")
    print(f"full window {summary['full_window_growth']}")
    print(f"charts -> {CHARTS}")


if __name__ == "__main__":
    main()
