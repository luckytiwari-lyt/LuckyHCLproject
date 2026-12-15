"""Clean raw retail customer sales CSV and export a validated Star Schema.

Reads:
    data/raw/retail_customer_sales_dataset.csv

Outputs:
    data/clean/dim_customer.csv
    data/clean/dim_product.csv
    data/clean/dim_geography.csv
    data/clean/dim_date.csv
    data/clean/fact_sales.csv
    data/clean/data_quality_log.csv
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

REGION_MAP = {
    "north": "North",
    "nort": "North",
    "south": "South",
    "sth": "South",
    "east": "East",
    "west": "West",
}

GENDER_MAP = {
    "male": "Male",
    "m": "Male",
    "female": "Female",
    "f": "Female",
}


def parse_mixed_date(series: pd.Series) -> pd.Series:
    """Parse YYYY-MM-DD, DD-Mon-YYYY, DD/MM/YYYY, and MM-DD-YYYY into datetime64."""
    s = series.astype("string").str.strip()
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    formats = ("%Y-%m-%d", "%d-%b-%Y", "%d/%m/%Y", "%m-%d-%Y")
    for fmt in formats:
        mask = parsed.isna() & s.notna() & (s != "")
        if not mask.any():
            break
        parsed.loc[mask] = pd.to_datetime(s.loc[mask], format=fmt, errors="coerce")
    return parsed


def clean_retail_dataframe(
    raw_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean raw retail sales DataFrame and return (clean_df, quality_log_df)."""
    df = raw_df.copy()
    dq_records: list[dict[str, object]] = []

    def log_stage(stage: str, rule: str, affected: int, notes: str = "") -> None:
        dq_records.append(
            {
                "Stage": stage,
                "Rule_Applied": rule,
                "Rows_Affected": int(affected),
                "Notes": notes,
            }
        )

    initial_rows = len(df)
    log_stage("01_Raw_Ingestion", "Loaded raw retail CSV rows", initial_rows, "24 source columns")

    # 1. Exact duplicate rows before normalization
    exact_dups = int(df.duplicated(keep="first").sum())
    df = df.drop_duplicates(keep="first").reset_index(drop=True)
    log_stage(
        "02_Exact_Duplicates",
        "Drop identical rows across all 24 columns (keep='first')",
        exact_dups,
        f"Remaining rows: {len(df)}",
    )

    # 2. Trim strings & standardize Region and Gender
    str_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in str_cols:
        df[col] = df[col].astype("string").str.strip()

    raw_region_variants = int((~df["Region"].isin(["North", "South", "East", "West"])).sum())
    df["Region"] = df["Region"].str.lower().map(REGION_MAP)
    log_stage(
        "03_Region_Standardization",
        "Map casing/typo variants (north, NORTH, Nort, Sth, west, east) to 4 canonical Regions",
        raw_region_variants,
        "Standardized to North, South, East, West",
    )

    raw_gender_variants = int((~df["Gender"].isin(["Male", "Female"])).sum())
    df["Gender"] = df["Gender"].str.lower().map(GENDER_MAP)
    log_stage(
        "04_Gender_Standardization",
        "Map M/F/lowercase/uppercase variants to Male/Female",
        raw_gender_variants,
        "Standardized to Male, Female",
    )

    # 3. Parse mixed date formats
    raw_non_iso_order = int((~df["Order_Date"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)).sum())
    df["Order_Date_Parsed"] = parse_mixed_date(df["Order_Date"])
    bad_order_dates = int(df["Order_Date_Parsed"].isna().sum())
    df = df[df["Order_Date_Parsed"].notna()].copy()
    log_stage(
        "05_Order_Date_Normalization",
        "Parse YYYY-MM-DD, DD-Mon-YYYY, DD/MM/YYYY, MM-DD-YYYY to ISO date; drop unparseable",
        raw_non_iso_order,
        f"Unparseable dropped: {bad_order_dates}",
    )

    raw_non_iso_deliv = int(
        (df["Delivery_Date"].notna() & ~df["Delivery_Date"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)).sum()
    )
    df["Delivery_Date_Parsed"] = parse_mixed_date(df["Delivery_Date"])
    null_deliv = int(df["Delivery_Date_Parsed"].isna().sum())
    log_stage(
        "06_Delivery_Date_Normalization",
        "Parse mixed Delivery_Date formats; preserve NULLs as missing delivery SLA",
        raw_non_iso_deliv + null_deliv,
        f"Non-ISO normalized: {raw_non_iso_deliv}; Missing Delivery_Date: {null_deliv}",
    )

    # 4. Post-normalization duplicate Transaction_IDs (differed only by formatting/casing)
    norm_dups = int(df.duplicated(subset=["Transaction_ID"], keep="first").sum())
    df = df.drop_duplicates(subset=["Transaction_ID"], keep="first").reset_index(drop=True)
    log_stage(
        "07_Normalized_ID_Duplicates",
        "Drop remaining duplicate Transaction_IDs revealed after Region/Gender/Date normalization",
        norm_dups,
        f"Unique valid transactions retained: {len(df)}",
    )

    # 5. Numeric coercion & invalid/negative amount checks
    num_cols = ["Age", "Income", "Quantity", "Unit_Price", "Discount", "Sales", "Cost", "Profit", "Customer_Rating"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    invalid_amounts_mask = (
        df["Quantity"].isna()
        | (df["Quantity"] <= 0)
        | df["Unit_Price"].isna()
        | (df["Unit_Price"] <= 0)
        | df["Sales"].isna()
        | (df["Sales"] <= 0)
        | df["Cost"].isna()
        | (df["Cost"] < 0)
    )
    invalid_amount_rows = int(invalid_amounts_mask.sum())
    df = df[~invalid_amounts_mask].copy()
    log_stage(
        "08_Negative_Zero_Amounts",
        "Drop rows with NULL/non-positive Quantity, Unit_Price, Sales, or negative Cost",
        invalid_amount_rows,
        "Ensures clean revenue & unit metrics",
    )

    # 6. Repair missing or out-of-range Discount (<0 or >1) using implied discount from Sales/(Qty*Price)
    bad_disc_mask = df["Discount"].isna() | (df["Discount"] < 0) | (df["Discount"] > 1)
    bad_disc_count = int(bad_disc_mask.sum())
    if bad_disc_count > 0:
        implied_disc = (1.0 - (df.loc[bad_disc_mask, "Sales"] / (df.loc[bad_disc_mask, "Quantity"] * df.loc[bad_disc_mask, "Unit_Price"]))).round(2)
        valid_implied = implied_disc.between(0.0, 0.99)
        df.loc[bad_disc_mask, "Discount"] = np.where(valid_implied, implied_disc, 0.0)
    log_stage(
        "09_Discount_Imputation_Repair",
        "Repair NULL or out-of-bounds (<0 or >1) Discount using 1 - Sales/(Quantity*Unit_Price)",
        bad_disc_count,
        "Preserves 100% Sales parity while fixing corrupted Discount values",
    )

    # 7. Clean Age outliers (<15 or >100) and impute missing Customer attributes
    bad_age_mask = df["Age"].notna() & ((df["Age"] < 15) | (df["Age"] > 100))
    bad_age_count = int(bad_age_mask.sum())
    df.loc[bad_age_mask, "Age"] = np.nan
    null_age_count = int(df["Age"].isna().sum())
    df["Age"] = df["Age"].fillna(df["Age"].median()).round(0).astype(int)
    log_stage(
        "10_Age_Outlier_Imputation",
        "Nullify out-of-range Age (<15 or >100) and impute missing Age with median",
        null_age_count,
        f"Outliers fixed: {bad_age_count}; total imputed: {null_age_count}",
    )

    null_income_count = int(df["Income"].isna().sum())
    df["Income"] = df["Income"].fillna(df["Income"].median()).round(2)
    log_stage(
        "11_Income_Imputation",
        "Impute missing Income with median customer income",
        null_income_count,
        f"Median imputed: {df['Income'].median():,.2f}",
    )

    null_rating_count = int(df["Customer_Rating"].isna().sum())
    df["Customer_Rating"] = df["Customer_Rating"].fillna(df["Customer_Rating"].median()).round(1)
    null_sat_count = int(df["Satisfaction_Level"].isna().sum())
    df["Satisfaction_Level"] = df["Satisfaction_Level"].fillna("Unknown")
    log_stage(
        "12_Feedback_Imputation",
        "Impute missing Customer_Rating with median and Satisfaction_Level with 'Unknown'",
        null_rating_count + null_sat_count,
        f"Ratings imputed: {null_rating_count}; Satisfaction imputed: {null_sat_count}",
    )

    # 8. Delivery SLA & Profit Margin enrichment
    deliv_days = (df["Delivery_Date_Parsed"] - df["Order_Date_Parsed"]).dt.days
    invalid_deliv_sla = int((deliv_days < 0).sum())
    df["Delivery_Days"] = deliv_days.where(deliv_days >= 0, np.nan)
    df["Delivery_Date_ISO"] = df["Delivery_Date_Parsed"].dt.strftime("%Y-%m-%d").fillna("")
    df["Order_Date_ISO"] = df["Order_Date_Parsed"].dt.strftime("%Y-%m-%d")
    df["Date_Key"] = df["Order_Date_Parsed"].dt.strftime("%Y%m%d").astype(int)
    df["Profit_Margin_Pct"] = ((df["Profit"] / df["Sales"]) * 100.0).round(2)
    df["Is_Returned"] = np.where(df["Returned"].str.lower() == "yes", 1, 0)
    log_stage(
        "13_Delivery_SLA_Check",
        "Compute Delivery_Days and set negative delivery intervals (<0) to NULL",
        invalid_deliv_sla,
        f"Valid clean rows ready for Star Schema: {len(df)}",
    )

    return df, pd.DataFrame(dq_records)


def build_star_schema(clean_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split cleansed transactional DataFrame into Star Schema tables."""
    # dim_product (25 products -> 5 categories)
    dim_product = (
        clean_df[["Product", "Product_Category"]]
        .drop_duplicates()
        .sort_values(["Product_Category", "Product"])
        .reset_index(drop=True)
    )
    dim_product.insert(0, "Product_Key", range(1, len(dim_product) + 1))
    dim_product = dim_product.rename(columns={"Product": "Product_Name"})

    # dim_geography (48 cities -> 16 states -> 4 regions)
    dim_geography = (
        clean_df[["City", "State", "Region"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "Geo_Key", range(1, len(dim_geography) + 1))

    # dim_customer (canonical profile per Customer_ID using mode/latest attributes)
    cust_sorted = clean_df.sort_values(["Customer_ID", "Order_Date_ISO", "Transaction_ID"])
    dim_customer = (
        cust_sorted.groupby("Customer_ID", as_index=False)
        .agg(
            Gender=("Gender", lambda s: s.mode().iloc[0]),
            Age=("Age", "median"),
            Income=("Income", "median"),
            Primary_Segment=("Customer_Segment", lambda s: s.mode().iloc[0]),
            Primary_Region=("Region", lambda s: s.mode().iloc[0]),
            Primary_State=("State", lambda s: s.mode().iloc[0]),
            Primary_City=("City", lambda s: s.mode().iloc[0]),
            First_Order_Date=("Order_Date_ISO", "min"),
            Last_Order_Date=("Order_Date_ISO", "max"),
        )
        .sort_values("Customer_ID")
        .reset_index(drop=True)
    )
    dim_customer["Age"] = dim_customer["Age"].round(0).astype(int)
    dim_customer["Income"] = dim_customer["Income"].round(2)

    # dim_date (full continuous calendar covering min..max Order_Date)
    min_dt = clean_df["Order_Date_Parsed"].min()
    max_dt = clean_df["Order_Date_Parsed"].max()
    all_dates = pd.date_range(min_dt, max_dt, freq="D")
    dim_date = pd.DataFrame(
        {
            "Date_Key": all_dates.strftime("%Y%m%d").astype(int),
            "Full_Date": all_dates.strftime("%Y-%m-%d"),
            "Year": all_dates.year,
            "Quarter": "Q" + all_dates.quarter.astype(str),
            "Year_Quarter": all_dates.year.astype(str) + "-Q" + all_dates.quarter.astype(str),
            "Month_Num": all_dates.month,
            "Month_Name": all_dates.strftime("%b"),
            "Year_Month": all_dates.strftime("%Y-%m"),
            "Day_Of_Week": all_dates.strftime("%A"),
            "Is_Weekend": np.where(all_dates.dayofweek >= 5, 1, 0),
        }
    )

    # fact_sales (lookup foreign keys cleanly)
    fact = clean_df.merge(
        dim_product,
        left_on=["Product", "Product_Category"],
        right_on=["Product_Name", "Product_Category"],
        how="left",
    ).merge(
        dim_geography,
        on=["City", "State", "Region"],
        how="left",
    )

    fact_sales = fact[
        [
            "Transaction_ID",
            "Customer_ID",
            "Product_Key",
            "Geo_Key",
            "Date_Key",
            "Order_Date_ISO",
            "Delivery_Date_ISO",
            "Delivery_Days",
            "Customer_Segment",
            "Payment_Method",
            "Delivery_Mode",
            "Quantity",
            "Unit_Price",
            "Discount",
            "Sales",
            "Cost",
            "Profit",
            "Profit_Margin_Pct",
            "Customer_Rating",
            "Satisfaction_Level",
            "Returned",
            "Is_Returned",
        ]
    ].rename(
        columns={
            "Order_Date_ISO": "Order_Date",
            "Delivery_Date_ISO": "Delivery_Date",
        }
    )

    return {
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "dim_geography": dim_geography,
        "dim_date": dim_date,
        "fact_sales": fact_sales,
    }


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = pd.read_csv(RAW_FILE)
    clean_df, dq_df = clean_retail_dataframe(raw_df)
    tables = build_star_schema(clean_df)

    for name, table_df in tables.items():
        table_df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)

    dq_df.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    print(f"Cleaned {len(raw_df):,} raw rows -> {len(tables['fact_sales']):,} fact_sales rows")
    print(f"Total Sales: {tables['fact_sales']['Sales'].sum():,.2f}")
    print(f"Total Profit: {tables['fact_sales']['Profit'].sum():,.2f}")
    print(
        "Dimensions:",
        f"dim_customer={len(tables['dim_customer']):,},",
        f"dim_product={len(tables['dim_product']):,},",
        f"dim_geography={len(tables['dim_geography']):,},",
        f"dim_date={len(tables['dim_date']):,}",
    )


if __name__ == "__main__":
    main()
