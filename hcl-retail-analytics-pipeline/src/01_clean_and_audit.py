import json
from pathlib import Path
import numpy as np
import pandas as pd

RAW_PATH = Path("data/raw/retail_customer_sales_dataset.csv")
PROCESSED_PATH = Path("data/processed/cleaned_retail_orders.csv")
STAR_DIR = Path("data/star_schema")
REPORT_PATH = Path("docs/data_quality_report.md")
RECON_PATH = Path("outputs/reconciliation_metrics.json")


def parse_multiformat_date(val):
    """Explicitly parse all 4 date patterns found in raw data without month/day swapping."""
    if pd.isna(val):
        return pd.NaT
    text = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d/%m/%Y", "%m-%d-%Y"):
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            continue
    return pd.NaT


def run_cleaning_pipeline():
    raw_df = pd.read_csv(RAW_PATH)
    audit = {"raw_rows": int(len(raw_df)), "raw_columns": int(raw_df.shape[1])}

    df = raw_df.copy()

    # 1. Standardize Gender & Region before deduplication (fixes disguised duplicates + slicer)
    gender_lookup = {"MALE": "Male", "M": "Male", "FEMALE": "Female", "F": "Female"}
    region_lookup = {
        "NORTH": "North", "NORT": "North",
        "SOUTH": "South", "STH": "South",
        "EAST": "East", "WEST": "West",
    }
    audit["dirty_region_variants_before"] = int(df["Region"].nunique())
    audit["dirty_gender_variants_before"] = int(df["Gender"].nunique())

    df["Gender"] = df["Gender"].astype(str).str.strip().str.upper().map(gender_lookup)
    df["Region"] = df["Region"].astype(str).str.strip().str.upper().map(region_lookup)
    for col in ["State", "City", "Customer_Segment", "Product_Category", "Product",
                "Payment_Method", "Delivery_Mode", "Returned"]:
        df[col] = df[col].astype(str).str.strip()

    # 2. Standardize mixed date formats
    iso_check = pd.to_datetime(df["Order_Date"], format="%Y-%m-%d", errors="coerce")
    audit["non_iso_order_dates_fixed"] = int(iso_check.isna().sum())
    df["Order_Date"] = df["Order_Date"].apply(parse_multiformat_date)
    df["Delivery_Date"] = df["Delivery_Date"].apply(parse_multiformat_date)

    # 3. Remove duplicate Transaction_IDs (both exact & format-disguised)
    audit["duplicate_txns_removed"] = int(df["Transaction_ID"].duplicated().sum())
    df = df.drop_duplicates(subset=["Transaction_ID"], keep="first").copy()

    # 4. Recover invalid/missing Discount algebraically from Sales = Qty * Unit_Price * (1 - Disc)
    bad_disc = df["Discount"].isna() | (df["Discount"] < 0) | (df["Discount"] > 1)
    audit["invalid_or_null_discounts_recovered"] = int(bad_disc.sum())
    df.loc[bad_disc, "Discount"] = (
        1.0 - (df.loc[bad_disc, "Sales"] / (df.loc[bad_disc, "Quantity"] * df.loc[bad_disc, "Unit_Price"]))
    ).round(2)

    # 5. Clean Age outliers (<18 or >90) and impute via Customer median -> Global median
    bad_age = (df["Age"] < 18) | (df["Age"] > 90)
    audit["out_of_range_ages_fixed"] = int(bad_age.sum())
    audit["null_ages_imputed"] = int(df["Age"].isna().sum())
    df.loc[bad_age, "Age"] = np.nan
    df["Age"] = df.groupby("Customer_ID")["Age"].transform(lambda s: s.fillna(s.median()))
    df["Age"] = df["Age"].fillna(df["Age"].median()).round(0).astype(int)

    # 6. Clean extreme Income outliers (>300,000) and impute missing values
    bad_inc = df["Income"] > 300000
    audit["extreme_income_outliers_fixed"] = int(bad_inc.sum())
    audit["null_income_imputed"] = int(df["Income"].isna().sum())
    df.loc[bad_inc, "Income"] = np.nan
    df["Income"] = df.groupby("Customer_ID")["Income"].transform(lambda s: s.fillna(s.median()))
    df["Income"] = df["Income"].fillna(df["Income"].median()).round(2)

    # 7. Fix Delivery_Date < Order_Date and impute missing Delivery_Date using Delivery_Mode median
    neg_deliv = df["Delivery_Date"] < df["Order_Date"]
    audit["delivery_before_order_fixed"] = int(neg_deliv.sum())
    audit["null_delivery_dates_imputed"] = int(df["Delivery_Date"].isna().sum())
    df.loc[neg_deliv, "Delivery_Date"] = pd.NaT

    valid_lead = (df["Delivery_Date"] - df["Order_Date"]).dt.days
    mode_medians = valid_lead.groupby(df["Delivery_Mode"]).median().round().astype(int).to_dict()
    miss_deliv = df["Delivery_Date"].isna()
    df.loc[miss_deliv, "Delivery_Date"] = df.loc[miss_deliv, "Order_Date"] + (
        df.loc[miss_deliv, "Delivery_Mode"].map(mode_medians).apply(lambda d: pd.Timedelta(days=int(d)))
    )
    df["Delivery_Days"] = (df["Delivery_Date"] - df["Order_Date"]).dt.days.astype(int)

    # 8. Impute Customer_Rating & Satisfaction_Level
    audit["null_ratings_imputed"] = int(df["Customer_Rating"].isna().sum())
    audit["null_satisfaction_labeled"] = int(df["Satisfaction_Level"].isna().sum())
    df["Customer_Rating"] = df["Customer_Rating"].fillna(df["Customer_Rating"].median()).round(1)
    df["Satisfaction_Level"] = df["Satisfaction_Level"].fillna("Unknown")

    # 9. Verify non-negative financials (Test Case check)
    assert (df["Sales"] > 0).all() and (df["Quantity"] > 0).all(), "Negative sales or quantity detected!"
    assert df.isna().sum().sum() == 0, "Remaining nulls found after cleaning!"

    # Save master cleaned CSV
    PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_PATH, index=False)

    # 10. Build Star Schema CSVs for Oracle & Power BI
    STAR_DIR.mkdir(parents=True, exist_ok=True)

    dim_buyer = (
        df.groupby("Customer_ID", as_index=False)
        .agg(GENDER=("Gender", "first"), AGE=("Age", "median"), ANNUAL_INCOME=("Income", "median"))
        .rename(columns={"Customer_ID": "BUYER_KEY"})
    )
    dim_buyer["AGE"] = dim_buyer["AGE"].round(0).astype(int)
    dim_buyer["ANNUAL_INCOME"] = dim_buyer["ANNUAL_INCOME"].round(2)

    dim_sku = (
        df[["Product", "Product_Category"]].drop_duplicates().sort_values(["Product_Category", "Product"]).reset_index(drop=True)
    )
    dim_sku.insert(0, "SKU_KEY", range(1, len(dim_sku) + 1))
    dim_sku.columns = ["SKU_KEY", "PRODUCT_NAME", "PRODUCT_CATEGORY"]

    dim_geo = (
        df[["City", "State", "Region"]].drop_duplicates().sort_values(["Region", "State", "City"]).reset_index(drop=True)
    )
    dim_geo.insert(0, "GEO_KEY", range(1, len(dim_geo) + 1))
    dim_geo.columns = ["GEO_KEY", "CITY", "STATE", "REGION"]

    all_dates = pd.date_range(df["Order_Date"].min(), df["Order_Date"].max(), freq="D")
    dim_cal = pd.DataFrame({
        "DATE_KEY": all_dates.strftime("%Y%m%d").astype(int),
        "FULL_DATE": all_dates.strftime("%Y-%m-%d"),
        "CAL_YEAR": all_dates.year,
        "CAL_QUARTER": all_dates.quarter,
        "CAL_MONTH": all_dates.month,
        "MONTH_NAME": all_dates.strftime("%b"),
        "YEAR_MONTH": all_dates.strftime("%Y-%m"),
    })

    fact = (
        df.merge(dim_sku, left_on=["Product", "Product_Category"], right_on=["PRODUCT_NAME", "PRODUCT_CATEGORY"], how="left")
          .merge(dim_geo, left_on=["City", "State", "Region"], right_on=["CITY", "STATE", "REGION"], how="left")
    )
    fact_orders = pd.DataFrame({
        "TRANSACTION_ID": fact["Transaction_ID"],
        "BUYER_KEY": fact["Customer_ID"],
        "SKU_KEY": fact["SKU_KEY"],
        "GEO_KEY": fact["GEO_KEY"],
        "ORDER_DATE_KEY": fact["Order_Date"].dt.strftime("%Y%m%d").astype(int),
        "DELIVERY_DATE": fact["Delivery_Date"].dt.strftime("%Y-%m-%d"),
        "DELIVERY_DAYS": fact["Delivery_Days"],
        "CUSTOMER_SEGMENT": fact["Customer_Segment"],
        "PAYMENT_METHOD": fact["Payment_Method"],
        "DELIVERY_MODE": fact["Delivery_Mode"],
        "QUANTITY": fact["Quantity"],
        "UNIT_PRICE": fact["Unit_Price"],
        "DISCOUNT_RATE": fact["Discount"],
        "SALES_AMOUNT": fact["Sales"],
        "COST_AMOUNT": fact["Cost"],
        "PROFIT_AMOUNT": fact["Profit"],
        "CUSTOMER_RATING": fact["Customer_Rating"],
        "SATISFACTION_LEVEL": fact["Satisfaction_Level"],
        "IS_RETURNED": fact["Returned"],
    })

    dim_buyer.to_csv(STAR_DIR / "rt_dim_buyer.csv", index=False)
    dim_sku.to_csv(STAR_DIR / "rt_dim_sku.csv", index=False)
    dim_geo.to_csv(STAR_DIR / "rt_dim_geo.csv", index=False)
    dim_cal.to_csv(STAR_DIR / "rt_dim_calendar.csv", index=False)
    fact_orders.to_csv(STAR_DIR / "rt_fact_orders.csv", index=False)

    # 11. Save Reconciliation Baseline & Markdown Audit Report
    recon = {
        "final_row_count": int(len(fact_orders)),
        "total_sales": round(float(fact_orders["SALES_AMOUNT"].sum()), 2),
        "total_cost": round(float(fact_orders["COST_AMOUNT"].sum()), 2),
        "total_profit": round(float(fact_orders["PROFIT_AMOUNT"].sum()), 2),
        "profit_margin_pct": round(float(fact_orders["PROFIT_AMOUNT"].sum() / fact_orders["SALES_AMOUNT"].sum() * 100), 2),
        "total_units": int(fact_orders["QUANTITY"].sum()),
        "avg_order_value": round(float(fact_orders["SALES_AMOUNT"].mean()), 2),
        "return_rate_pct": round(float((fact_orders["IS_RETURNED"] == "Yes").mean() * 100), 2),
        "audit_summary": audit,
    }
    RECON_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECON_PATH.write_text(json.dumps(recon, indent=2), encoding="utf-8")

    md = f"""# Data Quality & Reconciliation Report

## 1. Pipeline Volume Summary
- **Raw Records Ingested:** {audit['raw_rows']:,}
- **Duplicate `Transaction_ID` Removed:** {audit['duplicate_txns_removed']}
- **Clean Unique Orders Output:** {recon['final_row_count']:,}
- **Remaining Nulls Across All Columns:** 0

## 2. Anomaly Remediation Log
| Test Case / Issue | Count Fixed | Resolution Strategy |
|---|---:|---|
| Dirty `Region` variants (`Nort`, `Sth`, casing) | {audit['dirty_region_variants_before']} -> 4 | Canonical mapping to North, South, East, West |
| Dirty `Gender` variants (`M`, `F`, casing) | {audit['dirty_gender_variants_before']} -> 2 | Canonical mapping to Male, Female |
| Non-ISO `Order_Date` strings | {audit['non_iso_order_dates_fixed']} | Explicit 4-format parser (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`) |
| Invalid/Null `Discount` (`<0`, `>1`, `NaN`) | {audit['invalid_or_null_discounts_recovered']} | Algebraic recovery: `1 - Sales / (Qty * Unit_Price)` |
| Out-of-Range `Age` (`<18` or `>90`) + Nulls | {audit['out_of_range_ages_fixed']} + {audit['null_ages_imputed']} | Customer-level median, fallback to global median |
| Extreme `Income` (`>300k`) + Nulls | {audit['extreme_income_outliers_fixed']} + {audit['null_income_imputed']} | Customer-level median, fallback to global median |
| `Delivery_Date < Order_Date` + Nulls | {audit['delivery_before_order_fixed']} + {audit['null_delivery_dates_imputed']} | Replaced using median transit days per `Delivery_Mode` |
| Null `Customer_Rating` / `Satisfaction_Level` | {audit['null_ratings_imputed']} / {audit['null_satisfaction_labeled']} | Median rating / labeled `'Unknown'` |

## 3. Financial Reconciliation Baseline (CSV Source of Truth)
- **Total Sales:** ₹{recon['total_sales']:,.2f}
- **Total Profit:** ₹{recon['total_profit']:,.2f} ({recon['profit_margin_pct']}%)
- **Total Units Sold:** {recon['total_units']:,}
- **Average Order Value (AOV):** ₹{recon['avg_order_value']:,.2f}
- **Return Rate:** {recon['return_rate_pct']}%
"""
    REPORT_PATH.write_text(md, encoding="utf-8")
    print(f"Cleaning complete! Rows: {recon['final_row_count']:,} | Total Sales: {recon['total_sales']:,.2f}")


if __name__ == "__main__":
    run_cleaning_pipeline()
