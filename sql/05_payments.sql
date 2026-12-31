-- Question 5: how do customers pay, and does the method change the basket?
-- The view already aggregates payment rows to the order and joins the methods in
-- a fixed order, so this query and the dashboard read the same figure. Value is
-- what the customer actually paid, which is not the same as the order total:
-- vouchers and instalments both move one without the other.

SELECT
    payment_methods,
    COUNT(*)                                 AS orders,
    ROUND(SUM(paid), 2)                      AS paid_total,
    ROUND(AVG(paid), 2)                      AS avg_paid,
    ROUND(AVG(installments), 2)              AS avg_installments,
    ROUND(100.0 * SUM(CASE WHEN installments > 1 THEN 1 ELSE 0 END) / COUNT(*), 1)
                                             AS pct_instalments
FROM v_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
  AND order_total IS NOT NULL
  AND paid IS NOT NULL
GROUP BY payment_methods
ORDER BY paid_total DESC;
