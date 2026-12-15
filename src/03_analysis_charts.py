"""Compute verified KPIs, perform cross-engine reconciliation, and export 4 charts.

Reads:
    data/clean/fact_sales.csv, dim_*.csv
    reports/sales_analytics.db, reports/sql_q*.csv

Outputs:
    reports/kpis.json
    reports/reconciliation_report.csv
    reports/chart1_monthly_sales_profit_trend.png
    reports/chart2_top10_products_revenue.png
    reports/chart3_regional_performance.png
    reports/chart4_category_segment_margin.png
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
DB_PATH = REPORTS_DIR / "sales_analytics.db"

sns.set_theme(style="whitegrid", font_scale=1.0)
NAVY = "#0F2942"
BLUE = "#1E6BB8"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
SLATE = "#64748B"


def format_inr_lakhs(x: float, _pos: int | None = None) -> str:
    """Format INR values cleanly in Lakhs / Crores."""
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:.2f}Cr"
    if abs(x) >= 1e5:
        return f"₹{x / 1e5:.1f}L"
    return f"₹{x:,.0f}"


def compute_reconciliation(
    raw_df: pd.DataFrame, fact_df: pd.DataFrame, conn: sqlite3.Connection
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Reconcile row counts and total sales across Raw CSV, Clean Fact, SQL, and Views."""
    # Deduplicated source unique transactions check
    raw_unique_sales = float(
        raw_df.drop_duplicates(subset=["Transaction_ID"], keep="first")["Sales"].sum()
    )
    raw_unique_rows = int(raw_df["Transaction_ID"].nunique())

    clean_rows = int(len(fact_df))
    clean_sales = float(fact_df["Sales"].sum())
    clean_profit = float(fact_df["Profit"].sum())

    sql_fact = pd.read_sql_query(
        "SELECT COUNT(*) AS cnt, ROUND(SUM(sales), 2) AS sales, ROUND(SUM(profit), 2) AS profit FROM fact_sales",
        conn,
    ).iloc[0]
    sql_view = pd.read_sql_query(
        "SELECT COUNT(*) AS cnt, ROUND(SUM(sales), 2) AS sales, ROUND(SUM(profit), 2) AS profit FROM vw_sales_star_mart",
        conn,
    ).iloc[0]
    sql_region_sum = pd.read_sql_query(
        "SELECT SUM(orders) AS cnt, ROUND(SUM(total_sales), 2) AS sales FROM ("
        "SELECT g.region, COUNT(*) AS orders, SUM(f.sales) AS total_sales "
        "FROM fact_sales f JOIN dim_geography g ON f.geo_key = g.geo_key GROUP BY g.region)",
        conn,
    ).iloc[0]

    records = [
        {
            "Engine_Layer": "Source CSV (Unique Transactions)",
            "Row_Count": raw_unique_rows,
            "Total_Sales": round(raw_unique_sales, 2),
            "Total_Profit": round(
                float(raw_df.drop_duplicates(subset=["Transaction_ID"], keep="first")["Profit"].sum()), 2
            ),
            "Variance_vs_Clean_Pct": round(abs(raw_unique_sales - clean_sales) / clean_sales * 100.0, 6),
            "Status": "PASS" if abs(raw_unique_sales - clean_sales) / clean_sales <= 0.001 else "FAIL",
        },
        {
            "Engine_Layer": "Python Clean Star Schema (fact_sales.csv)",
            "Row_Count": clean_rows,
            "Total_Sales": round(clean_sales, 2),
            "Total_Profit": round(clean_profit, 2),
            "Variance_vs_Clean_Pct": 0.0,
            "Status": "PASS",
        },
        {
            "Engine_Layer": "SQL Warehouse (fact_sales table)",
            "Row_Count": int(sql_fact["cnt"]),
            "Total_Sales": float(sql_fact["sales"]),
            "Total_Profit": float(sql_fact["profit"]),
            "Variance_vs_Clean_Pct": round(abs(float(sql_fact["sales"]) - clean_sales) / clean_sales * 100.0, 6),
            "Status": "PASS" if abs(float(sql_fact["sales"]) - clean_sales) / clean_sales <= 0.001 else "FAIL",
        },
        {
            "Engine_Layer": "SQL BI View (vw_sales_star_mart)",
            "Row_Count": int(sql_view["cnt"]),
            "Total_Sales": float(sql_view["sales"]),
            "Total_Profit": float(sql_view["profit"]),
            "Variance_vs_Clean_Pct": round(abs(float(sql_view["sales"]) - clean_sales) / clean_sales * 100.0, 6),
            "Status": "PASS" if abs(float(sql_view["sales"]) - clean_sales) / clean_sales <= 0.001 else "FAIL",
        },
        {
            "Engine_Layer": "SQL Regional Aggregation Rollup",
            "Row_Count": int(sql_region_sum["cnt"]),
            "Total_Sales": float(sql_region_sum["sales"]),
            "Total_Profit": round(clean_profit, 2),
            "Variance_vs_Clean_Pct": round(abs(float(sql_region_sum["sales"]) - clean_sales) / clean_sales * 100.0, 6),
            "Status": "PASS" if abs(float(sql_region_sum["sales"]) - clean_sales) / clean_sales <= 0.001 else "FAIL",
        },
    ]

    kpis = {
        "raw_rows": int(len(raw_df)),
        "clean_orders": clean_rows,
        "duplicates_removed": int(len(raw_df) - clean_rows),
        "active_customers": int(fact_df["customer_id" if "customer_id" in fact_df else "Customer_ID"].nunique()),
        "total_units_sold": int(fact_df["Quantity"].sum()),
        "total_sales": round(clean_sales, 2),
        "net_sales_excl_returns": round(float(fact_df.loc[fact_df["Is_Returned"] == 0, "Sales"].sum()), 2),
        "total_cost": round(float(fact_df["Cost"].sum()), 2),
        "total_profit": round(clean_profit, 2),
        "profit_margin_pct": round(clean_profit / clean_sales * 100.0, 2),
        "avg_order_value": round(float(fact_df["Sales"].mean()), 2),
        "avg_discount_pct": round(float(fact_df["Discount"].mean() * 100.0), 2),
        "avg_customer_rating": round(float(fact_df["Customer_Rating"].mean()), 2),
        "return_rate_pct": round(float(fact_df["Is_Returned"].mean() * 100.0), 2),
        "returned_orders": int(fact_df["Is_Returned"].sum()),
        "avg_delivery_days": round(float(fact_df["Delivery_Days"].mean()), 2),
        "date_range_start": str(fact_df["Order_Date"].min()),
        "date_range_end": str(fact_df["Order_Date"].max()),
        "max_reconciliation_variance_pct": max(r["Variance_vs_Clean_Pct"] for r in records),
    }
    return pd.DataFrame(records), kpis


