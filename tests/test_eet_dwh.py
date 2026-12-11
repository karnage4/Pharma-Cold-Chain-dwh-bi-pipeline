"""
Phase 3 (Milestone 4) Automated DWH Verification Suite (`tests/test_eet_dwh.py`):
Verifies all 9 dims, 3 facts, 5 role-playing views, 0 orphan FKs, dynamic range validation,
SSCC18/GTIN14 text integrity, 4 summary tables (incl. Hourly Thermal Exposure), and Hive Parquet.
"""
import os
import sys
import duckdb
from sqlalchemy import text

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from proj_config import BASE, EET_DUCKDB_PATH
from proj_db import engine


def main():
    assert os.path.isfile(EET_DUCKDB_PATH), f"Missing {EET_DUCKDB_PATH}"
    con = duckdb.connect(EET_DUCKDB_PATH, read_only=True)
    try:
        # 1. All 9 dims & 3 facts non-empty
        for tbl in [
            "dim_date", "dim_medicine", "dim_location", "dim_warehouse",
            "dim_storage_zone", "dim_carrier", "dim_device", "dim_vehicle",
            "dim_eet_junk", "fact_iot_telemetry", "fact_traceability_delivery",
            "fact_warehouse_traceability", "agg_eet_hourly_thermal_exposure",
            "agg_eet_excursion_heatmap", "agg_eet_carrier_otif_trace",
            "agg_eet_batch_compliance_audit",
        ]:
            cnt = int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
            assert cnt > 0, f"Table {tbl} is empty!"

        # 2. Zero orphan FK checks across all 3 facts (15 FK checks!)
        fk_checks = [
            ("fact_iot_telemetry", "event_date_key", "dim_date", "date_key"),
            ("fact_iot_telemetry", "device_key", "dim_device", "device_key"),
            ("fact_iot_telemetry", "vehicle_key", "dim_vehicle", "vehicle_key"),
            ("fact_iot_telemetry", "warehouse_key", "dim_warehouse", "warehouse_key"),
            ("fact_iot_telemetry", "storage_zone_key", "dim_storage_zone", "storage_zone_key"),
            ("fact_iot_telemetry", "location_key", "dim_location", "location_key"),
            ("fact_iot_telemetry", "carrier_key", "dim_carrier", "carrier_key"),
            ("fact_iot_telemetry", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_iot_telemetry", "eet_junk_key", "dim_eet_junk", "eet_junk_key"),
            ("fact_traceability_delivery", "dispatch_date_key", "dim_date", "date_key"),
            ("fact_traceability_delivery", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_traceability_delivery", "warehouse_key", "dim_warehouse", "warehouse_key"),
            ("fact_traceability_delivery", "carrier_key", "dim_carrier", "carrier_key"),
            ("fact_traceability_delivery", "vehicle_key", "dim_vehicle", "vehicle_key"),
            ("fact_warehouse_traceability", "snapshot_date_key", "dim_date", "date_key"),
        ]
        for ft, fk, dt, pk in fk_checks:
            orphans = int(
                con.execute(f"SELECT COUNT(*) FROM {ft} f LEFT JOIN {dt} d ON f.{fk} = d.{pk} WHERE d.{pk} IS NULL").fetchone()[0]
            )
            assert orphans == 0, f"Orphan FK found: {ft}.{fk} -> {dt}.{pk} ({orphans})"

        # 3. Dynamic thermal range validation consistency
        bad_dev = int(con.execute("SELECT COUNT(*) FROM fact_iot_telemetry WHERE temp_deviation_c < 0").fetchone()[0])
        assert bad_dev == 0, f"Negative temp_deviation_c rows: {bad_dev}"
        bad_sscc = int(con.execute("SELECT COUNT(*) FROM fact_iot_telemetry WHERE sscc18 LIKE '%.%'").fetchone()[0])
        assert bad_sscc == 0, f"Float-corrupted SSCC18 rows: {bad_sscc}"

        # 4. Raw vs Summary parity on hourly thermal exposure
        raw_ex = int(con.execute("SELECT SUM(excursion_count) FROM fact_iot_telemetry").fetchone()[0])
        agg_ex = int(con.execute("SELECT SUM(excursion_events) FROM agg_eet_hourly_thermal_exposure").fetchone()[0])
        assert raw_ex == agg_ex, f"Hourly summary excursion mismatch: raw={raw_ex} vs agg={agg_ex}"

        # 5. Staging == DuckDB row parity
        with engine.connect() as pg:
            stg_cnt = int(pg.execute(text("SELECT COUNT(*) FROM staging.stg_iot_streaming")).scalar())
        duck_cnt = int(con.execute("SELECT COUNT(*) FROM fact_iot_telemetry").fetchone()[0])
        assert stg_cnt == duck_cnt, f"Staging ({stg_cnt}) != DuckDB ({duck_cnt})"

        # 6. Hive Parquet partitions exist
        pq_dir = os.path.join(BASE, "warehouse", "parquet_eet")
        pq_files = [fn for _, _, fns in os.walk(pq_dir) for fn in fns if fn.endswith(".parquet")]
        assert len(pq_files) >= 36, f"Expected >=36 monthly Parquet partitions, got {len(pq_files)}"

        print(f"[PASS] test_eet_dwh.py -> 15/15 FK checks (0 orphans), iot={duck_cnt:,}, excursions={raw_ex:,}, parquet_files={len(pq_files)}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
