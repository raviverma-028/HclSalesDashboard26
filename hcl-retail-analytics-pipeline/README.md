# Retail & E-Commerce Sales Performance Analytics Pipeline

End-to-end data engineering and business intelligence solution built with **Python (`pandas`, `oracledb`)**, **Oracle Database 21c Express Edition**, and **Microsoft Power BI**.

---

## Architecture & Workflow
1. **Automated Data Cleansing & Auditing (`src/01_clean_and_audit.py`)**
   - Ingests `7,084` raw retail records and resolves `84` exact/format-disguised duplicate `Transaction_ID` entries (`7,000` unique orders).
   - Standardizes `12` dirty `Region` variants (`Nort`, `Sth`, mixed casing) into `4` canonical zones and `8` `Gender` variants into `2` canonical values.
   - Parses `483` mixed-format date strings (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`) into ISO dates and repairs `15` negative transit intervals (`Delivery_Date < Order_Date`).
   - Algebraically recovers `76` missing/out-of-range discounts using `1 - Sales / (Quantity * Unit_Price)` so zero revenue records are lost.
   - Exports normalized **5-table Star Schema** CSVs (`RT_FACT_ORDERS`, `RT_DIM_BUYER`, `RT_DIM_SKU`, `RT_DIM_GEO`, `RT_DIM_CALENDAR`) and generates `docs/data_quality_report.md`.
2. **Oracle 21c XE Data Warehouse (`sql/` & `src/02_load_to_oracle.py`)**
   - Enforces primary keys, foreign keys, and `CHECK` constraints via `sql/01_ddl_star_schema.sql`.
   - Bulk-loads all `7,000` fact records and `4` dimension tables via Python `oracledb`.
   - Executes analytical SQL queries (`DENSE_RANK`, `LAG` MoM growth, `PARTITION BY` running YTD totals, `ROW_NUMBER` regional rankings) in `sql/02_analytics_queries.sql` and creates reporting views in `sql/03_views_and_reconciliation.sql`.
3. **Cross-System Reconciliation (`src/03_verify_reconciliation.py`)**
   - Programmatically verifies CSV vs. Oracle row counts (`7,000`), Total Sales (`₹76,731,189.27`), Total Profit (`₹25,127,882.66`), and Total Units (`21,068`) with **0.000000% variance** (acceptance limit: `< 0.1%`).
4. **Interactive Power BI Dashboard (`powerbi/retail_sales_performance.pbix`)**
   - Features **8 DAX KPIs**, **4 dynamic slicers** (`Region`, `Year`, `Product Category`, `Customer Segment`), and **3 report pages** with multi-level drill-down (`Year -> Quarter -> Month` and `Region -> State -> City`).

---

## Project Structure
```text
hcl-retail-analytics-pipeline/
├── data/
│   ├── processed/               # Cleaned master dataset (7,000 rows)
│   └── star_schema/             # 1 Fact + 4 Dimension CSVs
├── docs/
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.md
│   ├── data_quality_report.md
│   └── insights_summary.md
├── outputs/
│   ├── oracle_analytics_output.txt
│   ├── reconciliation_metrics.json
│   └── screenshots/             # Power BI dashboard captures
├── powerbi/
│   └── retail_sales_performance.pbix
├── sql/
│   ├── 01_ddl_star_schema.sql
│   ├── 02_analytics_queries.sql
│   └── 03_views_and_reconciliation.sql
├── src/
│   ├── 01_clean_and_audit.py
│   ├── 02_load_to_oracle.py
│   └── 03_verify_reconciliation.py
├── requirements.txt
└── README.md
```

---

## Quickstart Execution (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. Clean raw CSV & build Star Schema
python src\01_clean_and_audit.py

# 2. Create Oracle tables, bulk load & run SQL analytics
sqlplus RETAIL_ANALYTICS/<password>@localhost:1521/XEPDB1 "@sql\01_ddl_star_schema.sql"
python src\02_load_to_oracle.py
sqlplus RETAIL_ANALYTICS/<password>@localhost:1521/XEPDB1 "@sql\03_views_and_reconciliation.sql"
sqlplus RETAIL_ANALYTICS/<password>@localhost:1521/XEPDB1 "@sql\02_analytics_queries.sql" > outputs\oracle_analytics_output.txt

# 3. Verify < 0.1% reconciliation threshold
python src\03_verify_reconciliation.py
```
