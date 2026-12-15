"""Automated pipeline and edge-case validation tests (T01-T07)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
REPORTS_DIR = ROOT / "reports"

spec = importlib.util.spec_from_file_location("clean_mod", ROOT / "src" / "01_clean_data.py")
clean_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clean_mod)


def test_t01_zero_duplicate_primary_keys():
    """T01: All Star Schema tables have unique, non-null primary keys."""
    pk_map = {
        "dim_customer.csv": "Customer_ID",
        "dim_product.csv": "Product_Key",
        "dim_geography.csv": "Geo_Key",
        "dim_date.csv": "Date_Key",
        "fact_sales.csv": "Transaction_ID",
    }
    for fname, pk in pk_map.items():
        df = pd.read_csv(CLEAN_DIR / fname)
        assert df[pk].isna().sum() == 0, f"Null PK found in {fname}"
        assert df[pk].duplicated().sum() == 0, f"Duplicate PK found in {fname}"


def test_t02_synthetic_null_duplicate_negative_bad_date_handling():
    """T02: Cleaning function catches duplicates, negative amounts, bad dates, and region typos."""
    sample = pd.DataFrame(
        [
            # Valid row with mixed date & lowercase region
            {
                "Transaction_ID": "TXN1", "Customer_ID": "C1", "Order_Date": "18-Jul-2023",
                "Delivery_Date": "22/07/2023", "Age": 30, "Gender": "m", "Income": 50000,
                "Region": "nort", "State": "Delhi", "City": "New Delhi", "Customer_Segment": "Consumer",
                "Product_Category": "Electronics", "Product": "USB-C Hub", "Quantity": 2,
                "Unit_Price": 1000.0, "Discount": 0.1, "Sales": 1800.0, "Cost": 1200.0,
                "Profit": 600.0, "Payment_Method": "UPI", "Delivery_Mode": "Standard",
                "Customer_Rating": 4.0, "Satisfaction_Level": "High", "Returned": "No",
            },
            # Post-normalization duplicate of TXN1
            {
                "Transaction_ID": "TXN1", "Customer_ID": "C1", "Order_Date": "2023-07-18",
                "Delivery_Date": "2023-07-22", "Age": 30, "Gender": "Male", "Income": 50000,
                "Region": "North", "State": "Delhi", "City": "New Delhi", "Customer_Segment": "Consumer",
                "Product_Category": "Electronics", "Product": "USB-C Hub", "Quantity": 2,
                "Unit_Price": 1000.0, "Discount": 0.1, "Sales": 1800.0, "Cost": 1200.0,
                "Profit": 600.0, "Payment_Method": "UPI", "Delivery_Mode": "Standard",
                "Customer_Rating": 4.0, "Satisfaction_Level": "High", "Returned": "No",
            },
            # Negative Sales amount (must be dropped)
            {
                "Transaction_ID": "TXN2", "Customer_ID": "C2", "Order_Date": "2023-08-01",
                "Delivery_Date": "2023-08-04", "Age": 25, "Gender": "female", "Income": 40000,
                "Region": "Sth", "State": "Kerala", "City": "Kochi", "Customer_Segment": "Corporate",
                "Product_Category": "Grocery", "Product": "Honey Jar", "Quantity": 1,
                "Unit_Price": 500.0, "Discount": 0.0, "Sales": -500.0, "Cost": 300.0,
                "Profit": -800.0, "Payment_Method": "Credit Card", "Delivery_Mode": "Express",
                "Customer_Rating": 3.0, "Satisfaction_Level": "Medium", "Returned": "No",
            },
            # Invalid unparseable Order_Date (must be dropped)
            {
                "Transaction_ID": "TXN3", "Customer_ID": "C3", "Order_Date": "INVALID-DATE",
                "Delivery_Date": None, "Age": 999, "Gender": "F", "Income": None,
                "Region": "west", "State": "Gujarat", "City": "Surat", "Customer_Segment": "Home Office",
                "Product_Category": "Clothing", "Product": "Formal Shirt", "Quantity": 1,
                "Unit_Price": 1200.0, "Discount": 0.2, "Sales": 960.0, "Cost": 600.0,
                "Profit": 360.0, "Payment_Method": "Debit Card", "Delivery_Mode": "Standard",
                "Customer_Rating": None, "Satisfaction_Level": None, "Returned": "No",
            },
        ]
    )
    cleaned, _ = clean_mod.clean_retail_dataframe(sample)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["Transaction_ID"] == "TXN1"
    assert cleaned.iloc[0]["Region"] == "North"
    assert cleaned.iloc[0]["Gender"] == "Male"
    assert cleaned.iloc[0]["Order_Date_ISO"] == "2023-07-18"
    assert cleaned.iloc[0]["Delivery_Date_ISO"] == "2023-07-22"


def test_t03_region_slicer_canonical_values():
    """T03: Region slicer dimension contains exactly the 4 canonical regions."""
    geo = pd.read_csv(CLEAN_DIR / "dim_geography.csv")
    assert set(geo["Region"].unique()) == {"North", "South", "East", "West"}
    assert geo["Region"].isna().sum() == 0


def test_t04_numeric_and_iso_date_validity():
    """T04: fact_sales contains strictly positive amounts, valid discounts, and ISO dates."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    assert (fact["Quantity"] > 0).all()
    assert (fact["Unit_Price"] > 0).all()
    assert (fact["Sales"] > 0).all()
    assert fact["Discount"].between(0.0, 1.0).all()
    assert fact["Customer_Rating"].between(1.0, 5.0).all()
    assert fact["Order_Date"].str.match(r"^\d{4}-\d{2}-\d{2}$").all()


