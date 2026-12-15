"""Build SQLite 3 Star Schema warehouse (mirroring Oracle DDL), load CSVs, and run Q1-Q7.

Outputs:
    reports/sales_analytics.db
    reports/sql_q1_executive_kpis.csv
    reports/sql_q2_monthly_trend.csv
    reports/sql_q3_top10_products.csv
    reports/sql_q4_regional_performance.csv
    reports/sql_q5_category_performance.csv
    reports/sql_q6_segment_payment_mix.csv
    reports/sql_q7_returns_delivery_sla.csv
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
SQL_DIR = PROJECT_ROOT / "sql"
REPORTS_DIR = PROJECT_ROOT / "reports"
DB_PATH = REPORTS_DIR / "sales_analytics.db"

QUERY_FILENAMES = {
    "Q1": "sql_q1_executive_kpis.csv",
    "Q2": "sql_q2_monthly_trend.csv",
    "Q3": "sql_q3_top10_products.csv",
    "Q4": "sql_q4_regional_performance.csv",
    "Q5": "sql_q5_category_performance.csv",
    "Q6": "sql_q6_segment_payment_mix.csv",
    "Q7": "sql_q7_returns_delivery_sla.csv",
}

SQLITE_VIEWS_SQL = """
CREATE VIEW IF NOT EXISTS vw_sales_star_mart AS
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
"""


def parse_named_queries(sql_text: str) -> dict[str, str]:
    """Extract query blocks marked with -- [QUERY: Qn]."""
    pattern = re.compile(
        r"--\s*\[QUERY:\s*(Q\d+)\]\s*\n(.*?)(?=--\s*\[QUERY:\s*Q\d+\]|\Z)",
        re.DOTALL,
    )
    return {m.group(1).strip(): m.group(2).strip() for m in pattern.finditer(sql_text)}


def load_table(conn: sqlite3.Connection, csv_name: str, table_name: str) -> int:
    """Load CSV into SQLite table with lowercase columns matching schema."""
    df = pd.read_csv(CLEAN_DIR / csv_name)
    df.columns = [c.lower() for c in df.columns]
    df.to_sql(table_name, conn, if_exists="append", index=False)
    return len(df)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    schema_sql = (SQL_DIR / "sqlite_schema.sql").read_text(encoding="utf-8")
    queries_sql = (SQL_DIR / "sqlite_queries.sql").read_text(encoding="utf-8")
    queries = parse_named_queries(queries_sql)

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(schema_sql)
        load_order = [
            ("dim_customer.csv", "dim_customer"),
            ("dim_product.csv", "dim_product"),
            ("dim_geography.csv", "dim_geography"),
            ("dim_date.csv", "dim_date"),
            ("fact_sales.csv", "fact_sales"),
        ]
        for csv_name, tbl in load_order:
            cnt = load_table(conn, csv_name, tbl)
            print(f"Loaded {tbl}: {cnt:,} rows")

        conn.executescript(SQLITE_VIEWS_SQL)

        for q_id, sql in queries.items():
            out_file = REPORTS_DIR / QUERY_FILENAMES[q_id]
            res_df = pd.read_sql_query(sql, conn)
            res_df.to_csv(out_file, index=False)
            print(f"Executed {q_id} -> {out_file.name} ({len(res_df)} rows)")


if __name__ == "__main__":
    main()
