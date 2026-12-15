# Sales Performance Dashboard — Retail & E-Commerce Analytics

**Submitted by:** Lucky Tiwari (`2500321530106`, CSE-AIML — 2nd Year, 3rd Semester)  
**Program:** HCL Career Shaper — Data Analytics Portfolio Project  
**Live Interactive Web App:** [https://luckytiwari-lyt.github.io/LuckyHCLproject/](https://luckytiwari-lyt.github.io/LuckyHCLproject/)  
**GitHub Repository:** [https://github.com/luckytiwari-lyt/LuckyHCLproject](https://github.com/luckytiwari-lyt/LuckyHCLproject)

---

## Project Overview
An end-to-end **Retail & E-Commerce Sales Performance Analytics** pipeline engineered with **Python (Pandas, NumPy, Matplotlib, Seaborn, Pytest)**, **Oracle 19c/21c SQL & SQLite 3**, **Power BI Desktop Build Pack (Power Query M + DAX)**, **Streamlit**, and a **Live Deployed Interactive Web Dashboard**.

The pipeline ingests **7,084** raw retail transaction rows (`retail_customer_sales_dataset.csv`), remediates exact & format-masked duplicates, mixed date formats (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`), region/gender typos, out-of-range discounts/ages, and missing socioeconomic attributes to produce **7,000 verified unique transactions** inside a 5-table **Star Schema** with **0.00% cross-engine revenue variance**.

---

## Key Verified KPIs (Jan 2023 – Dec 2024)
| KPI / Metric | Verified Value |
|---|---|
| **Raw → Clean Orders** | 7,084 raw rows → **7,000** unique transactions (84 duplicates removed) |
| **Total Gross Sales** | **₹7,67,31,189.27** (₹7.67 Cr) |
| **Net Sales (Excl. Returns)** | **₹6,76,93,428.50** (₹6.77 Cr) |
| **Total Profit & Margin** | **₹2,51,27,882.66** (₹2.51 Cr) \| **32.75% Margin** |
| **Average Order Value (AOV)** | **₹10,961.60** across 21,068 units sold |
| **Active Customers** | **1,576** customers across 4 Regions, 16 States, 48 Cities |
| **Return Rate & Avg Delivery SLA** | **12.57%** (880 returns) \| **5.65 days** |
| **Cross-Engine Parity (CSV ↔ SQL ↔ BI)** | **0.000000% variance** (Acceptance Criterion: `<= 0.1%`) |

---

## Repository Structure
```text
LuckyHCLproject/
├── data/
│   ├── raw/retail_customer_sales_dataset.csv   # 7,084 raw retail orders
│   └── clean/                                  # Star Schema CSVs & data_quality_log.csv
├── docs/
│   ├── index.html                              # Live GitHub Pages Interactive Dashboard
│   ├── 01_Problem_Statement_and_KPIs.md
│   ├── 02_Star_Schema_ER_Diagram.md
│   ├── 03_Data_Quality_Report.md
│   ├── 04_Insights_Summary.md
│   ├── Data_Dictionary.md & Data_Dictionary.xlsx
├── notebooks/Sales_Performance_Analysis.ipynb
├── powerbi/                                    # Power Query M, DAX Measures, Theme JSON & Guide
├── reports/                                    # SQLite DB, SQL Q1-Q7 CSVs, 4 PNG charts, KPIs
├── sql/                                        # Oracle 19c/21c DDL, Load, Queries, Views + SQLite mirror
├── src/                                        # Modular Python ETL, SQL loader & chart scripts
├── tests/                                      # 11 automated Pytest cases (Pipeline + Reconciliation)
├── demo/                                       # Recorded interactive dashboard walkthrough video
├── app.py                                      # 4-tab Streamlit + Plotly web application
└── run_all.py                                  # Single-command pipeline orchestrator
```

---

## Quick Launch Commands
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run full ETL, SQLite warehouse, reconciliation & charts
python run_all.py

# 3. Execute automated Pytest validation & parity suite (11 tests)
pytest tests -v

# 4. Launch Streamlit interactive dashboard
streamlit run app.py
```
