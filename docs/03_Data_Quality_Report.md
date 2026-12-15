# 03 | Data Quality & Reconciliation Report

## 1. Sequential Cleansing Audit (`data/clean/data_quality_log.csv`)

Every transformation in `src/01_clean_data.py` logs exact row counts affected:

| Stage | Cleansing Issue / Rule Applied | Rows Affected | Notes |
|---|---|---:|---|
| 01_Raw_Ingestion | Loaded raw retail CSV rows | 7,084 | 24 source columns |
| 02_Exact_Duplicates | Drop identical rows across all 24 columns (`keep='first'`) | 61 | Remaining rows: 7,023 |
| 03_Region_Standardization | Map casing/typo variants (`north`, `NORTH`, `Nort`, `Sth`, `west`, `east`) | 159 | Standardized to North, South, East, West |
| 04_Gender_Standardization | Map `M`/`F`/case variants to `Male`/`Female` | 267 | Canonical gender labels |
| 05_Order_Date_Normalization | Parse `YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY` | 483 | 0 unparseable dropped |
| 06_Delivery_Date_Normalization | Parse mixed `Delivery_Date` formats; preserve missing as NULL | 574 | 469 normalized, 105 NULL |
| 07_Normalized_ID_Duplicates | Drop remaining duplicate `Transaction_ID`s revealed post-normalization | 23 | **7,000** unique valid transactions retained |
| 08_Negative_Zero_Amounts | Drop NULL/non-positive Quantity, Unit_Price, Sales, or Cost < 0 | 0 | Verified clean monetary fields |
| 09_Discount_Imputation_Repair | Repair NULL (70) or out-of-bounds (`<0` or `>1`, 6) Discounts | 76 | Derived via `1 - Sales/(Quantity*Unit_Price)` |
| 10_Age_Outlier_Imputation | Nullify out-of-range Age (`<15` or `>100`, 6 rows) and median-impute | 146 | 6 outliers + 140 nulls fixed |
| 11_Income_Imputation | Impute missing `Income` with median (`₹49,005.17`) | 245 | Eliminates demographic nulls |
| 12_Feedback_Imputation | Impute missing `Customer_Rating` (median `3.0`) & `Satisfaction_Level` (`Unknown`) | 595 | 420 ratings + 175 satisfaction levels |
| 13_Delivery_SLA_Check | Set negative `Delivery_Days` (`Delivery_Date < Order_Date`) to NULL | 15 | Valid SLA averages 5.65 days |

## 2. Cross-Engine Reconciliation (`reports/reconciliation_report.csv`)

| Engine Layer | Row Count | Total Sales (₹) | Total Profit (₹) | Variance vs Clean (%) | Status |
|---|---:|---:|---:|---:|---|
| Source CSV (Unique Transactions) | 7,000 | 76,731,189.27 | 25,127,882.66 | 0.000000% | PASS |
| Python Clean Star Schema (`fact_sales.csv`) | 7,000 | 76,731,189.27 | 25,127,882.66 | 0.000000% | PASS |
| SQL Warehouse (`fact_sales` table) | 7,000 | 76,731,189.27 | 25,127,882.66 | 0.000000% | PASS |
| SQL BI View (`vw_sales_star_mart`) | 7,000 | 76,731,189.27 | 25,127,882.66 | 0.000000% | PASS |
| SQL Regional Aggregation Rollup | 7,000 | 76,731,189.27 | 25,127,882.66 | 0.000000% | PASS |
