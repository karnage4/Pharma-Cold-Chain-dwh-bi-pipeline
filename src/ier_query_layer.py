"""
Phase 2 (Milestone 3): IER Analytical Query Optimization & Parquet Partitioning Layer
Creates 4 summary tables, 10 OLAP indexes, Hive-partitioned Parquet by SnapshotDate (year/month),
benchmarks 5 Raw vs. Optimized IER queries into PostgreSQL ops.query_log, and logs IER storage sizes.
"""
import os
import shutil
import time
import duckdb
from sqlalchemy import text
from proj_config import BASE, IER_DUCKDB_PATH
from proj_db import engine, init_db

IER_PARQUET_DIR = os.path.join(BASE, "warehouse", "parquet_ier")

SUMMARY_SQL = """
CREATE OR REPLACE TABLE agg_ier_warehouse_month AS
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.year,
    w.warehouse_name,
    l.region,
    m.cold_chain_flag,
    COUNT(*) AS lot_snapshots,
    SUM(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS stockout_events,
    SUM(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END) AS overstock_events,
    SUM(f.bin_utilization_pct) AS sum_bin_util_pct,
    SUM(f.inventory_value_usd) AS total_inventory_value_usd
FROM fact_warehouse_inventory_snapshot f
JOIN dim_date d ON d.date_key = f.snapshot_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE TABLE agg_ier_expiry_risk_matrix AS
SELECT
    w.warehouse_name,
    m.cold_chain_flag,
    j.expiry_risk_band,
    COUNT(*) AS lot_snapshots,
    SUM(f.closing_quantity_packs) AS closing_packs,
    SUM(f.at_risk_30d_value_usd) AS risk_30d_usd,
    SUM(f.at_risk_60d_value_usd) AS risk_60d_usd,
    SUM(f.at_risk_90d_value_usd) AS risk_90d_usd,
    SUM(f.expired_loss_value_usd) AS expired_loss_usd
FROM fact_warehouse_inventory_snapshot f
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE agg_ier_fefo_warehouse_zone AS
SELECT
    w.warehouse_name,
    sz.storage_condition,
    COUNT(*) AS total_snapshots,
    SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) AS fefo_compliant,
    SUM(f.dock_to_stock_hours) AS sum_dock_to_stock_hrs,
    SUM(f.order_picking_accuracy_pct) AS sum_picking_acc_pct
FROM fact_warehouse_inventory_snapshot f
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_storage_zone sz ON sz.storage_zone_key = f.storage_zone_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2;

CREATE OR REPLACE TABLE agg_ier_carrier_plant_perf AS
SELECT
    c.carrier_name,
    c.transport_mode,
    COUNT(*) AS shipment_lines,
    SUM(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) AS otif_lines,
    SUM(f.transit_hours) AS sum_transit_hrs,
    SUM(f.delivery_delay_days) AS sum_delay_days,
    SUM(f.freight_cost_usd) AS total_freight_usd,
    SUM(f.damaged_quantity_packs + f.short_quantity_packs) AS exception_packs
FROM fact_manufacturer_delivery f
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
GROUP BY 1, 2;
"""

INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_wh_snap_date ON fact_warehouse_inventory_snapshot(snapshot_date_key);
CREATE INDEX IF NOT EXISTS idx_wh_exp_date ON fact_warehouse_inventory_snapshot(expiry_date_key);
CREATE INDEX IF NOT EXISTS idx_wh_warehouse ON fact_warehouse_inventory_snapshot(warehouse_key);
CREATE INDEX IF NOT EXISTS idx_wh_med ON fact_warehouse_inventory_snapshot(medicine_key);
CREATE INDEX IF NOT EXISTS idx_wh_junk ON fact_warehouse_inventory_snapshot(ier_junk_key);
CREATE INDEX IF NOT EXISTS idx_wh_zone ON fact_warehouse_inventory_snapshot(storage_zone_key);
CREATE INDEX IF NOT EXISTS idx_deliv_carrier ON fact_manufacturer_delivery(carrier_key);
CREATE INDEX IF NOT EXISTS idx_deliv_wh ON fact_manufacturer_delivery(warehouse_key);
CREATE INDEX IF NOT EXISTS idx_mfg_plant ON fact_manufacturing_batch(plant_key);
CREATE INDEX IF NOT EXISTS idx_mfg_med ON fact_manufacturing_batch(medicine_key);
"""

BENCHMARKS = [
    (
        "ier_q1_warehouse_stockout_overstock_monthly",
        """
        SELECT strftime(d.full_date, '%Y-%m') AS year_month, w.warehouse_name, l.region, m.cold_chain_flag,
               COUNT(*) AS lot_snapshots,
               SUM(CASE WHEN j.stockout_flag='Y' THEN 1 ELSE 0 END) AS stockout_events,
               SUM(CASE WHEN j.overstock_flag='Y' THEN 1 ELSE 0 END) AS overstock_events,
               ROUND(SUM(f.inventory_value_usd), 2) AS total_inventory_value_usd
        FROM fact_warehouse_inventory_snapshot f
        JOIN dim_date d ON d.date_key = f.snapshot_date_key
        JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
        JOIN dim_location l ON l.location_key = f.location_key
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
        GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 4
        """,
        """
        SELECT year_month, warehouse_name, region, cold_chain_flag,
               lot_snapshots, stockout_events, overstock_events,
               ROUND(total_inventory_value_usd, 2) AS total_inventory_value_usd
        FROM agg_ier_warehouse_month ORDER BY 1, 2, 4
        """,
    ),
    (
        "ier_q2_expiry_30_60_90_financial_risk",
        """
        SELECT w.warehouse_name, m.cold_chain_flag, j.expiry_risk_band,
               COUNT(*) AS lot_snapshots, SUM(f.closing_quantity_packs) AS closing_packs,
               ROUND(SUM(f.at_risk_90d_value_usd), 2) AS risk_90d_usd
        FROM fact_warehouse_inventory_snapshot f
        JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
        """,
        """
        SELECT warehouse_name, cold_chain_flag, expiry_risk_band,
               lot_snapshots, closing_packs, ROUND(risk_90d_usd, 2) AS risk_90d_usd
        FROM agg_ier_expiry_risk_matrix ORDER BY 1, 2, 3
        """,
    ),
    (
        "ier_q3_fefo_compliance_by_warehouse_storage",
        """
        SELECT w.warehouse_name, sz.storage_condition, COUNT(*) AS total_snapshots,
               SUM(CASE WHEN j.fefo_compliance_flag='Y' THEN 1 ELSE 0 END) AS fefo_compliant,
               ROUND(SUM(CASE WHEN j.fefo_compliance_flag='Y' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*),0), 2) AS fefo_pct
        FROM fact_warehouse_inventory_snapshot f
        JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
        JOIN dim_storage_zone sz ON sz.storage_zone_key = f.storage_zone_key
        JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
        GROUP BY 1, 2 ORDER BY 1, 2
        """,
        """
        SELECT warehouse_name, storage_condition, total_snapshots, fefo_compliant,
               ROUND(fefo_compliant * 100.0 / NULLIF(total_snapshots, 0), 2) AS fefo_pct
        FROM agg_ier_fefo_warehouse_zone ORDER BY 1, 2
        """,
    ),
    (
        "ier_q4_carrier_otif_and_freight_efficiency",
        """
        SELECT c.carrier_name, c.transport_mode, COUNT(*) AS shipment_lines,
               ROUND(SUM(CASE WHEN f.otif_flag='Y' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*),0), 2) AS otif_pct,
               ROUND(SUM(f.freight_cost_usd), 2) AS total_freight_usd
        FROM fact_manufacturer_delivery f
        JOIN dim_carrier c ON c.carrier_key = f.carrier_key
        GROUP BY 1, 2 ORDER BY 1, 2
        """,
        """
        SELECT carrier_name, transport_mode, shipment_lines,
               ROUND(otif_lines * 100.0 / NULLIF(shipment_lines, 0), 2) AS otif_pct,
               ROUND(total_freight_usd, 2) AS total_freight_usd
        FROM agg_ier_carrier_plant_perf ORDER BY 1, 2
        """,
    ),
]


def _dir_size_mb(path: str) -> float:
    total = 0
    if os.path.isdir(path):
        for root, _, files in os.walk(path):
            for fn in files:
                total += os.path.getsize(os.path.join(root, fn))
    return round(total / (1024 * 1024), 3)


def run() -> dict:
    init_db()
    con = duckdb.connect(IER_DUCKDB_PATH)
    results = []
    parquet_count = 0
    try:
        con.execute(SUMMARY_SQL)
        con.execute(INDEX_SQL)

        # Export Hive-partitioned Parquet by SnapshotDate (year/month)
        wh_pq_dir = os.path.join(IER_PARQUET_DIR, "warehouse_inventory")
        if os.path.exists(wh_pq_dir):
            shutil.rmtree(wh_pq_dir)
        os.makedirs(wh_pq_dir, exist_ok=True)
        con.execute(f"""
            COPY (
                SELECT f.*, d.year AS snap_year, d.month_number AS snap_month
                FROM fact_warehouse_inventory_snapshot f
                JOIN dim_date d ON d.date_key = f.snapshot_date_key
            ) TO '{wh_pq_dir.replace(os.sep, '/')}'
            (FORMAT PARQUET, PARTITION_BY (snap_year, snap_month), OVERWRITE_OR_IGNORE 1)
        """)
        for _, _, files in os.walk(wh_pq_dir):
            parquet_count += sum(1 for fn in files if fn.endswith(".parquet"))

        # Benchmark Raw vs Optimized and log to PostgreSQL ops.query_log
        with engine.begin() as pg:
            for qname, raw_sql, opt_sql in BENCHMARKS:
                t0 = time.perf_counter()
                raw_rows = con.execute(raw_sql).fetchall()
                raw_ms = round((time.perf_counter() - t0) * 1000.0, 2)

                t1 = time.perf_counter()
                opt_rows = con.execute(opt_sql).fetchall()
                opt_ms = round((time.perf_counter() - t1) * 1000.0, 2)

                assert len(raw_rows) == len(opt_rows), f"{qname}: row count mismatch {len(raw_rows)} vs {len(opt_rows)}"
                speedup = round(raw_ms / max(opt_ms, 0.01), 2)
                results.append({"query": qname, "raw_ms": raw_ms, "opt_ms": opt_ms, "speedup": speedup, "rows": len(opt_rows)})

                for variant, ms, cnt in [("raw", raw_ms, len(raw_rows)), ("optimized", opt_ms, len(opt_rows))]:
                    pg.execute(
                        text("INSERT INTO ops.query_log(query_name, variant, exec_ms, row_count, status) VALUES (:q, :v, :ms, :c, 'success')"),
                        {"q": qname, "v": variant, "ms": ms, "c": cnt},
                    )

        # Log IER DuckDB & Parquet storage sizes to ops.storage_log for Grafana Row 3
        meta = con.execute("""
            SELECT CAST(MIN(d.full_date) AS VARCHAR), CAST(MAX(d.full_date) AS VARCHAR),
                   COUNT(DISTINCT strftime(d.full_date, '%Y-%m')), COUNT(*)
            FROM fact_warehouse_inventory_snapshot f
            JOIN dim_date d ON d.date_key = f.snapshot_date_key
        """).fetchone()
    finally:
        con.close()

    min_d, max_d, d_months, wh_cnt = meta
    duck_mb = round(os.path.getsize(IER_DUCKDB_PATH) / (1024 * 1024), 3) if os.path.exists(IER_DUCKDB_PATH) else 0.0
    pq_mb = _dir_size_mb(IER_PARQUET_DIR)
    with engine.begin() as pg:
        pg.execute(
            text("""
                INSERT INTO ops.storage_log(table_name, row_count, size_mb, storage_layer, min_date, max_date, distinct_months)
                VALUES
                  ('ier_duckdb_warehouse_snapshot', :cnt, :dmb, 'duckdb_ier', :mn, :mx, :dm),
                  ('ier_parquet_partitions', :cnt, :pmb, 'parquet_ier', :mn, :mx, :dm)
            """),
            {"cnt": int(wh_cnt), "dmb": duck_mb, "pmb": pq_mb, "mn": min_d, "mx": max_d, "dm": int(d_months)},
        )

    out = {"benchmarks": results, "parquet_files": parquet_count, "duckdb_mb": duck_mb, "parquet_mb": pq_mb}
    print(f"[IER QUERY LAYER DONE] {out}")
    return out


if __name__ == "__main__":
    run()
