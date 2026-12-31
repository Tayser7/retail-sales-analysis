-- Question 2: which categories carry the revenue, and how concentrated is it?
-- Revenue is attributed to the order's leading category (the most expensive
-- item), so a mixed basket is counted once rather than once per item.

SELECT
    category,
    COUNT(*)                              AS orders,
    ROUND(SUM(order_total), 2)            AS revenue,
    ROUND(AVG(order_total), 2)            AS avg_order_value,
    ROUND(AVG(review_score), 2)           AS avg_review,
    ROUND(100.0 * SUM(order_total) / (SELECT SUM(order_total) FROM v_orders
                                      WHERE order_status NOT IN ('canceled', 'unavailable')), 2)
                                          AS revenue_share_pct
FROM v_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY category
ORDER BY revenue DESC;
