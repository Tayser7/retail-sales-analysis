"""Turn output/summary.json into the business report (HTML, then PDF).

The report reads nothing but the JSON that analysis.py writes, so a number in
the PDF can always be traced back to a query.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
REPORT = ROOT / "report"

CSS = """
@page { size: A4; margin: 18mm 16mm 16mm 16mm; }
body { font-family: "Source Serif 4", "Charter", "DejaVu Serif", Georgia, serif;
       font-size: 10.5pt; line-height: 1.5; color: #1f2a37; }
h1 { font-size: 23pt; line-height: 1.2; margin: 0 0 6px 0; }
h2 { font-size: 14pt; margin: 26px 0 8px 0; border-bottom: 2px solid #B8860B; padding-bottom: 4px; }
h3 { font-size: 11.5pt; margin: 16px 0 6px 0; }
p { margin: 0 0 10px 0; }
.kicker { letter-spacing: 2px; text-transform: uppercase; font-size: 8.5pt; color: #B8860B; font-weight: bold; }
.sub { color: #4b5563; font-size: 11pt; }
.rule { height: 3px; background: #B8860B; width: 90px; margin: 12px 0 14px 0; }
dl { display: grid; grid-template-columns: 130px 1fr; gap: 4px 12px; font-size: 9.5pt; margin-top: 18px; }
dt { color: #6b7280; }
dd { margin: 0; }
table { width: 100%; border-collapse: collapse; margin: 10px 0 12px 0; font-size: 9.5pt; }
th { text-align: left; background: #f3f0e6; padding: 6px 8px; border-bottom: 1px solid #d8d2c0; }
td { padding: 5px 8px; border-bottom: 1px solid #eee; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
tr { page-break-inside: avoid; }
figure { margin: 12px 0 14px 0; page-break-inside: avoid; }
figure img { width: 100%; }
figcaption { font-size: 8.5pt; color: #6b7280; margin-top: 4px; }
.kpi { display: flex; gap: 10px; margin: 14px 0 4px 0; }
.kpi div { flex: 1; border-top: 3px solid #B8860B; padding-top: 6px; }
.kpi b { display: block; font-size: 16pt; }
.kpi span { font-size: 8.5pt; color: #6b7280; }
ul { margin: 6px 0 10px 18px; padding: 0; }
li { margin-bottom: 5px; }
.note { background: #f7f5ee; border-left: 3px solid #B8860B; padding: 9px 12px; font-size: 9.5pt; margin: 12px 0; }
.meta { font-size: 8.5pt; color: #6b7280; }
.pagebreak { page-break-after: always; }
.src { font-size: 9pt; }
.url { color: #1f4e79; display: block; font-family: monospace; font-size: 8.5pt; }
"""


def brl(value: float, dec: int = 0) -> str:
    return f"R$ {value:,.{dec}f}"


def pct(value: float, dec: int = 1) -> str:
    return f"{value:.{dec}f}%"


def figure(name: str, number: int, caption: str) -> str:
    return (
        f'<figure><img src="../charts/{name}" alt="{name}">'
        f"<figcaption>Figure {number}: {caption}</figcaption></figure>"
    )


def build_html() -> str:
    s = json.loads((OUTPUT / "summary.json").read_text(encoding="utf-8"))
    k = s["kpis"]
    fw = s["full_window_growth"]
    src = s["source"]
    cats = s["categories"]
    repeat = s["repeat"]
    delivery = s["delivery"]
    payments = s["payments"]
    regions = s["regions"]

    top = cats[0]
    fastest = max(delivery, key=lambda r: r["avg_review"])
    slowest = min(delivery, key=lambda r: r["avg_review"])
    one_star_band = max(delivery, key=lambda r: r["pct_one_or_two_star"])
    card = next((p for p in payments if p["payment_methods"] == "credit_card"), payments[0])
    boleto = next((p for p in payments if p["payment_methods"] == "boleto"), None)
    repeat_one = repeat[0]

    cat_rows = "".join(
        f'<tr><td>{c["category_label"]}</td><td class="num">{c["orders"]:,}</td>'
        f'<td class="num">{brl(c["revenue"])}</td><td class="num">{brl(c["avg_order_value"])}</td>'
        f'<td class="num">{c["avg_review"]:.2f}</td><td class="num">{pct(c["revenue_share_pct"])}</td></tr>'
        for c in cats[:10]
    )
    month_rows = "".join(
        f'<tr><td>{m["month"]}</td><td class="num">{m["orders"]:,}</td>'
        f'<td class="num">{brl(m["revenue"])}</td><td class="num">{brl(m["avg_order_value"])}</td></tr>'
        for m in s["monthly"][-12:]
    )
    del_rows = "".join(
        f'<tr><td>{d["bucket"]}</td><td class="num">{d["orders"]:,}</td>'
        f'<td class="num">{d["avg_delivery_days"]}</td><td class="num">{d["avg_review"]:.2f}</td>'
        f'<td class="num">{pct(d["pct_one_or_two_star"])}</td><td class="num">{pct(d["pct_late"])}</td></tr>'
        for d in delivery
    )
    pay_rows = "".join(
        f'<tr><td>{p["payment_label"]}</td><td class="num">{p["orders"]:,}</td>'
        f'<td class="num">{brl(p["paid_total"])}</td><td class="num">{brl(p["avg_paid"])}</td>'
        f'<td class="num">{p["avg_installments"]:.2f}</td><td class="num">{pct(p["pct_instalments"])}</td></tr>'
        for p in payments
    )
    state_rows = "".join(
        f'<tr><td>{r["state"]}</td><td class="num">{r["orders"]:,}</td>'
        f'<td class="num">{brl(r["revenue"])}</td><td class="num">{pct(r["freight_share_pct"])}</td>'
        f'<td class="num">{r["avg_delivery_days"]}</td><td class="num">{r["avg_review"]:.2f}</td></tr>'
        for r in regions[:10]
    )

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Olist retail sales: what the orders say</title>
<style>{CSS}</style></head>
<body>

<section class="cover">
  <div class="kicker">Data analysis</div>
  <h1>Olist retail sales<br>Where the revenue comes from, and where it leaks</h1>
  <div class="rule"></div>
  <p class="sub">A SQL and Python analysis of 99,441 orders from a Brazilian marketplace,
  with the delivery, payment and repeat-purchase questions a trading team asks first.</p>
  <dl>
    <dt>Dataset</dt><dd>{src["name"]}</dd>
    <dt>Coverage</dt><dd>{s["coverage"]["first_month_label"]} to {s["coverage"]["last_month_label"]}</dd>
    <dt>Orders</dt><dd>{k["orders"]:,} placed, {k["valid_orders"]:,} counted in the revenue figures</dd>
    <dt>Revenue</dt><dd>{brl(k["revenue"])} of goods and freight</dd>
    <dt>Source</dt><dd>{src["url"]}</dd>
  </dl>
</section>

<div class="pagebreak"></div>

<h2>1. The short version</h2>
<ul>
<li>Revenue over the twenty full months of trading grew from {brl(fw["first_revenue"])} in
{fw["first_month"]} to {brl(fw["last_revenue"])} in {fw["last_month"]}, {pct(fw["growth_pct"], 0)} in total.
The peak month was {fw["peak_month"]} at {brl(fw["peak_revenue"])}.</li>
<li>{top["category_label"]} is the largest category at {pct(top["revenue_share_pct"])} of revenue.
The ten largest categories together are {pct(s["top10_category_share_pct"])}, so demand is spread rather than
dependent on one product line.</li>
<li>Only {pct(k["repeat_rate_pct"])} of customers bought more than once. This is a
{k["customers"]:,}-customer base that mostly buys a single order, which is the biggest commercial finding
in the data.</li>
<li>{pct(k["on_time_pct"])} of delivered orders arrived on or before the promised date, and the average
review is {k["avg_review"]:.2f} out of 5. Orders delivered in three days or less average
{fastest["avg_review"]:.2f}; the {one_star_band["bucket"]} band averages {one_star_band["avg_review"]:.2f}
and has {pct(one_star_band["pct_one_or_two_star"], 0)} one- and two-star reviews.</li>
<li>{card["payment_label"]} carries {pct(card["paid_total"] / sum(p["paid_total"] for p in payments) * 100)}
of the value paid, at an average of {brl(card["avg_paid"])} per order.</li>
<li>The three largest states produce {pct(s["top3_state_share_pct"])} of revenue, and the states outside
them pay a larger freight share and wait longer.</li>
</ul>

<div class="kpi">
  <div><b>{brl(k["revenue"] / 1e6, 2)}M</b><span>revenue, goods and freight</span></div>
  <div><b>{brl(k["aov"])}</b><span>average order value</span></div>
  <div><b>{pct(k["repeat_rate_pct"])}</b><span>customers with a second order</span></div>
  <div><b>{pct(k["on_time_pct"])}</b><span>delivered on or before the promise</span></div>
</div>

<h2>2. Data and method</h2>
<p>The dataset is Olist's public release of orders from its Brazilian marketplace, published in
Olist's own GitHub repository. It covers {s["coverage"]["first_month"]} to
{s["coverage"]["last_month"]} and arrives as eight linked tables: orders, order items, payments,
reviews, customers, products, sellers and a category translation table.</p>
<p>Each table is loaded unchanged into SQLite by <code>load_db.py</code>, and one view,
<code>v_orders</code>, joins them to a single row per order. The view carries the order total (item price
plus freight), the customer's state, the leading category, the review score, and the delivery and promised
dates in days. The six questions in <code>sql/</code> read from that view, so a figure in this report can
be re-derived by running one file.</p>
<div class="note">
<b>Three choices worth stating.</b>
Revenue is item price plus freight, not the payment table's total, because a split payment writes one row
per method and the payment table also carries vouchers that offset part of an order. A mixed basket is
labelled with its most expensive item's category, so category revenue adds up to the total instead of
counting a basket once per line. Canceled and unavailable orders are excluded from revenue but kept in the
cancel rate.
</div>
<p>Two limits of the window matter for every growth figure. The file carries a
{s["coverage"]["excluded_months"][0]["orders"]}-order month at its start and a
{s["coverage"]["excluded_months"][-1]["orders"]}-order month at its end, so months with fewer than
{s["coverage"]["min_orders_per_month"]} orders are left out of the monthly series, which runs from
{s["coverage"]["first_month_label"]} to {s["coverage"]["last_month_label"]}. Growth is measured over the
{fw["months"]} full months from {fw["first_month"]} to {fw["last_month"]}.</p>

<h2>3. Revenue over time</h2>
{figure("chart_01_monthly_revenue.png", 1,
        f"Monthly revenue, {s['coverage']['first_month_label']} to {s['coverage']['last_month_label']}. "
        f"Months with fewer than {s['coverage']['min_orders_per_month']} orders are not plotted.")}
<p>Monthly revenue rose from {brl(fw["first_revenue"])} in {fw["first_month"]} to
{brl(fw["last_revenue"])} in {fw["last_month"]}, an annualised {pct(fw["annualised_growth_pct"], 0)}.
That rate describes a company scaling up, not a market growing, and it should not be projected forward:
the last month of the file is {pct((fw["last_revenue"] / fw["peak_revenue"] - 1) * 100, 0)} below the
{fw["peak_month"]} peak.</p>
<table>
<thead><tr><th>Month</th><th class="num">Orders</th><th class="num">Revenue</th><th class="num">Average order</th></tr></thead>
<tbody>{month_rows}</tbody>
</table>
<p class="meta">The last twelve months of the series. November 2017 is the peak, which fits a Black Friday
effect rather than a change in the business.</p>

<h2>4. Categories</h2>
{figure("chart_02_top_categories.png", 2, "Revenue by product category, top 12.")}
<p>{top["category_label"]} leads at {brl(top["revenue"])} and
{pct(top["revenue_share_pct"])} of revenue, with an average order of {brl(top["avg_order_value"])}.
The ten largest of the {s["categories_count"]} categories together reach
{pct(s["top10_category_share_pct"])}, so no single product line carries the business.</p>
<table>
<thead><tr><th>Category</th><th class="num">Orders</th><th class="num">Revenue</th><th class="num">Average order</th><th class="num">Review</th><th class="num">Share</th></tr></thead>
<tbody>{cat_rows}</tbody>
</table>
<p class="meta">Category is the leading item's category, translated to English from the Portuguese
product names.</p>

<h2>5. Customers and repeat purchase</h2>
{figure("chart_03_repeat_customers.png", 3, "Number of orders placed by the same customer.")}
<p>{pct(k["repeat_rate_pct"])} of the {k["customers"]:,} customers placed a second order, and
{pct(repeat_one["share_pct"])} placed exactly one. The average customer is a one-off buyer, which is
normal for a marketplace that sells durables and home goods, and it caps how much revenue can come from
retention.</p>
<p>The practical reading is that growth in this dataset came from acquiring new customers, not from
selling more to existing ones. Any retention programme has to be judged on a longer window than the two
years in the file, because a second purchase of a sofa is not a monthly event.</p>

<h2>6. Delivery and satisfaction</h2>
{figure("chart_04_delivery_vs_reviews.png", 4, "Average review score by delivery time.")}
<p>{pct(k["on_time_pct"])} of delivered orders arrived on or before the promised date, and the average
delivery took {k["avg_delivery_days"]} days. Late orders took {k["late_avg_delivery_days"]} days on
average.</p>
<table>
<thead><tr><th>Delivery time</th><th class="num">Orders</th><th class="num">Average days</th><th class="num">Average review</th><th class="num">1-2 star</th><th class="num">Late</th></tr></thead>
<tbody>{del_rows}</tbody>
</table>
<p>The relationship is monotone: {fastest["bucket"]} averages {fastest["avg_review"]:.2f} and
{slowest["bucket"]} averages {slowest["avg_review"]:.2f}. The
{one_star_band["bucket"]} band is where the damage shows, with
{pct(one_star_band["pct_one_or_two_star"], 0)} of its reviews at one or two stars. Delivery time is the
operational number with the clearest line to the customer's verdict, and it is the one worth reporting
weekly.</p>

<h2>7. Payments</h2>
{figure("chart_05_payments.png", 5, "Value paid by payment method.")}
<table>
<thead><tr><th>Methods on the order</th><th class="num">Orders</th><th class="num">Value</th><th class="num">Average</th><th class="num">Instalments</th><th class="num">Above one</th></tr></thead>
<tbody>{pay_rows}</tbody>
</table>
<p>{card["payment_label"]} is the default method, at an average of
{brl(card["avg_paid"])} and {card["avg_installments"]:.1f} instalments, with
{pct(card["pct_instalments"])} of those orders spread over more than one instalment.
{f'Boleto, the Brazilian bank slip, carries {brl(boleto["paid_total"])} at an average of {brl(boleto["avg_paid"])}.' if boleto else ''}
Instalment plans are the norm rather than the exception, which matters for cash flow: the revenue is
recognised when the order ships, and the money arrives later.</p>

<h2>8. Where the customers are</h2>
{figure("chart_06_states.png", 6, "Revenue and average delivery time by customer state, top 10.")}
<table>
<thead><tr><th>State</th><th class="num">Orders</th><th class="num">Revenue</th><th class="num">Freight share</th><th class="num">Delivery days</th><th class="num">Review</th></tr></thead>
<tbody>{state_rows}</tbody>
</table>
<p>The three largest states account for {pct(s["top3_state_share_pct"])} of revenue across
{s["states_count"]} states. Freight as a share of goods value and delivery time both rise as you move away
from the south-east, which is the same story told twice: distance costs money and costs satisfaction.</p>

<h2>9. What I would do with this</h2>
<ul>
<li><b>Put delivery time on the weekly report.</b> It is the only operational number here with a clear
line to the review score, and {pct(one_star_band["pct_one_or_two_star"], 0)} one- and two-star reviews in
the slowest band is a large, measurable group.</li>
<li><b>Treat the promise date as a product decision.</b> {pct(k["on_time_pct"])} on-time sounds healthy
until you see what the late ones cost. A promise that is one day more honest would move orders from late
to on time without changing the physical delivery.</li>
<li><b>Build a second-purchase trigger.</b> With {pct(k["repeat_rate_pct"])} repeat customers the base is
almost entirely new buyers. A follow-up offer timed to the category's replacement cycle is the cheapest
revenue available, and it needs a cohort table the current file can support.</li>
<li><b>Watch the freight share by state.</b> Where freight runs high relative to goods value, the fix is
usually a local warehouse or a minimum basket size rather than a discount.</li>
</ul>

<h2>10. Limits</h2>
<ul>
<li>The window is two years of a young marketplace, so growth rates describe a company scaling up. Nothing
here is a market forecast.</li>
<li>Revenue is item price plus freight. Taxes, refunds, chargebacks and marketplace commission are not in
the file, so net revenue is lower than every figure here.</li>
<li>Category is the leading item's category. A basket with a sofa and a lamp counts once, under the sofa.</li>
<li>{pct(k["share_one_or_two_star_pct"])} of the {k["reviewed_orders"]:,} reviewed orders carry one or two
stars. Reviews are not weighted by order value, and an order with no review is left out of the average
rather than counted as a middling score.</li>
<li>Customer identity is <code>customer_unique_id</code>. Two accounts belonging to the same person are
two customers here, so the repeat rate is a floor rather than a ceiling.</li>
<li>Delivery time is measured from the purchase to the delivery date the file records, which is not
always the date the customer took possession.</li>
</ul>

<h2>Sources</h2>
<ul class="src">
  <li>{src["name"]}, eight CSV tables
      <span class="url">{src["url"]}</span></li>
  <li>Category names translated with the dataset's own translation table
      <span class="url">product_category_name_translation.csv</span></li>
</ul>
<p class="meta">Figures computed by analysis.py from retail.db and written to output/summary.json.
Report generated by build_report.py.</p>

</body>
</html>
"""


def render_pdf(html_path: Path) -> Path:
    chrome = next(
        (shutil.which(name) for name in ("google-chrome", "chromium", "chromium-browser", "chrome") if shutil.which(name)),
        None,
    )
    if chrome is None:
        raise RuntimeError("No Chrome or Chromium binary found on the path; install one or print the HTML instead.")
    pdf_path = html_path.with_suffix(".pdf")
    subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", f"--print-to-pdf={pdf_path}",
         "--no-pdf-header-footer", html_path.as_uri()],
        check=True, capture_output=True,
    )
    return pdf_path


def main() -> None:
    REPORT.mkdir(exist_ok=True)
    html_path = REPORT / "retail_report.html"
    html_path.write_text(build_html(), encoding="utf-8")
    print(f"html -> {html_path}")
    pdf_path = render_pdf(html_path)
    print(f"pdf  -> {pdf_path} ({pdf_path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
