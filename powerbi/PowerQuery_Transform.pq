// ============================================================================
// Power Query M Transformation Script — Sales Performance Dashboard
// Connects to cleaned Star Schema CSVs or Oracle Views (vw_sales_star_mart)
// ============================================================================
let
    Source = Csv.Document(
        File.Contents("C:\Users\tiwar\.gemini\antigravity\scratch\LuckyHCLproject\data\clean\fact_sales.csv"),
        [Delimiter=",", Columns=22, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"Transaction_ID", type text},
        {"Customer_ID", type text},
        {"Product_Key", Int64.Type},
        {"Geo_Key", Int64.Type},
        {"Date_Key", Int64.Type},
        {"Order_Date", type date},
        {"Delivery_Date", type date},
        {"Delivery_Days", Int64.Type},
        {"Customer_Segment", type text},
        {"Payment_Method", type text},
        {"Delivery_Mode", type text},
        {"Quantity", Int64.Type},
        {"Unit_Price", type number},
        {"Discount", type number},
        {"Sales", type number},
        {"Cost", type number},
        {"Profit", type number},
        {"Profit_Margin_Pct", type number},
        {"Customer_Rating", type number},
        {"Satisfaction_Level", type text},
        {"Returned", type text},
        {"Is_Returned", Int64.Type}
    })
in
    ChangedTypes
