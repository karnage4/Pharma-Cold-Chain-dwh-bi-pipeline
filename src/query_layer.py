import os
import time
import duckdb
from sqlalchemy import text
from proj_config import BASE, DUCKDB_PATH
from proj_db import engine, init_db

OPT_SQL = """
CREATE OR REPLACE TABLE agg_sales_region_channel_rx AS
SELECT d.year, d.quarter, d.month_number, l.region, j.sales_channel, m.prescription_class,
       sum(f.net_sales_amount_usd) AS net_sales,
       sum(f.gross_margin_usd) AS gross_margin,
       sum(f.cost_of_goods_sold_usd) AS cogs,
       sum(f.quantity_sold_packs) AS packs_sold,
       sum(f.returned_quantity_packs) AS returned_packs,
       count(DISTINCT f.sales_transaction_id) AS distinct_txns
FROM fact_pharmacy_sales f
JOIN dim_date d ON d.date_key = f.sales_date_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2, 3, 4, 5, 6;

CREATE OR REPLACE TABLE agg_medicine_month AS
SELECT f.medicine_key, d.year, d.month_number,
       sum(f.net_sales_amount_usd) AS net_sales,
       sum(f.quantity_sold_packs) AS packs_sold
FROM fact_pharmacy_sales f
JOIN dim_date d ON d.date_key = f.sales_date_key
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE agg_coldchain_hospital_season AS
SELECT d.year, d.season, hd.trauma_level, hd.hospital_name, m.therapeutic_class,
       sum(f.stockout_days) AS stockout_days,
       sum(f.unfulfilled_demand_packs) AS unfulfilled_packs,
       sum(f.consumed_quantity_packs) AS consumed_packs,
       sum(f.forecast_demand_packs) AS forecast_packs,
       sum(abs(f.forecast_demand_packs - f.consumed_quantity_packs)) AS abs_forecast_err,
       sum(f.wastage_quantity_packs) AS wastage_packs
FROM fact_hospital_demand f
JOIN dim_date d ON d.date_key = f.demand_month_date_key
JOIN dim_hospital hd ON hd.hospital_key = f.hospital_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
WHERE m.cold_chain_flag = 'Y'
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE TABLE agg_city_month_unconstrained_demand AS
WITH retail AS (
    SELECT l.city, d.year, d.month_number, m.med_name, m.cold_chain_flag, m.shelf_life_months,
           sum(f.quantity_sold_packs) AS retail_packs_sold,
           sum(CASE WHEN j.expiry_band_at_sale = '<90 Days (Critical)' THEN f.quantity_sold_packs ELSE 0 END) AS critical_expiry_packs,
           round(avg(CASE WHEN dd.full_date IS NOT NULL THEN datediff('day', dd.full_date, d.full_date) END), 1) AS avg_shelf_dwell_days,
           count(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS total_deliveries,
           count(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL AND j.delivery_otif_flag = 'Y' THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS otif_deliveries
    FROM fact_pharmacy_sales f
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_date d ON d.date_key = f.sales_date_key
    LEFT JOIN dim_date dd ON dd.date_key = f.delivery_date_key
    JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
    GROUP BY 1, 2, 3, 4, 5, 6
),
hosp AS (
    SELECT l.city, d.year, d.month_number, m.med_name,
           sum(f.consumed_quantity_packs) AS hospital_consumed_packs,
           sum(f.unfulfilled_demand_packs) AS hospital_unfulfilled_packs,
           sum(f.wastage_quantity_packs) AS hospital_wastage_packs
    FROM fact_hospital_demand f
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_date d ON d.date_key = f.demand_month_date_key
    GROUP BY 1, 2, 3, 4
)
SELECT coalesce(r.city, h.city) AS city,
       coalesce(r.year, h.year) AS year,
       coalesce(r.month_number, h.month_number) AS month_number,
       coalesce(r.med_name, h.med_name) AS med_name,
       coalesce(r.retail_packs_sold, 0) + coalesce(h.hospital_consumed_packs, 0) + coalesce(h.hospital_unfulfilled_packs, 0) AS unconstrained_demand_packs,
       coalesce(r.critical_expiry_packs, 0) AS critical_expiry_retail_packs,
       r.avg_shelf_dwell_days,
       round(100.0 * r.otif_deliveries / nullif(r.total_deliveries, 0), 1) AS store_delivery_otif_pct,
       coalesce(h.hospital_wastage_packs, 0) AS hospital_wastage_packs
FROM retail r
FULL OUTER JOIN hosp h
  ON r.city = h.city AND r.year = h.year AND r.month_number = h.month_number AND r.med_name = h.med_name;

-- OLAP Indexes matching DWH_Template_KHR.xlsx (Fact.Table)
CREATE INDEX IF NOT EXISTS idx_sales_date ON fact_pharmacy_sales(sales_date_key);
CREATE INDEX IF NOT EXISTS idx_sales_delivery_date ON fact_pharmacy_sales(delivery_date_key);
CREATE INDEX IF NOT EXISTS idx_sales_medicine ON fact_pharmacy_sales(medicine_key);
CREATE INDEX IF NOT EXISTS idx_sales_pharmacy ON fact_pharmacy_sales(pharmacy_key);
CREATE INDEX IF NOT EXISTS idx_sales_location ON fact_pharmacy_sales(location_key);
CREATE INDEX IF NOT EXISTS idx_sales_junk ON fact_pharmacy_sales(sales_junk_key);
CREATE INDEX IF NOT EXISTS idx_sales_txn ON fact_pharmacy_sales(sales_transaction_id);
CREATE INDEX IF NOT EXISTS idx_demand_month ON fact_hospital_demand(demand_month_date_key);
CREATE INDEX IF NOT EXISTS idx_demand_hospital ON fact_hospital_demand(hospital_key);
CREATE INDEX IF NOT EXISTS idx_demand_medicine ON fact_hospital_demand(medicine_key);
CREATE INDEX IF NOT EXISTS idx_demand_location ON fact_hospital_demand(location_key);
CREATE INDEX IF NOT EXISTS idx_demand_junk ON fact_hospital_demand(demand_junk_key)
"""

