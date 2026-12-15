# Data Dictionary — Sales Performance Star Schema

## 1. `fact_sales` (7,000 rows, 22 columns)
| Column | Type | Description |
|---|---|---|
| Transaction_ID | VARCHAR2(20) PK | Unique order transaction identifier |
| Customer_ID | VARCHAR2(20) FK | Reference to `dim_customer` |
| Product_Key | NUMBER(10) FK | Surrogate key to `dim_product` |
| Geo_Key | NUMBER(10) FK | Surrogate key to `dim_geography` |
| Date_Key | NUMBER(8) FK | YYYYMMDD key to `dim_date` |
| Order_Date | DATE | Standardized ISO order date (`YYYY-MM-DD`) |
| Delivery_Date | DATE | Standardized ISO delivery date (nullable) |
| Delivery_Days | NUMBER(5) | Calendar days from order to delivery |
| Customer_Segment | VARCHAR2(30) | `Consumer`, `Corporate`, or `Home Office` |
| Payment_Method | VARCHAR2(30) | `UPI`, `Credit Card`, `Debit Card`, `Net Banking`, `Cash on Delivery` |
| Delivery_Mode | VARCHAR2(30) | `Standard`, `Express`, `Same-Day` |
| Quantity | NUMBER(6) | Units ordered (> 0) |
| Unit_Price | NUMBER(12,2) | Unit selling price in INR (> 0) |
| Discount | NUMBER(5,2) | Discount fraction between 0.00 and 1.00 |
| Sales | NUMBER(14,2) | Gross transaction revenue in INR |
| Cost | NUMBER(14,2) | Transaction cost in INR |
| Profit | NUMBER(14,2) | `Sales - Cost` in INR |
| Profit_Margin_Pct | NUMBER(6,2) | `(Profit / Sales) * 100` |
| Customer_Rating | NUMBER(3,1) | Customer rating from 1.0 to 5.0 |
| Satisfaction_Level | VARCHAR2(20) | `High`, `Medium`, `Low`, or `Unknown` |
| Returned | VARCHAR2(5) | `Yes` or `No` |
| Is_Returned | NUMBER(1) | Binary flag (`1` = Returned, `0` = Retained) |

## 2. Dimension Tables
- `dim_customer` (1,576 rows): Canonical customer attributes (`Customer_ID`, `Gender`, `Age`, `Income`, `Primary_Segment`, `Primary_Region`, `Primary_State`, `Primary_City`, `First_Order_Date`, `Last_Order_Date`).
- `dim_product` (25 rows): Product hierarchy (`Product_Key`, `Product_Name`, `Product_Category`).
- `dim_geography` (48 rows): Geographic hierarchy (`Geo_Key`, `City`, `State`, `Region`).
- `dim_date` (731 rows): Continuous calendar (`Date_Key`, `Full_Date`, `Year`, `Quarter`, `Year_Quarter`, `Month_Num`, `Month_Name`, `Year_Month`, `Day_Of_Week`, `Is_Weekend`).
