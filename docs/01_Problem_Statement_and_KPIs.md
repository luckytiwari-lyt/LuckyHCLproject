# 01 | Problem Statement & KPI Definitions

## Business Problem Statement
Retail and e-commerce leadership lack unified visibility into revenue, profitability, product velocity, and regional performance because raw transactional exports (`retail_customer_sales_dataset.csv`, 7,084 records) contain exact and format-masked duplicate orders, mixed date formats (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`), inconsistent region and gender labels (`north`, `Nort`, `Sth`, `M`, `FEMALE`), corrupted discount values (`< 0` or `> 1`), out-of-range customer ages (`-12` to `999`), and missing socioeconomic/feedback attributes.

Without automated cleansing, relational Star Schema modeling, and cross-engine reconciliation, BI dashboards report inflated totals, broken regional slicers, and inconsistent Top 10 product rankings.

## Project Objective
Build a reproducible, industry-grade analytics pipeline that:
1. Cleans and validates 7,084 raw retail orders into **7,000 unique transactions** using Python (`pandas`), logging every transformation in `data_quality_log.csv`.
2. Models the data into a 5-table **Star Schema** (`fact_sales`, `dim_customer`, `dim_product`, `dim_geography`, `dim_date`) with Oracle 19c/21c DDL, SQL*Loader scripts, analytical window-function queries, and BI views (mirrored locally in SQLite 3).
3. Reconciles row counts and total sales across **Source CSV, Python Clean Star Schema, SQL Warehouse, SQL BI Views, and Dashboard** within `<= 0.1%` (achieved `0.00%`).
4. Delivers interactive executive dashboards (Streamlit + Live GitHub Pages Web App + Power BI Build Pack) with **6 KPI cards** and **4 interactive slicers** (`Region`, `Product_Category`, `Customer_Segment`, `Year`).

## Formal KPI Definitions

| # | KPI Name | Formula / Definition | Verified Value |
|---|----------|----------------------|----------------|
| 1 | **Total Gross Sales (₹)** | `SUM(fact_sales[Sales])` across all 7,000 valid unique transactions | ₹7,67,31,189.27 (₹7.67 Cr) |
| 2 | **Total Profit (₹)** | `SUM(fact_sales[Profit])` | ₹2,51,27,882.66 (₹2.51 Cr) |
| 3 | **Profit Margin (%)** | `(SUM(Profit) / SUM(Sales)) * 100` | 32.75% |
| 4 | **Total Orders & Units Sold** | `COUNT(DISTINCT Transaction_ID)` & `SUM(Quantity)` | 7,000 orders \| 21,068 units |
| 5 | **Average Order Value (AOV)** | `SUM(Sales) / COUNT(DISTINCT Transaction_ID)` | ₹10,961.60 |
| 6 | **Net Sales (Excl. Returns)** | `SUM(Sales WHERE Is_Returned = 0)` | ₹6,76,93,428.50 (₹6.77 Cr) |
| 7 | **Return Rate (%)** | `(SUM(Is_Returned) / COUNT(*)) * 100` | 12.57% (880 returned orders) |
| 8 | **Avg. Delivery SLA (Days)** | `AVG(Delivery_Date - Order_Date)` for valid non-null deliveries | 5.65 days |
