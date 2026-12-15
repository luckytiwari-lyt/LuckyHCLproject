-- ============================================================================
-- Sales Performance Dashboard — SQLite 3 Star Schema DDL (Local Mirror of Oracle)
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_geography;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_customer (
    customer_id        TEXT PRIMARY KEY,
    gender             TEXT NOT NULL CHECK (gender IN ('Male', 'Female')),
    age                INTEGER NOT NULL CHECK (age BETWEEN 15 AND 100),
    income             REAL NOT NULL CHECK (income >= 0),
    primary_segment    TEXT NOT NULL,
    primary_region     TEXT NOT NULL CHECK (primary_region IN ('North', 'South', 'East', 'West')),
    primary_state      TEXT NOT NULL,
    primary_city       TEXT NOT NULL,
    first_order_date   TEXT NOT NULL,
    last_order_date    TEXT NOT NULL
);

CREATE TABLE dim_product (
    product_key        INTEGER PRIMARY KEY,
    product_name       TEXT NOT NULL UNIQUE,
    product_category   TEXT NOT NULL
);

CREATE TABLE dim_geography (
    geo_key            INTEGER PRIMARY KEY,
    city               TEXT NOT NULL,
    state              TEXT NOT NULL,
    region             TEXT NOT NULL CHECK (region IN ('North', 'South', 'East', 'West')),
    UNIQUE (city, state, region)
);

CREATE TABLE dim_date (
    date_key           INTEGER PRIMARY KEY,
    full_date          TEXT NOT NULL UNIQUE,
    year               INTEGER NOT NULL,
    quarter            TEXT NOT NULL,
    year_quarter       TEXT NOT NULL,
    month_num          INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name         TEXT NOT NULL,
    year_month         TEXT NOT NULL,
    day_of_week        TEXT NOT NULL,
    is_weekend         INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE fact_sales (
    transaction_id     TEXT PRIMARY KEY,
    customer_id        TEXT NOT NULL REFERENCES dim_customer(customer_id),
    product_key        INTEGER NOT NULL REFERENCES dim_product(product_key),
    geo_key            INTEGER NOT NULL REFERENCES dim_geography(geo_key),
    date_key           INTEGER NOT NULL REFERENCES dim_date(date_key),
    order_date         TEXT NOT NULL,
    delivery_date      TEXT,
    delivery_days      REAL,
    customer_segment   TEXT NOT NULL,
    payment_method     TEXT NOT NULL,
    delivery_mode      TEXT NOT NULL,
    quantity           INTEGER NOT NULL CHECK (quantity > 0),
    unit_price         REAL NOT NULL CHECK (unit_price > 0),
    discount           REAL NOT NULL CHECK (discount BETWEEN 0 AND 1),
    sales              REAL NOT NULL CHECK (sales > 0),
    cost               REAL NOT NULL CHECK (cost >= 0),
    profit             REAL NOT NULL,
    profit_margin_pct  REAL NOT NULL,
    customer_rating    REAL NOT NULL CHECK (customer_rating BETWEEN 1 AND 5),
    satisfaction_level TEXT NOT NULL,
    returned           TEXT NOT NULL CHECK (returned IN ('Yes', 'No')),
    is_returned        INTEGER NOT NULL CHECK (is_returned IN (0, 1))
);

CREATE INDEX idx_fact_date_key    ON fact_sales(date_key);
CREATE INDEX idx_fact_geo_key     ON fact_sales(geo_key);
CREATE INDEX idx_fact_product_key ON fact_sales(product_key);
CREATE INDEX idx_fact_customer_id ON fact_sales(customer_id);
