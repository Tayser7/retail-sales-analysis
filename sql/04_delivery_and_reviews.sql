-- Question 4: does delivery speed move the review score?
-- Buckets are fixed in advance so the comparison is not chosen after the fact.
-- Only delivered orders with both a delivery date and a review are counted.

WITH delivered AS (
    SELECT
        order_id,
        delivery_days,
        promised_days,
        late,
        review_score,
        CASE
            WHEN delivery_days <= 3  THEN '0-3 days'
            WHEN delivery_days <= 7  THEN '4-7 days'
            WHEN delivery_days <= 14 THEN '8-14 days'
            WHEN delivery_days <= 21 THEN '15-21 days'
            ELSE '22+ days'
        END AS bucket
    FROM v_orders
    WHERE order_status = 'delivered'
      AND delivery_days IS NOT NULL
      AND review_score IS NOT NULL
)
SELECT
    bucket,
    COUNT(*)                        AS orders,
    ROUND(AVG(delivery_days), 1)    AS avg_delivery_days,
    ROUND(AVG(review_score), 2)     AS avg_review,
    ROUND(100.0 * AVG(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0.0 END), 1) AS pct_one_or_two_star,
    ROUND(100.0 * AVG(late), 1)     AS pct_late
FROM delivered
GROUP BY bucket
ORDER BY avg_delivery_days;
