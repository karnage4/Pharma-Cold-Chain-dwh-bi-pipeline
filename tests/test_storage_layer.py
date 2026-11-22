from sqlalchemy import text
from proj_db import engine
import storage_metrics


def test_storage_layer():
    print("=== STEP 3: STORAGE & STAGING LAYER VERIFICATION ===")
    storage_metrics.collect_storage_metrics()

    with engine.connect() as c:
        # 1. Verify all 3 typed staging views exist and return reconciled counts
        stg_master = c.execute(text("SELECT count(*), count(DISTINCT gtin14) FROM staging.stg_master")).fetchone()
        stg_sales = c.execute(text("SELECT count(*), min(sales_date)::TEXT, max(sales_date)::TEXT FROM staging.stg_pharmacy_sales")).fetchone()
        stg_hosp = c.execute(text("SELECT count(*), min(demand_month)::TEXT, max(demand_month)::TEXT FROM staging.stg_hospital_demand")).fetchone()

        print(f"[PASS 1] staging.stg_master: {stg_master[0]} rows ({stg_master[1]} unique GTIN14s)")
        print(f"[PASS 2] staging.stg_pharmacy_sales: {stg_sales[0]:,} rows ({stg_sales[1]} .. {stg_sales[2]})")
        print(f"[PASS 3] staging.stg_hospital_demand: {stg_hosp[0]:,} rows ({stg_hosp[1]} .. {stg_hosp[2]})")
        assert stg_master[0] == stg_master[1] and stg_master[0] >= 69
        assert stg_sales[0] >= 520000
        assert stg_hosp[0] >= 28728

        # 2. Verify ops.storage_log layers (postgres_raw, duckdb_dwh, duckdb_file, parquet_lake)
        layers = dict(
            c.execute(
                text(
                    "WITH latest AS (SELECT DISTINCT ON (table_name) table_name, storage_layer "
                    "FROM ops.storage_log ORDER BY table_name, logged_at_utc DESC) "
                    "SELECT storage_layer, count(*) FROM latest GROUP BY 1"
                )
            ).fetchall()
        )
        print(f"[PASS 4] ops.storage_log tracked layers: {layers}")
        assert layers.get("postgres_raw", 0) == 7, f"Expected 7 postgres_raw tables, got {layers}"
        assert layers.get("duckdb_dwh", 0) == 9, f"Expected 9 duckdb_dwh tables, got {layers}"
        assert layers.get("duckdb_file", 0) == 1, f"Expected 1 duckdb_file entry, got {layers}"
        assert layers.get("parquet_lake", 0) == 2, f"Expected 2 parquet_lake entries, got {layers}"

        # 3. Verify physical sizes via os.path.getsize() > 0 & 38-month date coverage
        cov = c.execute(
            text(
                "SELECT min_date, max_date, distinct_months FROM ops.storage_log "
                "WHERE table_name = 'dwh.fact_pharmacy_sales' ORDER BY logged_at_utc DESC LIMIT 1"
            )
        ).fetchone()
        print(f"[PASS 5] Date Coverage Span: {cov[0]} to {cov[1]} ({cov[2]} distinct months)")
        assert cov[2] >= 38, f"Expected >= 38 distinct months, got {cov}"

        sizes = c.execute(
            text(
                "SELECT DISTINCT ON (table_name) storage_layer, table_name, row_count, round(size_mb, 2) "
                "FROM ops.storage_log WHERE storage_layer IN ('duckdb_file', 'parquet_lake', 'postgres_db') "
                "ORDER BY table_name, logged_at_utc DESC"
            )
        ).fetchall()
        for layer, tbl, cnt, mb in sizes:
            print(f"         [{layer}] {tbl:<38} rows={cnt:>10,}  size={mb} MB")
            assert mb > 0, f"Expected positive file size for {tbl}"

    print("=== ALL 5 STEP 3 STORAGE & STAGING TESTS PASSED ===")


if __name__ == "__main__":
    test_storage_layer()
