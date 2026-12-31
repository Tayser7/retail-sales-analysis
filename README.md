# Olist retail sales: SQL, Python and a dashboard

An analysis of 99,441 orders from Olist, a Brazilian marketplace, over October 2016 to August 2018.
Eight linked tables are loaded into SQLite, six business questions are answered in SQL, and the results
feed a short report, six charts and a Streamlit dashboard.

The work is organised around questions a trading or operations team would actually ask, not around the
tables that happen to exist in the file.

![Monthly revenue](charts/chart_01_monthly_revenue.png)

## What it answers

| Question | Where | Short answer |
| --- | --- | --- |
| How did revenue move month by month? | `sql/01_revenue_by_month.sql` | R$ 15.7M over the period, peaking at R$ 1.17M in November 2017 |
| Which categories carry the revenue? | `sql/02_top_categories.sql` | Health & beauty leads at 9.1%; the top ten are 62.3% |
| Do customers come back? | `sql/03_repeat_customers.sql` | 3.0% of 94,990 customers placed a second order |
| Does delivery speed move the review score? | `sql/04_delivery_and_reviews.sql` | 4.48 average for 0-3 day deliveries, 3.11 for 22+ days |
| How do customers pay? | `sql/05_payments.sql` | Credit card is 77.6% of the value paid, at R$ 166 an order |
| Where are the customers? | `sql/06_regions.sql` | SP, RJ and MG are 62.5% of revenue across 27 states |

![Revenue by category](charts/chart_02_top_categories.png)

## The dashboard

`app.py` is a Streamlit app over the same database. It has a month range, a category filter and a state
filter, then shows revenue, orders, average order value, the repeat rate and the average review, followed
by revenue by month, the top ten categories, review score against delivery time, revenue by state and a
payment-method table. Every number on the page responds to the filters.

```bash
streamlit run app.py
```

It needs `retail.db` in the project root, which the two commands below create.

## Running it

```bash
pip install -r requirements.txt
python download_data.py     # fetches the eight CSVs into data/ (about 60 MB)
python load_db.py           # builds retail.db from data/ and sql/00_schema.sql
python analysis.py          # runs the six queries, writes charts/ and output/summary.json
python build_report.py      # writes report/retail_report.html and .pdf
streamlit run app.py        # the dashboard
python -m pytest tests -q   # the unit tests
```

`build_report.py` prints the PDF through headless Chrome, so a Chrome or Chromium binary has to be on the
path. The CSVs and the database are not committed; `download_data.py` fetches them from the source.

## How the numbers are built

The eight tables are loaded unchanged, and one view, `v_orders`, joins them into a single row per order
with the order total, the customer's state, the leading category, the review score and the delivery timings
in days. The six queries read from that view.

Three choices are worth knowing before comparing these figures with a dashboard built by someone else:

- **Revenue is item price plus freight**, taken from the order items rather than the payment table. The
  payment table writes one row per method for a split payment and carries vouchers that offset part of an
  order, so summing it does not give the same number.
- **A mixed basket is labelled with its most expensive item's category**, so category revenue adds up to
  the total instead of counting one basket once per line.
- **Months with fewer than 100 orders are dropped from the monthly series**, which runs from October 2016
  to August 2018. The file carries a two-order month at each end, and a month with two orders says nothing
  about the business. Growth is measured over the 20 full months from January 2017 to August 2018.

![Review score against delivery time](charts/chart_04_delivery_vs_reviews.png)

## What is in the repo

```
retail-project/
├── download_data.py          fetches the eight CSVs into data/
├── load_db.py                builds retail.db from the CSVs and the schema
├── analysis.py               runs the six queries, writes charts and output/summary.json
├── app.py                    Streamlit dashboard
├── build_report.py           the business report, HTML then PDF
├── requirements.txt
├── sql/
│   ├── 00_schema.sql         tables, plus the v_orders view every query reads
│   ├── 01_revenue_by_month.sql
│   ├── 02_top_categories.sql
│   ├── 03_repeat_customers.sql
│   ├── 04_delivery_and_reviews.sql
│   ├── 05_payments.sql
│   └── 06_regions.sql
├── tests/test_core.py        unit tests for the measures
├── charts/                   six charts, English labels
├── output/                   summary.json, monthly_revenue.csv, categories.csv, regions.csv
└── report/                   retail_report.html and retail_report.pdf
```

## Sources

- Olist, Brazilian e-commerce public dataset, eight CSV tables:
  https://github.com/olist/work-at-olist-data
- Category names are translated with the dataset's own `product_category_name_translation.csv`.

## Limits

- Two years of a young marketplace. The growth rate in the report describes a company scaling up, not a
  market, and it is not a forecast.
- Revenue is goods plus freight. Taxes, refunds, chargebacks and marketplace commission are not in the
  file, so net revenue is lower than every figure here.
- `customer_unique_id` is the customer key. Two accounts belonging to the same person count as two
  customers, so the repeat rate is a floor.
- Reviews are per order and are not weighted by order value.
- The dataset has no cost data, so nothing here is a margin.