# Query 3 from Star.Schema sheet: Cross-fact Unconstrained Demand + Retail Near-Expiry, Store Delivery OTIF & Shelf Dwell Time
Q3_RAW = """
WITH retail AS (
    SELECT l.city, d.year, d.month_number, m.med_name, m.cold_chain_flag, m.shelf_life_months,
           sum(f.quantity_sold_packs) AS retail_packs_sold,
           sum(CASE WHEN j.expiry_band_at_sale = '<90 Days (Critical)' THEN f.quantity_sold_packs ELSE 0 END) AS critical_expiry_packs,
           round(avg(CASE WHEN dd.full_date IS NOT NULL THEN datediff('day', dd.full_date, d.full_date) END), 1) AS avg_shelf_dwell_days,
           count(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS total_deliveries,
           count(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL AND j.delivery_otif_flag = 'Y' THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS otif_deliveries
    FROM fact_pharmacy_sales f
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_date d ON d.date_key = f.sales_date_key
    LEFT JOIN dim_date dd ON dd.date_key = f.delivery_date_key
    JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
    WHERE l.city IN ('New York', 'Los Angeles', 'Chicago') AND d.year = 2025
    GROUP BY 1, 2, 3, 4, 5, 6
),
hosp AS (
    SELECT l.city, d.year, d.month_number, m.med_name,
           sum(f.consumed_quantity_packs) AS hospital_consumed_packs,
           sum(f.unfulfilled_demand_packs) AS hospital_unfulfilled_packs,
           sum(f.wastage_quantity_packs) AS hospital_wastage_packs
    FROM fact_hospital_demand f
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_date d ON d.date_key = f.demand_month_date_key
    WHERE l.city IN ('New York', 'Los Angeles', 'Chicago') AND d.year = 2025
    GROUP BY 1, 2, 3, 4
)
SELECT coalesce(r.city, h.city) AS city,
       coalesce(r.year, h.year) AS year,
       coalesce(r.month_number, h.month_number) AS month_number,
       coalesce(r.med_name, h.med_name) AS med_name,
       coalesce(r.retail_packs_sold, 0) + coalesce(h.hospital_consumed_packs, 0) + coalesce(h.hospital_unfulfilled_packs, 0) AS unconstrained_demand_packs,
       coalesce(r.critical_expiry_packs, 0) AS critical_expiry_retail_packs,
       r.avg_shelf_dwell_days,
       round(100.0 * r.otif_deliveries / nullif(r.total_deliveries, 0), 1) AS store_delivery_otif_pct,
       coalesce(h.hospital_wastage_packs, 0) AS hospital_wastage_packs
FROM retail r
FULL OUTER JOIN hosp h
  ON r.city = h.city AND r.year = h.year AND r.month_number = h.month_number AND r.med_name = h.med_name
ORDER BY unconstrained_demand_packs DESC, city, month_number, med_name
LIMIT 25
"""

