-- Question 6: where are the customers, and how much does distance cost them?
-- Freight is charged per item, so the freight share is measured against the
-- goods value of the same orders.

SELECT
    customer_state                            AS state,
    COUNT(*)                                  AS orders,
    ROUND(SUM(order_total), 2)                AS revenue,
    ROUND(AVG(order_total), 2)                AS avg_order_value,
    ROUND(100.0 * SUM(freight) / SUM(item_revenue), 1) AS freight_share_pct,
    ROUND(AVG(delivery_days), 1)              AS avg_delivery_days,
    ROUND(AVG(review_score), 2)               AS avg_review
FROM v_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY customer_state
ORDER BY revenue DESC;
