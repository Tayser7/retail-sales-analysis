-- Question 1: how did revenue and order volume move month by month?
-- Revenue here is item price plus freight, the amount the customer pays for
-- goods and delivery, before the payment table's rounding and vouchers.
-- Orders with no items carry no revenue and no category, so they are left out
-- here and in every other question; the count and the average then describe the
-- same set of orders. Months with fewer than 100 orders are dropped downstream
-- by analysis.py, and the months it drops are listed in output/summary.json.

SELECT
    purchase_month                        AS month,
    COUNT(*)                              AS orders,
    ROUND(SUM(order_total), 2)            AS revenue,
    ROUND(AVG(order_total), 2)            AS avg_order_value,
    ROUND(SUM(item_revenue), 2)           AS goods_revenue,
    ROUND(SUM(freight), 2)                AS freight_revenue
FROM v_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
  AND order_total IS NOT NULL
GROUP BY purchase_month
ORDER BY purchase_month;
