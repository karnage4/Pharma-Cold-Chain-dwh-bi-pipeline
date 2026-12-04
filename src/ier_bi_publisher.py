"""
Phase 2 (Milestone 3): Gold IER BI Serving Layer Publisher (DuckDB warehouse/ier.duckdb -> PostgreSQL mart_ier.*)
Publishes 6 conformed slicer dimensions + 4 monthly-grain Gold BI cubes into PostgreSQL `mart_ier.*`
and logs timestamped snapshots into `ops.ier_refresh_log` for Power BI Desktop Import refreshes.
"""
import time
import duckdb
import pandas as pd
from sqlalchemy import Date, text
from proj_config import IER_DUCKDB_PATH
from proj_db import engine, init_db


WAREHOUSE_STOCK_CUBE_SQL = """
WITH month_bounds AS (
    SELECT
        strftime(d.full_date, '%Y-%m') AS ym,
        MAX(f.snapshot_date_key) AS eom_date_key,
        COUNT(DISTINCT f.snapshot_date_key) AS month_snap_days
    FROM fact_warehouse_inventory_snapshot f
    JOIN dim_date d ON d.date_key = f.snapshot_date_key
    GROUP BY 1
)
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
    m.cold_chain_flag,
    j.expiry_risk_band,
    j.stock_health_status,
    COUNT(*) AS lot_snapshots,
    CAST(MAX(mb.month_snap_days) AS INT) AS month_snap_days,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.closing_quantity_packs ELSE 0 END) AS BIGINT) AS eom_closing_packs,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.inventory_value_usd ELSE 0 END) AS DOUBLE) AS eom_inventory_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_30d_value_usd ELSE 0 END) AS DOUBLE) AS eom_at_risk_30d_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_60d_value_usd ELSE 0 END) AS DOUBLE) AS eom_at_risk_60d_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_90d_value_usd ELSE 0 END) AS DOUBLE) AS eom_at_risk_90d_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.expired_loss_value_usd ELSE 0 END) AS DOUBLE) AS eom_expired_loss_value_usd,
    CAST(SUM(f.inventory_value_usd) / NULLIF(MAX(mb.month_snap_days), 0) AS DOUBLE) AS avg_daily_inventory_value_usd,
    CAST(SUM(f.at_risk_90d_value_usd) / NULLIF(MAX(mb.month_snap_days), 0) AS DOUBLE) AS avg_daily_at_risk_90d_value_usd,
    CAST(SUM(f.closing_quantity_packs) AS BIGINT) AS closing_packs,
    CAST(SUM(f.available_quantity_packs) AS BIGINT) AS available_packs,
    CAST(SUM(f.quarantine_quantity_packs) AS BIGINT) AS quarantine_packs,
    CAST(SUM(f.expired_quantity_packs) AS BIGINT) AS expired_packs,
    CAST(SUM(f.damaged_quantity_packs) AS BIGINT) AS damaged_packs,
    CAST(SUM(f.allocated_bin_capacity_packs) AS BIGINT) AS allocated_bin_packs,
    CAST(SUM(f.inventory_value_usd) AS DOUBLE) AS inventory_value_usd,
    CAST(SUM(f.at_risk_30d_value_usd) AS DOUBLE) AS at_risk_30d_value_usd,
    CAST(SUM(f.at_risk_60d_value_usd) AS DOUBLE) AS at_risk_60d_value_usd,
    CAST(SUM(f.at_risk_90d_value_usd) AS DOUBLE) AS at_risk_90d_value_usd,
    CAST(SUM(f.expired_loss_value_usd) AS DOUBLE) AS expired_loss_value_usd,
    CAST(SUM(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS stockout_events,
    CAST(SUM(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS overstock_events,
    CAST(SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS fefo_compliant_events,
    CAST(SUM(CASE WHEN j.near_expiry_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS near_expiry_events,
    CAST(SUM(f.bin_utilization_pct) AS DOUBLE) AS sum_bin_util_pct,
    CAST(SUM(f.dock_to_stock_hours) AS DOUBLE) AS sum_dock_to_stock_hrs,
    CAST(SUM(f.order_picking_accuracy_pct) AS DOUBLE) AS sum_picking_acc_pct,
    CAST(SUM(f.days_to_expiry) AS BIGINT) AS sum_days_to_expiry
FROM fact_warehouse_inventory_snapshot f
JOIN dim_date d ON d.date_key = f.snapshot_date_key
JOIN month_bounds mb ON mb.ym = strftime(d.full_date, '%Y-%m')
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
"""

