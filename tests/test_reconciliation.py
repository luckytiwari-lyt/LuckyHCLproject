"""Cross-engine row count and revenue reconciliation tests (REC-01 to REC-04)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
CLEAN_DIR = ROOT / "data" / "clean"
REPORTS_DIR = ROOT / "reports"
DB_PATH = REPORTS_DIR / "sales_analytics.db"


def test_rec01_source_csv_to_clean_fact_parity():
    """REC-01: Clean fact_sales total sales matches unique source CSV within 0.1%."""
    raw_df = pd.read_csv(RAW_FILE).drop_duplicates(subset=["Transaction_ID"], keep="first")
    fact_df = pd.read_csv(CLEAN_DIR / "fact_sales.csv")

    assert len(raw_df) == len(fact_df)
    pct_diff = abs(raw_df["Sales"].sum() - fact_df["Sales"].sum()) / raw_df["Sales"].sum() * 100.0
    assert pct_diff <= 0.1


def test_rec02_sqlite_fact_and_view_parity():
    """REC-02: SQLite fact_sales and vw_sales_star_mart match clean CSV within 0.1%."""
    fact_df = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    csv_sales = fact_df["Sales"].sum()

    with sqlite3.connect(DB_PATH) as conn:
        db_fact = pd.read_sql_query("SELECT COUNT(*) AS cnt, SUM(sales) AS sales FROM fact_sales", conn).iloc[0]
        db_view = pd.read_sql_query("SELECT COUNT(*) AS cnt, SUM(sales) AS sales FROM vw_sales_star_mart", conn).iloc[0]

    assert int(db_fact["cnt"]) == len(fact_df)
    assert int(db_view["cnt"]) == len(fact_df)
    assert abs(float(db_fact["sales"]) - csv_sales) / csv_sales * 100.0 <= 0.1
    assert abs(float(db_view["sales"]) - csv_sales) / csv_sales * 100.0 <= 0.1


def test_rec03_kpis_json_matches_sql_q1():
    """REC-03: KPI JSON matches SQL Q1 executive summary (>= 5 KPIs verified)."""
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    sql_q1 = pd.read_csv(REPORTS_DIR / "sql_q1_executive_kpis.csv").iloc[0]

    assert kpis["clean_orders"] == int(sql_q1["total_orders"])
    assert kpis["active_customers"] == int(sql_q1["active_customers"])
    assert kpis["total_units_sold"] == int(sql_q1["total_units_sold"])
    assert abs(kpis["total_sales"] - float(sql_q1["total_sales"])) < 0.1
    assert abs(kpis["total_profit"] - float(sql_q1["total_profit"])) < 0.1
    assert abs(kpis["avg_order_value"] - float(sql_q1["avg_order_value"])) < 0.1
    assert abs(kpis["profit_margin_pct"] - float(sql_q1["profit_margin_pct"])) < 0.05


def test_rec04_reconciliation_report_all_pass():
    """REC-04: All rows in reconciliation_report.csv report PASS."""
    rec = pd.read_csv(REPORTS_DIR / "reconciliation_report.csv")
    assert len(rec) >= 5
    assert (rec["Status"] == "PASS").all()
    assert (rec["Variance_vs_Clean_Pct"] <= 0.1).all()
