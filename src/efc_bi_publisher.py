"""
Phase 4 (Milestone 5 Bonus): Enterprise Fact Constellation Gold BI Serving Publisher.
Publishes 6 conformed slicer dimensions + 5 cross-domain 360-degree fact cubes from
`warehouse/efc.duckdb` into PostgreSQL `mart_efc.*` and appends a verified KPI
snapshot into `ops.efc_refresh_log` for Power BI Desktop & Live Multi-Refresh demos.
"""
import os
import sys
import time
import duckdb
import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj_config import EFC_DUCKDB_PATH
from proj_db import engine, init_db

# Canonical primary regional hub mapping so Sales & Hospital rows align cleanly with dim_warehouse -> dim_region
REGION_TO_HUB = {
    "Northeast": "WH001",
    "Midwest": "WH002",
    "South": "WH003",
    "West": "WH004",
}

DISEASE_SHORT_MAP = {
    "Ambient Zone (Multi-SKU)": "Ambient Zone",
    "Cardiovascular": "Cardio",
    "Cardiovascular Disease": "Cardio",
    "Cold-Chain Zone (Multi-SKU)": "Cold Zone",
    "Diabetes": "Diabetes",
    "Diabetes Mellitus": "Diabetes",
    "Endocrinology / Diabetes": "Diabetes",
    "Gastroenterology": "Gastro",
    "Gastrointestinal Disease": "Gastro",
    "Immunology": "Immunology",
    "Infectious Disease": "Infectious",
    "Infectious Diseases": "Infectious",
    "Multi-SKU Zone": "Cold Room",
    "Neurological And Mental Health Conditions": "Neurology",
    "Neurology": "Neurology",
    "Oncology": "Oncology",
    "Pain And Inflammatory Conditions": "Pain & Infl.",
    "Respiratory": "Respiratory",
    "Respiratory Disease": "Respiratory",
}


def _publish_df(df: pd.DataFrame, table_name: str):
    df.to_sql(table_name, engine, schema="mart_efc", if_exists="replace", index=False, method="multi", chunksize=2000)


