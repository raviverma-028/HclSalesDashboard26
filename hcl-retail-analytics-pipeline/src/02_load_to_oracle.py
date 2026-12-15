import os
from pathlib import Path
import oracledb
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
STAR_DIR = Path("data/star_schema")


def get_conn():
    return oracledb.connect(
        user=os.getenv("ORACLE_USER"),
        password=os.getenv("ORACLE_PASSWORD"),
        dsn=os.getenv("ORACLE_DSN"),
    )


def load_table(cur, csv_name, insert_sql, date_cols=None):
    df = pd.read_csv(STAR_DIR / csv_name)
    if date_cols:
        for col in date_cols:
            df[col] = pd.to_datetime(df[col]).dt.to_pydatetime()
    rows = [tuple(x) for x in df.itertuples(index=False, name=None)]
    cur.executemany(insert_sql, rows)
    print(f"Loaded {len(rows):,} rows from {csv_name}")


def main():
    with get_conn() as conn:
        with conn.cursor() as cur:
            load_table(cur, "rt_dim_buyer.csv",
                       "INSERT INTO RT_DIM_BUYER VALUES (:1, :2, :3, :4)")
            load_table(cur, "rt_dim_sku.csv",
                       "INSERT INTO RT_DIM_SKU VALUES (:1, :2, :3)")
            load_table(cur, "rt_dim_geo.csv",
                       "INSERT INTO RT_DIM_GEO VALUES (:1, :2, :3, :4)")
            load_table(cur, "rt_dim_calendar.csv",
                       "INSERT INTO RT_DIM_CALENDAR VALUES (:1, :2, :3, :4, :5, :6, :7)",
                       date_cols=["FULL_DATE"])
            load_table(cur, "rt_fact_orders.csv",
                       "INSERT INTO RT_FACT_ORDERS VALUES (:1,:2,:3,:4,:5,:6,:7,:8,:9,:10,:11,:12,:13,:14,:15,:16,:17,:18,:19)",
                       date_cols=["DELIVERY_DATE"])
        conn.commit()
    print("All Star Schema tables committed to Oracle successfully!")


if __name__ == "__main__":
    verify=main()
