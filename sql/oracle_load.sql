-- ============================================================================
-- Sales Performance Dashboard — Oracle Data Load & Staging Script
-- Supports SQL*Loader / External Tables + Staging Merge into Star Schema
-- ============================================================================

-- Step 1: Staging table matching cleaned fact/denormalized extract or CSV load
-- Run SQL*Loader with:
--   sqlldr userid=retail_bi/password@ORCL control=load_clean_retail.ctl log=load.log
/*
-- Example SQL*Loader Control File (load_dim_product.ctl):
OPTIONS (SKIP=1)
LOAD DATA
INFILE '../data/clean/dim_product.csv'
INTO TABLE dim_product
REPLACE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    product_key,
    product_name,
    product_category
)

-- Example SQL*Loader Control File (load_fact_sales.ctl):
OPTIONS (SKIP=1)
LOAD DATA
INFILE '../data/clean/fact_sales.csv'
INTO TABLE fact_sales
REPLACE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    transaction_id,
    customer_id,
    product_key,
    geo_key,
    date_key,
    order_date DATE "YYYY-MM-DD",
    delivery_date DATE "YYYY-MM-DD" NULLIF delivery_date=BLANKS,
    delivery_days,
    customer_segment,
    payment_method,
    delivery_mode,
    quantity,
    unit_price,
    discount,
    sales,
    cost,
    profit,
    profit_margin_pct,
    customer_rating,
    satisfaction_level,
    returned,
    is_returned
)
*/

-- Step 2: Post-Load Reconciliation Check (Run immediately after SQL*Loader)
ALTER SESSION SET NLS_DATE_FORMAT = 'YYYY-MM-DD';

SELECT 'DIM_CUSTOMER'  AS table_name, COUNT(*) AS row_count FROM dim_customer
UNION ALL
SELECT 'DIM_PRODUCT'   AS table_name, COUNT(*) AS row_count FROM dim_product
UNION ALL
SELECT 'DIM_GEOGRAPHY' AS table_name, COUNT(*) AS row_count FROM dim_geography
UNION ALL
SELECT 'DIM_DATE'      AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL
SELECT 'FACT_SALES'    AS table_name, COUNT(*) AS row_count FROM fact_sales;

-- Verify Revenue & Profit Totals match cleaned CSV within 0.00%
SELECT
    COUNT(*)                             AS total_orders,
    SUM(quantity)                        AS total_units_sold,
    ROUND(SUM(sales), 2)                 AS gross_sales,
    ROUND(SUM(profit), 2)                AS total_profit,
    ROUND(AVG(sales), 2)                 AS avg_order_value,
    SUM(CASE WHEN is_returned = 1 THEN 1 ELSE 0 END) AS returned_orders
FROM fact_sales;
