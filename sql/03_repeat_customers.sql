-- Question 3: how many customers come back?
-- customer_id is unique per order, so a returning buyer is identified by
-- customer_unique_id. Every order counts except canceled and unavailable ones, and
-- orders with no items are left out because they carry no value.

WITH per_customer AS (
    SELECT
        customer_unique_id,
        COUNT(*)                AS orders,
        MIN(purchase_month)     AS first_month,
        MAX(purchase_month)     AS last_month,
        ROUND(SUM(order_total), 2) AS lifetime_value
    FROM v_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
      AND order_total IS NOT NULL
    GROUP BY customer_unique_id
)
SELECT
    orders                                              AS orders_per_customer,
    COUNT(*)                                            AS customers,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM per_customer), 2) AS share_pct,
    ROUND(AVG(lifetime_value), 2)                       AS avg_lifetime_value
FROM per_customer
GROUP BY orders
ORDER BY orders;
