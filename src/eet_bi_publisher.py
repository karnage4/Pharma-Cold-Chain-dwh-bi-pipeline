"""
Phase 3 (Milestone 4): Gold EET BI Serving Layer Publisher (`warehouse/eet.duckdb` -> PostgreSQL `mart_eet.*`)
Publishes 7 conformed slicer dimensions + 4 Gold BI cubes into PostgreSQL `mart_eet.*`
and logs timestamped KPI snapshots into `ops.eet_refresh_log` for Power BI Desktop refreshes.
"""
import time
import duckdb
import pandas as pd
from sqlalchemy import Date, text
from proj_config import EET_DUCKDB_PATH
from proj_db import engine, init_db


TELEMETRY_MONTHLY_CUBE_SQL = """
SELECT
    d.year,
    d.quarter,
    d.month_number,
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.season,
    w.warehouse_id,
    w.warehouse_name,
    l.city,
    l.region,
    j.asset_type,
    CASE WHEN dev.storage_condition LIKE 'Cold%' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
    dev.storage_condition,
    j.alert_severity,
    j.excursion_type,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(CASE WHEN j.alert_severity = 'Warning' THEN 1 ELSE 0 END) AS warning_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    SUM(CASE WHEN j.door_open_flag = 'Y' THEN 1 ELSE 0 END) AS door_open_events,
    SUM(CASE WHEN j.late_arrival_flag = 'Y' THEN 1 ELSE 0 END) AS late_arrival_events,
    CAST(SUM(f.exposure_duration_hours) AS DOUBLE) AS exposure_duration_hours,
    CAST(SUM(f.temperature_c) AS DOUBLE) AS sum_temp_c,
    CAST(MAX(f.temperature_c) AS DOUBLE) AS peak_temp_c,
    CAST(SUM(f.temp_deviation_c) AS DOUBLE) AS sum_temp_deviation_c,
    CAST(MAX(f.temp_deviation_c) AS DOUBLE) AS max_temp_deviation_c,
    CAST(SUM(f.relative_humidity_pct) AS DOUBLE) AS sum_humidity_pct,
    CAST(MAX(f.shock_g) AS DOUBLE) AS max_shock_g,
    CAST(SUM(f.data_latency_seconds) AS DOUBLE) AS sum_latency_sec,
    COUNT(DISTINCT f.device_key) AS active_devices
FROM fact_iot_telemetry f
JOIN dim_date d ON d.date_key = f.event_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1,2,3,4,5,6,7,8,9,10,11,12,13,14
"""

EXCURSION_HEATMAP_CUBE_SQL = """
SELECT
    d.year,
    strftime(d.full_date, '%Y-%m') AS year_month,
    f.event_hour,
    CASE
        WHEN f.event_hour BETWEEN 0 AND 5 THEN '00-05 Night'
        WHEN f.event_hour BETWEEN 6 AND 11 THEN '06-11 Morning'
        WHEN f.event_hour BETWEEN 12 AND 17 THEN '12-17 Afternoon'
        ELSE '18-23 Evening'
    END AS time_band,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    j.asset_type,
    CASE WHEN j.asset_type = 'WarehouseZone' THEN z.storage_zone_id ELSE v.vehicle_id END AS asset_unit_id,
    v.vehicle_type,
    CASE WHEN dev.storage_condition LIKE 'Cold%' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
    dev.storage_condition,
    j.alert_severity,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    CAST(SUM(f.exposure_duration_hours) AS DOUBLE) AS exposure_duration_hours,
    CAST(MAX(f.temperature_c) AS DOUBLE) AS peak_temp_c,
    CAST(MAX(f.temp_deviation_c) AS DOUBLE) AS max_temp_deviation_c,
    CAST(MAX(f.shock_g) AS DOUBLE) AS max_shock_g
FROM fact_iot_telemetry f
JOIN dim_date d ON d.date_key = f.event_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1,2,3,4,5,6,7,8,9,10,11,12,13
"""

CARRIER_OTIF_CUBE_SQL = """
SELECT
    d.year,
    strftime(d.full_date, '%Y-%m') AS year_month,
    c.carrier_id,
    c.carrier_name,
    c.transport_mode,
    v.vehicle_id,
    v.vehicle_type,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    f.cold_chain_required_flag AS cold_chain_flag,
    COUNT(*) AS total_shipments,
    SUM(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) AS otif_shipments,
    SUM(CASE WHEN f.on_time_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS on_time_shipments,
    SUM(CASE WHEN f.in_full_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS in_full_shipments,
    SUM(CASE WHEN f.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS iot_breached_shipments,
    SUM(f.iot_excursion_count) AS total_iot_excursions,
    SUM(f.iot_critical_count) AS total_iot_critical,
    CAST(SUM(f.shipped_quantity_packs) AS BIGINT) AS shipped_packs,
    CAST(SUM(f.received_quantity_packs) AS BIGINT) AS received_packs,
    CAST(SUM(f.damaged_quantity_packs) AS BIGINT) AS damaged_packs,
    CAST(SUM(f.freight_cost_usd) AS DOUBLE) AS freight_cost_usd,
    CAST(SUM(f.transit_hours) AS DOUBLE) AS sum_transit_hours,
    CAST(SUM(f.distance_miles) AS DOUBLE) AS sum_distance_miles,
    CAST(SUM(f.iot_exposure_hours) AS DOUBLE) AS iot_exposure_hours
FROM fact_traceability_delivery f
JOIN dim_date d ON d.date_key = f.dispatch_date_key
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
GROUP BY 1,2,3,4,5,6,7,8,9,10,11
"""

