"""
Phase 3 (Milestone 4): EET Query Optimization, Hourly Thermal Exposure Aggregation,
Hive-Partitioned Parquet Lakehouse & Benchmark Telemetry (`ops.query_log`).
"""
import os
import shutil
import time
import duckdb
from sqlalchemy import text
from proj_config import BASE, EET_DUCKDB_PATH
from proj_db import engine, init_db

PARQUET_EET_DIR = os.path.join(BASE, "warehouse", "parquet_eet")

SUMMARY_DDL = """
-- 1. Hourly Thermal Exposure Table (Explicit Phase 3 DE Requirement — Monthly x Hour x Zone/Vehicle grain)
CREATE OR REPLACE TABLE agg_eet_hourly_thermal_exposure AS
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.year,
    f.event_hour,
    f.warehouse_key,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    f.storage_zone_key,
    z.storage_zone_id,
    f.vehicle_key,
    v.vehicle_id,
    v.vehicle_type,
    j.asset_type,
    dev.storage_condition,
    CASE WHEN dev.storage_condition LIKE 'Cold%' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(CASE WHEN j.alert_severity = 'Warning' THEN 1 ELSE 0 END) AS warning_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    ROUND(AVG(f.temperature_c), 2) AS avg_temp_c,
    ROUND(MAX(f.temperature_c), 2) AS peak_temp_c,
    ROUND(MIN(f.temperature_c), 2) AS min_temp_c,
    ROUND(MAX(f.temp_deviation_c), 2) AS max_temp_dev_c,
    ROUND(AVG(f.relative_humidity_pct), 2) AS avg_humidity_pct,
    ROUND(MAX(f.shock_g), 3) AS max_shock_g,
    ROUND(SUM(f.exposure_duration_hours), 2) AS total_exposure_hrs
FROM fact_iot_telemetry f
JOIN dim_date d ON d.date_key = f.event_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15;

-- 2. Monthly Excursion & Compliance Summary by Hub, Zone & Storage Regime
CREATE OR REPLACE TABLE agg_eet_excursion_heatmap AS
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.year,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    z.storage_zone_id,
    dev.storage_condition,
    j.asset_type,
    j.alert_severity,
    j.excursion_type,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    ROUND(MAX(f.temperature_c), 2) AS peak_temp_c,
    ROUND(MAX(f.temp_deviation_c), 2) AS max_temp_dev_c,
    ROUND(SUM(f.exposure_duration_hours), 2) AS total_exposure_hrs
FROM fact_iot_telemetry f
JOIN dim_date d ON d.date_key = f.event_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1,2,3,4,5,6,7,8,9,10;

-- 3. Carrier OTIF, Freight Efficiency & Correlated IoT Breaches
CREATE OR REPLACE TABLE agg_eet_carrier_otif_trace AS
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    c.carrier_id,
    c.carrier_name,
    c.transport_mode,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    f.cold_chain_required_flag,
    COUNT(*) AS total_shipments,
    SUM(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) AS otif_shipments,
    SUM(CASE WHEN f.on_time_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS on_time_shipments,
    SUM(CASE WHEN f.in_full_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS in_full_shipments,
    SUM(CASE WHEN f.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS iot_breached_shipments,
    SUM(f.iot_excursion_count) AS total_iot_excursions,
    SUM(f.iot_critical_count) AS total_iot_critical,
    SUM(f.shipped_quantity_packs) AS shipped_packs,
    SUM(f.received_quantity_packs) AS received_packs,
    SUM(f.damaged_quantity_packs) AS damaged_packs,
    ROUND(SUM(f.freight_cost_usd), 2) AS total_freight_usd,
    ROUND(SUM(f.transit_hours), 2) AS sum_transit_hrs,
    ROUND(SUM(f.distance_miles), 2) AS sum_distance_miles
FROM fact_traceability_delivery f
JOIN dim_date d ON d.date_key = f.dispatch_date_key
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
GROUP BY 1,2,3,4,5,6,7,8;

-- 4. Batch / Shipment End-to-End Traceability Compliance Audit Table
CREATE OR REPLACE TABLE agg_eet_batch_compliance_audit AS
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    j.asset_type,
    CASE WHEN j.asset_type = 'WarehouseZone' THEN z.storage_zone_id ELSE v.vehicle_id END AS monitored_asset,
    c.carrier_name,
    m.medicine_id,
    m.med_name,
    m.disease_category,
    CASE WHEN dev.storage_condition LIKE 'Cold%' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
    dev.storage_condition,
    COALESCE(f.production_batch_id, z.storage_zone_id) AS batch_or_zone_ref,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    ROUND(MAX(f.temperature_c), 2) AS peak_temp_c,
    ROUND(MAX(f.temp_deviation_c), 2) AS max_temp_dev_c,
    ROUND(MAX(f.shock_g), 3) AS max_shock_g,
    ROUND(SUM(f.exposure_duration_hours), 2) AS exposure_hrs
FROM fact_iot_telemetry f
JOIN dim_date d ON d.date_key = f.event_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1,2,3,4,5,6,7,8,9,10,11,12,13;
"""

