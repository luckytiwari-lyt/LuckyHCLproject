-- ============================================================================
-- Sales Performance Dashboard — Oracle Analytical Queries (JOIN, GROUP BY, Window)
-- ============================================================================

-- [QUERY: Q1] Executive KPI Summary
SELECT
    COUNT(DISTINCT f.transaction_id)                                        AS total_orders,
    COUNT(DISTINCT f.customer_id)                                           AS active_customers,
    SUM(f.quantity)                                                         AS total_units_sold,
    ROUND(SUM(f.sales), 2)                                                  AS total_sales,
    ROUND(SUM(CASE WHEN f.is_returned = 0 THEN f.sales ELSE 0 END), 2)      AS net_sales_excl_returns,
    ROUND(SUM(f.profit), 2)                                                 AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales), 0)) * 100, 2)               AS profit_margin_pct,
    ROUND(AVG(f.sales), 2)                                                  AS avg_order_value,
    ROUND(AVG(f.customer_rating), 2)                                        AS avg_customer_rating,
    ROUND(AVG(f.is_returned) * 100, 2)                                      AS return_rate_pct
FROM fact_sales f;

-- [QUERY: Q2] Monthly Sales, Profit, MoM Growth % & Running Revenue (Window Functions)
WITH monthly_agg AS (
    SELECT
        d.year,
        d.year_month,
        COUNT(DISTINCT f.transaction_id) AS orders,
        SUM(f.quantity)                  AS units_sold,
        ROUND(SUM(f.sales), 2)           AS monthly_sales,
        ROUND(SUM(f.profit), 2)          AS monthly_profit
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year, d.year_month
)
SELECT
    year,
    year_month,
    orders,
    units_sold,
    monthly_sales,
    monthly_profit,
    ROUND((monthly_profit / NULLIF(monthly_sales, 0)) * 100, 2) AS margin_pct,
    LAG(monthly_sales) OVER (ORDER BY year_month)               AS prev_month_sales,
    ROUND(
        ((monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_month))
         / NULLIF(LAG(monthly_sales) OVER (ORDER BY year_month), 0)) * 100,
        2
    ) AS mom_growth_pct,
    ROUND(SUM(monthly_sales) OVER (PARTITION BY year ORDER BY year_month), 2) AS ytd_running_sales
FROM monthly_agg
ORDER BY year_month;

-- [QUERY: Q3] Top 10 Products by Revenue with RANK() & Category Revenue Share
WITH product_agg AS (
    SELECT
        p.product_name,
        p.product_category,
        COUNT(DISTINCT f.transaction_id) AS orders,
        SUM(f.quantity)                  AS units_sold,
        ROUND(SUM(f.sales), 2)           AS total_sales,
        ROUND(SUM(f.profit), 2)          AS total_profit,
        ROUND((SUM(f.profit) / NULLIF(SUM(f.sales), 0)) * 100, 2) AS margin_pct,
        ROUND(AVG(f.customer_rating), 2) AS avg_rating
    FROM fact_sales f
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.product_name, p.product_category
)
SELECT
    RANK() OVER (ORDER BY total_sales DESC, product_name ASC) AS sales_rank,
    product_name,
    product_category,
    orders,
    units_sold,
    total_sales,
    total_profit,
    margin_pct,
    avg_rating,
    ROUND((total_sales / SUM(total_sales) OVER ()) * 100, 2) AS revenue_share_pct
FROM product_agg
ORDER BY sales_rank
FETCH FIRST 10 ROWS ONLY;

-- [QUERY: Q4] Regional & State Performance with Window Ranking & Share %
SELECT
    g.region,
    COUNT(DISTINCT f.transaction_id)                          AS orders,
    COUNT(DISTINCT f.customer_id)                             AS unique_customers,
    SUM(f.quantity)                                           AS units_sold,
    ROUND(SUM(f.sales), 2)                                    AS total_sales,
    ROUND(SUM(f.profit), 2)                                   AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales), 0)) * 100, 2) AS margin_pct,
    ROUND(AVG(f.sales), 2)                                    AS avg_order_value,
    ROUND((SUM(f.sales) / SUM(SUM(f.sales)) OVER ()) * 100, 2) AS revenue_share_pct,
    DENSE_RANK() OVER (ORDER BY SUM(f.sales) DESC)            AS region_rank
FROM fact_sales f
JOIN dim_geography g ON f.geo_key = g.geo_key
GROUP BY g.region
ORDER BY region_rank;

-- [QUERY: Q5] Product Category Performance & Within-Category Top Product
SELECT
    p.product_category,
    COUNT(DISTINCT f.transaction_id)                          AS orders,
    SUM(f.quantity)                                           AS units_sold,
    ROUND(SUM(f.sales), 2)                                    AS total_sales,
    ROUND(SUM(f.profit), 2)                                   AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales), 0)) * 100, 2) AS margin_pct,
    ROUND(AVG(f.discount) * 100, 2)                           AS avg_discount_pct,
    ROUND((SUM(f.sales) / SUM(SUM(f.sales)) OVER ()) * 100, 2) AS revenue_share_pct
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_category
ORDER BY total_sales DESC;

-- [QUERY: Q6] Customer Segment & Payment Method Mix
SELECT
    f.customer_segment,
    f.payment_method,
    COUNT(DISTINCT f.transaction_id)                          AS orders,
    ROUND(SUM(f.sales), 2)                                    AS total_sales,
    ROUND(SUM(f.profit), 2)                                   AS total_profit,
    ROUND(AVG(f.sales), 2)                                    AS avg_order_value
FROM fact_sales f
GROUP BY f.customer_segment, f.payment_method
ORDER BY f.customer_segment, total_sales DESC;

-- [QUERY: Q7] Delivery Mode SLA & Return Rate Analysis
SELECT
    f.delivery_mode,
    COUNT(DISTINCT f.transaction_id)                          AS orders,
    ROUND(AVG(f.delivery_days), 2)                            AS avg_delivery_days,
    SUM(f.is_returned)                                        AS returned_orders,
    ROUND(AVG(f.is_returned) * 100, 2)                        AS return_rate_pct,
    ROUND(AVG(f.customer_rating), 2)                          AS avg_rating,
    ROUND(SUM(f.sales), 2)                                    AS total_sales
FROM fact_sales f
GROUP BY f.delivery_mode
ORDER BY orders DESC;
