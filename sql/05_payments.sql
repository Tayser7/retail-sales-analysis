-- Question 5: how do customers pay, and does the method change the basket?
-- Payment rows are aggregated to the order first, because a split payment
-- writes one row per method.

WITH per_order AS (
    SELECT
        order_id,
        SUM(payment_value)                       AS paid,
        MAX(payment_installments)                AS installments,
        GROUP_CONCAT(DISTINCT payment_type)      AS methods
    FROM payments
    GROUP BY order_id
)
SELECT
    p.methods                                AS payment_methods,
    COUNT(*)                                 AS orders,
    ROUND(SUM(p.paid), 2)                    AS paid_total,
    ROUND(AVG(p.paid), 2)                    AS avg_paid,
    ROUND(AVG(p.installments), 2)            AS avg_installments,
    ROUND(100.0 * SUM(CASE WHEN p.installments > 1 THEN 1 ELSE 0 END) / COUNT(*), 1)
                                             AS pct_instalments
FROM per_order p
JOIN v_orders o ON o.order_id = p.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY p.methods
ORDER BY paid_total DESC;
