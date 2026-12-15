# 02 | Star Schema & Entity-Relationship (ER) Diagram

The analytical data warehouse uses a 5-table **Star Schema** separating quantitative sales facts (`fact_sales`, 7,000 rows) from conformed dimensions (`dim_customer`, `dim_product`, `dim_geography`, `dim_date`).

```mermaid
erDiagram
    FACT_SALES {
        varchar2 Transaction_ID PK
        varchar2 Customer_ID FK
        number Product_Key FK
        number Geo_Key FK
        number Date_Key FK
        date Order_Date
        date Delivery_Date
        number Delivery_Days
        varchar2 Customer_Segment
        varchar2 Payment_Method
        varchar2 Delivery_Mode
        number Quantity
        number Unit_Price
        number Discount
        number Sales
        number Cost
        number Profit
        number Profit_Margin_Pct
        number Customer_Rating
        varchar2 Satisfaction_Level
        varchar2 Returned
        number Is_Returned
    }

    DIM_CUSTOMER {
        varchar2 Customer_ID PK
        varchar2 Gender
        number Age
        number Income
        varchar2 Primary_Segment
        varchar2 Primary_Region
        varchar2 Primary_State
        varchar2 Primary_City
        date First_Order_Date
        date Last_Order_Date
    }

    DIM_PRODUCT {
        number Product_Key PK
        varchar2 Product_Name
        varchar2 Product_Category
    }

    DIM_GEOGRAPHY {
        number Geo_Key PK
        varchar2 City
        varchar2 State
        varchar2 Region
    }

    DIM_DATE {
        number Date_Key PK
        date Full_Date
        number Year
        varchar2 Quarter
        varchar2 Year_Quarter
        number Month_Num
        varchar2 Month_Name
        char Year_Month
        varchar2 Day_Of_Week
        number Is_Weekend
    }

    DIM_CUSTOMER ||--o{ FACT_SALES : "places (1:N)"
    DIM_PRODUCT ||--o{ FACT_SALES : "sold in (1:N)"
    DIM_GEOGRAPHY ||--o{ FACT_SALES : "shipped to (1:N)"
    DIM_DATE ||--o{ FACT_SALES : "ordered on (1:N)"
```

## Schema Design Highlights
- **Grain:** 1 row = 1 unique retail transaction (`Transaction_ID`).
- **Slicer Optimization:** `dim_geography` enforces a clean hierarchy (`Region -> State -> City`, 48 cities across 16 states and 4 regions) for Power BI drill-down.
- **Calendar Intelligence:** `dim_date` spans all 731 calendar days from `2023-01-01` to `2024-12-31` supporting MoM growth (`LAG`) and YTD running totals (`SUM OVER`).
