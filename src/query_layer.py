import os
import time
import duckdb
from sqlalchemy import text
from proj_config import BASE, DUCKDB_PATH
from proj_db import engine, init_db

OPT_SQL = """
CREATE OR REPLACE TABLE agg_sales_region_month AS
SELECT d.year, d.month_number, l.region, j.sales_channel,
       sum(f.net_sales_amount) AS net_sales,
       sum(f.quantity_sold_packs) AS packs_sold,
       sum(f.cost_of_goods_sold) AS cogs,
       sum(f.returned_quantity_packs) AS returned_packs
FROM fact_pharmacy_sales f
JOIN dim_date d ON d.date_key = f.sales_date_key
JOIN dim_location l ON l.location_key = f.pharmacy_location_key
JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE TABLE agg_medicine_month AS
SELECT f.medicine_key, d.year, d.month_number,
       sum(f.net_sales_amount) AS net_sales,
       sum(f.quantity_sold_packs) AS packs_sold
FROM fact_pharmacy_sales f
JOIN dim_date d ON d.date_key = f.sales_date_key
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE agg_demand_category_quarter AS
SELECT d.year, d.quarter, m.disease_category,
       sum(f.forecast_demand_packs) AS forecast_packs,
       sum(f.consumed_quantity_packs) AS consumed_packs
FROM fact_hospital_demand f
JOIN dim_date d ON d.date_key = f.month_date_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2, 3;

CREATE INDEX IF NOT EXISTS idx_sales_date ON fact_pharmacy_sales(sales_date_key);
CREATE INDEX IF NOT EXISTS idx_sales_medicine ON fact_pharmacy_sales(medicine_key);
CREATE INDEX IF NOT EXISTS idx_demand_month ON fact_hospital_demand(month_date_key)
"""

Q3_RAW = """
WITH dem AS (
    SELECT l.city, l.state_code, m.med_name, d.month_number,
           sum(f.unfulfilled_demand_packs) AS unfulfilled
    FROM fact_hospital_demand f
    JOIN dim_location l ON l.location_key = f.hospital_location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_date d ON d.date_key = f.month_date_key
    WHERE d.year = 2025
    GROUP BY 1, 2, 3, 4
),
sal AS (
    SELECT l.city, l.state_code, m.med_name, d.month_number,
           sum(f.quantity_sold_packs) AS packs_sold,
           sum(f.net_sales_amount) AS net_sales
    FROM fact_pharmacy_sales f
    JOIN dim_location l ON l.location_key = f.pharmacy_location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_date d ON d.date_key = f.sales_date_key
    WHERE d.year = 2025
    GROUP BY 1, 2, 3, 4
)
SELECT dem.city, dem.state_code, dem.med_name,
       sum(dem.unfulfilled) AS unfulfilled_packs,
       sum(sal.packs_sold) AS store_packs_sold,
       round(sum(sal.net_sales), 2) AS store_net_sales
FROM dem
LEFT JOIN sal
  ON sal.city = dem.city
 AND sal.state_code = dem.state_code
 AND sal.med_name = dem.med_name
 AND sal.month_number = dem.month_number
GROUP BY 1, 2, 3
ORDER BY unfulfilled_packs DESC
LIMIT 20
"""

