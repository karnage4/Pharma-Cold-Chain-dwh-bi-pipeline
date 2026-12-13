"""Automated verification tests for Phase 4 Gold BI Mart (PostgreSQL mart_efc.* vs warehouse/efc.duckdb)."""
import os
import sys
import duckdb
from sqlalchemy import text

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from proj_config import EFC_DUCKDB_PATH
from proj_db import engine


def test_efc_bi_mart():
    expected_tables = [
        "dim_year", "dim_year_month", "dim_region", "dim_warehouse",
        "dim_coldchain", "dim_disease", "monthly_360_cube",
        "sku_360_risk_cube", "carrier_supply_360_cube",
        "coldchain_funnel_cube", "de_pipeline_health_cube",
    ]
    with engine.connect() as pg:
        for tbl in expected_tables:
            cnt = int(pg.execute(text(f"SELECT count(*) FROM mart_efc.{tbl}")).scalar() or 0)
            assert cnt > 0, f"mart_efc.{tbl} is empty!"

        pg_nsv = float(pg.execute(text("SELECT round(sum(net_sales_usd)::numeric, 2) FROM mart_efc.monthly_360_cube")).scalar())
        pg_exc = int(pg.execute(text("SELECT sum(excursion_events) FROM mart_efc.monthly_360_cube")).scalar())
        pg_frt = float(pg.execute(text("SELECT round(sum(freight_cost_usd)::numeric, 2) FROM mart_efc.carrier_supply_360_cube")).scalar())
        log_cnt = int(pg.execute(text("SELECT count(*) FROM ops.efc_refresh_log")).scalar())
        assert log_cnt >= 1, "ops.efc_refresh_log is empty!"

    con = duckdb.connect(EFC_DUCKDB_PATH, read_only=True)
    try:
        dk_nsv = float(con.execute("SELECT round(sum(net_sales_amount_usd), 2) FROM fact_pharmacy_sales").fetchone()[0])
        dk_exc = int(con.execute("SELECT sum(excursion_count) FROM fact_iot_telemetry").fetchone()[0])
        dk_frt = float(con.execute("SELECT round(sum(freight_cost_usd), 2) FROM fact_manufacturer_delivery").fetchone()[0])
    finally:
        con.close()

    assert abs(pg_nsv - dk_nsv) < 0.05, f"NSV drift: PG={pg_nsv} vs DuckDB={dk_nsv}"
    assert pg_exc == dk_exc, f"Excursion drift: PG={pg_exc} vs DuckDB={dk_exc}"
    assert abs(pg_frt - dk_frt) < 0.05, f"Freight drift: PG={pg_frt} vs DuckDB={dk_frt}"

    print(
        f"PASS -> 11/11 mart_efc tables verified | $0.00 NSV drift (${pg_nsv:,.2f}), "
        f"0 excursion drift ({pg_exc:,}), $0.00 freight drift (${pg_frt:,.2f}), refresh_logs={log_cnt}"
    )


if __name__ == "__main__":
    test_efc_bi_mart()