EXPIRY_DISEASE_CUBE_SQL = """
WITH month_bounds AS (
    SELECT
        strftime(d.full_date, '%Y-%m') AS ym,
        MAX(f.snapshot_date_key) AS eom_date_key,
        COUNT(DISTINCT f.snapshot_date_key) AS month_snap_days
    FROM fact_warehouse_inventory_snapshot f
    JOIN dim_date d ON d.date_key = f.snapshot_date_key
    GROUP BY 1
)
SELECT
    d.year,
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.season,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    m.medicine_id,
    m.med_name,
    m.disease_category,
    m.therapeutic_class,
    m.cold_chain_flag,
    j.expiry_risk_band,
    COUNT(*) AS lot_snapshots,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.closing_quantity_packs ELSE 0 END) AS BIGINT) AS eom_closing_packs,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.inventory_value_usd ELSE 0 END) AS DOUBLE) AS eom_inventory_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_30d_value_usd ELSE 0 END) AS DOUBLE) AS eom_at_risk_30d_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_60d_value_usd ELSE 0 END) AS DOUBLE) AS eom_at_risk_60d_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_90d_value_usd ELSE 0 END) AS DOUBLE) AS eom_at_risk_90d_value_usd,
    CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.expired_loss_value_usd ELSE 0 END) AS DOUBLE) AS eom_expired_loss_value_usd,
    CAST(SUM(f.inventory_value_usd) / NULLIF(MAX(mb.month_snap_days), 0) AS DOUBLE) AS avg_daily_inventory_value_usd,
    CAST(SUM(f.at_risk_90d_value_usd) / NULLIF(MAX(mb.month_snap_days), 0) AS DOUBLE) AS avg_daily_at_risk_90d_value_usd,
    CAST(SUM(f.closing_quantity_packs) AS BIGINT) AS closing_packs,
    CAST(SUM(f.inventory_value_usd) AS DOUBLE) AS inventory_value_usd,
    CAST(SUM(f.at_risk_30d_value_usd) AS DOUBLE) AS at_risk_30d_value_usd,
    CAST(SUM(f.at_risk_60d_value_usd) AS DOUBLE) AS at_risk_60d_value_usd,
    CAST(SUM(f.at_risk_90d_value_usd) AS DOUBLE) AS at_risk_90d_value_usd,
    CAST(SUM(f.expired_loss_value_usd) AS DOUBLE) AS expired_loss_value_usd,
    CAST(SUM(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS stockout_events,
    CAST(SUM(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS overstock_events,
    CAST(SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS fefo_compliant_events
FROM fact_warehouse_inventory_snapshot f
JOIN dim_date d ON d.date_key = f.snapshot_date_key
JOIN month_bounds mb ON mb.ym = strftime(d.full_date, '%Y-%m')
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
"""

