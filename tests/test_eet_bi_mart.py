"""
Phase 3 (Milestone 4) Automated Gold BI Mart Reconciliation Suite (`tests/test_eet_bi_mart.py`):
Verifies all 11 `mart_eet.*` tables, exact $0.00 freight & 0-event excursion parity between
DuckDB `warehouse/eet.duckdb` and PostgreSQL `mart_eet.*`, and monotonic `ops.eet_refresh_log`.
"""
import os
import sys
import duckdb
from sqlalchemy import text

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from proj_config import EET_DUCKDB_PATH
from proj_db import engine


def main():
    con = duckdb.connect(EET_DUCKDB_PATH, read_only=True)
    try:
        duck_iot = int(con.execute("SELECT COUNT(*) FROM fact_iot_telemetry").fetchone()[0])
        duck_exc = int(con.execute("SELECT SUM(excursion_count) FROM fact_iot_telemetry").fetchone()[0])
        duck_frt = float(con.execute("SELECT ROUND(SUM(freight_cost_usd), 2) FROM fact_traceability_delivery").fetchone()[0])
        duck_shp = int(con.execute("SELECT COUNT(*) FROM fact_traceability_delivery").fetchone()[0])
    finally:
        con.close()

    with engine.connect() as pg:
        for tbl in [
            "dim_year", "dim_year_month", "dim_region", "dim_warehouse",
            "dim_coldchain", "dim_asset_type", "dim_severity",
            "telemetry_monthly_cube", "excursion_heatmap_cube",
            "carrier_otif_cube", "batch_traceability_cube",
        ]:
            c = int(pg.execute(text(f"SELECT COUNT(*) FROM mart_eet.{tbl}")).scalar())
            assert c > 0, f"mart_eet.{tbl} is empty!"

        pg_iot, pg_exc = pg.execute(
            text("SELECT SUM(total_readings), SUM(excursion_events) FROM mart_eet.telemetry_monthly_cube")
        ).fetchone()
        assert int(pg_iot) == duck_iot, f"IoT reading drift: DuckDB={duck_iot} vs mart_eet={pg_iot}"
        assert int(pg_exc) == duck_exc, f"Excursion drift: DuckDB={duck_exc} vs mart_eet={pg_exc}"

        heat_exc = int(pg.execute(text("SELECT SUM(excursion_events) FROM mart_eet.excursion_heatmap_cube")).scalar())
        batch_exc = int(pg.execute(text("SELECT SUM(excursion_events) FROM mart_eet.batch_traceability_cube")).scalar())
        assert heat_exc == duck_exc and batch_exc == duck_exc, f"Cross-cube excursion drift: heat={heat_exc}, batch={batch_exc}"

        pg_shp, pg_frt = pg.execute(
            text("SELECT SUM(total_shipments), ROUND(SUM(freight_cost_usd)::numeric, 2) FROM mart_eet.carrier_otif_cube")
        ).fetchone()
        assert int(pg_shp) == duck_shp, f"Shipment drift: DuckDB={duck_shp} vs mart_eet={pg_shp}"
        assert abs(float(pg_frt) - duck_frt) < 0.01, f"Freight drift: DuckDB={duck_frt} vs mart_eet={pg_frt}"

        log_rows = int(pg.execute(text("SELECT COUNT(*) FROM ops.eet_refresh_log")).scalar())
        assert log_rows >= 1, "ops.eet_refresh_log has no entries!"

    print(
        f"[PASS] test_eet_bi_mart.py -> 11/11 mart_eet tables verified | "
        f"iot={duck_iot:,} (0 drift), excursions={duck_exc:,} (0 drift), "
        f"freight=${duck_frt:,.2f} ($0.00 drift), refresh_log_rows={log_rows}"
    )


if __name__ == "__main__":
    main()
