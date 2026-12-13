import os
import duckdb
from sqlalchemy import text
from proj_config import BASE, DUCKDB_PATH
from proj_db import engine, init_db

RAW_DATE_COLS = {
    "raw_pharmacy_sales": "SalesDate",
    "raw_hospital_demand": "DemandMonth",
    "raw_warehouse": "SnapshotDate",
    "raw_manufacturing": "ProductionDate",
    "raw_manufacturer_delivery": "ShipmentDate",
    "raw_iot_streaming": "EventTimestampUTC",
    "raw_master": "EffectiveFromDate",
}

DWH_TABLES = [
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


def _path_size_mb(path: str) -> float:
    """Compute physical OS file or directory size in MB using os.path.getsize()."""
    if not os.path.exists(path):
        return 0.0
    if os.path.isfile(path):
        return round(os.path.getsize(path) / 1048576.0, 3)
    total = 0
    for root, _, files in os.walk(path):
        for fname in files:
            total += os.path.getsize(os.path.join(root, fname))
    return round(total / 1048576.0, 3)


def apply_typed_staging_views():
    sql_path = os.path.join(BASE, "sql", "01_typed_staging.sql")
    if not os.path.isfile(sql_path):
        return
    with open(sql_path, "r", encoding="utf-8") as f:
        script = f.read()
    with engine.begin() as c:
        for stmt in script.split(";"):
            cleaned = "\n".join(line for line in stmt.splitlines() if not line.strip().startswith("--")).strip()
            if cleaned:
                c.execute(text(cleaned))
    print("[STAGING] Typed PostgreSQL staging views applied (staging.stg_master, stg_pharmacy_sales, stg_hospital_demand)")


def collect_storage_metrics():
    """
    Collects complete Storage & Staging Layer telemetry into ops.storage_log:
      1. PostgreSQL raw.* tables (row counts, pg_total_relation_size MB, date coverage span)
      2. PostgreSQL database total footprint (pg_database_size MB)
      3. DuckDB Star Schema dimension & fact table row counts + date coverage
      4. Physical OS file sizes via os.path.getsize() for sdi.duckdb and Parquet directories
    """
    init_db()
    apply_typed_staging_views()

    rows_to_log: list[dict] = []

    # 1. PostgreSQL raw.* tables
    with engine.begin() as c:
        raw_tables = c.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'raw' ORDER BY table_name")
        ).fetchall()
        for (tbl,) in raw_tables:
            cnt = int(c.execute(text(f"SELECT count(*) FROM raw.{tbl}")).scalar() or 0)
            mb = round(float(c.execute(text(f"SELECT pg_total_relation_size('raw.{tbl}') / 1048576.0")).scalar() or 0.0), 3)

            min_d, max_d, d_months = None, None, None
            date_col = RAW_DATE_COLS.get(tbl)
            if date_col:
                has_col = c.execute(
                    text(
                        "SELECT 1 FROM information_schema.columns "
                        "WHERE table_schema = 'raw' AND table_name = :t AND column_name = :col"
                    ),
                    {"t": tbl, "col": date_col},
                ).fetchone()
                if has_col:
                    res = c.execute(
                        text(
                            f'SELECT min(left(trim("{date_col}"), 10)), '
                            f'max(left(trim("{date_col}"), 10)), '
                            f'count(DISTINCT left(trim("{date_col}"), 7)) '
                            f'FROM raw.{tbl} WHERE nullif(trim("{date_col}"), \'\') IS NOT NULL'
                        )
                    ).fetchone()
                    if res:
                        min_d, max_d, d_months = res[0], res[1], int(res[2] or 0)

            rows_to_log.append({
                "table_name": tbl,
                "row_count": cnt,
                "size_mb": mb,
                "storage_layer": "postgres_raw",
                "min_date": min_d,
                "max_date": max_d,
                "distinct_months": d_months,
            })

        pg_db_mb = round(float(c.execute(text("SELECT pg_database_size(current_database()) / 1048576.0")).scalar() or 0.0), 3)
        rows_to_log.append({
            "table_name": "__postgres_database__",
            "row_count": sum(r["row_count"] for r in rows_to_log),
            "size_mb": pg_db_mb,
            "storage_layer": "postgres_db",
            "min_date": None,
            "max_date": None,
            "distinct_months": None,
        })

    # 2. DuckDB Star Schema Dim & Fact tables + OS file size (os.path.getsize)
    if os.path.isfile(DUCKDB_PATH):
        duck_mb = _path_size_mb(DUCKDB_PATH)
        con = duckdb.connect(DUCKDB_PATH, read_only=True)
        try:
            dwh_total_rows = 0
            for tbl in DWH_TABLES:
                exists = con.execute(
                    "SELECT count(*) FROM information_schema.tables WHERE table_name = ?",
                    [tbl],
                ).fetchone()[0]
                if not exists:
                    continue
                cnt = int(con.execute(f"SELECT count(*) FROM {tbl}").fetchone()[0])
                dwh_total_rows += cnt

                min_d, max_d, d_months = None, None, None
                if tbl == "fact_pharmacy_sales":
                    r = con.execute(
                        "SELECT min(d.full_date)::VARCHAR, max(d.full_date)::VARCHAR, "
                        "count(DISTINCT strftime(d.full_date, '%Y-%m')) "
                        "FROM fact_pharmacy_sales f JOIN dim_date d ON d.date_key = f.sales_date_key"
                    ).fetchone()
                    min_d, max_d, d_months = r[0], r[1], int(r[2] or 0)
                elif tbl == "fact_hospital_demand":
                    r = con.execute(
                        "SELECT min(d.full_date)::VARCHAR, max(d.full_date)::VARCHAR, "
                        "count(DISTINCT strftime(d.full_date, '%Y-%m')) "
                        "FROM fact_hospital_demand f JOIN dim_date d ON d.date_key = f.demand_month_date_key"
                    ).fetchone()
                    min_d, max_d, d_months = r[0], r[1], int(r[2] or 0)

                rows_to_log.append({
                    "table_name": f"dwh.{tbl}",
                    "row_count": cnt,
                    "size_mb": 0.0,
                    "storage_layer": "duckdb_dwh",
                    "min_date": min_d,
                    "max_date": max_d,
                    "distinct_months": d_months,
                })

            rows_to_log.append({
                "table_name": "warehouse/sdi.duckdb",
                "row_count": dwh_total_rows,
                "size_mb": duck_mb,
                "storage_layer": "duckdb_file",
                "min_date": "2023-01-01",
                "max_date": "2026-02-28",
                "distinct_months": 38,
            })
        finally:
            con.close()

    # 3. Phase 2 (IER), Phase 3 (EET) & Phase 4 (EFC) DuckDB files + Partitioned Parquet directories via os.path.getsize()
    for ddb_name in ("ier.duckdb", "eet.duckdb", "efc.duckdb"):
        ddb_path = os.path.join(BASE, "warehouse", ddb_name)
        if os.path.isfile(ddb_path):
            rows_to_log.append({
                "table_name": f"warehouse/{ddb_name}",
                "row_count": 0,
                "size_mb": _path_size_mb(ddb_path),
                "storage_layer": "duckdb_file",
                "min_date": None,
                "max_date": None,
                "distinct_months": None,
            })

    for pq_name in ("fact_pharmacy_sales_parquet", "fact_hospital_demand_parquet", "parquet_ier", "parquet_eet", "parquet_efc"):
        pq_path = os.path.join(BASE, "warehouse", pq_name)
        if os.path.exists(pq_path):
            rows_to_log.append({
                "table_name": f"warehouse/{pq_name}",
                "row_count": 0,
                "size_mb": _path_size_mb(pq_path),
                "storage_layer": "parquet_lake",
                "min_date": None,
                "max_date": None,
                "distinct_months": None,
            })

    with engine.begin() as c:
        for row in rows_to_log:
            c.execute(
                text(
                    """
                    INSERT INTO ops.storage_log(
                        table_name, row_count, size_mb, storage_layer,
                        min_date, max_date, distinct_months
                    ) VALUES (:table_name, :row_count, :size_mb, :storage_layer, :min_date, :max_date, :distinct_months)
                    """
                ),
                row,
            )

    print(f"[STORAGE METRICS] Logged {len(rows_to_log)} storage objects across postgres_raw, postgres_db, duckdb_dwh, duckdb_file, parquet_lake")
    return rows_to_log


if __name__ == "__main__":
    collect_storage_metrics()