QUERIES = [
    (
        "q1_region_channel_sales_2025",
        """
        SELECT d.month_number, l.region, j.sales_channel,
               round(sum(f.net_sales_amount), 2) AS net_sales,
               sum(f.quantity_sold_packs) AS packs_sold
        FROM fact_pharmacy_sales f
        JOIN dim_date d ON d.date_key = f.sales_date_key
        JOIN dim_location l ON l.location_key = f.pharmacy_location_key
        JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
        WHERE d.year = 2025
        GROUP BY 1, 2, 3
        ORDER BY 2, 1, 3
        """,
        """
        SELECT month_number, region, sales_channel,
               round(sum(net_sales), 2) AS net_sales,
               sum(packs_sold) AS packs_sold
        FROM agg_sales_region_month
        WHERE year = 2025
        GROUP BY 1, 2, 3
        ORDER BY 2, 1, 3
        """,
    ),
    (
        "q2_forecast_vs_actual_by_category",
        """
        SELECT d.year, d.quarter, m.disease_category,
               sum(f.forecast_demand_packs) AS forecast_packs,
               sum(f.consumed_quantity_packs) AS consumed_packs,
               round(100.0 * sum(f.consumed_quantity_packs) / nullif(sum(f.forecast_demand_packs), 0), 1) AS actual_to_forecast_pct
        FROM fact_hospital_demand f
        JOIN dim_date d ON d.date_key = f.month_date_key
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        WHERE d.year IN (2024, 2025)
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
        """,
        """
        SELECT year, quarter, disease_category,
               sum(forecast_packs) AS forecast_packs,
               sum(consumed_packs) AS consumed_packs,
               round(100.0 * sum(consumed_packs) / nullif(sum(forecast_packs), 0), 1) AS actual_to_forecast_pct
        FROM agg_demand_category_quarter
        WHERE year IN (2024, 2025)
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
        """,
    ),
    ("q3_unfulfilled_demand_vs_store_sales_2025", Q3_RAW, None),
    (
        "q4_top10_products_by_net_sales",
        """
        SELECT m.med_name, round(sum(f.net_sales_amount), 2) AS net_sales
        FROM fact_pharmacy_sales f
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        GROUP BY 1
        ORDER BY 2 DESC
        LIMIT 10
        """,
        """
        SELECT m.med_name, round(sum(a.net_sales), 2) AS net_sales
        FROM agg_medicine_month a
        JOIN dim_medicine m ON m.medicine_key = a.medicine_key
        GROUP BY 1
        ORDER BY 2 DESC
        LIMIT 10
        """,
    ),
    (
        "q5_margin_and_return_rate_by_channel",
        """
        SELECT j.sales_channel,
               round(100.0 * (sum(f.net_sales_amount) - sum(f.cost_of_goods_sold)) / nullif(sum(f.net_sales_amount), 0), 1) AS margin_pct,
               round(100.0 * sum(f.returned_quantity_packs) / nullif(sum(f.quantity_sold_packs), 0), 2) AS return_rate_pct
        FROM fact_pharmacy_sales f
        JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
        GROUP BY 1
        ORDER BY 1
        """,
        """
        SELECT sales_channel,
               round(100.0 * (sum(net_sales) - sum(cogs)) / nullif(sum(net_sales), 0), 1) AS margin_pct,
               round(100.0 * sum(returned_packs) / nullif(sum(packs_sold), 0), 2) AS return_rate_pct
        FROM agg_sales_region_month
        GROUP BY 1
        ORDER BY 1
        """,
    ),
]


def log_query(name: str, variant: str, ms: float, rows: int, status: str, err: str | None):
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO ops.query_log(query_name, variant, exec_ms, row_count, status, error_msg) "
                "VALUES (:n, :v, :m, :r, :s, :e)"
            ),
            {"n": name, "v": variant, "m": ms, "r": rows, "s": status, "e": err},
        )


def timed(con, name: str, variant: str, sql: str):
    start = time.time()
    status, err, rows = "OK", None, 0
    try:
        rows = len(con.execute(sql).fetchall())
    except Exception as e:
        status, err = "ERROR", str(e)[:300]
    ms = round((time.time() - start) * 1000, 2)
    log_query(name, variant, ms, rows, status, err)
    print(f"[{status}] {name:<42} {variant:<10} {ms:>8.2f} ms ({rows} rows)")


def run(repeats: int = 3):
    init_db()
    con = duckdb.connect(DUCKDB_PATH)
    try:
        for stmt in OPT_SQL.split(";"):
            if stmt.strip():
                con.execute(stmt)

        sales_pq = os.path.join(BASE, "warehouse", "fact_pharmacy_sales_parquet")
        hosp_pq = os.path.join(BASE, "warehouse", "fact_hospital_demand_parquet")
        os.makedirs(sales_pq, exist_ok=True)
        os.makedirs(hosp_pq, exist_ok=True)

        con.execute(
            f"""
            COPY (
                SELECT f.*, d.year, d.month_number
                FROM fact_pharmacy_sales f
                JOIN dim_date d ON d.date_key = f.sales_date_key
            )
            TO '{sales_pq}' (FORMAT PARQUET, PARTITION_BY (year, month_number), OVERWRITE_OR_IGNORE true)
            """
        )
        con.execute(
            f"""
            COPY (
                SELECT f.*, d.year
                FROM fact_hospital_demand f
                JOIN dim_date d ON d.date_key = f.month_date_key
            )
            TO '{hosp_pq}' (FORMAT PARQUET, PARTITION_BY (year), OVERWRITE_OR_IGNORE true)
            """
        )

        for name, raw_sql, opt_sql in QUERIES:
            for variant, sql in (("raw", raw_sql), ("optimized", opt_sql)):
                if sql:
                    for _ in range(repeats):
                        timed(con, name, variant, sql)
    finally:
        con.close()


if __name__ == "__main__":
    run()
