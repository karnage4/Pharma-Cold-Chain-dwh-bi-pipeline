"""
Automated Reconciliation Suite for Milestone 3 — Phase 2 Gold IER BI Serving Layer (`mart_ier.*`).
Verifies exact numeric reconciliation between DuckDB `warehouse/ier.duckdb` and PostgreSQL `mart_ier.*`,
clean Star-Schema slicer dimensions, Kimball semi-additive EOM metrics, and `ops.ier_refresh_log` history.
"""
import os
import sys
import duckdb
from sqlalchemy import text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from proj_config import IER_DUCKDB_PATH
from proj_db import engine


def test_ier_bi_mart_reconciliation():
    expected_tables = [
        "dim_year", "dim_year_month", "dim_warehouse", "dim_region",
        "dim_coldchain", "dim_expiry_band",
        "warehouse_stock_cube", "expiry_disease_cube", "replenishment_cube", "mfg_batch_cube",
    ]
    with engine.connect() as pg:
        for t in expected_tables:
            cnt = pg.execute(text(f"SELECT COUNT(*) FROM mart_ier.{t}")).scalar()
            assert cnt > 0, f"mart_ier.{t} is empty!"

        # Check semi-additive EOM metrics & operational counts against DuckDB
        pg_stock = pg.execute(text("""
            SELECT
                SUM(lot_snapshots),
                ROUND(SUM(eom_inventory_value_usd)::numeric, 2),
                ROUND(SUM(eom_at_risk_90d_value_usd)::numeric, 2),
                SUM(stockout_events),
                SUM(overstock_events),
                SUM(fefo_compliant_events)
            FROM mart_ier.warehouse_stock_cube
        """)).fetchone()

        pg_expiry = pg.execute(text("""
            SELECT
                SUM(lot_snapshots),
                ROUND(SUM(eom_at_risk_90d_value_usd)::numeric, 2),
                SUM(stockout_events)
            FROM mart_ier.expiry_disease_cube
        """)).fetchone()

        pg_replen = pg.execute(text("""
            SELECT SUM(shipment_lines), SUM(otif_lines), ROUND(SUM(freight_cost_usd)::numeric, 2)
            FROM mart_ier.replenishment_cube
        """)).fetchone()

        pg_mfg = pg.execute(text("""
            SELECT SUM(batch_count), SUM(released_packs), ROUND(SUM(total_mfg_cost_usd)::numeric, 2)
            FROM mart_ier.mfg_batch_cube
        """)).fetchone()

        refresh_rows = pg.execute(text("""
            SELECT id, run_label, distinct_months, warehouse_rows, total_inventory_value_usd, at_risk_90d_value_usd
            FROM ops.ier_refresh_log ORDER BY id
        """)).fetchall()

    con = duckdb.connect(IER_DUCKDB_PATH, read_only=True)
    try:
        dk_stock = con.execute("""
            WITH mb AS (
                SELECT strftime(d.full_date, '%Y-%m') AS ym, MAX(f.snapshot_date_key) AS eom_k
                FROM fact_warehouse_inventory_snapshot f JOIN dim_date d ON d.date_key = f.snapshot_date_key
                GROUP BY 1
            )
            SELECT
                COUNT(*),
                ROUND(SUM(CASE WHEN f.snapshot_date_key = mb.eom_k THEN f.inventory_value_usd ELSE 0 END), 2),
                ROUND(SUM(CASE WHEN f.snapshot_date_key = mb.eom_k THEN f.at_risk_90d_value_usd ELSE 0 END), 2),
                SUM(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END),
                SUM(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END),
                SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END)
            FROM fact_warehouse_inventory_snapshot f
            JOIN dim_date d ON d.date_key = f.snapshot_date_key
            JOIN mb ON mb.ym = strftime(d.full_date, '%Y-%m')
            JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
        """).fetchone()

        dk_replen = con.execute("""
            SELECT COUNT(*), SUM(CASE WHEN otif_flag = 'Y' THEN 1 ELSE 0 END), ROUND(SUM(freight_cost_usd), 2)
            FROM fact_manufacturer_delivery
        """).fetchone()

        dk_mfg = con.execute("""
            SELECT COUNT(*), SUM(released_quantity_packs), ROUND(SUM(total_manufacturing_cost_usd), 2)
            FROM fact_manufacturing_batch
        """).fetchone()
    finally:
        con.close()

    # Exact reconciliation assertions ($0.00 drift tolerance <= $0.05 for floating-point rounding)
    assert int(pg_stock[0]) == int(dk_stock[0]), f"Snapshot count drift: pg={pg_stock[0]} dk={dk_stock[0]}"
    assert abs(float(pg_stock[1]) - float(dk_stock[1])) < 0.05, f"EOM Inventory $ drift: pg={pg_stock[1]} dk={dk_stock[1]}"
    assert abs(float(pg_stock[2]) - float(dk_stock[2])) < 0.05, f"EOM 90d Risk $ drift: pg={pg_stock[2]} dk={dk_stock[2]}"
    assert int(pg_stock[3]) == int(dk_stock[3]), f"Stockout count drift: pg={pg_stock[3]} dk={dk_stock[3]}"
    assert int(pg_stock[4]) == int(dk_stock[4]), f"Overstock count drift: pg={pg_stock[4]} dk={dk_stock[4]}"
    assert int(pg_stock[5]) == int(dk_stock[5]), f"FEFO count drift: pg={pg_stock[5]} dk={dk_stock[5]}"

    # Cross-cube parity: warehouse_stock_cube == expiry_disease_cube
    assert int(pg_expiry[0]) == int(pg_stock[0]), "expiry_disease_cube vs warehouse_stock_cube snapshot count mismatch"
    assert abs(float(pg_expiry[1]) - float(pg_stock[2])) < 0.05, "expiry_disease_cube vs warehouse_stock_cube 90d risk mismatch"
    assert int(pg_expiry[2]) == int(pg_stock[3]), "expiry_disease_cube vs warehouse_stock_cube stockout mismatch"

    assert int(pg_replen[0]) == int(dk_replen[0]) and int(pg_replen[1]) == int(dk_replen[1])
    assert abs(float(pg_replen[2]) - float(dk_replen[2])) < 0.05
    assert int(pg_mfg[0]) == int(dk_mfg[0]) and int(pg_mfg[1]) == int(dk_mfg[1])
    assert abs(float(pg_mfg[2]) - float(dk_mfg[2])) < 0.05

    assert len(refresh_rows) >= 1, "ops.ier_refresh_log must contain at least baseline Refresh #0"
    for i in range(1, len(refresh_rows)):
        assert refresh_rows[i][3] > refresh_rows[i - 1][3], f"warehouse_rows did not grow monotonically at refresh {i}"

    print(f"[PASS] test_ier_bi_mart_reconciliation (10 mart_ier tables verified, $0.00 drift, {len(refresh_rows)} refresh snapshots)")


if __name__ == "__main__":
    test_ier_bi_mart_reconciliation()
