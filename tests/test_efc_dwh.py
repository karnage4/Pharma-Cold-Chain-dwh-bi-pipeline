"""Automated verification tests for Phase 4 Enterprise Fact Constellation (warehouse/efc.duckdb)."""
import os
import sys
import duckdb

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from proj_config import BASE, DUCKDB_PATH, IER_DUCKDB_PATH, EET_DUCKDB_PATH, EFC_DUCKDB_PATH


def test_efc_constellation():
    assert os.path.isfile(EFC_DUCKDB_PATH), f"Missing {EFC_DUCKDB_PATH}"
    con = duckdb.connect(EFC_DUCKDB_PATH, read_only=True)
    try:
        # 1. Verify all 15 dimensions + 6 facts + 4 summary tables exist and are non-empty
        dims = [
            "dim_date", "dim_medicine", "dim_location", "dim_warehouse", "dim_storage_zone",
            "dim_carrier", "dim_plant", "dim_pharmacy", "dim_hospital", "dim_device",
            "dim_vehicle", "dim_sales_junk", "dim_demand_junk", "dim_ier_junk", "dim_eet_junk",
        ]
        facts = [
            "fact_manufacturing_batch", "fact_manufacturer_delivery",
            "fact_warehouse_inventory_snapshot", "fact_pharmacy_sales",
            "fact_hospital_demand", "fact_iot_telemetry",
        ]
        aggs = [
            "agg_efc_monthly_360", "agg_efc_sku_supply_risk",
            "agg_efc_hub_coldchain_impact", "agg_efc_carrier_to_shelf",
        ]
        for t in dims + facts + aggs:
            cnt = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            assert cnt > 0, f"Table {t} is empty!"

        # 2. Verify 7 role-playing date views exist
        views = [
            "dim_sales_date", "dim_delivery_date", "dim_demand_date",
            "dim_snapshot_date", "dim_expiry_date", "dim_production_date", "dim_event_date",
        ]
        for v in views:
            cnt = con.execute(f"SELECT count(*) FROM {v}").fetchone()[0]
            assert cnt >= 2557, f"View {v} missing rows ({cnt})"

        # 3. Verify 0 orphan FKs across key cross-constellation joins
        fk_pairs = [
            ("fact_pharmacy_sales", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_pharmacy_sales", "location_key", "dim_location", "location_key"),
            ("fact_hospital_demand", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_warehouse_inventory_snapshot", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_warehouse_inventory_snapshot", "warehouse_key", "dim_warehouse", "warehouse_key"),
            ("fact_manufacturer_delivery", "carrier_key", "dim_carrier", "carrier_key"),
            ("fact_manufacturing_batch", "plant_key", "dim_plant", "plant_key"),
            ("fact_iot_telemetry", "device_key", "dim_device", "device_key"),
            ("fact_iot_telemetry", "warehouse_key", "dim_warehouse", "warehouse_key"),
        ]
        for ft, fk, dt, dk in fk_pairs:
            orphans = con.execute(f"SELECT count(*) FROM {ft} f LEFT JOIN {dt} d ON d.{dk}=f.{fk} WHERE d.{dk} IS NULL").fetchone()[0]
            assert orphans == 0, f"Orphan FK {ft}.{fk} -> {dt}.{dk}: {orphans}"

        # 4. Exact cross-mart reconciliation vs SDI, IER, EET DuckDBs
        con.execute(f"ATTACH '{DUCKDB_PATH}' AS sdi (READ_ONLY)")
        con.execute(f"ATTACH '{IER_DUCKDB_PATH}' AS ier (READ_ONLY)")
        con.execute(f"ATTACH '{EET_DUCKDB_PATH}' AS eet (READ_ONLY)")

        nsv_sdi = float(con.execute("SELECT round(sum(net_sales_amount_usd), 2) FROM sdi.fact_pharmacy_sales").fetchone()[0])
        nsv_efc = float(con.execute("SELECT round(sum(net_sales_amount_usd), 2) FROM fact_pharmacy_sales").fetchone()[0])
        assert abs(nsv_sdi - nsv_efc) < 0.01, f"NSV drift: {nsv_sdi} vs {nsv_efc}"

        r90_ier = float(con.execute("SELECT round(sum(at_risk_90d_value_usd), 2) FROM ier.fact_warehouse_inventory_snapshot").fetchone()[0])
        r90_efc = float(con.execute("SELECT round(sum(at_risk_90d_value_usd), 2) FROM fact_warehouse_inventory_snapshot").fetchone()[0])
        assert abs(r90_ier - r90_efc) < 0.01, f"90d risk drift: {r90_ier} vs {r90_efc}"

        exc_eet = int(con.execute("SELECT sum(excursion_count) FROM eet.fact_iot_telemetry").fetchone()[0])
        exc_efc = int(con.execute("SELECT sum(excursion_count) FROM fact_iot_telemetry").fetchone()[0])
        assert exc_eet == exc_efc, f"Excursion drift: {exc_eet} vs {exc_efc}"

        # 5. Verify Hive Parquet directory exists with files
        pq_dir = os.path.join(BASE, "warehouse", "parquet_efc")
        pq_files = [fn for _, _, fns in os.walk(pq_dir) for fn in fns if fn.endswith(".parquet")]
        assert len(pq_files) >= 50, f"Too few parquet files: {len(pq_files)}"

        print(
            f"PASS -> EFC Constellation verified: 15 dims, 6 facts, 7 date views, 4 OLAP summaries, "
            f"0 orphan FKs, NSV=${nsv_efc:,.2f} ($0.00 drift), excursions={exc_efc:,} (0 drift), parquet_files={len(pq_files)}"
        )
    finally:
        con.close()


if __name__ == "__main__":
    test_efc_constellation()