REPLENISHMENT_CUBE_SQL = """
SELECT
    d.year,
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.season,
    w.warehouse_id,
    w.warehouse_name,
    l.region,
    p.plant_id,
    p.plant_name,
    c.carrier_id,
    c.carrier_name,
    c.transport_mode,
    m.cold_chain_flag,
    m.disease_category,
    COUNT(*) AS shipment_lines,
    CAST(SUM(CASE WHEN f.on_time_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS on_time_lines,
    CAST(SUM(CASE WHEN f.in_full_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS in_full_lines,
    CAST(SUM(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT) AS otif_lines,
    CAST(SUM(f.shipped_quantity_packs) AS BIGINT) AS shipped_packs,
    CAST(SUM(f.received_quantity_packs) AS BIGINT) AS received_packs,
    CAST(SUM(f.damaged_quantity_packs) AS BIGINT) AS damaged_packs,
    CAST(SUM(f.short_quantity_packs) AS BIGINT) AS short_packs,
    CAST(SUM(f.transit_hours) AS DOUBLE) AS sum_transit_hrs,
    CAST(SUM(f.delivery_delay_days) AS BIGINT) AS sum_delay_days,
    CAST(SUM(f.freight_cost_usd) AS DOUBLE) AS freight_cost_usd
FROM fact_manufacturer_delivery f
JOIN dim_date d ON d.date_key = f.dispatch_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_plant p ON p.plant_key = f.plant_key
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13
"""

MFG_BATCH_CUBE_SQL = """
SELECT
    d.year,
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.season,
    p.plant_id,
    p.plant_name,
    m.disease_category,
    m.cold_chain_flag,
    f.batch_status,
    f.quality_test_status,
    COUNT(*) AS batch_count,
    CAST(SUM(f.planned_quantity_packs) AS BIGINT) AS planned_packs,
    CAST(SUM(f.actual_quantity_packs) AS BIGINT) AS actual_packs,
    CAST(SUM(f.rejected_quantity_packs) AS BIGINT) AS rejected_packs,
    CAST(SUM(f.released_quantity_packs) AS BIGINT) AS released_packs,
    CAST(SUM(f.yield_pct) AS DOUBLE) AS sum_yield_pct,
    CAST(SUM(f.manufacturing_lead_time_days) AS BIGINT) AS sum_lead_days,
    CAST(SUM(f.delay_days) AS BIGINT) AS sum_delay_days,
    CAST(SUM(f.downtime_hours) AS DOUBLE) AS sum_downtime_hrs,
    CAST(SUM(f.total_manufacturing_cost_usd) AS DOUBLE) AS total_mfg_cost_usd
FROM fact_manufacturing_batch f
JOIN dim_date d ON d.date_key = f.order_date_key
JOIN dim_plant p ON p.plant_key = f.plant_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9
"""


