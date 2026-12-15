# Power BI Desktop Build Guide — Sales Performance Dashboard

> **Note:** Because Power BI Desktop (`.pbix`) is a proprietary Microsoft Windows Desktop binary format and is not installed on the build host, this folder provides the complete **Power BI Desktop Build Pack** alongside the live deployed interactive web dashboard (`docs/index.html`) and Streamlit app (`app.py`).

## 1. Data Model & Relationships (Star Schema)
Import `data/clean/fact_sales.csv`, `dim_customer.csv`, `dim_product.csv`, `dim_geography.csv`, and `dim_date.csv` (or connect directly to Oracle views via `sql/oracle_views.sql`):
- `dim_date[Date_Key]` (1) → `fact_sales[Date_Key]` (*)
- `dim_product[Product_Key]` (1) → `fact_sales[Product_Key]` (*)
- `dim_geography[Geo_Key]` (1) → `fact_sales[Geo_Key]` (*)
- `dim_customer[Customer_ID]` (1) → `fact_sales[Customer_ID]` (*)

Mark `dim_date` as the **Date Table** on `Full_Date`. Create a Geographic Hierarchy in `dim_geography`: `Region -> State -> City` for drill-down.

## 2. Dashboard Pages & Visual Layout (3 Pages)
- **Page 1 — Executive Overview:** 6 KPI Cards (`Total Sales`, `Total Profit`, `Profit Margin %`, `Total Orders`, `Average Order Value`, `Return Rate %`), 4 Slicers (`Region`, `Product_Category`, `Customer_Segment`, `Year`), Monthly Sales & Profit Combo Chart, Top 10 Products Bar Chart (Visual-level Top N = 10 by `Total Sales`).
- **Page 2 — Regional & Category Drill-Down:** Regional Sales & Margin Clustered Bar with drill-down (`Region -> State -> City`), Category Revenue vs. Margin % Ribbon/Combo, Segment & Payment Method Donut/Treemap.
- **Page 3 — Order Explorer & Data Quality Audit:** Searchable transaction table with `Transaction_ID`, `Order_Date`, `Region`, `State`, `Product_Name`, `Sales`, `Profit`, `Returned`, plus cross-engine reconciliation summary.
