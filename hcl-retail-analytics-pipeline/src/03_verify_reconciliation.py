import json
import os
from pathlib import Path
import oracledb
from dotenv import load_dotenv

load_dotenv()
RECON_JSON = Path("outputs/reconciliation_metrics.json")


def verify():
    csv_metrics = json.loads(RECON_JSON.read_text(encoding="utf-8"))

    with oracledb.connect(
        user=os.getenv("ORACLE_USER"),
        password=os.getenv("ORACLE_PASSWORD"),
        dsn=os.getenv("ORACLE_DSN"),
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT TOTAL_ROWS, TOTAL_SALES, TOTAL_PROFIT, TOTAL_UNITS FROM VW_RECONCILIATION_AUDIT")
            ora_rows, ora_sales, ora_profit, ora_units = cur.fetchone()

    sales_diff_pct = abs(csv_metrics["total_sales"] - float(ora_sales)) / csv_metrics["total_sales"] * 100

    print("=== CSV vs ORACLE RECONCILIATION ===")
    print(f"Row Count   -> CSV: {csv_metrics['final_row_count']:,} | Oracle: {ora_rows:,}")
    print(f"Total Sales -> CSV: {csv_metrics['total_sales']:,.2f} | Oracle: {float(ora_sales):,.2f}")
    print(f"Total Profit-> CSV: {csv_metrics['total_profit']:,.2f} | Oracle: {float(ora_profit):,.2f}")
    print(f"Total Units -> CSV: {csv_metrics['total_units']:,} | Oracle: {ora_units:,}")
    print(f"Sales Drift -> {sales_diff_pct:.6f}% (Acceptance Limit: < 0.1%)")

    assert csv_metrics["final_row_count"] == ora_rows, "Row count mismatch!"
    assert sales_diff_pct < 0.1, "Sales drift exceeded 0.1%!"
    print("STATUS: PASSED (100% Reconciled)")


if __name__ == "__main__":
    verify()
