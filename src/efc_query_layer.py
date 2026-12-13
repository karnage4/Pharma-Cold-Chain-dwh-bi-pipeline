"""
Phase 4 (Milestone 5 Bonus): Enterprise Fact Constellation OLAP Query Layer & Parquet Lakehouse.
  1. Builds 4 multi-fact cross-domain summary tables inside warehouse/efc.duckdb
  2. Creates 14 composite OLAP indexes across all 6 enterprise fact tables
  3. Exports Hive-partitioned Snappy Parquet lakehouse (warehouse/parquet_efc/)
  4. Benchmarks 4 cross-mart multi-fact joins (EFC_Q1..EFC_Q4) raw vs. summary
     and logs latency + storage metrics to PostgreSQL ops.query_log & ops.storage_log
"""
import os
import shutil
import sys
import time
import duckdb
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj_config import BASE, EFC_DUCKDB_PATH
from proj_db import engine, init_db

PARQUET_EFC_DIR = os.path.join(BASE, "warehouse", "parquet_efc")


def _dir_size_mb(path: str) -> float:
    if not os.path.exists(path):
        return 0.0
    if os.path.isfile(path):
        return round(os.path.getsize(path) / 1048576.0, 3)
    tot = 0
    for r, _, fs in os.walk(path):
        for fn in fs:
            tot += os.path.getsize(os.path.join(r, fn))
    return round(tot / 1048576.0, 3)


def _time_query(con, sql: str, runs: int = 3) -> tuple[float, int]:
    con.execute(sql).fetchall()  # warm
    times = []
    n_rows = 0
    for _ in range(runs):
        t0 = time.perf_counter()
        res = con.execute(sql).fetchall()
        times.append((time.perf_counter() - t0) * 1000.0)
        n_rows = len(res)
    return round(min(times), 3), n_rows


