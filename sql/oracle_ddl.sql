-- ============================================================================
-- Sales Performance Dashboard — Oracle 19c/21c Star Schema DDL
-- Author: Lucky Tiwari | Domain: Retail & E-Commerce (HCL Career Shaper)
-- ============================================================================

-- Drop tables in dependency order (safe re-run block)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN ('FACT_SALES', 'DIM_CUSTOMER', 'DIM_PRODUCT', 'DIM_GEOGRAPHY', 'DIM_DATE')
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- 1. Dimension: Customer
CREATE TABLE dim_customer (
    customer_id        VARCHAR2(20)  PRIMARY KEY,
    gender             VARCHAR2(10)  NOT NULL CHECK (gender IN ('Male', 'Female')),
    age                NUMBER(3)     NOT NULL CHECK (age BETWEEN 15 AND 100),
    income             NUMBER(12, 2) NOT NULL CHECK (income >= 0),
    primary_segment    VARCHAR2(30)  NOT NULL,
    primary_region     VARCHAR2(20)  NOT NULL CHECK (primary_region IN ('North', 'South', 'East', 'West')),
    primary_state      VARCHAR2(60)  NOT NULL,
    primary_city       VARCHAR2(60)  NOT NULL,
    first_order_date   DATE          NOT NULL,
    last_order_date    DATE          NOT NULL
);

-- 2. Dimension: Product
CREATE TABLE dim_product (
    product_key        NUMBER(10)    PRIMARY KEY,
    product_name       VARCHAR2(100) NOT NULL UNIQUE,
    product_category   VARCHAR2(50)  NOT NULL
);

-- 3. Dimension: Geography
CREATE TABLE dim_geography (
    geo_key            NUMBER(10)    PRIMARY KEY,
    city               VARCHAR2(60)  NOT NULL,
    state              VARCHAR2(60)  NOT NULL,
    region             VARCHAR2(20)  NOT NULL CHECK (region IN ('North', 'South', 'East', 'West')),
    CONSTRAINT uq_dim_geo_city_state UNIQUE (city, state, region)
);

-- 4. Dimension: Date
CREATE TABLE dim_date (
    date_key           NUMBER(8)     PRIMARY KEY,
    full_date          DATE          NOT NULL UNIQUE,
    year               NUMBER(4)     NOT NULL,
    quarter            VARCHAR2(4)   NOT NULL,
    year_quarter       VARCHAR2(10)  NOT NULL,
    month_num          NUMBER(2)     NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name         VARCHAR2(10)  NOT NULL,
    year_month         CHAR(7)       NOT NULL,
    day_of_week        VARCHAR2(15)  NOT NULL,
    is_weekend         NUMBER(1)     NOT NULL CHECK (is_weekend IN (0, 1))
);

-- 5. Fact Table: Sales Transactions
CREATE TABLE fact_sales (
    transaction_id     VARCHAR2(20)  PRIMARY KEY,
    customer_id        VARCHAR2(20)  NOT NULL,
    product_key        NUMBER(10)    NOT NULL,
    geo_key            NUMBER(10)    NOT NULL,
    date_key           NUMBER(8)     NOT NULL,
    order_date         DATE          NOT NULL,
    delivery_date      DATE,
    delivery_days      NUMBER(5),
    customer_segment   VARCHAR2(30)  NOT NULL,
    payment_method     VARCHAR2(30)  NOT NULL,
    delivery_mode      VARCHAR2(30)  NOT NULL,
    quantity           NUMBER(6)     NOT NULL CHECK (quantity > 0),
    unit_price         NUMBER(12, 2) NOT NULL CHECK (unit_price > 0),
    discount           NUMBER(5, 2)  NOT NULL CHECK (discount BETWEEN 0 AND 1),
    sales              NUMBER(14, 2) NOT NULL CHECK (sales > 0),
    cost               NUMBER(14, 2) NOT NULL CHECK (cost >= 0),
    profit             NUMBER(14, 2) NOT NULL,
    profit_margin_pct  NUMBER(6, 2)  NOT NULL,
    customer_rating    NUMBER(3, 1)  NOT NULL CHECK (customer_rating BETWEEN 1 AND 5),
    satisfaction_level VARCHAR2(20)  NOT NULL,
    returned           VARCHAR2(5)   NOT NULL CHECK (returned IN ('Yes', 'No')),
    is_returned        NUMBER(1)     NOT NULL CHECK (is_returned IN (0, 1)),
    CONSTRAINT fk_fact_customer  FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id),
    CONSTRAINT fk_fact_product   FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
    CONSTRAINT fk_fact_geography FOREIGN KEY (geo_key)     REFERENCES dim_geography(geo_key),
    CONSTRAINT fk_fact_date      FOREIGN KEY (date_key)    REFERENCES dim_date(date_key)
);

-- Analytical Indexes for Power BI & BI Slicer Queries
CREATE INDEX idx_fact_date_key    ON fact_sales(date_key);
CREATE INDEX idx_fact_geo_key     ON fact_sales(geo_key);
CREATE INDEX idx_fact_product_key ON fact_sales(product_key);
CREATE INDEX idx_fact_customer_id ON fact_sales(customer_id);
CREATE INDEX idx_fact_segment     ON fact_sales(customer_segment);