BATCH_TRACEABILITY_CUBE_SQL = """
SELECT
    d.year,
    strftime(d.full_date, '%Y-%m') AS year_month,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    j.asset_type,
    CASE WHEN j.asset_type = 'WarehouseZone' THEN z.storage_zone_id ELSE v.vehicle_id END AS asset_unit_id,
    c.carrier_name,
    m.medicine_id,
    m.med_name,
    m.disease_category,
    CASE WHEN dev.storage_condition LIKE 'Cold%' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
    dev.storage_condition,
    j.alert_severity,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    CAST(MAX(f.temperature_c) AS DOUBLE) AS peak_temp_c,
    CAST(MAX(f.temp_deviation_c) AS DOUBLE) AS max_temp_deviation_c,
    CAST(MAX(f.shock_g) AS DOUBLE) AS max_shock_g,
    CAST(SUM(f.exposure_duration_hours) AS DOUBLE) AS exposure_duration_hours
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
GROUP BY 1,2,3,4,5,6,7,8,9,10,11,12,13,14
"""


def publish_eet_bi_mart(run_label: str = "eet_manual_refresh"):
    t0 = time.perf_counter()
    init_db()

    con = duckdb.connect(EET_DUCKDB_PATH, read_only=True)
    try:
        df_tel = con.execute(TELEMETRY_MONTHLY_CUBE_SQL).fetchdf()
        df_heat = con.execute(EXCURSION_HEATMAP_CUBE_SQL).fetchdf()
        df_car = con.execute(CARRIER_OTIF_CUBE_SQL).fetchdf()
        df_batch = con.execute(BATCH_TRACEABILITY_CUBE_SQL).fetchdf()

        # Headline KPI snapshot directly from DuckDB facts for ops.eet_refresh_log
        kpi_iot = con.execute(
            """
            SELECT
                MIN(d.full_date)::VARCHAR AS min_date,
                MAX(d.full_date)::VARCHAR AS max_date,
                COUNT(DISTINCT strftime(d.full_date, '%Y-%m')) AS distinct_months,
                COUNT(*) AS iot_rows,
                SUM(f.excursion_count) AS total_excursions,
                SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_excursions,
                SUM(f.temp_breach_count) AS temp_breaches,
                SUM(f.humidity_breach_count) AS humidity_breaches,
                SUM(f.shock_breach_count) AS shock_breaches,
                ROUND(100.0 * (COUNT(*) - SUM(f.excursion_count)) / NULLIF(COUNT(*), 0), 4) AS compliance_rate_pct,
                ROUND(AVG(CASE WHEN f.temp_deviation_c > 0 THEN f.temp_deviation_c END), 3) AS avg_temp_dev_c,
                ROUND(SUM(f.exposure_duration_hours), 2) AS total_exposure_hrs
            FROM fact_iot_telemetry f
            JOIN dim_date d ON d.date_key = f.event_date_key
            JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
            """
        ).fetchone()
        kpi_deliv = con.execute(
            """
            SELECT
                COUNT(*) AS delivery_rows,
                ROUND(100.0 * SUM(CASE WHEN otif_flag = 'Y' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 4) AS delivery_otif_pct,
                ROUND(SUM(freight_cost_usd), 2) AS total_freight_usd
            FROM fact_traceability_delivery
            """
        ).fetchone()
        wh_rows = int(con.execute("SELECT COUNT(*) FROM fact_warehouse_traceability").fetchone()[0] or 0)
        wh_dim = con.execute(
            """
            SELECT w.warehouse_id, w.warehouse_name, l.city, l.region
            FROM dim_warehouse w JOIN dim_location l ON l.location_key = w.location_key
            ORDER BY w.warehouse_id
            """
        ).fetchdf()
    finally:
        con.close()

    # Build 7 Conformed Slicer Dimensions (strict single-path relationships for Power BI!)
    all_yms = sorted(set(df_tel["year_month"].tolist()) | set(df_car["year_month"].tolist()))
    dim_ym = pd.DataFrame({
        "year_month": all_yms,
        "year": [int(ym.split("-")[0]) for ym in all_yms],
        "month_number": [int(ym.split("-")[1]) for ym in all_yms],
        "month_sort": [int(ym.replace("-", "")) for ym in all_yms],
        "month_date": [pd.Timestamp(f"{ym}-01").date() for ym in all_yms],
    })
    dim_year = pd.DataFrame({"year": sorted(dim_ym["year"].unique().tolist())})
    dim_region = pd.DataFrame({"region": sorted(wh_dim["region"].dropna().unique().tolist())})
    dim_warehouse = wh_dim.drop_duplicates("warehouse_id").reset_index(drop=True)
    dim_coldchain = pd.DataFrame([
        {"cold_chain_flag": "Y", "storage_label": "Cold-Chain (2-8 C)"},
        {"cold_chain_flag": "N", "storage_label": "Ambient (15-25 C)"},
    ])
    dim_asset_type = pd.DataFrame([
        {"asset_type": "WarehouseZone", "asset_label": "Warehouse Zone"},
        {"asset_type": "Shipment", "asset_label": "In-Transit Vehicle"},
    ])
    dim_severity = pd.DataFrame([
        {"alert_severity": "Critical", "severity_sort": 1},
        {"alert_severity": "Warning", "severity_sort": 2},
        {"alert_severity": "Normal", "severity_sort": 3},
    ])

    # Atomic replace into PostgreSQL `mart_eet.*`
    with engine.begin() as conn:
        dim_year.to_sql("dim_year", conn, schema="mart_eet", if_exists="replace", index=False)
        dim_ym.to_sql("dim_year_month", conn, schema="mart_eet", if_exists="replace", index=False, dtype={"month_date": Date()})
        dim_region.to_sql("dim_region", conn, schema="mart_eet", if_exists="replace", index=False)
        dim_warehouse.to_sql("dim_warehouse", conn, schema="mart_eet", if_exists="replace", index=False)
        dim_coldchain.to_sql("dim_coldchain", conn, schema="mart_eet", if_exists="replace", index=False)
        dim_asset_type.to_sql("dim_asset_type", conn, schema="mart_eet", if_exists="replace", index=False)
        dim_severity.to_sql("dim_severity", conn, schema="mart_eet", if_exists="replace", index=False)

        df_tel.to_sql("telemetry_monthly_cube", conn, schema="mart_eet", if_exists="replace", index=False)
        df_heat.to_sql("excursion_heatmap_cube", conn, schema="mart_eet", if_exists="replace", index=False)
        df_car.to_sql("carrier_otif_cube", conn, schema="mart_eet", if_exists="replace", index=False)
        df_batch.to_sql("batch_traceability_cube", conn, schema="mart_eet", if_exists="replace", index=False)

        dur = round(time.perf_counter() - t0, 3)
        conn.execute(
            text(
                """
                INSERT INTO ops.eet_refresh_log(
                    run_label, min_date, max_date, distinct_months,
                    iot_rows, delivery_rows, warehouse_rows,
                    total_excursions, critical_excursions,
                    temp_breaches, humidity_breaches, shock_breaches,
                    compliance_rate_pct, delivery_otif_pct,
                    avg_temp_deviation_c, total_freight_cost_usd, total_exposure_hours, refresh_duration_sec
                ) VALUES (
                    :lbl, :mind, :maxd, :dmos,
                    :iotr, :delr, :whr,
                    :tex, :cex, :tb, :hb, :sb,
                    :comp, :otif, :adev, :frt, :exph, :dur
                )
                """
            ),
            {
                "lbl": run_label,
                "mind": kpi_iot[0],
                "maxd": kpi_iot[1],
                "dmos": int(kpi_iot[2] or 0),
                "iotr": int(kpi_iot[3] or 0),
                "delr": int(kpi_deliv[0] or 0),
                "whr": wh_rows,
                "tex": int(kpi_iot[4] or 0),
                "cex": int(kpi_iot[5] or 0),
                "tb": int(kpi_iot[6] or 0),
                "hb": int(kpi_iot[7] or 0),
                "sb": int(kpi_iot[8] or 0),
                "comp": float(kpi_iot[9] or 0.0),
                "otif": float(kpi_deliv[1] or 0.0),
                "adev": float(kpi_iot[10] or 0.0),
                "frt": float(kpi_deliv[2] or 0.0),
                "exph": float(kpi_iot[11] or 0.0),
                "dur": dur,
            },
        )

    print(
        f"[EET BI MART PUBLISHED] {run_label} in {dur:.2f}s | "
        f"months={kpi_iot[2]} ({kpi_iot[0]}..{kpi_iot[1]}), iot={kpi_iot[3]:,}, "
        f"excursions={kpi_iot[4]:,} (crit={kpi_iot[5]:,}), compliance={kpi_iot[9]:.2f}%, otif={kpi_deliv[1]:.2f}%"
    )


if __name__ == "__main__":
    publish_eet_bi_mart()