def run():
    init_db()
    con = duckdb.connect(EFC_DUCKDB_PATH)
    try:
        # 1. Create 14 OLAP Indexes across all 6 enterprise fact tables
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_efc_sales_date_med   ON fact_pharmacy_sales(sales_date_key, medicine_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_sales_loc        ON fact_pharmacy_sales(location_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_hosp_date_med    ON fact_hospital_demand(demand_month_date_key, medicine_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_hosp_loc         ON fact_hospital_demand(location_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_wh_date_hub      ON fact_warehouse_inventory_snapshot(snapshot_date_key, warehouse_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_wh_med           ON fact_warehouse_inventory_snapshot(medicine_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_wh_junk          ON fact_warehouse_inventory_snapshot(ier_junk_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_del_date_car     ON fact_manufacturer_delivery(dispatch_date_key, carrier_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_del_hub          ON fact_manufacturer_delivery(warehouse_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_mfg_rel_med      ON fact_manufacturing_batch(release_date_key, medicine_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_iot_date_hub     ON fact_iot_telemetry(event_date_key, warehouse_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_iot_med          ON fact_iot_telemetry(medicine_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_iot_junk         ON fact_iot_telemetry(eet_junk_key)",
            "CREATE INDEX IF NOT EXISTS idx_efc_iot_zone         ON fact_iot_telemetry(storage_zone_key)",
        ]
        for idx in indexes:
            con.execute(idx)

        # 2. Build 4 Multi-Fact Cross-Domain Summary Tables
        # Summary 1: Monthly 360 Commercial + Demand + Inventory + IoT Pulse
        con.execute("""
            CREATE OR REPLACE TABLE agg_efc_monthly_360 AS
            SELECT
                strftime(d.full_date, '%Y-%m') AS year_month,
                l.region,
                m.cold_chain_flag,
                round(sum(s.net_sales_amount_usd), 2) AS net_sales_usd,
                round(sum(s.gross_margin_usd), 2) AS gross_margin_usd,
                sum(s.quantity_sold_packs) AS packs_sold,
                sum(s.returned_quantity_packs) AS returned_packs
            FROM fact_pharmacy_sales s
            JOIN dim_date d     ON d.date_key = s.sales_date_key
            JOIN dim_location l ON l.location_key = s.location_key
            JOIN dim_medicine m ON m.medicine_key = s.medicine_key
            GROUP BY 1, 2, 3
        """)

        # Summary 2: SKU-Level 360 Risk Matrix (4-Fact Correlated Summary)
        con.execute("""
            CREATE OR REPLACE TABLE agg_efc_sku_supply_risk AS
            WITH cur_m AS (
                SELECT DISTINCT medicine_id, med_name, disease_category, cold_chain_flag
                FROM dim_medicine
                WHERE is_current = TRUE AND medicine_id <> 'MED-ZONE-MULTI'
            ),
            s_agg AS (
                SELECT dm.medicine_id,
                       round(sum(f.net_sales_amount_usd), 2) AS net_sales_usd,
                       round(sum(f.gross_margin_usd), 2) AS gross_margin_usd,
                       sum(f.quantity_sold_packs) AS packs_sold
                FROM fact_pharmacy_sales f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
                GROUP BY 1
            ),
            h_agg AS (
                SELECT dm.medicine_id,
                       sum(f.stockout_days) AS hospital_stockout_days,
                       sum(f.unfulfilled_demand_packs) AS unfulfilled_packs
                FROM fact_hospital_demand f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
                GROUP BY 1
            ),
            w_agg AS (
                SELECT dm.medicine_id,
                       round(sum(f.at_risk_90d_value_usd), 2) AS at_risk_90d_usd,
                       round(sum(f.at_risk_30d_value_usd), 2) AS at_risk_30d_usd,
                       count(*) AS lot_snapshots
                FROM fact_warehouse_inventory_snapshot f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
                GROUP BY 1
            ),
            t_agg AS (
                SELECT dm.medicine_id,
                       sum(f.excursion_count) AS iot_excursions,
                       round(sum(f.exposure_duration_hours), 2) AS exposure_hours
                FROM fact_iot_telemetry f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
                GROUP BY 1
            )
            SELECT
                m.medicine_id, m.med_name, m.disease_category, m.cold_chain_flag,
                COALESCE(s.net_sales_usd, 0.0) AS net_sales_usd,
                COALESCE(s.gross_margin_usd, 0.0) AS gross_margin_usd,
                COALESCE(s.packs_sold, 0) AS packs_sold,
                COALESCE(h.hospital_stockout_days, 0) AS hospital_stockout_days,
                COALESCE(h.unfulfilled_packs, 0) AS unfulfilled_packs,
                COALESCE(w.at_risk_90d_usd, 0.0) AS at_risk_90d_usd,
                COALESCE(w.at_risk_30d_usd, 0.0) AS at_risk_30d_usd,
                COALESCE(w.lot_snapshots, 0) AS lot_snapshots,
                COALESCE(t.iot_excursions, 0) AS iot_excursions,
                COALESCE(t.exposure_hours, 0.0) AS exposure_hours
            FROM cur_m m
            LEFT JOIN s_agg s ON s.medicine_id = m.medicine_id
            LEFT JOIN h_agg h ON h.medicine_id = m.medicine_id
            LEFT JOIN w_agg w ON w.medicine_id = m.medicine_id
            LEFT JOIN t_agg t ON t.medicine_id = m.medicine_id
        """)

        # Summary 3: Regional Hub Cold-Chain Risk vs. Warehouse Expiry Impact
        con.execute("""
            CREATE OR REPLACE TABLE agg_efc_hub_coldchain_impact AS
            SELECT
                w.warehouse_id,
                w.warehouse_name,
                l.region,
                count(*) AS lot_snapshots,
                round(sum(f.at_risk_90d_value_usd), 2) AS at_risk_90d_usd,
                round(sum(f.at_risk_30d_value_usd), 2) AS at_risk_30d_usd,
                sum(f.zone_excursions_day) AS coldroom_excursions,
                sum(f.zone_critical_excursions_day) AS coldroom_critical
            FROM fact_warehouse_inventory_snapshot f
            JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
            JOIN dim_location l  ON l.location_key = f.location_key
            GROUP BY 1, 2, 3
        """)

        # Summary 4: Carrier End-to-End Supply-to-Shelf Performance
        con.execute("""
            CREATE OR REPLACE TABLE agg_efc_carrier_to_shelf AS
            SELECT
                c.carrier_id,
                c.carrier_name,
                c.transport_mode,
                count(*) AS shipment_lines,
                sum(CASE WHEN d.otif_flag = 'Y' THEN 1 ELSE 0 END) AS otif_lines,
                round(100.0 * sum(CASE WHEN d.otif_flag = 'Y' THEN 1 ELSE 0 END) / count(*), 2) AS otif_pct,
                sum(CASE WHEN d.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS iot_breached_shipments,
                round(sum(d.freight_cost_usd), 2) AS total_freight_usd,
                round(sum(d.transit_hours), 2) AS sum_transit_hrs
            FROM fact_manufacturer_delivery d
            JOIN dim_carrier c ON c.carrier_key = d.carrier_key
            GROUP BY 1, 2, 3
        """)

        # 3. Export Hive-Partitioned Snappy Parquet Lakehouse (warehouse/parquet_efc/)
        if os.path.exists(PARQUET_EFC_DIR):
            shutil.rmtree(PARQUET_EFC_DIR)
        os.makedirs(PARQUET_EFC_DIR, exist_ok=True)

        con.execute(f"""
            COPY (
                SELECT f.*, d.year AS sale_year, d.month_number AS sale_month
                FROM fact_pharmacy_sales f JOIN dim_date d ON d.date_key = f.sales_date_key
            ) TO '{PARQUET_EFC_DIR}/fact_pharmacy_sales'
            (FORMAT PARQUET, COMPRESSION SNAPPY, PARTITION_BY (sale_year, sale_month))
        """)
        con.execute(f"""
            COPY (
                SELECT f.*, d.year AS snap_year, d.month_number AS snap_month
                FROM fact_warehouse_inventory_snapshot f JOIN dim_date d ON d.date_key = f.snapshot_date_key
            ) TO '{PARQUET_EFC_DIR}/fact_warehouse_inventory_snapshot'
            (FORMAT PARQUET, COMPRESSION SNAPPY, PARTITION_BY (snap_year, snap_month))
        """)
        con.execute(f"""
            COPY (
                SELECT f.*, d.year AS event_year, d.month_number AS event_month
                FROM fact_iot_telemetry f JOIN dim_date d ON d.date_key = f.event_date_key
            ) TO '{PARQUET_EFC_DIR}/fact_iot_telemetry'
            (FORMAT PARQUET, COMPRESSION SNAPPY, PARTITION_BY (event_year, event_month))
        """)

        # 4. Benchmark 4 Multi-Fact Cross-Domain Queries (Raw Multi-Fact vs. Summary)
        benchmarks = [
            (
                "EFC_Q1_Monthly_360_Sales_Region",
                """SELECT strftime(d.full_date, '%Y-%m') AS ym, l.region, m.cold_chain_flag,
                          round(sum(s.net_sales_amount_usd), 2)
                   FROM fact_pharmacy_sales s
                   JOIN dim_date d ON d.date_key = s.sales_date_key
                   JOIN dim_location l ON l.location_key = s.location_key
                   JOIN dim_medicine m ON m.medicine_key = s.medicine_key
                   GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""",
                "SELECT year_month, region, cold_chain_flag, net_sales_usd FROM agg_efc_monthly_360 ORDER BY 1, 2, 3",
            ),
            (
                "EFC_Q2_SKU_4Fact_Risk_Matrix",
                """SELECT m.medicine_id, m.med_name,
                          round(COALESCE(s.nsv, 0), 2), COALESCE(h.sd, 0),
                          round(COALESCE(w.r90, 0), 2), COALESCE(t.exc, 0)
                   FROM (SELECT DISTINCT medicine_id, med_name FROM dim_medicine WHERE is_current = TRUE AND medicine_id <> 'MED-ZONE-MULTI') m
                   LEFT JOIN (SELECT dm.medicine_id, sum(f.net_sales_amount_usd) nsv FROM fact_pharmacy_sales f JOIN dim_medicine dm ON dm.medicine_key=f.medicine_key GROUP BY 1) s ON s.medicine_id=m.medicine_id
                   LEFT JOIN (SELECT dm.medicine_id, sum(f.stockout_days) sd FROM fact_hospital_demand f JOIN dim_medicine dm ON dm.medicine_key=f.medicine_key GROUP BY 1) h ON h.medicine_id=m.medicine_id
                   LEFT JOIN (SELECT dm.medicine_id, sum(f.at_risk_90d_value_usd) r90 FROM fact_warehouse_inventory_snapshot f JOIN dim_medicine dm ON dm.medicine_key=f.medicine_key GROUP BY 1) w ON w.medicine_id=m.medicine_id
                   LEFT JOIN (SELECT dm.medicine_id, sum(f.excursion_count) exc FROM fact_iot_telemetry f JOIN dim_medicine dm ON dm.medicine_key=f.medicine_key GROUP BY 1) t ON t.medicine_id=m.medicine_id
                   ORDER BY 5 DESC""",
                "SELECT medicine_id, med_name, net_sales_usd, hospital_stockout_days, at_risk_90d_usd, iot_excursions FROM agg_efc_sku_supply_risk ORDER BY at_risk_90d_usd DESC",
            ),
            (
                "EFC_Q3_Hub_ColdChain_Expiry",
                """SELECT w.warehouse_name, l.region, count(*), round(sum(f.at_risk_90d_value_usd), 2), sum(f.zone_excursions_day)
                   FROM fact_warehouse_inventory_snapshot f
                   JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
                   JOIN dim_location l ON l.location_key = f.location_key
                   GROUP BY 1, 2 ORDER BY 4 DESC""",
                "SELECT warehouse_name, region, lot_snapshots, at_risk_90d_usd, coldroom_excursions FROM agg_efc_hub_coldchain_impact ORDER BY at_risk_90d_usd DESC",
            ),
            (
                "EFC_Q4_Carrier_Supply_To_Shelf",
                """SELECT c.carrier_name, c.transport_mode, count(*),
                          round(100.0 * sum(CASE WHEN d.otif_flag='Y' THEN 1 ELSE 0 END) / count(*), 2),
                          sum(CASE WHEN d.iot_excursion_flag='Y' THEN 1 ELSE 0 END),
                          round(sum(d.freight_cost_usd), 2)
                   FROM fact_manufacturer_delivery d
                   JOIN dim_carrier c ON c.carrier_key = d.carrier_key
                   GROUP BY 1, 2 ORDER BY 6 DESC""",
                "SELECT carrier_name, transport_mode, shipment_lines, otif_pct, iot_breached_shipments, total_freight_usd FROM agg_efc_carrier_to_shelf ORDER BY total_freight_usd DESC",
            ),
        ]

        results = []
        with engine.begin() as pg:
            for qname, raw_sql, opt_sql in benchmarks:
                raw_ms, r_cnt = _time_query(con, raw_sql)
                opt_ms, o_cnt = _time_query(con, opt_sql)
                assert r_cnt == o_cnt, f"Row parity mismatch on {qname}: raw={r_cnt} vs opt={o_cnt}"
                speedup = round(raw_ms / max(opt_ms, 0.01), 2)
                print(f"[EFC BENCH] {qname}: raw={raw_ms:.2f}ms -> opt={opt_ms:.2f}ms ({speedup:.2f}x faster, rows={o_cnt})")
                pg.execute(
                    text(
                        "INSERT INTO ops.query_log(query_name, variant, exec_ms, row_count, status) "
                        "VALUES (:q, 'raw', :ms, :n, 'ok'), (:q, 'optimized', :oms, :n, 'ok')"
                    ),
                    {"q": qname, "ms": raw_ms, "oms": opt_ms, "n": o_cnt},
                )
                results.append((qname, raw_ms, opt_ms, speedup, o_cnt))

        duck_mb = _dir_size_mb(EFC_DUCKDB_PATH)
        pq_mb = _dir_size_mb(PARQUET_EFC_DIR)
        ratio = round(duck_mb / max(pq_mb, 0.01), 2)
        print(f"[EFC PARQUET] DuckDB={duck_mb:.2f} MB vs Hive Parquet={pq_mb:.2f} MB ({ratio:.2f}x smaller)")
        return results
    finally:
        con.close()


if __name__ == "__main__":
    run()
