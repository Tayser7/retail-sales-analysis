"""Streamlit dashboard for the Olist retail analysis.

    streamlit run app.py

The app reads retail.db, which load_db.py builds from the CSVs. Filters at the
top of the page apply to every number and chart below them.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

import download_data
import load_db

ROOT = Path(__file__).resolve().parent
DB = ROOT / "retail.db"

st.set_page_config(page_title="Olist retail sales", layout="wide")


@st.cache_data(show_spinner=False)
def load_orders(path: str, mtime: float) -> pd.DataFrame:
    con = sqlite3.connect(path)
    frame = pd.read_sql_query(
        """SELECT order_id, purchase_month, purchase_date, customer_unique_id, customer_state,
                  category, order_total, item_revenue, freight, paid, review_score, late,
                  delivery_days, payment_methods, installments, order_status
           FROM v_orders""",
        con,
    )
    con.close()
    return frame


if not DB.exists():
    # A hosted copy of the app starts with an empty filesystem, so the first
    # visit fetches the CSVs and builds the database. It takes a minute once.
    with st.spinner("First run: downloading the data and building the database, about a minute."):
        download_data.main()
        load_db.build()

orders = load_orders(str(DB), DB.stat().st_mtime)
valid = orders[~orders["order_status"].isin(["canceled", "unavailable"]) & orders["order_total"].notna()]

st.title("Olist retail sales")
st.caption("Brazilian marketplace orders, September 2016 to August 2018. Revenue is item price plus freight.")

months = sorted(valid["purchase_month"].dropna().unique())
col1, col2, col3 = st.columns([2, 2, 1])
start = col1.selectbox("From month", months, index=months.index("2017-01") if "2017-01" in months else 0)
end = col2.selectbox("To month", months, index=len(months) - 2)
categories = sorted(valid["category"].dropna().unique())
picked = col3.multiselect("Category", categories, default=[])

states = sorted(valid["customer_state"].dropna().unique())
picked_states = st.multiselect("Customer state", states, default=[])

view = valid[(valid["purchase_month"] >= start) & (valid["purchase_month"] <= end)]
if picked:
    view = view[view["category"].isin(picked)]
if picked_states:
    view = view[view["customer_state"].isin(picked_states)]

if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

delivered = view[(view["order_status"] == "delivered") & view["delivery_days"].notna()]
customers = view.groupby("customer_unique_id").size()

a, b, c, d, e = st.columns(5)
a.metric("Revenue", f"R$ {view['order_total'].sum() / 1e6:,.2f}M")
b.metric("Orders", f"{len(view):,}")
c.metric("Average order", f"R$ {view['order_total'].mean():,.0f}")
d.metric("Repeat customers", f"{(customers > 1).mean() * 100:.1f}%")
e.metric("Average review", f"{view['review_score'].mean():.2f}")

left, right = st.columns(2)

with left:
    st.subheader("Revenue by month")
    by_month = view.groupby("purchase_month")["order_total"].sum()
    st.bar_chart(by_month.rename("revenue"), color="#B8860B")

with right:
    st.subheader("Top categories")
    by_cat = view.groupby("category")["order_total"].sum().nlargest(10)
    st.bar_chart(by_cat.rename("revenue"), color="#1f4e79", horizontal=True)

left2, right2 = st.columns(2)

with left2:
    st.subheader("Delivery time against review score")
    if not delivered.empty:
        buckets = pd.cut(
            delivered["delivery_days"],
            bins=[-0.1, 3, 7, 14, 21, 1000],
            labels=["0-3", "4-7", "8-14", "15-21", "22+"],
        )
        table = delivered.groupby(buckets, observed=True).agg(
            orders=("order_id", "size"), avg_review=("review_score", "mean")
        )
        st.bar_chart(table["avg_review"], color="#2E7D32")
        st.dataframe(table.reset_index().rename(columns={"delivery_days": "days"}), hide_index=True)
    else:
        st.info("No delivered orders with a delivery date in this selection.")

with right2:
    st.subheader("Revenue by state")
    by_state = view.groupby("customer_state")["order_total"].sum().nlargest(10)
    st.bar_chart(by_state.rename("revenue"), color="#8a6d1f")

st.subheader("Payment methods")
# Value is what the customer paid, and a split payment is one row for the order,
# which is the same rule sql/05_payments.sql uses.
pay = (
    view.dropna(subset=["paid"])
    .groupby("payment_methods")
    .agg(
        orders=("order_id", "size"),
        value=("paid", "sum"),
        average=("paid", "mean"),
        instalments=("installments", "mean"),
    )
)
st.dataframe(pay.sort_values("value", ascending=False).round(2), width="stretch")

st.caption(
    f"{len(view):,} orders from {view['purchase_month'].min()} to {view['purchase_month'].max()}. "
    f"Source: Olist public dataset, github.com/olist/work-at-olist-data."
)