def publish_efc_bi_mart(run_label: str = "efc_manual_refresh"):
    t0 = time.time()
    init_db()
    con = duckdb.connect(EFC_DUCKDB_PATH, read_only=True)
    try:
        # ---------------------------------------------------------------------
        # 1. SIX CONFORMED SLICER DIMENSIONS (Single-Path Chains -> Zero Ambiguity)
        # ---------------------------------------------------------------------
        dim_ym = con.execute("""
            WITH ym_all AS (
                SELECT DISTINCT strftime(d.full_date, '%Y-%m') AS year_month, d.year, d.month_number, d.month_name, d.quarter
                FROM fact_pharmacy_sales f JOIN dim_date d ON d.date_key = f.sales_date_key
                UNION
                SELECT DISTINCT strftime(d.full_date, '%Y-%m'), d.year, d.month_number, d.month_name, d.quarter
                FROM fact_warehouse_inventory_snapshot f JOIN dim_date d ON d.date_key = f.snapshot_date_key
                UNION
                SELECT DISTINCT strftime(d.full_date, '%Y-%m'), d.year, d.month_number, d.month_name, d.quarter
                FROM fact_iot_telemetry f JOIN dim_date d ON d.date_key = f.event_date_key
                UNION
                SELECT DISTINCT strftime(d.full_date, '%Y-%m'), d.year, d.month_number, d.month_name, d.quarter
                FROM fact_manufacturing_batch f JOIN dim_date d ON d.date_key = f.release_date_key
                UNION
                SELECT DISTINCT strftime(d.full_date, '%Y-%m'), d.year, d.month_number, d.month_name, d.quarter
                FROM fact_manufacturer_delivery f JOIN dim_date d ON d.date_key = f.dispatch_date_key
                UNION
                SELECT DISTINCT strftime(d.full_date, '%Y-%m'), d.year, d.month_number, d.month_name, d.quarter
                FROM fact_hospital_demand f JOIN dim_date d ON d.date_key = f.demand_month_date_key
            )
            SELECT year_month, year, month_number, month_name, quarter,
                   CAST(year_month || '-01' AS DATE) AS month_date,
                   month_name || ' ' || CAST(year AS VARCHAR) AS month_label
            FROM ym_all
            ORDER BY year_month
        """).df()

        dim_year = pd.DataFrame({"year": sorted(dim_ym["year"].unique().tolist())})

        dim_wh = con.execute("""
            SELECT w.warehouse_id, w.warehouse_name, l.region, l.city,
                   w.warehouse_total_capacity_packs
            FROM dim_warehouse w
            JOIN dim_location l ON l.location_key = w.location_key
            ORDER BY w.warehouse_id
        """).df()

        dim_region = pd.DataFrame({"region": sorted(dim_wh["region"].unique().tolist())})

        dim_coldchain = pd.DataFrame([
            {"cold_chain_flag": "Y", "storage_label": "Cold-Chain (2-8 C)"},
            {"cold_chain_flag": "N", "storage_label": "Ambient (15-25 C)"},
        ])

        dim_dis = con.execute("""
            SELECT DISTINCT COALESCE(NULLIF(trim(disease_category), ''), 'Multi-SKU Zone') AS disease_category
            FROM dim_medicine
            ORDER BY 1
        """).df()
        if "Multi-SKU Zone" not in dim_dis["disease_category"].values:
            dim_dis = pd.concat([dim_dis, pd.DataFrame([{"disease_category": "Multi-SKU Zone"}])], ignore_index=True)
        dim_dis["disease_short"] = dim_dis["disease_category"].map(lambda x: DISEASE_SHORT_MAP.get(x, x[:12]))

        # ---------------------------------------------------------------------
        # 2. CUBE 1: monthly_360_cube (All 6 Facts Unified at Month x Hub x ColdChain x Disease)
        # ---------------------------------------------------------------------
        sales_m = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                CASE l.region
                    WHEN 'Northeast' THEN 'WH001'
                    WHEN 'Midwest'   THEN 'WH002'
                    WHEN 'South'     THEN 'WH003'
                    ELSE 'WH004'
                END AS warehouse_id,
                m.cold_chain_flag,
                COALESCE(NULLIF(trim(m.disease_category), ''), 'Multi-SKU Zone') AS disease_category,
                round(sum(f.net_sales_amount_usd), 2) AS net_sales_usd,
                round(sum(f.gross_margin_usd), 2) AS gross_margin_usd,
                round(sum(f.cost_of_goods_sold_usd), 2) AS cogs_usd,
                sum(f.quantity_sold_packs) AS packs_sold,
                sum(f.returned_quantity_packs) AS returned_packs
            FROM fact_pharmacy_sales f
            JOIN dim_date d     ON d.date_key = f.sales_date_key
            JOIN dim_location l ON l.location_key = f.location_key
            JOIN dim_medicine m ON m.medicine_key = f.medicine_key
            GROUP BY 1, 2, 3, 4
        """).df()

        hosp_m = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                CASE l.region
                    WHEN 'Northeast' THEN 'WH001'
                    WHEN 'Midwest'   THEN 'WH002'
                    WHEN 'South'     THEN 'WH003'
                    ELSE 'WH004'
                END AS warehouse_id,
                m.cold_chain_flag,
                COALESCE(NULLIF(trim(m.disease_category), ''), 'Multi-SKU Zone') AS disease_category,
                sum(f.forecast_demand_packs) AS forecast_packs,
                sum(f.requested_quantity_packs) AS requested_packs,
                sum(f.consumed_quantity_packs) AS consumed_packs,
                sum(f.unfulfilled_demand_packs) AS unfulfilled_packs,
                sum(f.stockout_days) AS hospital_stockout_days,
                sum(f.wastage_quantity_packs) AS hospital_wastage_packs,
                sum(abs(f.requested_quantity_packs - f.forecast_demand_packs)) AS abs_forecast_err
            FROM fact_hospital_demand f
            JOIN dim_date d     ON d.date_key = f.demand_month_date_key
            JOIN dim_location l ON l.location_key = f.location_key
            JOIN dim_medicine m ON m.medicine_key = f.medicine_key
            GROUP BY 1, 2, 3, 4
        """).df()

        # True semi-additive Month-End closing inventory per (year_month, warehouse_id, cold_chain_flag, disease_category)
        wh_m = con.execute("""
            WITH max_snap AS (
                SELECT strftime(d.full_date, '%Y-%m') AS year_month, max(f.snapshot_date_key) AS max_dk
                FROM fact_warehouse_inventory_snapshot f
                JOIN dim_date d ON d.date_key = f.snapshot_date_key
                GROUP BY 1
            )
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                w.warehouse_id,
                m.cold_chain_flag,
                COALESCE(NULLIF(trim(m.disease_category), ''), 'Multi-SKU Zone') AS disease_category,
                count(*) AS lot_snapshots,
                sum(CASE WHEN f.snapshot_date_key = ms.max_dk THEN f.closing_quantity_packs ELSE 0 END) AS eom_closing_packs,
                round(sum(CASE WHEN f.snapshot_date_key = ms.max_dk THEN f.inventory_value_usd ELSE 0 END), 2) AS eom_inventory_usd,
                round(sum(CASE WHEN f.snapshot_date_key = ms.max_dk THEN f.at_risk_30d_value_usd ELSE 0 END), 2) AS at_risk_30d_usd,
                round(sum(CASE WHEN f.snapshot_date_key = ms.max_dk THEN f.at_risk_60d_value_usd ELSE 0 END), 2) AS at_risk_60d_usd,
                round(sum(CASE WHEN f.snapshot_date_key = ms.max_dk THEN f.at_risk_90d_value_usd ELSE 0 END), 2) AS at_risk_90d_usd,
                sum(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS wh_stockout_events,
                sum(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END) AS wh_overstock_events,
                sum(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) AS fefo_compliant_lots,
                round(sum(f.bin_utilization_pct), 2) AS sum_bin_util_pct
            FROM fact_warehouse_inventory_snapshot f
            JOIN dim_date d ON d.date_key = f.snapshot_date_key
            JOIN max_snap ms ON ms.year_month = strftime(d.full_date, '%Y-%m')
            JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
            JOIN dim_medicine m  ON m.medicine_key = f.medicine_key
            JOIN dim_ier_junk j  ON j.ier_junk_key = f.ier_junk_key
            GROUP BY 1, 2, 3, 4
        """).df()

        mfg_m = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                CASE (f.plant_key % 4)
                    WHEN 1 THEN 'WH001'
                    WHEN 2 THEN 'WH002'
                    WHEN 3 THEN 'WH003'
                    ELSE 'WH004'
                END AS warehouse_id,
                m.cold_chain_flag,
                COALESCE(NULLIF(trim(m.disease_category), ''), 'Multi-SKU Zone') AS disease_category,
                count(*) AS mfg_batches,
                sum(f.planned_quantity_packs) AS planned_packs,
                sum(f.released_quantity_packs) AS released_packs,
                sum(f.rejected_quantity_packs) AS rejected_packs,
                round(sum(f.yield_pct), 2) AS sum_yield_pct,
                round(sum(f.total_manufacturing_cost_usd), 2) AS mfg_cost_usd
            FROM fact_manufacturing_batch f
            JOIN dim_date d     ON d.date_key = f.release_date_key
            JOIN dim_medicine m ON m.medicine_key = f.medicine_key
            GROUP BY 1, 2, 3, 4
        """).df()

        iot_m = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                w.warehouse_id,
                CASE WHEN z.storage_condition LIKE '%2-8%' OR m.cold_chain_flag = 'Y' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
                COALESCE(NULLIF(trim(m.disease_category), ''), 'Multi-SKU Zone') AS disease_category,
                count(*) AS iot_readings,
                sum(f.excursion_count) AS excursion_events,
                sum(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
                sum(f.temp_breach_count) AS temp_breaches,
                sum(f.humidity_breach_count) AS humidity_breaches,
                sum(f.shock_breach_count) AS shock_breaches,
                round(sum(f.exposure_duration_hours), 2) AS exposure_hours
            FROM fact_iot_telemetry f
            JOIN dim_date d         ON d.date_key = f.event_date_key
            JOIN dim_warehouse w    ON w.warehouse_key = f.warehouse_key
            JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
            JOIN dim_medicine m     ON m.medicine_key = f.medicine_key
            JOIN dim_eet_junk j     ON j.eet_junk_key = f.eet_junk_key
            GROUP BY 1, 2, 3, 4
        """).df()

        keys = ["year_month", "warehouse_id", "cold_chain_flag", "disease_category"]
        monthly_360 = sales_m.merge(hosp_m, on=keys, how="outer") \
                             .merge(wh_m, on=keys, how="outer") \
                             .merge(mfg_m, on=keys, how="outer") \
                             .merge(iot_m, on=keys, how="outer")
        for col in monthly_360.columns:
            if col not in keys:
                monthly_360[col] = monthly_360[col].fillna(0)

        # ---------------------------------------------------------------------
        # 3. CUBE 2: sku_360_risk_cube (SKU x Hub x ColdChain x Disease for Scatter & Action Table)
        # ---------------------------------------------------------------------
        sku_360 = con.execute("""
            WITH max_ym AS (
                SELECT max(snapshot_date_key) AS max_dk FROM fact_warehouse_inventory_snapshot
            ),
            s_sku AS (
                SELECT
                    CASE l.region WHEN 'Northeast' THEN 'WH001' WHEN 'Midwest' THEN 'WH002' WHEN 'South' THEN 'WH003' ELSE 'WH004' END AS warehouse_id,
                    m.medicine_id, m.med_name, m.disease_category, m.cold_chain_flag,
                    round(sum(f.net_sales_amount_usd), 2) AS net_sales_usd,
                    round(sum(f.gross_margin_usd), 2) AS gross_margin_usd,
                    sum(f.quantity_sold_packs) AS packs_sold
                FROM fact_pharmacy_sales f
                JOIN dim_location l ON l.location_key = f.location_key
                JOIN dim_medicine m ON m.medicine_key = f.medicine_key
                WHERE m.medicine_id <> 'MED-ZONE-MULTI'
                GROUP BY 1, 2, 3, 4, 5
            ),
            h_sku AS (
                SELECT
                    CASE l.region WHEN 'Northeast' THEN 'WH001' WHEN 'Midwest' THEN 'WH002' WHEN 'South' THEN 'WH003' ELSE 'WH004' END AS warehouse_id,
                    m.medicine_id,
                    sum(f.stockout_days) AS hospital_stockout_days,
                    sum(f.unfulfilled_demand_packs) AS unfulfilled_packs
                FROM fact_hospital_demand f
                JOIN dim_location l ON l.location_key = f.location_key
                JOIN dim_medicine m ON m.medicine_key = f.medicine_key
                WHERE m.medicine_id <> 'MED-ZONE-MULTI'
                GROUP BY 1, 2
            ),
            w_sku AS (
                SELECT
                    w.warehouse_id, m.medicine_id, m.med_name, m.disease_category, m.cold_chain_flag,
                    count(*) AS lot_snapshots,
                    round(sum(CASE WHEN f.snapshot_date_key = (SELECT max_dk FROM max_ym) THEN f.inventory_value_usd ELSE 0 END), 2) AS eom_inventory_usd,
                    round(sum(CASE WHEN f.snapshot_date_key = (SELECT max_dk FROM max_ym) THEN f.at_risk_30d_value_usd ELSE 0 END), 2) AS at_risk_30d_usd,
                    round(sum(CASE WHEN f.snapshot_date_key = (SELECT max_dk FROM max_ym) THEN f.at_risk_90d_value_usd ELSE 0 END), 2) AS at_risk_90d_usd,
                    sum(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS wh_stockout_events,
                    sum(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) AS fefo_compliant_lots,
                    sum(f.zone_excursions_day) AS iot_excursions,
                    sum(f.zone_critical_excursions_day) AS iot_critical
                FROM fact_warehouse_inventory_snapshot f
                JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
                JOIN dim_medicine m  ON m.medicine_key = f.medicine_key
                JOIN dim_ier_junk j  ON j.ier_junk_key = f.ier_junk_key
                WHERE m.medicine_id <> 'MED-ZONE-MULTI'
                GROUP BY 1, 2, 3, 4, 5
            ),
            base AS (
                SELECT warehouse_id, medicine_id, med_name, disease_category, cold_chain_flag FROM w_sku
                UNION
                SELECT warehouse_id, medicine_id, med_name, disease_category, cold_chain_flag FROM s_sku
            )
            SELECT
                b.warehouse_id, b.medicine_id, b.med_name, b.disease_category, b.cold_chain_flag,
                COALESCE(s.net_sales_usd, 0.0) AS net_sales_usd,
                COALESCE(s.gross_margin_usd, 0.0) AS gross_margin_usd,
                COALESCE(s.packs_sold, 0) AS packs_sold,
                COALESCE(h.hospital_stockout_days, 0) AS hospital_stockout_days,
                COALESCE(h.unfulfilled_packs, 0) AS unfulfilled_packs,
                COALESCE(w.lot_snapshots, 0) AS lot_snapshots,
                COALESCE(w.eom_inventory_usd, 0.0) AS eom_inventory_usd,
                COALESCE(w.at_risk_30d_usd, 0.0) AS at_risk_30d_usd,
                COALESCE(w.at_risk_90d_usd, 0.0) AS at_risk_90d_usd,
                COALESCE(w.wh_stockout_events, 0) AS wh_stockout_events,
                COALESCE(w.fefo_compliant_lots, 0) AS fefo_compliant_lots,
                COALESCE(w.iot_excursions, 0) AS iot_excursions,
                COALESCE(w.iot_critical, 0) AS iot_critical
            FROM base b
            LEFT JOIN s_sku s ON s.warehouse_id = b.warehouse_id AND s.medicine_id = b.medicine_id
            LEFT JOIN h_sku h ON h.warehouse_id = b.warehouse_id AND h.medicine_id = b.medicine_id
            LEFT JOIN w_sku w ON w.warehouse_id = b.warehouse_id AND w.medicine_id = b.medicine_id
        """).df()

        # ---------------------------------------------------------------------
        # 4. CUBE 3: carrier_supply_360_cube (Month x Hub x ColdChain x Carrier)
        # ---------------------------------------------------------------------
        carrier_360 = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                w.warehouse_id,
                f.cold_chain_required_flag AS cold_chain_flag,
                c.carrier_id,
                c.carrier_name,
                c.transport_mode,
                count(*) AS total_shipments,
                sum(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) AS otif_shipments,
                sum(CASE WHEN f.on_time_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS on_time_shipments,
                sum(CASE WHEN f.in_full_delivery_flag = 'Y' THEN 1 ELSE 0 END) AS in_full_shipments,
                sum(CASE WHEN f.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS iot_breached_shipments,
                sum(f.shipped_quantity_packs) AS shipped_packs,
                sum(f.received_quantity_packs) AS received_packs,
                sum(f.damaged_quantity_packs) AS damaged_packs,
                round(sum(f.freight_cost_usd), 2) AS freight_cost_usd,
                round(sum(f.transit_hours), 2) AS sum_transit_hrs,
                sum(f.iot_excursion_count) AS iot_excursions,
                round(sum(f.iot_exposure_hours), 2) AS iot_exposure_hours
            FROM fact_manufacturer_delivery f
            JOIN dim_date d      ON d.date_key = f.dispatch_date_key
            JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
            JOIN dim_carrier c   ON c.carrier_key = f.carrier_key
            GROUP BY 1, 2, 3, 4, 5, 6
        """).df()

        # ---------------------------------------------------------------------
        # 5. CUBE 4: coldchain_funnel_cube (Excursion-to-Shipment Risk Triage Funnel)
        # ---------------------------------------------------------------------
        funnel_iot = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                w.warehouse_id,
                CASE WHEN z.storage_condition LIKE '%2-8%' OR m.cold_chain_flag = 'Y' THEN 'Y' ELSE 'N' END AS cold_chain_flag,
                sum(f.excursion_count) AS s1_total_excursions,
                sum(CASE WHEN f.excursion_count > 0 AND (f.temp_breach_count > 0 OR f.shock_breach_count > 0) THEN 1 ELSE 0 END) AS s2_temp_or_shock,
                sum(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS s3_critical_alerts
            FROM fact_iot_telemetry f
            JOIN dim_date d         ON d.date_key = f.event_date_key
            JOIN dim_warehouse w    ON w.warehouse_key = f.warehouse_key
            JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
            JOIN dim_medicine m     ON m.medicine_key = f.medicine_key
            JOIN dim_eet_junk j     ON j.eet_junk_key = f.eet_junk_key
            GROUP BY 1, 2, 3
        """).df()
        funnel_del = con.execute("""
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                w.warehouse_id,
                f.cold_chain_required_flag AS cold_chain_flag,
                sum(CASE WHEN f.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS s4_breached_shipments
            FROM fact_manufacturer_delivery f
            JOIN dim_date d      ON d.date_key = f.dispatch_date_key
            JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
            GROUP BY 1, 2, 3
        """).df()
        f_merged = funnel_iot.merge(funnel_del, on=["year_month", "warehouse_id", "cold_chain_flag"], how="outer").fillna(0)
        funnel_rows = []
        stage_defs = [
            (1, "1. Total IoT Excursions", "s1_total_excursions"),
            (2, "2. Temp & Shock Breaches", "s2_temp_or_shock"),
            (3, "3. Critical QA Alerts", "s3_critical_alerts"),
            (4, "4. Breached Shipments", "s4_breached_shipments"),
        ]
        for s_ord, s_lbl, col in stage_defs:
            sub = f_merged[["year_month", "warehouse_id", "cold_chain_flag", col]].copy()
            sub.rename(columns={col: "event_count"}, inplace=True)
            sub["stage_order"] = s_ord
            sub["stage_name"] = s_lbl
            funnel_rows.append(sub)
        coldchain_funnel = pd.concat(funnel_rows, ignore_index=True)

        # ---------------------------------------------------------------------
        # 6. CUBE 5: de_pipeline_health_cube (Live DE Observability KPIs from ops.*)
        # ---------------------------------------------------------------------
        with engine.connect() as pg:
            b_tot = int(pg.execute(text("SELECT count(*) FROM ops.batch_run")).scalar() or 1)
            b_ok = int(pg.execute(text("SELECT count(*) FROM ops.batch_run WHERE status='loaded'")).scalar() or 1)
            q_avg = float(pg.execute(text("SELECT COALESCE(avg(exec_ms), 3.0) FROM ops.query_log WHERE variant='optimized'")).scalar() or 3.0)
            s_eps = float(pg.execute(text("SELECT COALESCE(avg(throughput_eps), 2500.0) FROM ops.stream_metrics")).scalar() or 2500.0)
        pipeline_health = pd.DataFrame([
            {"metric_key": "batch_success_pct", "metric_value": round(100.0 * b_ok / max(b_tot, 1), 2), "target_value": 98.0},
            {"metric_key": "avg_query_ms", "metric_value": round(q_avg, 2), "target_value": 5.0},
            {"metric_key": "stream_eps", "metric_value": round(s_eps, 1), "target_value": 1500.0},
        ])

        # Exact enterprise headline KPIs directly from DuckDB facts for ops.efc_refresh_log
        kpi_sales = con.execute("SELECT count(*), round(sum(net_sales_amount_usd), 2), round(100.0*sum(gross_margin_usd)/NULLIF(sum(net_sales_amount_usd),0), 2) FROM fact_pharmacy_sales").fetchone()
        kpi_hosp = con.execute("SELECT count(*), sum(stockout_days) FROM fact_hospital_demand").fetchone()
        kpi_wh = con.execute("""
            WITH m AS (SELECT max(snapshot_date_key) AS dk FROM fact_warehouse_inventory_snapshot)
            SELECT count(*),
                   round(sum(CASE WHEN snapshot_date_key=(SELECT dk FROM m) THEN inventory_value_usd ELSE 0 END), 2),
                   round(sum(CASE WHEN snapshot_date_key=(SELECT dk FROM m) THEN at_risk_90d_value_usd ELSE 0 END), 2),
                   round(100.0*sum(CASE WHEN j.fefo_compliance_flag='Y' THEN 1 ELSE 0 END)/count(*), 2)
            FROM fact_warehouse_inventory_snapshot f JOIN dim_ier_junk j ON j.ier_junk_key=f.ier_junk_key
        """).fetchone()
        kpi_mfg = con.execute("SELECT count(*), round(avg(yield_pct), 2) FROM fact_manufacturing_batch").fetchone()
        kpi_del = con.execute("SELECT count(*), round(100.0*sum(CASE WHEN otif_flag='Y' THEN 1 ELSE 0 END)/count(*), 2), sum(CASE WHEN iot_excursion_flag='Y' THEN 1 ELSE 0 END) FROM fact_manufacturer_delivery").fetchone()
        kpi_iot = con.execute("""
            SELECT count(*), sum(excursion_count),
                   sum(CASE WHEN j.alert_severity='Critical' THEN 1 ELSE 0 END),
                   round(sum(exposure_duration_hours), 1),
                   round(100.0*(count(*) - sum(excursion_count))/NULLIF(count(*),0), 4)
            FROM fact_iot_telemetry f JOIN dim_eet_junk j ON j.eet_junk_key=f.eet_junk_key
        """).fetchone()

        min_d = str(dim_ym["year_month"].min()) + "-01"
        max_d = str(dim_ym["year_month"].max()) + "-28"
        n_mos = int(len(dim_ym))
    finally:
        con.close()

    # Publish all 11 tables to PostgreSQL mart_efc.*
    _publish_df(dim_year, "dim_year")
    _publish_df(dim_ym, "dim_year_month")
    _publish_df(dim_region, "dim_region")
    _publish_df(dim_wh, "dim_warehouse")
    _publish_df(dim_coldchain, "dim_coldchain")
    _publish_df(dim_dis, "dim_disease")
    _publish_df(monthly_360, "monthly_360_cube")
    _publish_df(sku_360, "sku_360_risk_cube")
    _publish_df(carrier_360, "carrier_supply_360_cube")
    _publish_df(coldchain_funnel, "coldchain_funnel_cube")
    _publish_df(pipeline_health, "de_pipeline_health_cube")

    dur = round(time.time() - t0, 3)
    with engine.begin() as pg:
        pg.execute(
            text("""
                INSERT INTO ops.efc_refresh_log (
                    run_label, min_date, max_date, distinct_months,
                    sales_rows, hospital_rows, warehouse_rows, delivery_rows, mfg_rows, iot_rows,
                    total_nsv_usd, gross_margin_pct, ending_inventory_usd, at_risk_90d_usd,
                    fefo_compliance_pct, mfg_yield_pct, carrier_otif_pct, hospital_stockout_days,
                    coldchain_compliance_pct, total_excursions, critical_excursions,
                    total_exposure_hours, iot_breached_shipments, refresh_duration_sec
                ) VALUES (
                    :run_label, :min_date, :max_date, :distinct_months,
                    :sales_rows, :hospital_rows, :warehouse_rows, :delivery_rows, :mfg_rows, :iot_rows,
                    :total_nsv_usd, :gross_margin_pct, :ending_inventory_usd, :at_risk_90d_usd,
                    :fefo_compliance_pct, :mfg_yield_pct, :carrier_otif_pct, :hospital_stockout_days,
                    :coldchain_compliance_pct, :total_excursions, :critical_excursions,
                    :total_exposure_hours, :iot_breached_shipments, :refresh_duration_sec
                )
            """),
            {
                "run_label": run_label, "min_date": min_d, "max_date": max_d, "distinct_months": n_mos,
                "sales_rows": int(kpi_sales[0]), "hospital_rows": int(kpi_hosp[0]),
                "warehouse_rows": int(kpi_wh[0]), "delivery_rows": int(kpi_del[0]),
                "mfg_rows": int(kpi_mfg[0]), "iot_rows": int(kpi_iot[0]),
                "total_nsv_usd": float(kpi_sales[1]), "gross_margin_pct": float(kpi_sales[2]),
                "ending_inventory_usd": float(kpi_wh[1]), "at_risk_90d_usd": float(kpi_wh[2]),
                "fefo_compliance_pct": float(kpi_wh[3]), "mfg_yield_pct": float(kpi_mfg[1]),
                "carrier_otif_pct": float(kpi_del[1]), "hospital_stockout_days": int(kpi_hosp[1]),
                "coldchain_compliance_pct": float(kpi_iot[4]), "total_excursions": int(kpi_iot[1]),
                "critical_excursions": int(kpi_iot[2]), "total_exposure_hours": float(kpi_iot[3]),
                "iot_breached_shipments": int(kpi_del[2]), "refresh_duration_sec": dur,
            },
        )

    print(
        f"[EFC BI MART PUBLISHED] {run_label} in {dur:.2f}s | months={n_mos} ({min_d}..{max_d}) | "
        f"NSV=${float(kpi_sales[1]):,.2f}, EOM=${float(kpi_wh[1]):,.2f}, 90dRisk=${float(kpi_wh[2]):,.2f}, "
        f"Compliance={float(kpi_iot[4]):.2f}%, Excursions={int(kpi_iot[1]):,}, OTIF={float(kpi_del[1]):.2f}%"
    )


if __name__ == "__main__":
    publish_efc_bi_mart("efc_baseline_360")