INDEX_STMTS = [
    "CREATE INDEX IF NOT EXISTS idx_eet_iot_date ON fact_iot_telemetry(event_date_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_iot_wh ON fact_iot_telemetry(warehouse_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_iot_zone ON fact_iot_telemetry(storage_zone_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_iot_veh ON fact_iot_telemetry(vehicle_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_iot_dev ON fact_iot_telemetry(device_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_iot_junk ON fact_iot_telemetry(eet_junk_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_deliv_date ON fact_traceability_delivery(dispatch_date_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_deliv_car ON fact_traceability_delivery(carrier_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_deliv_wh ON fact_traceability_delivery(warehouse_key)",
    "CREATE INDEX IF NOT EXISTS idx_eet_wh_snap ON fact_warehouse_traceability(snapshot_date_key)",
]

BENCHMARKS = [
    (
        "EET_Q1_Monthly_Excursions",
        """SELECT strftime(d.full_date, '%Y-%m') AS ym, j.asset_type, COUNT(*) AS r, SUM(f.excursion_count) AS ex, ROUND(SUM(f.exposure_duration_hours),2) AS hrs
           FROM fact_iot_telemetry f JOIN dim_date d ON d.date_key=f.event_date_key JOIN dim_eet_junk j ON j.eet_junk_key=f.eet_junk_key
           GROUP BY 1,2 ORDER BY 1,2""",
        """SELECT year_month AS ym, asset_type, SUM(total_readings) AS r, SUM(excursion_events) AS ex, ROUND(SUM(total_exposure_hrs),2) AS hrs
           FROM agg_eet_excursion_heatmap GROUP BY 1,2 ORDER BY 1,2""",
    ),
    (
        "EET_Q2_Zone_Heatmap",
        """SELECT w.warehouse_id, z.storage_zone_id, dev.storage_condition, SUM(f.excursion_count) AS ex, SUM(CASE WHEN j.alert_severity='Critical' THEN 1 ELSE 0 END) AS crit
           FROM fact_iot_telemetry f JOIN dim_warehouse w ON w.warehouse_key=f.warehouse_key JOIN dim_storage_zone z ON z.storage_zone_key=f.storage_zone_key
           JOIN dim_device dev ON dev.device_key=f.device_key JOIN dim_eet_junk j ON j.eet_junk_key=f.eet_junk_key
           GROUP BY 1,2,3 ORDER BY ex DESC, warehouse_id""",
        """SELECT warehouse_id, storage_zone_id, storage_condition, SUM(excursion_events) AS ex, SUM(critical_events) AS crit
           FROM agg_eet_excursion_heatmap GROUP BY 1,2,3 ORDER BY ex DESC, warehouse_id""",
    ),
    (
        "EET_Q3_Carrier_OTIF_Trace",
        """SELECT c.carrier_id, c.carrier_name, COUNT(*) AS shp, SUM(CASE WHEN f.otif_flag='Y' THEN 1 ELSE 0 END) AS otif,
           ROUND(SUM(f.freight_cost_usd),2) AS freight, SUM(f.iot_excursion_count) AS iot_ex
           FROM fact_traceability_delivery f JOIN dim_carrier c ON c.carrier_key=f.carrier_key GROUP BY 1,2 ORDER BY freight DESC""",
        """SELECT carrier_id, carrier_name, SUM(total_shipments) AS shp, SUM(otif_shipments) AS otif,
           ROUND(SUM(total_freight_usd),2) AS freight, SUM(total_iot_excursions) AS iot_ex
           FROM agg_eet_carrier_otif_trace GROUP BY 1,2 ORDER BY freight DESC""",
    ),
    (
        "EET_Q4_Hourly_Thermal_Exposure",
        """SELECT f.event_hour, j.asset_type, COUNT(*) AS r, SUM(f.excursion_count) AS ex, ROUND(SUM(f.exposure_duration_hours),2) AS hrs
           FROM fact_iot_telemetry f JOIN dim_eet_junk j ON j.eet_junk_key=f.eet_junk_key GROUP BY 1,2 ORDER BY 1,2""",
        """SELECT event_hour, asset_type, SUM(total_readings) AS r, SUM(excursion_events) AS ex, ROUND(SUM(total_exposure_hrs),2) AS hrs
           FROM agg_eet_hourly_thermal_exposure GROUP BY 1,2 ORDER BY 1,2""",
    ),
]