Q3_OPT = """
SELECT city, year, month_number, med_name,
       unconstrained_demand_packs, critical_expiry_retail_packs,
       avg_shelf_dwell_days, store_delivery_otif_pct, hospital_wastage_packs
FROM agg_city_month_unconstrained_demand
WHERE city IN ('New York', 'Los Angeles', 'Chicago') AND year = 2025
ORDER BY unconstrained_demand_packs DESC, city, month_number, med_name
LIMIT 25
"""

QUERIES = [
    # Query 1 from Star.Schema sheet
    (
        "q1_nsv_margin_atv_return_by_channel_rx",
        """
        SELECT d.quarter, d.month_number, l.region, j.sales_channel, m.prescription_class,
               round(sum(f.net_sales_amount_usd), 2) AS nsv_usd,
               round(100.0 * sum(f.gross_margin_usd) / nullif(sum(f.net_sales_amount_usd), 0), 1) AS gross_margin_pct,
               round(sum(f.net_sales_amount_usd) / nullif(count(DISTINCT f.sales_transaction_id), 0), 2) AS atv_usd,
               round(100.0 * sum(f.returned_quantity_packs) / nullif(sum(f.quantity_sold_packs), 0), 2) AS return_rate_pct
        FROM fact_pharmacy_sales f
        JOIN dim_date d ON d.date_key = f.sales_date_key
        JOIN dim_location l ON l.location_key = f.location_key
        JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        WHERE d.year = 2025
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY 3, 1, 2, 4, 5
        """,
        """
        SELECT quarter, month_number, region, sales_channel, prescription_class,
               round(sum(net_sales), 2) AS nsv_usd,
               round(100.0 * sum(gross_margin) / nullif(sum(net_sales), 0), 1) AS gross_margin_pct,
               round(sum(net_sales) / nullif(sum(distinct_txns), 0), 2) AS atv_usd,
               round(100.0 * sum(returned_packs) / nullif(sum(packs_sold), 0), 2) AS return_rate_pct
        FROM agg_sales_region_channel_rx
        WHERE year = 2025
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY 3, 1, 2, 4, 5
        """,
    ),
    # Query 2 from Star.Schema sheet
    (
        "q2_coldchain_stockouts_wape_wastage",
        """
        SELECT d.season, hd.trauma_level, m.therapeutic_class, hd.hospital_name,
               sum(f.stockout_days) AS stockout_days,
               sum(f.unfulfilled_demand_packs) AS unfulfilled_packs,
               sum(f.consumed_quantity_packs + f.unfulfilled_demand_packs) AS unconstrained_demand_packs,
               round(100.0 * sum(abs(f.forecast_demand_packs - f.consumed_quantity_packs)) / nullif(sum(f.consumed_quantity_packs), 0), 1) AS wape_pct,
               sum(f.wastage_quantity_packs) AS cold_chain_shrinkage_packs
        FROM fact_hospital_demand f
        JOIN dim_date d ON d.date_key = f.demand_month_date_key
        JOIN dim_hospital hd ON hd.hospital_key = f.hospital_key
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        WHERE m.cold_chain_flag = 'Y' AND d.year IN (2024, 2025)
        GROUP BY 1, 2, 3, 4
        ORDER BY stockout_days DESC, unfulfilled_packs DESC, season, hospital_name, therapeutic_class
        LIMIT 25
        """,
        """
        SELECT season, trauma_level, therapeutic_class, hospital_name,
               sum(stockout_days) AS stockout_days,
               sum(unfulfilled_packs) AS unfulfilled_packs,
               sum(consumed_packs + unfulfilled_packs) AS unconstrained_demand_packs,
               round(100.0 * sum(abs_forecast_err) / nullif(sum(consumed_packs), 0), 1) AS wape_pct,
               sum(wastage_packs) AS cold_chain_shrinkage_packs
        FROM agg_coldchain_hospital_season
        WHERE year IN (2024, 2025)
        GROUP BY 1, 2, 3, 4
        ORDER BY stockout_days DESC, unfulfilled_packs DESC, season, hospital_name, therapeutic_class
        LIMIT 25
        """,
    ),
    # Query 3 from Star.Schema sheet (now with both RAW and OPTIMIZED variants!)
    ("q3_unconstrained_demand_otif_dwell_top_cities", Q3_RAW, Q3_OPT),
    # Query 4: Top 10 Products by Net Sales Value
    (
        "q4_top10_products_by_net_sales",
        """
        SELECT m.med_name, round(sum(f.net_sales_amount_usd), 2) AS net_sales
        FROM fact_pharmacy_sales f
        JOIN dim_medicine m ON m.medicine_key = f.medicine_key
        GROUP BY 1
        ORDER BY 2 DESC, 1
        LIMIT 10
        """,
        """
        SELECT m.med_name, round(sum(a.net_sales), 2) AS net_sales
        FROM agg_medicine_month a
        JOIN dim_medicine m ON m.medicine_key = a.medicine_key
        GROUP BY 1
        ORDER BY 2 DESC, 1
        LIMIT 10
        """,
    ),
    # Query 5: Margin & Return Rate by Standardized Channel
    (
        "q5_margin_and_return_rate_by_channel",
        """
        SELECT j.sales_channel,
               round(100.0 * sum(f.gross_margin_usd) / nullif(sum(f.net_sales_amount_usd), 0), 1) AS margin_pct,
               round(100.0 * sum(f.returned_quantity_packs) / nullif(sum(f.quantity_sold_packs), 0), 2) AS return_rate_pct
        FROM fact_pharmacy_sales f
        JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
        GROUP BY 1
        ORDER BY 1
        """,
        """
        SELECT sales_channel,
               round(100.0 * sum(gross_margin) / nullif(sum(net_sales), 0), 1) AS margin_pct,
               round(100.0 * sum(returned_packs) / nullif(sum(packs_sold), 0), 2) AS return_rate_pct
        FROM agg_sales_region_channel_rx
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
    print(f"[{status}] {name:<48} {variant:<10} {ms:>8.2f} ms ({rows} rows)")
    return status, ms, rows


def run(repeats: int = 3):
    init_db()
    con = duckdb.connect(DUCKDB_PATH)
    try:
        for stmt in OPT_SQL.split(";"):
            cleaned = "\n".join(line for line in stmt.splitlines() if not line.strip().startswith("--")).strip()
            if cleaned:
                con.execute(cleaned)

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
                JOIN dim_date d ON d.date_key = f.demand_month_date_key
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
