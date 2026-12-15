# Problem Statement & KPI Definitions — Retail Sales Performance Dashboard

## 1. Business Problem Statement
Multi-region retail and e-commerce operations generate high-volume transactional data across diverse product categories, customer segments, payment modes, and delivery channels. However, raw operational exports suffer from duplicate order IDs, inconsistent date formatting (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`), unstandardized region/gender labels (`Nort`, `Sth`, casing mismatches), invalid/missing discount entries, demographic outliers, and logical delivery-date anomalies.

The objective of this project is to engineer an automated, auditable **Python -> Oracle 21c XE -> Power BI** analytics pipeline that cleanses raw transactional records, models them into a normalized **5-table Star Schema**, enforces cross-system financial reconciliation within a **< 0.1% variance threshold**, and delivers an interactive executive Power BI dashboard with multi-level drill-down and dynamic slicing.

---

## 2. Core KPI Definitions & Formulas

| # | KPI Name | Business Definition | Formula / DAX Expression | Verified Baseline |
|---:|---|---|---|---:|
| 1 | **Total Sales** | Gross realized revenue net of item discounts across unique orders | `SUM(RT_FACT_ORDERS[SALES_AMOUNT])` | `₹76,731,189.27` |
| 2 | **Total Profit** | Net operating profit after deducting product cost from realized sales | `SUM(RT_FACT_ORDERS[PROFIT_AMOUNT])` | `₹25,127,882.66` |
| 3 | **Profit Margin %** | Percentage of realized revenue retained as net profit | `DIVIDE([Total Profit], [Total Sales], 0)` | `32.75%` |
| 4 | **Total Orders** | Count of unique, deduplicated customer transactions | `DISTINCTCOUNT(RT_FACT_ORDERS[TRANSACTION_ID])` | `7,000` |
| 5 | **Average Order Value (AOV)** | Mean revenue generated per completed order | `DIVIDE([Total Sales], [Total Orders], 0)` | `₹10,961.60` |
| 6 | **Total Units Sold** | Aggregate physical item quantity shipped across all orders | `SUM(RT_FACT_ORDERS[QUANTITY])` | `21,068` |
| 7 | **Return Rate %** | Share of total orders marked as returned by customers | `DIVIDE(CALCULATE(COUNTROWS(RT_FACT_ORDERS), RT_FACT_ORDERS[IS_RETURNED] = "Yes"), COUNTROWS(RT_FACT_ORDERS), 0)` | `12.57%` |
| 8 | **Avg Delivery Days** | Mean transit duration (in days) from `Order_Date` to `Delivery_Date` | `AVERAGE(RT_FACT_ORDERS[DELIVERY_DAYS])` | `6.00 days` |

---

## 3. Acceptance & Verification Rules
1. **Deduplication & Integrity:** Zero duplicate `TRANSACTION_ID` rows and zero null/negative financial values in `RT_FACT_ORDERS`.
2. **Cross-Platform Reconciliation:** Row counts, Total Sales, Total Profit, and Total Units must match across Cleaned CSV, Oracle `VW_RECONCILIATION_AUDIT`, and Power BI within **0.1%** (`0.000000%` achieved).
3. **Interactive BI Standards:** Minimum **5 KPIs** (8 implemented), **3 slicers** (4 implemented: Region, Year, Category, Customer Segment), accurate Top 10 products, monthly trend analysis, and hierarchical drill-down.