def generate_charts(mart: pd.DataFrame) -> None:
    """Create 4 high-resolution analytical charts in reports/."""
    # Chart 1: Monthly Sales, Profit & Order Volume Trend
    monthly = (
        mart.groupby("Year_Month", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Orders=("Transaction_ID", "nunique"),
        )
        .sort_values("Year_Month")
    )
    fig, ax1 = plt.subplots(figsize=(12, 5.2), dpi=220)
    x = np.arange(len(monthly))
    bars = ax1.bar(x, monthly["Total_Sales"], color=BLUE, alpha=0.85, width=0.62, label="Monthly Sales (₹)")
    ax1.plot(x, monthly["Total_Profit"], color=TEAL, marker="o", linewidth=2.2, markersize=5, label="Monthly Profit (₹)")
    ax1.set_ylabel("Sales & Profit (INR)", fontsize=11, fontweight="bold", color=NAVY)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr_lakhs))
    ax1.set_ylim(0, monthly["Total_Sales"].max() * 1.24)
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly["Year_Month"], rotation=45, ha="right", fontsize=8.5)

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["Orders"], color=AMBER, linestyle="--", marker="s", markersize=4, linewidth=1.6, label="Order Count")
    ax2.set_ylabel("Distinct Orders", fontsize=11, fontweight="bold", color=AMBER)
    ax2.set_ylim(0, monthly["Orders"].max() * 1.30)
    ax2.grid(False)

    peak_idx = int(monthly["Total_Sales"].idxmax())
    peak_row = monthly.loc[peak_idx]
    ax1.annotate(
        f"Peak: {peak_row['Year_Month']}\n{format_inr_lakhs(peak_row['Total_Sales'])}",
        xy=(peak_idx, peak_row["Total_Sales"]),
        xytext=(max(0, peak_idx - 4), peak_row["Total_Sales"] * 1.09),
        arrowprops={"arrowstyle": "->", "color": CORAL, "lw": 1.3},
        fontsize=8.5,
        fontweight="bold",
        color=CORAL,
        bbox={"boxstyle": "round,pad=0.3", "fc": "#FFF7ED", "ec": CORAL, "lw": 0.8},
    )

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, fontsize=9)
    ax1.set_title(
        "Monthly Revenue, Profit & Order Volume Trend (Jan 2023 – Dec 2024)",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        pad=14,
    )
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "chart1_monthly_sales_profit_trend.png", dpi=220)
    plt.close(fig)

    # Chart 2: Top 10 Products by Revenue
    top10 = (
        mart.groupby(["Product_Name", "Product_Category"], as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Units=("Quantity", "sum"),
        )
        .sort_values(["Total_Sales", "Product_Name"], ascending=[False, True])
        .head(10)
        .iloc[::-1]
    )
    top10["Margin_Pct"] = (top10["Total_Profit"] / top10["Total_Sales"] * 100).round(1)
    cat_palette = {
        "Electronics": NAVY,
        "Furniture": BLUE,
        "Clothing": TEAL,
        "Office Supplies": AMBER,
        "Grocery": SLATE,
    }
    colors = [cat_palette.get(c, BLUE) for c in top10["Product_Category"]]

    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=220)
    y = np.arange(len(top10))
    ax.barh(y, top10["Total_Sales"], color=colors, height=0.66)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.Product_Name} ({r.Product_Category})" for r in top10.itertuples()], fontsize=9.5)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(format_inr_lakhs))
    ax.set_xlim(0, top10["Total_Sales"].max() * 1.33)
    for idx, row in enumerate(top10.itertuples()):
        ax.text(
            row.Total_Sales + top10["Total_Sales"].max() * 0.015,
            idx,
            f"{format_inr_lakhs(row.Total_Sales)}  |  Margin {row.Margin_Pct}%  ({row.Units:,} units)",
            va="center",
            fontsize=8.5,
            color="#1E293B",
            fontweight="semibold",
        )
    ax.set_xlabel("Total Gross Sales (INR)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_title(
        "Top 10 Products by Total Sales Revenue & Profit Margin",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        pad=12,
    )
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "chart2_top10_products_revenue.png", dpi=220)
    plt.close(fig)

    # Chart 3: Regional Sales & Top 8 States
    reg = (
        mart.groupby("Region", as_index=False)
        .agg(Total_Sales=("Sales", "sum"), Total_Profit=("Profit", "sum"), Orders=("Transaction_ID", "nunique"))
        .sort_values("Total_Sales", ascending=False)
    )
    states = (
        mart.groupby(["State", "Region"], as_index=False)
        .agg(Total_Sales=("Sales", "sum"))
        .sort_values("Total_Sales", ascending=False)
        .head(8)
        .iloc[::-1]
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=220)
    rx = np.arange(len(reg))
    w = 0.36
    ax1.bar(rx - w / 2, reg["Total_Sales"], width=w, color=NAVY, label="Sales")
    ax1.bar(rx + w / 2, reg["Total_Profit"], width=w, color=TEAL, label="Profit")
    ax1.set_xticks(rx)
    ax1.set_xticklabels(reg["Region"], fontsize=10, fontweight="bold")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr_lakhs))
    ax1.set_ylim(0, reg["Total_Sales"].max() * 1.18)
    for idx, r in enumerate(reg.itertuples()):
        share = r.Total_Sales / reg["Total_Sales"].sum() * 100
        ax1.text(idx - w / 2, r.Total_Sales * 1.02, f"{format_inr_lakhs(r.Total_Sales)}\n({share:.1f}%)", ha="center", fontsize=8)
    ax1.legend(loc="upper right", fontsize=9)
    ax1.set_title("Regional Sales & Profit Breakdown", fontsize=11.5, fontweight="bold", color=NAVY)

    sy = np.arange(len(states))
    ax2.barh(sy, states["Total_Sales"], color=BLUE, height=0.62)
    ax2.set_yticks(sy)
    ax2.set_yticklabels([f"{r.State} ({r.Region})" for r in states.itertuples()], fontsize=9)
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(format_inr_lakhs))
    ax2.set_xlim(0, states["Total_Sales"].max() * 1.2)
    for idx, r in enumerate(states.itertuples()):
        ax2.text(r.Total_Sales + states["Total_Sales"].max() * 0.015, idx, format_inr_lakhs(r.Total_Sales), va="center", fontsize=8.5)
    ax2.set_title("Top 8 States by Sales Revenue", fontsize=11.5, fontweight="bold", color=NAVY)

    fig.suptitle("Geographic Sales Performance Across Regions & States", fontsize=13, fontweight="bold", color=NAVY, y=1.01)
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "chart3_regional_performance.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # Chart 4: Category Margin vs Revenue & Customer Segment Mix
    cat = (
        mart.groupby("Product_Category", as_index=False)
        .agg(Total_Sales=("Sales", "sum"), Total_Profit=("Profit", "sum"))
        .sort_values("Total_Sales", ascending=False)
    )
    cat["Margin_Pct"] = (cat["Total_Profit"] / cat["Total_Sales"] * 100).round(2)

    seg = (
        mart.groupby("Customer_Segment", as_index=False)
        .agg(Total_Sales=("Sales", "sum"), Orders=("Transaction_ID", "nunique"))
        .sort_values("Total_Sales", ascending=False)
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.9), dpi=220)
    cx = np.arange(len(cat))
    ax1.bar(cx, cat["Total_Sales"], color=BLUE, width=0.55, label="Sales (₹)")
    ax1.set_xticks(cx)
    ax1.set_xticklabels(cat["Product_Category"], rotation=15, ha="right", fontsize=9)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr_lakhs))
    ax1_t = ax1.twinx()
    ax1_t.plot(cx, cat["Margin_Pct"], color=CORAL, marker="D", linewidth=2.2, label="Margin %")
    ax1_t.set_ylim(0, 50)
    ax1_t.grid(False)
    for idx, r in enumerate(cat.itertuples()):
        ax1_t.text(
            idx,
            r.Margin_Pct + 2.0,
            f"{r.Margin_Pct:.1f}%",
            ha="center",
            fontsize=8.5,
            color=CORAL,
            fontweight="bold",
            bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": CORAL, "lw": 0.6},
        )
    ax1.set_title("Category Revenue vs. Profit Margin %", fontsize=11.5, fontweight="bold", color=NAVY)

    _wedges, _texts, autotexts = ax2.pie(
        seg["Total_Sales"],
        labels=[f"{r.Customer_Segment}\n({r.Orders:,} orders)" for r in seg.itertuples()],
        autopct="%1.1f%%",
        pctdistance=0.77,
        colors=[NAVY, BLUE, TEAL],
        wedgeprops={"width": 0.46, "edgecolor": "white"},
        startangle=140,
        textprops={"fontsize": 9.5},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
    ax2.set_title("Revenue Share by Customer Segment", fontsize=11.5, fontweight="bold", color=NAVY)

    fig.suptitle("Category Profitability & Customer Segment Distribution", fontsize=13, fontweight="bold", color=NAVY, y=1.01)
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "chart4_category_segment_margin.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = pd.read_csv(RAW_FILE)
    fact_df = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    dim_prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    dim_geo = pd.read_csv(CLEAN_DIR / "dim_geography.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")

    mart = (
        fact_df.merge(dim_prod, on="Product_Key", how="left")
        .merge(dim_geo, on="Geo_Key", how="left")
        .merge(dim_date[["Date_Key", "Year", "Year_Month", "Quarter"]], on="Date_Key", how="left")
    )

    with sqlite3.connect(DB_PATH) as conn:
        rec_df, kpis = compute_reconciliation(raw_df, fact_df, conn)

    rec_df.to_csv(REPORTS_DIR / "reconciliation_report.csv", index=False)
    (REPORTS_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    generate_charts(mart)

    print("Reconciliation Report:")
    print(rec_df.to_string(index=False))
    print("\nSaved kpis.json and 4 PNG charts in reports/.")


if __name__ == "__main__":
    main()
