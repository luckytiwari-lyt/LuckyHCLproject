"""Interactive 4-Tab Sales Performance Dashboard (Streamlit + Plotly)."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
CLEAN_DIR = ROOT / "data" / "clean"
REPORTS_DIR = ROOT / "reports"

st.set_page_config(
    page_title="Sales Performance Dashboard | HCL Career Shaper",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_mart() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    geo = pd.read_csv(CLEAN_DIR / "dim_geography.csv")
    dt = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dq = pd.read_csv(CLEAN_DIR / "data_quality_log.csv")
    rec = pd.read_csv(REPORTS_DIR / "reconciliation_report.csv")
    mart = (
        fact.merge(prod, on="Product_Key", how="left")
        .merge(geo, on="Geo_Key", how="left")
        .merge(dt[["Date_Key", "Year", "Quarter", "Year_Month"]], on="Date_Key", how="left")
    )
    return mart, dq, rec


def fmt_inr(val: float) -> str:
    if abs(val) >= 1e7:
        return f"₹{val / 1e7:.2f} Cr"
    if abs(val) >= 1e5:
        return f"₹{val / 1e5:.2f} L"
    return f"₹{val:,.0f}"


mart, dq_log, rec_df = load_mart()

st.sidebar.markdown("## 📊 Sales Analytics")
st.sidebar.caption("Retail & E-Commerce | Lucky Tiwari")
st.sidebar.markdown("---")

years = sorted(mart["Year"].unique().tolist())
regions = sorted(mart["Region"].unique().tolist())
categories = sorted(mart["Product_Category"].unique().tolist())
segments = sorted(mart["Customer_Segment"].unique().tolist())

sel_years = st.sidebar.multiselect("Year", years, default=years)
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
sel_categories = st.sidebar.multiselect("Product Category", categories, default=categories)
sel_segments = st.sidebar.multiselect("Customer Segment", segments, default=segments)

filtered = mart[
    mart["Year"].isin(sel_years or years)
    & mart["Region"].isin(sel_regions or regions)
    & mart["Product_Category"].isin(sel_categories or categories)
    & mart["Customer_Segment"].isin(sel_segments or segments)
]

st.title("Sales Performance Dashboard")
st.caption("End-to-end Python, Oracle/SQLite Star Schema & BI Analytics | HCL Career Shaper Portfolio")

# 6 KPI Cards (>= 5 required)
k1, k2, k3, k4, k5, k6 = st.columns(6)
total_sales = filtered["Sales"].sum()
total_profit = filtered["Profit"].sum()
margin_pct = (total_profit / total_sales * 100) if total_sales else 0.0
orders = filtered["Transaction_ID"].nunique()
aov = total_sales / orders if orders else 0.0
ret_rate = filtered["Is_Returned"].mean() * 100 if len(filtered) else 0.0

k1.metric("Total Gross Sales", fmt_inr(total_sales), f"{orders:,} orders")
k2.metric("Total Profit", fmt_inr(total_profit), f"{margin_pct:.2f}% margin")
k3.metric("Avg Order Value", f"₹{aov:,.0f}", f"{int(filtered['Quantity'].sum()):,} units")
k4.metric("Active Customers", f"{filtered['Customer_ID'].nunique():,}")
k5.metric("Return Rate", f"{ret_rate:.2f}%", f"{int(filtered['Is_Returned'].sum()):,} returns")
k6.metric("Avg Rating", f"{filtered['Customer_Rating'].mean():.2f} / 5")

tab1, tab2, tab3, tab4 = st.tabs(
    ["Executive Overview", "Regional & Category Drill-Down", "Order Explorer", "Data Quality & Reconciliation"]
)

with tab1:
    c1, c2 = st.columns([1.25, 1])
    monthly = (
        filtered.groupby("Year_Month", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Transaction_ID", "nunique"))
        .sort_values("Year_Month")
    )
    fig_m = go.Figure()
    fig_m.add_bar(x=monthly["Year_Month"], y=monthly["Sales"], name="Sales (₹)", marker_color="#1E6BB8")
    fig_m.add_scatter(x=monthly["Year_Month"], y=monthly["Profit"], name="Profit (₹)", mode="lines+markers", line={"color": "#0D9488", "width": 2.5})
    fig_m.update_layout(title="Monthly Sales & Profit Trend", height=390, margin={"t": 45, "b": 30})
    c1.plotly_chart(fig_m, use_container_width=True)

    top10 = (
        filtered.groupby(["Product_Name", "Product_Category"], as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Units=("Quantity", "sum"))
        .sort_values(["Sales", "Product_Name"], ascending=[False, True])
        .head(10)
        .iloc[::-1]
    )
    fig_p = px.bar(
        top10,
        x="Sales",
        y="Product_Name",
        color="Product_Category",
        orientation="h",
        title="Top 10 Products by Revenue",
        height=390,
    )
    c2.plotly_chart(fig_p, use_container_width=True)

with tab2:
    c1, c2 = st.columns(2)
    reg = filtered.groupby("Region", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    fig_r = px.bar(reg, x="Region", y=["Sales", "Profit"], barmode="group", title="Regional Sales vs. Profit")
    c1.plotly_chart(fig_r, use_container_width=True)

    st_df = (
        filtered.groupby(["Region", "State"], as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("Sales", ascending=False)
    )
    fig_s = px.bar(st_df.head(10), x="Sales", y="State", color="Region", orientation="h", title="Top 10 States Drill-Down")
    c2.plotly_chart(fig_s, use_container_width=True)

    c3, c4 = st.columns(2)
    cat = filtered.groupby("Product_Category", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    cat["Margin %"] = (cat["Profit"] / cat["Sales"] * 100).round(2)
    fig_cat = px.bar(cat, x="Product_Category", y="Sales", text="Margin %", title="Category Revenue & Margin %")
    c3.plotly_chart(fig_cat, use_container_width=True)

    seg = filtered.groupby("Customer_Segment", as_index=False).agg(Sales=("Sales", "sum"))
    fig_seg = px.pie(seg, names="Customer_Segment", values="Sales", hole=0.48, title="Revenue Share by Segment")
    c4.plotly_chart(fig_seg, use_container_width=True)

with tab3:
    search = st.text_input("Search by Transaction ID, Product, or City")
    view_df = filtered[
        [
            "Transaction_ID", "Order_Date", "Region", "State", "City",
            "Customer_Segment", "Product_Category", "Product_Name",
            "Quantity", "Sales", "Profit", "Payment_Method", "Returned",
        ]
    ].sort_values("Order_Date", ascending=False)
    if search:
        m = (
            view_df["Transaction_ID"].str.contains(search, case=False, na=False)
            | view_df["Product_Name"].str.contains(search, case=False, na=False)
            | view_df["City"].str.contains(search, case=False, na=False)
        )
        view_df = view_df[m]
    st.dataframe(view_df.head(500), use_container_width=True, height=430)
    st.download_button("Export Filtered Orders CSV", view_df.to_csv(index=False), "filtered_sales.csv", "text/csv")

with tab4:
    st.subheader("Cross-Engine Reconciliation (CSV vs. Python vs. SQL)")
    st.dataframe(rec_df, use_container_width=True)
    st.subheader("Sequential Data-Quality Audit Log")
    st.dataframe(dq_log, use_container_width=True)
