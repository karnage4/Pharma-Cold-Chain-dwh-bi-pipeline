import duckdb
from proj_config import DUCKDB_PATH

TABLES = [
    "dim_date",
    "dim_medicine",
    "dim_pharmacy",
    "dim_hospital",
    "dim_location",
    "dim_sales_junk",
    "dim_demand_junk",
    "fact_pharmacy_sales",
    "fact_hospital_demand",
]

con = duckdb.connect(DUCKDB_PATH, read_only=True)
try:
    print(f"=== DuckDB Warehouse Row Counts ({DUCKDB_PATH}) ===")
    for t in TABLES:
        cnt = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        print(f"  {t:<24} {cnt:>10,}")
finally:
    con.close()