def _log_query(qname: str, variant: str, exec_ms: float, row_count: int):
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO ops.query_log(query_name, variant, exec_ms, row_count, status) "
                "VALUES (:q, :v, :ms, :rc, 'ok')"
            ),
            {"q": qname, "v": variant, "ms": round(exec_ms, 3), "rc": int(row_count)},
        )


def run():
    init_db()
    con = duckdb.connect(EET_DUCKDB_PATH)
    try:
        con.execute(SUMMARY_DDL)
        for stmt in INDEX_STMTS:
            con.execute(stmt)

        # Export Hive-partitioned Snappy Parquet lakehouse by (event_year, event_month)
        if os.path.exists(PARQUET_EET_DIR):
            shutil.rmtree(PARQUET_EET_DIR)
        os.makedirs(PARQUET_EET_DIR, exist_ok=True)
        con.execute(
            f"""
            COPY (
                SELECT
                    f.*,
                    d.year AS event_year,
                    d.month_number AS event_month
                FROM fact_iot_telemetry f
                JOIN dim_date d ON d.date_key = f.event_date_key
            ) TO '{PARQUET_EET_DIR}' (FORMAT PARQUET, COMPRESSION SNAPPY, PARTITION_BY (event_year, event_month))
            """
        )

        # Benchmark all 4 queries (warm-up + timed avg of 3 runs)
        results = []
        for qname, raw_sql, opt_sql in BENCHMARKS:
            # Raw
            con.execute(raw_sql).fetchall()
            t0 = time.perf_counter()
            for _ in range(3):
                raw_rows = con.execute(raw_sql).fetchall()
            raw_ms = (time.perf_counter() - t0) * 1000.0 / 3.0

            # Optimized
            con.execute(opt_sql).fetchall()
            t0 = time.perf_counter()
            for _ in range(3):
                opt_rows = con.execute(opt_sql).fetchall()
            opt_ms = (time.perf_counter() - t0) * 1000.0 / 3.0

            assert len(raw_rows) == len(opt_rows), f"Row mismatch on {qname}: raw={len(raw_rows)} vs opt={len(opt_rows)}"
            _log_query(qname, "raw", raw_ms, len(raw_rows))
            _log_query(qname, "optimized", opt_ms, len(opt_rows))
            speedup = raw_ms / max(opt_ms, 0.01)
            results.append((qname, raw_ms, opt_ms, speedup, len(opt_rows)))
            print(f"[EET BENCH] {qname}: raw={raw_ms:.2f}ms -> opt={opt_ms:.2f}ms ({speedup:.2f}x faster, rows={len(opt_rows)})")

        # Compute compression ratio
        ddb_mb = os.path.getsize(EET_DUCKDB_PATH) / 1048576.0
        pq_mb = sum(
            os.path.getsize(os.path.join(r, fn))
            for r, _, fns in os.walk(PARQUET_EET_DIR)
            for fn in fns
        ) / 1048576.0
        print(f"[EET PARQUET] DuckDB={ddb_mb:.2f} MB vs Hive Parquet={pq_mb:.2f} MB ({ddb_mb / max(pq_mb, 0.01):.2f}x smaller)")
        return results
    finally:
        con.close()


if __name__ == "__main__":
    run()