def publish_ier_bi_mart(run_label: str = "ier_manual_publish", log_refresh: bool = True) -> dict:
    t0 = time.perf_counter()
    init_db()

    con = duckdb.connect(IER_DUCKDB_PATH, read_only=True)
    try:
        stock_cube = con.execute(WAREHOUSE_STOCK_CUBE_SQL).df()
        expiry_cube = con.execute(EXPIRY_DISEASE_CUBE_SQL).df()
        replen_cube = con.execute(REPLENISHMENT_CUBE_SQL).df()
        mfg_cube = con.execute(MFG_BATCH_CUBE_SQL).df()
        dim_wh_raw = con.execute("""
            SELECT w.warehouse_id, w.warehouse_name, l.city, l.region, w.warehouse_total_capacity_packs
            FROM dim_warehouse w JOIN dim_location l ON l.location_key = w.location_key
            ORDER BY w.warehouse_id
        """).df()

        wh_meta = con.execute("""
            WITH month_bounds AS (
                SELECT strftime(d.full_date, '%Y-%m') AS ym, MAX(f.snapshot_date_key) AS eom_date_key
                FROM fact_warehouse_inventory_snapshot f
                JOIN dim_date d ON d.date_key = f.snapshot_date_key
                GROUP BY 1
            ),
            latest_day AS (
                SELECT MAX(snapshot_date_key) AS mx_date_key FROM fact_warehouse_inventory_snapshot
            )
            SELECT
                CAST(MIN(d.full_date) AS VARCHAR),
                CAST(MAX(d.full_date) AS VARCHAR),
                COUNT(DISTINCT strftime(d.full_date, '%Y-%m')),
                COUNT(*),
                CAST(SUM(CASE WHEN f.snapshot_date_key = ld.mx_date_key THEN f.inventory_value_usd ELSE 0 END) AS DOUBLE),
                CAST(SUM(CASE WHEN f.snapshot_date_key = mb.eom_date_key THEN f.at_risk_90d_value_usd ELSE 0 END) AS DOUBLE),
                CAST(SUM(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT),
                CAST(SUM(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END) AS BIGINT),
                CAST(SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) AS DOUBLE)
            FROM fact_warehouse_inventory_snapshot f
            JOIN dim_date d ON d.date_key = f.snapshot_date_key
            JOIN month_bounds mb ON mb.ym = strftime(d.full_date, '%Y-%m')
            CROSS JOIN latest_day ld
            JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
        """).fetchone()

        deliv_meta = con.execute("""
            SELECT COUNT(*),
                   CAST(SUM(CASE WHEN otif_flag = 'Y' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) AS DOUBLE)
            FROM fact_manufacturer_delivery
        """).fetchone()

        mfg_meta = con.execute("""
            SELECT COUNT(*), CAST(AVG(yield_pct) AS DOUBLE)
            FROM fact_manufacturing_batch
        """).fetchone()
    finally:
        con.close()

    min_date, max_date, distinct_months, wh_rows, tot_inv_val, risk_90d_val, so_events, ov_events, fefo_pct = wh_meta
    deliv_rows, deliv_otif_pct = deliv_meta
    mfg_rows, avg_yield_pct = mfg_meta

    # Conformed Power BI Star-Schema Slicer Dimensions
    all_ym = pd.concat([
        stock_cube[["year_month", "year", "quarter", "month_number", "season"]],
    ]).drop_duplicates().sort_values(["year", "month_number"]).reset_index(drop=True)
    # Include any year_month from delivery/mfg if beyond warehouse max
    extra_ym = set(replen_cube["year_month"].dropna()) | set(mfg_cube["year_month"].dropna())
    existing_ym = set(all_ym["year_month"])
    extra_rows = []
    season_by_m = {12: "Winter/Flu", 1: "Winter/Flu", 2: "Winter/Flu", 3: "Spring", 4: "Spring", 5: "Spring",
                   6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}
    for ym in sorted(extra_ym - existing_ym):
        y_i, m_i = int(ym[:4]), int(ym[5:7])
        extra_rows.append({"year_month": ym, "year": y_i, "quarter": f"Q{(m_i - 1)//3 + 1}", "month_number": m_i, "season": season_by_m[m_i]})
    if extra_rows:
        all_ym = pd.concat([all_ym, pd.DataFrame(extra_rows)], ignore_index=True).sort_values(["year", "month_number"]).reset_index(drop=True)

    all_ym["month_date"] = pd.to_datetime(all_ym["year_month"] + "-01").dt.date
    all_ym["quarter_label"] = all_ym["year"].astype(int).astype(str) + " " + all_ym["quarter"].astype(str)
    all_ym["month_sort"] = all_ym["year"].astype(int) * 100 + all_ym["month_number"].astype(int)
    all_ym["period_group"] = all_ym["year"].apply(lambda y: "2026 Automated Refresh" if int(y) >= 2026 else "2023-2025 Baseline")

    dim_year = pd.DataFrame({"year": sorted(all_ym["year"].astype(int).unique().tolist())})
    dim_year["period_group"] = dim_year["year"].apply(lambda y: "2026 Automated Refresh" if y >= 2026 else "2023-2025 Baseline")

    dim_region = pd.DataFrame({"region": sorted(dim_wh_raw["region"].dropna().unique().tolist())})
    dim_coldchain = pd.DataFrame([
        {"cold_chain_flag": "Y", "storage_label": "Cold-Chain (2-8 C)"},
        {"cold_chain_flag": "N", "storage_label": "Ambient (15-25 C)"},
    ])
    dim_expiry_band = pd.DataFrame([
        {"expiry_risk_band": "Expired (<=0d)", "band_sort": 1},
        {"expiry_risk_band": "Critical (1-30d)", "band_sort": 2},
        {"expiry_risk_band": "High Risk (31-60d)", "band_sort": 3},
        {"expiry_risk_band": "Watch (61-90d)", "band_sort": 4},
        {"expiry_risk_band": "Healthy (>90d)", "band_sort": 5},
    ])

    tables = {
        "dim_year": dim_year,
        "dim_year_month": all_ym,
        "dim_warehouse": dim_wh_raw,
        "dim_region": dim_region,
        "dim_coldchain": dim_coldchain,
        "dim_expiry_band": dim_expiry_band,
        "warehouse_stock_cube": stock_cube,
        "expiry_disease_cube": expiry_cube,
        "replenishment_cube": replen_cube,
        "mfg_batch_cube": mfg_cube,
    }

    with engine.begin() as pg_conn:
        for tname, df in tables.items():
            col_dtypes = {"month_date": Date()} if tname == "dim_year_month" else None
            df.to_sql(tname, pg_conn, schema="mart_ier", if_exists="replace", index=False, chunksize=5000, dtype=col_dtypes)

        duration_sec = round(time.perf_counter() - t0, 3)
        if log_refresh:
            pg_conn.execute(
                text("""
                    INSERT INTO ops.ier_refresh_log (
                        run_label, min_date, max_date, distinct_months,
                        mfg_rows, delivery_rows, warehouse_rows,
                        total_inventory_value_usd, at_risk_90d_value_usd,
                        stockout_events, overstock_events,
                        fefo_compliance_pct, delivery_otif_pct, avg_mfg_yield_pct,
                        refresh_duration_sec
                    ) VALUES (
                        :run_label, :min_date, :max_date, :distinct_months,
                        :mfg_rows, :delivery_rows, :warehouse_rows,
                        :tot_inv_val, :risk_90d_val,
                        :so_events, :ov_events,
                        :fefo_pct, :deliv_otif_pct, :avg_yield_pct,
                        :duration_sec
                    )
                """),
                {
                    "run_label": run_label,
                    "min_date": min_date,
                    "max_date": max_date,
                    "distinct_months": int(distinct_months),
                    "mfg_rows": int(mfg_rows),
                    "delivery_rows": int(deliv_rows),
                    "warehouse_rows": int(wh_rows),
                    "tot_inv_val": round(float(tot_inv_val), 2),
                    "risk_90d_val": round(float(risk_90d_val), 2),
                    "so_events": int(so_events),
                    "ov_events": int(ov_events),
                    "fefo_pct": round(float(fefo_pct), 4),
                    "deliv_otif_pct": round(float(deliv_otif_pct), 4),
                    "avg_yield_pct": round(float(avg_yield_pct), 4),
                    "duration_sec": duration_sec,
                },
            )

    summary = {
        "run_label": run_label,
        "min_date": min_date,
        "max_date": max_date,
        "distinct_months": int(distinct_months),
        "mfg_rows": int(mfg_rows),
        "delivery_rows": int(deliv_rows),
        "warehouse_rows": int(wh_rows),
        "total_inventory_value_usd": round(float(tot_inv_val), 2),
        "at_risk_90d_value_usd": round(float(risk_90d_val), 2),
        "stockout_events": int(so_events),
        "overstock_events": int(ov_events),
        "fefo_compliance_pct": round(float(fefo_pct), 2),
        "delivery_otif_pct": round(float(deliv_otif_pct), 2),
        "avg_mfg_yield_pct": round(float(avg_yield_pct), 2),
        "mart_tables": {k: len(v) for k, v in tables.items()},
        "duration_sec": duration_sec,
    }
    print(f"[IER BI MART PUBLISHED] {summary}")
    return summary


if __name__ == "__main__":
    publish_ier_bi_mart("ier_baseline_2023_2025")
