-- Schema for the Olist retail database.
-- Eight source tables, loaded from the CSVs by load_db.py, plus one view that
-- every business question reads from.

DROP VIEW IF EXISTS v_orders;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS category_translation;

CREATE TABLE orders (
    order_id                      TEXT PRIMARY KEY,
    customer_id                   TEXT NOT NULL,
    order_status                  TEXT,
    order_purchase_timestamp      TEXT,
    order_approved_at             TEXT,
    order_delivered_carrier_date  TEXT,
    order_delivered_customer_date TEXT,
    order_estimated_delivery_date TEXT
);

CREATE TABLE order_items (
    order_id            TEXT NOT NULL,
    order_item_id       INTEGER NOT NULL,
    product_id          TEXT,
    seller_id           TEXT,
    shipping_limit_date TEXT,
    price               REAL,
    freight_value       REAL,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE payments (
    order_id             TEXT NOT NULL,
    payment_sequential   INTEGER NOT NULL,
    payment_type         TEXT,
    payment_installments INTEGER,
    payment_value        REAL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE reviews (
    review_id               TEXT,
    order_id                TEXT NOT NULL,
    review_score            INTEGER,
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TEXT,
    review_answer_timestamp TEXT
);

CREATE TABLE customers (
    customer_id               TEXT PRIMARY KEY,
    customer_unique_id        TEXT,
    customer_zip_code_prefix  TEXT,
    customer_city             TEXT,
    customer_state            TEXT
);

CREATE TABLE products (
    product_id                 TEXT PRIMARY KEY,
    product_category_name      TEXT,
    product_name_lenght        INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty         INTEGER,
    product_weight_g           INTEGER,
    product_length_cm          INTEGER,
    product_height_cm          INTEGER,
    product_width_cm           INTEGER
);

CREATE TABLE sellers (
    seller_id              TEXT PRIMARY KEY,
    seller_zip_code_prefix TEXT,
    seller_city            TEXT,
    seller_state           TEXT
);

CREATE TABLE category_translation (
    product_category_name         TEXT PRIMARY KEY,
    product_category_name_english TEXT
);

-- One row per order with the facts the questions need: money, item count,
-- the leading category, the customer's state, the review score and the
-- delivery timings in days.
CREATE VIEW v_orders AS
WITH item_roll AS (
    SELECT
        oi.order_id,
        COUNT(*)                      AS items,
        SUM(oi.price)                 AS item_revenue,
        SUM(oi.freight_value)         AS freight,
        SUM(oi.price + oi.freight_value) AS order_total
    FROM order_items oi
    GROUP BY oi.order_id
),
lead_item AS (
    -- The category of the most expensive item in the order, which is a fair
    -- label for a mixed basket and avoids double counting revenue by category.
    SELECT order_id, product_id
    FROM (
        SELECT order_id, product_id,
               ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY price DESC, order_item_id) AS rn
        FROM order_items
    )
    WHERE rn = 1
),
pay_roll AS (
    -- One row per order. The methods are joined in alphabetical order inside an
    -- ordered subquery, because GROUP_CONCAT does not promise an order of its
    -- own; without that, a mixed credit_card + voucher order would be labelled
    -- by whichever row SQLite happened to read last.
    SELECT
        p.order_id,
        SUM(p.payment_value)        AS paid,
        MAX(p.payment_installments) AS installments,
        (
            SELECT GROUP_CONCAT(t.payment_type, ',')
            FROM (
                SELECT DISTINCT payment_type
                FROM payments p2
                WHERE p2.order_id = p.order_id
                ORDER BY payment_type
            ) t
        )                           AS payment_methods
    FROM payments p
    GROUP BY p.order_id
),
rev_roll AS (
    SELECT order_id, AVG(review_score) AS review_score, COUNT(*) AS review_rows
    FROM reviews
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    c.customer_city,
    o.order_status,
    substr(o.order_purchase_timestamp, 1, 7)  AS purchase_month,
    date(o.order_purchase_timestamp)          AS purchase_date,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    ir.items,
    ir.item_revenue,
    ir.freight,
    ir.order_total,
    pr.paid,
    pr.payment_methods,
    pr.installments,
    rv.review_score,
    ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp), 1)
        AS delivery_days,
    ROUND(julianday(o.order_estimated_delivery_date) - julianday(o.order_purchase_timestamp), 1)
        AS promised_days,
    CASE
        WHEN o.order_delivered_customer_date IS NULL THEN NULL
        WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1
        ELSE 0
    END AS late
FROM orders o
LEFT JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN item_roll ir ON ir.order_id = o.order_id
LEFT JOIN lead_item li ON li.order_id = o.order_id
LEFT JOIN products p ON p.product_id = li.product_id
LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
LEFT JOIN pay_roll pr ON pr.order_id = o.order_id
LEFT JOIN rev_roll rv ON rv.order_id = o.order_id;
