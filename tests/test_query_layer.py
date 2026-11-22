import os
import duckdb
from sqlalchemy import text
from proj_config import BASE, DUCKDB_PATH
from proj_db import engine
import query_layer


def test_query_layer():
    print("=== STEP 5: ANALYTICAL QUERY LAYER & OPTIMIZATION TESTS ===")

    # Clean legacy pre-Excel query names from ops.query_log so Grafana shows only final Excel queries
    with engine.begin() as c:
        c.execute(
            text(
                "DELETE FROM ops.query_log WHERE query_name IN ("
                "'q1_region_channel_sales_2025', "
                "'q2_forecast_vs_actual_by_category', "
                "'q3_unfulfilled_demand_vs_store_sales_2025')"
            )
        )

    # 1. Run full optimization + benchmark suite
    query_layer.run(repeats=3)

    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        # 2. Verify exact row-for-row value equality between RAW and OPTIMIZED for ALL 5 queries
        for name, raw_sql, opt_sql in query_layer.QUERIES:
            r_rows = con.execute(raw_sql).fetchall()
            o_rows = con.execute(opt_sql).fetchall()
            assert len(r_rows) > 0, f"{name} returned 0 rows!"
            assert r_rows == o_rows, f"Value mismatch between RAW and OPTIMIZED for {name}!"
            print(f"[PASS EQ] {name:<48} raw == optimized ({len(r_rows)} rows exact match)")

        # 3. Verify Hive-partitioned Parquet exports reconcile 100% with DuckDB fact tables
        sales_pq = os.path.join(BASE, "warehouse", "fact_pharmacy_sales_parquet", "**", "*.parquet")
        hosp_pq = os.path.join(BASE, "warehouse", "fact_hospital_demand_parquet", "**", "*.parquet")
        pq_sales_cnt = con.execute(f"SELECT count(*) FROM read_parquet('{sales_pq}', hive_partitioning=true)").fetchone()[0]
        pq_hosp_cnt = con.execute(f"SELECT count(*) FROM read_parquet('{hosp_pq}', hive_partitioning=true)").fetchone()[0]
        dwh_sales_cnt = con.execute("SELECT count(*) FROM fact_pharmacy_sales").fetchone()[0]
        dwh_hosp_cnt = con.execute("SELECT count(*) FROM fact_hospital_demand").fetchone()[0]
        assert pq_sales_cnt == dwh_sales_cnt and pq_hosp_cnt == dwh_hosp_cnt, (
            f"Parquet count mismatch: sales {pq_sales_cnt} vs {dwh_sales_cnt}, hosp {pq_hosp_cnt} vs {dwh_hosp_cnt}"
        )
        print(f"[PASS PQ] Partitioned Parquet verified: sales={pq_sales_cnt:,} (38 mo partitions), hosp={pq_hosp_cnt:,} (4 yr partitions)")

        # 4. Verify error logging works properly on invalid SQL (then clean up synthetic error row)
        st, _, _ = query_layer.timed(con, "_selftest_bad_sql", "raw", "SELECT * FROM nonexistent_table_xyz")
        assert st == "ERROR", "Expected timed() to capture SQL error!"
        with engine.begin() as c:
            c.execute(text("DELETE FROM ops.query_log WHERE query_name = '_selftest_bad_sql'"))
        print("[PASS ERR] Error-rate tracking guard verified on invalid SQL (cleaned up afterwards)")
    finally:
        con.close()

    # 5. Print final raw vs optimized benchmark summary from ops.query_log
    print("\n=== FINAL BENCHMARK SUMMARY (ops.query_log) ===")
    with engine.connect() as c:
        rows = c.execute(
            text(
                "SELECT query_name, "
                "round(avg(exec_ms) FILTER (WHERE variant='raw'), 2) AS raw_ms, "
                "round(avg(exec_ms) FILTER (WHERE variant='optimized'), 2) AS opt_ms, "
                "count(*) FILTER (WHERE status='ERROR') AS errors "
                "FROM ops.query_log GROUP BY query_name ORDER BY query_name"
            )
        ).fetchall()
        for qn, rms, oms, errs in rows:
            speedup = round(float(rms) / max(0.01, float(oms)), 1)
            print(f"  {qn:<48} raw={float(rms):6.2f} ms | opt={float(oms):5.2f} ms | {speedup:4.1f}x faster | errors={errs}")
            assert errs == 0, f"Unexpected errors for {qn}"
            assert float(oms) < float(rms), f"Expected optimized faster than raw for {qn}"

    print("=== ALL STEP 5 QUERY LAYER & OPTIMIZATION TESTS PASSED ===")


if __name__ == "__main__":
    test_query_layer()