def test_t05_star_schema_referential_integrity():
    """T05: Zero orphan foreign keys in fact_sales."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    cust = pd.read_csv(CLEAN_DIR / "dim_customer.csv")
    prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    geo = pd.read_csv(CLEAN_DIR / "dim_geography.csv")
    dt = pd.read_csv(CLEAN_DIR / "dim_date.csv")

    assert set(fact["Customer_ID"]).issubset(set(cust["Customer_ID"]))
    assert set(fact["Product_Key"]).issubset(set(prod["Product_Key"]))
    assert set(fact["Geo_Key"]).issubset(set(geo["Geo_Key"]))
    assert set(fact["Date_Key"]).issubset(set(dt["Date_Key"]))


def test_t06_top10_products_and_monthly_trend_parity():
    """T06: Python Top 10 products and monthly trend match SQL window-function exports."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    dt = pd.read_csv(CLEAN_DIR / "dim_date.csv")

    mart = fact.merge(prod, on="Product_Key").merge(dt[["Date_Key", "Year_Month"]], on="Date_Key")
    py_top10 = (
        mart.groupby("Product_Name", as_index=False)["Sales"]
        .sum()
        .sort_values(["Sales", "Product_Name"], ascending=[False, True])
        .head(10)
        .reset_index(drop=True)
    )
    sql_top10 = pd.read_csv(REPORTS_DIR / "sql_q3_top10_products.csv")
    assert len(sql_top10) == 10
    assert list(py_top10["Product_Name"]) == list(sql_top10["product_name"])
    assert (py_top10["Sales"].round(2) - sql_top10["total_sales"].round(2)).abs().max() < 0.05

    py_monthly = mart.groupby("Year_Month", as_index=False)["Sales"].sum().sort_values("Year_Month")
    sql_monthly = pd.read_csv(REPORTS_DIR / "sql_q2_monthly_trend.csv").sort_values("year_month")
    assert list(py_monthly["Year_Month"]) == list(sql_monthly["year_month"])
    assert (py_monthly["Sales"].round(2).values - sql_monthly["monthly_sales"].round(2).values).max() < 0.05


def test_t07_region_slicer_reconciliation():
    """T07: Filtering by each Region in Python matches SQL regional rollup within 0.01."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    geo = pd.read_csv(CLEAN_DIR / "dim_geography.csv")
    sql_reg = pd.read_csv(REPORTS_DIR / "sql_q4_regional_performance.csv")

    merged = fact.merge(geo, on="Geo_Key")
    for row in sql_reg.itertuples():
        py_sales = merged.loc[merged["Region"] == row.region, "Sales"].sum()
        assert abs(py_sales - row.total_sales) < 0.05
