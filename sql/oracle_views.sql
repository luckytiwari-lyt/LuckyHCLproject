-- ============================================================================
-- Sales Performance Dashboard — Oracle BI Views for Power BI Consumption
-- ============================================================================

CREATE OR REPLACE VIEW vw_sales_star_mart AS
SELECT
    f.transaction_id,
    f.customer_id,
    c.gender,
    c.age,
    c.income,
    f.customer_segment,
    p.product_key,
    p.product_name,
    p.product_category,
    g.geo_key,
    g.region,
    g.state,
    g.city,
    d.date_key,
    d.full_date AS order_date,
    d.year,
    d.quarter,
    d.year_quarter,
    d.month_num,
    d.month_name,
    d.year_month,
    d.is_weekend,
    f.delivery_date,
    f.delivery_days,
    f.payment_method,
    f.delivery_mode,
    f.quantity,
    f.unit_price,
    f.discount,
    f.sales,
    f.cost,
    f.profit,
    f.profit_margin_pct,
    f.customer_rating,
    f.satisfaction_level,
    f.returned,
    f.is_returned
FROM fact_sales f
JOIN dim_customer  c ON f.customer_id = c.customer_id
JOIN dim_product   p ON f.product_key = p.product_key
JOIN dim_geography g ON f.geo_key     = g.geo_key
JOIN dim_date      d ON f.date_key    = d.date_key;

CREATE OR REPLACE VIEW vw_monthly_sales_trend AS
SELECT
    d.year,
    d.month_num,
    d.year_month,
    COUNT(DISTINCT f.transaction_id) AS orders,
    SUM(f.quantity)                  AS units_sold,
    ROUND(SUM(f.sales), 2)           AS total_sales,
    ROUND(SUM(f.profit), 2)          AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales), 0)) * 100, 2) AS margin_pct
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.month_num, d.year_month;

CREATE OR REPLACE VIEW vw_top10_products AS
SELECT *
FROM (
    SELECT
        p.product_name,
        p.product_category,
        COUNT(DISTINCT f.transaction_id) AS orders,
        SUM(f.quantity)                  AS units_sold,
        ROUND(SUM(f.sales), 2)           AS total_sales,
        ROUND(SUM(f.profit), 2)          AS total_profit,
        RANK() OVER (ORDER BY SUM(f.sales) DESC, p.product_name ASC) AS sales_rank
    FROM fact_sales f
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.product_name, p.product_category
)
WHERE sales_rank <= 10;

CREATE OR REPLACE VIEW vw_regional_sales_performance AS
SELECT
    g.region,
    g.state,
    COUNT(DISTINCT f.transaction_id)                          AS orders,
    COUNT(DISTINCT f.customer_id)                             AS customers,
    ROUND(SUM(f.sales), 2)                                    AS total_sales,
    ROUND(SUM(f.profit), 2)                                   AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales), 0)) * 100, 2) AS margin_pct
FROM fact_sales f
JOIN dim_geography g ON f.geo_key = g.geo_key
GROUP BY g.region, g.state;
