-- Question 1: how did revenue and order volume move month by month?
-- Revenue here is item price plus freight, the amount the customer pays for
-- goods and delivery, before the payment table's rounding and vouchers.
-- 2016 is partial (September onwards) and 2018 stops in August, so the series
-- is reported but the year-over-year comparisons use 2017 and 2018 only.

SELECT
    purchase_month                        AS month,
    COUNT(*)                              AS orders,
    ROUND(SUM(order_total), 2)            AS revenue,
    ROUND(AVG(order_total), 2)            AS avg_order_value,
    ROUND(SUM(item_revenue), 2)           AS goods_revenue,
    ROUND(SUM(freight), 2)                AS freight_revenue
FROM v_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY purchase_month
ORDER BY purchase_month;
