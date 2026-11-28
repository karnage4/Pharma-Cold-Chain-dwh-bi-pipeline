"""
Phase 1 Milestone 2 — Gold BI Serving Layer Publisher (DuckDB -> PostgreSQL mart_sdi.*)

Reads the validated DuckDB Star Schema (warehouse/sdi.duckdb, read_only=True) and
publishes 5 clean, filter-ready BI Gold tables into PostgreSQL schema `mart_sdi`,
plus logs every refresh snapshot into `ops.bi_refresh_log` so the live Streamlit
BI dashboard updates immediately after each Airflow run without DuckDB file locks.
"""
import time
import duckdb
import pandas as pd
from sqlalchemy import Date, text
from proj_config import DUCKDB_PATH
from proj_db import engine, init_db


SALES_CUBE_SQL = """
SELECT
    d.year,
    d.quarter,
    d.month_number,
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.season,
    l.region,
    j.sales_channel,
    m.prescription_class,
    m.cold_chain_flag,
    CAST(SUM(f.gross_sales_amount_usd) AS DOUBLE) AS gross_sales,
    CAST(SUM(f.discount_amount_usd) AS DOUBLE) AS discount_amount,
    CAST(SUM(f.net_sales_amount_usd) AS DOUBLE) AS net_sales,
    CAST(SUM(f.cost_of_goods_sold_usd) AS DOUBLE) AS cogs,
    CAST(SUM(f.gross_margin_usd) AS DOUBLE) AS gross_margin,
    CAST(SUM(f.quantity_sold_packs) AS BIGINT) AS packs_sold,
    CAST(SUM(f.returned_quantity_packs) AS BIGINT) AS returned_packs,
    CAST(COUNT(DISTINCT f.sales_transaction_id) AS BIGINT) AS distinct_txns,
    CAST(SUM(CASE WHEN j.expiry_band_at_sale = '<90 Days (Critical)' THEN f.quantity_sold_packs ELSE 0 END) AS BIGINT) AS critical_expiry_packs,
    CAST(COUNT(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS BIGINT) AS total_deliveries,
    CAST(COUNT(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL AND j.delivery_otif_flag = 'Y' THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS BIGINT) AS otif_deliveries,
    CAST(SUM(CASE WHEN dd.full_date IS NOT NULL THEN datediff('day', dd.full_date, d.full_date) ELSE 0 END) AS DOUBLE) AS sum_dwell_days,
    CAST(COUNT(CASE WHEN dd.full_date IS NOT NULL THEN 1 END) AS BIGINT) AS dwell_cnt,
    CAST(SUM(COALESCE(f.recommended_sales_price_usd, 0) * f.quantity_sold_packs) AS DOUBLE) AS mrp_benchmark_value
FROM fact_pharmacy_sales f
JOIN dim_date d ON d.date_key = f.sales_date_key
LEFT JOIN dim_date dd ON dd.date_key = f.delivery_date_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9
"""


HOSPITAL_CUBE_SQL = """
SELECT
    d.year,
    d.quarter,
    d.month_number,
    strftime(d.full_date, '%Y-%m') AS year_month,
    d.season,
    l.region,
    l.city,
    hd.hospital_name,
    hd.hospital_type,
    hd.trauma_level,
    m.therapeutic_class,
    m.med_name,
    m.cold_chain_flag,
    m.prescription_class,
    CAST(SUM(f.forecast_demand_packs) AS BIGINT) AS forecast_packs,
    CAST(SUM(f.requested_quantity_packs) AS BIGINT) AS requested_packs,
    CAST(SUM(f.consumed_quantity_packs) AS BIGINT) AS consumed_packs,
    CAST(SUM(f.unfulfilled_demand_packs) AS BIGINT) AS unfulfilled_packs,
    CAST(SUM(f.stockout_days) AS BIGINT) AS stockout_days,
    CAST(SUM(f.wastage_quantity_packs) AS BIGINT) AS wastage_packs,
    CAST(AVG(f.closing_stock_packs) AS DOUBLE) AS avg_closing_stock,
    CAST(AVG(f.occupancy_rate_pct) AS DOUBLE) AS avg_occupancy_pct,
    CAST(SUM(COALESCE(hd.licensed_beds, 0) * (COALESCE(f.occupancy_rate_pct, 0) / 100.0) * 30.0) AS DOUBLE) AS occupied_bed_days,
    CAST(SUM(ABS(f.forecast_demand_packs - f.consumed_quantity_packs)) AS BIGINT) AS abs_forecast_err
FROM fact_hospital_demand f
JOIN dim_date d ON d.date_key = f.demand_month_date_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_hospital hd ON hd.hospital_key = f.hospital_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14
"""


COLDCHAIN_VELOCITY_SQL = """
WITH r AS (
    SELECT
        d.year,
        strftime(d.full_date, '%Y-%m') AS year_month,
        d.season,
        l.region,
        m.medicine_id,
        m.med_name,
        m.therapeutic_class,
        m.disease_category,
        m.cold_chain_flag,
        m.prescription_class,
        m.shelf_life_months,
        CAST(SUM(f.quantity_sold_packs) AS BIGINT) AS retail_packs_sold,
        CAST(SUM(f.net_sales_amount_usd) AS DOUBLE) AS net_sales,
        CAST(SUM(f.gross_margin_usd) AS DOUBLE) AS gross_margin,
        CAST(SUM(f.gross_sales_amount_usd) AS DOUBLE) AS gross_sales,
        CAST(SUM(f.discount_amount_usd) AS DOUBLE) AS discount_amount,
        CAST(SUM(f.returned_quantity_packs) AS BIGINT) AS returned_packs,
        CAST(SUM(COALESCE(f.recommended_sales_price_usd, 0) * f.quantity_sold_packs) AS DOUBLE) AS mrp_benchmark_value
    FROM fact_pharmacy_sales f
    JOIN dim_date d ON d.date_key = f.sales_date_key
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
),
h AS (
    SELECT
        d.year,
        strftime(d.full_date, '%Y-%m') AS year_month,
        d.season,
        l.region,
        m.medicine_id,
        CAST(SUM(f.consumed_quantity_packs) AS BIGINT) AS hosp_consumed_packs,
        CAST(SUM(f.unfulfilled_demand_packs) AS BIGINT) AS hosp_unfulfilled_packs,
        CAST(SUM(f.stockout_days) AS BIGINT) AS stockout_days,
        CAST(SUM(f.wastage_quantity_packs) AS BIGINT) AS wastage_packs
    FROM fact_hospital_demand f
    JOIN dim_date d ON d.date_key = f.demand_month_date_key
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    GROUP BY 1, 2, 3, 4, 5
)
SELECT
    r.year,
    r.year_month,
    r.season,
    r.region,
    r.medicine_id,
    r.med_name,
    r.therapeutic_class,
    r.disease_category,
    r.cold_chain_flag,
    r.prescription_class,
    r.shelf_life_months,
    r.retail_packs_sold,
    r.net_sales,
    r.gross_margin,
    r.gross_sales,
    r.discount_amount,
    r.returned_packs,
    r.mrp_benchmark_value,
    COALESCE(h.hosp_consumed_packs, 0) AS hosp_consumed_packs,
    COALESCE(h.hosp_unfulfilled_packs, 0) AS hosp_unfulfilled_packs,
    COALESCE(h.stockout_days, 0) AS stockout_days,
    COALESCE(h.wastage_packs, 0) AS wastage_packs,
    r.retail_packs_sold + COALESCE(h.hosp_consumed_packs, 0) + COALESCE(h.hosp_unfulfilled_packs, 0) AS total_unconstrained_packs
FROM r
LEFT JOIN h
  ON r.year_month = h.year_month AND r.region = h.region AND r.medicine_id = h.medicine_id
"""


CITY_SKU_ACTION_SQL = """
WITH retail AS (
    SELECT
        l.city,
        l.region,
        d.year,
        strftime(d.full_date, '%Y-%m') AS year_month,
        d.season,
        m.medicine_id,
        m.med_name,
        m.therapeutic_class,
        m.cold_chain_flag,
        m.prescription_class,
        CAST(SUM(f.quantity_sold_packs) AS BIGINT) AS retail_packs_sold,
        CAST(SUM(f.net_sales_amount_usd) AS DOUBLE) AS retail_nsv_usd,
        CAST(SUM(f.gross_margin_usd) AS DOUBLE) AS retail_margin_usd,
        CAST(SUM(CASE WHEN j.expiry_band_at_sale = '<90 Days (Critical)' THEN f.quantity_sold_packs ELSE 0 END) AS BIGINT) AS critical_expiry_packs,
        CAST(COUNT(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS BIGINT) AS total_deliveries,
        CAST(COUNT(DISTINCT CASE WHEN f.delivery_date_key IS NOT NULL AND j.delivery_otif_flag = 'Y' THEN CAST(f.pharmacy_key AS VARCHAR) || '-' || CAST(f.delivery_date_key AS VARCHAR) END) AS BIGINT) AS otif_deliveries,
        CAST(SUM(CASE WHEN dd.full_date IS NOT NULL THEN datediff('day', dd.full_date, d.full_date) ELSE 0 END) AS DOUBLE) AS sum_dwell_days,
        CAST(COUNT(CASE WHEN dd.full_date IS NOT NULL THEN 1 END) AS BIGINT) AS dwell_cnt
    FROM fact_pharmacy_sales f
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_date d ON d.date_key = f.sales_date_key
    LEFT JOIN dim_date dd ON dd.date_key = f.delivery_date_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    JOIN dim_sales_junk j ON j.sales_junk_key = f.sales_junk_key
    GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
),
hosp AS (
    SELECT
        l.city,
        l.region,
        d.year,
        strftime(d.full_date, '%Y-%m') AS year_month,
        d.season,
        m.medicine_id,
        m.med_name,
        m.therapeutic_class,
        m.cold_chain_flag,
        m.prescription_class,
        CAST(SUM(f.forecast_demand_packs) AS BIGINT) AS hosp_forecast_packs,
        CAST(SUM(f.consumed_quantity_packs) AS BIGINT) AS hosp_consumed_packs,
        CAST(SUM(f.unfulfilled_demand_packs) AS BIGINT) AS hosp_unfulfilled_packs,
        CAST(SUM(f.stockout_days) AS BIGINT) AS hosp_stockout_days,
        CAST(SUM(f.wastage_quantity_packs) AS BIGINT) AS hosp_wastage_packs,
        CAST(SUM(ABS(f.forecast_demand_packs - f.consumed_quantity_packs)) AS BIGINT) AS abs_forecast_err
    FROM fact_hospital_demand f
    JOIN dim_location l ON l.location_key = f.location_key
    JOIN dim_date d ON d.date_key = f.demand_month_date_key
    JOIN dim_medicine m ON m.medicine_key = f.medicine_key
    GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
)
SELECT
    COALESCE(r.city, h.city) AS city,
    COALESCE(r.region, h.region) AS region,
    COALESCE(r.year, h.year) AS year,
    COALESCE(r.year_month, h.year_month) AS year_month,
    COALESCE(r.season, h.season) AS season,
    COALESCE(r.medicine_id, h.medicine_id) AS medicine_id,
    COALESCE(r.med_name, h.med_name) AS med_name,
    COALESCE(r.therapeutic_class, h.therapeutic_class) AS therapeutic_class,
    COALESCE(r.cold_chain_flag, h.cold_chain_flag) AS cold_chain_flag,
    COALESCE(r.prescription_class, h.prescription_class) AS prescription_class,
    COALESCE(r.retail_packs_sold, 0) AS retail_packs_sold,
    COALESCE(r.retail_nsv_usd, 0.0) AS retail_nsv_usd,
    COALESCE(r.retail_margin_usd, 0.0) AS retail_margin_usd,
    COALESCE(r.critical_expiry_packs, 0) AS critical_expiry_packs,
    COALESCE(r.total_deliveries, 0) AS total_deliveries,
    COALESCE(r.otif_deliveries, 0) AS otif_deliveries,
    COALESCE(r.sum_dwell_days, 0.0) AS sum_dwell_days,
    COALESCE(r.dwell_cnt, 0) AS dwell_cnt,
    COALESCE(h.hosp_forecast_packs, 0) AS hosp_forecast_packs,
    COALESCE(h.hosp_consumed_packs, 0) AS hosp_consumed_packs,
    COALESCE(h.hosp_unfulfilled_packs, 0) AS hosp_unfulfilled_packs,
    COALESCE(h.hosp_stockout_days, 0) AS hosp_stockout_days,
    COALESCE(h.hosp_wastage_packs, 0) AS hosp_wastage_packs,
    COALESCE(h.abs_forecast_err, 0) AS abs_forecast_err,
    COALESCE(r.retail_packs_sold, 0) + COALESCE(h.hosp_consumed_packs, 0) + COALESCE(h.hosp_unfulfilled_packs, 0) AS unconstrained_demand_packs
FROM retail r
FULL OUTER JOIN hosp h
  ON r.city = h.city
 AND r.year_month = h.year_month
 AND r.medicine_id = h.medicine_id
"""


def publish_bi_mart(run_label: str = "manual_publish", log_refresh: bool = True) -> dict:
    """
    Publish Gold BI tables from DuckDB into PostgreSQL `mart_sdi.*` and log a
    timestamped snapshot into `ops.bi_refresh_log`.
    """
    t0 = time.perf_counter()
    init_db()

    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        sales_cube = con.execute(SALES_CUBE_SQL).df()
        hosp_cube = con.execute(HOSPITAL_CUBE_SQL).df()
        velocity_df = con.execute(COLDCHAIN_VELOCITY_SQL).df()
        action_df = con.execute(CITY_SKU_ACTION_SQL).df()

        # Headline snapshot metrics directly from fact tables
        s_meta = con.execute(
            """
            SELECT
                CAST(MIN(d.full_date) AS VARCHAR),
                CAST(MAX(d.full_date) AS VARCHAR),
                COUNT(DISTINCT strftime(d.full_date, '%Y-%m')),
                COUNT(*),
                CAST(SUM(f.net_sales_amount_usd) AS DOUBLE),
                CAST(SUM(f.gross_margin_usd) AS DOUBLE),
                CAST(SUM(f.quantity_sold_packs) AS BIGINT)
            FROM fact_pharmacy_sales f
            JOIN dim_date d ON d.date_key = f.sales_date_key
            """
        ).fetchone()
        h_meta = con.execute(
            """
            SELECT
                COUNT(*),
                CAST(COALESCE(SUM(consumed_quantity_packs), 0) AS BIGINT),
                CAST(COALESCE(SUM(unfulfilled_demand_packs), 0) AS BIGINT),
                CAST(COALESCE(SUM(CASE WHEN m.cold_chain_flag = 'Y' THEN f.stockout_days ELSE 0 END), 0) AS BIGINT)
            FROM fact_hospital_demand f
            JOIN dim_medicine m ON m.medicine_key = f.medicine_key
            """
        ).fetchone()
    finally:
        con.close()

    min_date, max_date, distinct_months, sales_rows, total_nsv, total_margin, retail_packs = s_meta
    hosp_rows, hosp_consumed, hosp_unfulfilled, cc_stockout_days = h_meta
    unconstrained_total = int(retail_packs) + int(hosp_consumed) + int(hosp_unfulfilled)
    total_stockout_days = int(hosp_cube["stockout_days"].sum())
    total_deliv = int(sales_cube["total_deliveries"].sum())
    otif_pct = round((float(sales_cube["otif_deliveries"].sum()) / total_deliv * 100.0) if total_deliv > 0 else 0.0, 4)

    # Conformed Power BI Star-Schema Slicer Dimensions (1:* across all 4 cubes)
    dim_year = (
        pd.DataFrame({"year": sorted(sales_cube["year"].dropna().astype(int).unique().tolist())})
    )
    dim_year["period_group"] = dim_year["year"].apply(
        lambda y: "2026 Automated Refresh" if y >= 2026 else "2023-2025 Baseline"
    )

    dim_year_month = (
        sales_cube[["year_month", "year", "quarter", "month_number", "season"]]
        .drop_duplicates()
        .sort_values(["year", "month_number"])
        .reset_index(drop=True)
    )
    dim_year_month["month_date"] = pd.to_datetime(dim_year_month["year_month"] + "-01").dt.date
    dim_year_month["quarter_label"] = dim_year_month["year"].astype(int).astype(str) + " " + dim_year_month["quarter"].astype(str)
    dim_year_month["month_sort"] = dim_year_month["year"].astype(int) * 100 + dim_year_month["month_number"].astype(int)
    dim_year_month["period_group"] = dim_year_month["year"].apply(
        lambda y: "2026 Automated Refresh" if int(y) >= 2026 else "2023-2025 Baseline"
    )

    all_regions = sorted(
        set(sales_cube["region"].dropna()) | set(hosp_cube["region"].dropna())
    )
    dim_region = pd.DataFrame({"region": all_regions})

    dim_coldchain = pd.DataFrame(
        [
            {"cold_chain_flag": "Y", "storage_label": "Cold-Chain (2-8 C)"},
            {"cold_chain_flag": "N", "storage_label": "Ambient"},
        ]
    )

    all_rx = sorted(
        set(sales_cube["prescription_class"].dropna()) | set(hosp_cube["prescription_class"].dropna())
    )
    dim_rx = pd.DataFrame({"prescription_class": all_rx})

    season_order = {"Winter/Flu": 1, "Spring": 2, "Summer": 3, "Autumn": 4}
    all_seasons = sorted(
        set(sales_cube["season"].dropna()) | set(hosp_cube["season"].dropna()),
        key=lambda s: season_order.get(s, 99),
    )
    dim_season = pd.DataFrame(
        [{"season": s, "season_sort": season_order.get(s, 99)} for s in all_seasons]
    )

    # Publish atomically inside PostgreSQL mart_sdi schema
    tables = {
        "dim_year": dim_year,
        "dim_year_month": dim_year_month,
        "dim_region": dim_region,
        "dim_coldchain": dim_coldchain,
        "dim_rx": dim_rx,
        "dim_season": dim_season,
        "sales_cube": sales_cube,
        "hospital_cube": hosp_cube,
        "coldchain_velocity": velocity_df,
        "city_sku_action": action_df,
    }
    with engine.begin() as pg_conn:
        for tname, df in tables.items():
            col_dtypes = {"month_date": Date()} if tname == "dim_year_month" else None
            df.to_sql(tname, pg_conn, schema="mart_sdi", if_exists="replace", index=False, chunksize=5000, dtype=col_dtypes)

        duration_sec = round(time.perf_counter() - t0, 3)
        if log_refresh:
            pg_conn.execute(
                text(
                    """
                    INSERT INTO ops.bi_refresh_log (
                        run_label, min_date, max_date, distinct_months,
                        sales_rows, hospital_rows, total_nsv_usd, total_margin_usd,
                        unconstrained_demand_packs, coldchain_stockout_days,
                        total_stockout_days, otif_pct, refresh_duration_sec
                    ) VALUES (
                        :run_label, :min_date, :max_date, :distinct_months,
                        :sales_rows, :hospital_rows, :total_nsv, :total_margin,
                        :unconstrained_total, :cc_stockout_days,
                        :total_stockout_days, :otif_pct, :duration_sec
                    )
                    """
                ),
                {
                    "run_label": run_label,
                    "min_date": min_date,
                    "max_date": max_date,
                    "distinct_months": int(distinct_months),
                    "sales_rows": int(sales_rows),
                    "hospital_rows": int(hosp_rows),
                    "total_nsv": round(float(total_nsv), 2),
                    "total_margin": round(float(total_margin), 2),
                    "unconstrained_total": unconstrained_total,
                    "cc_stockout_days": int(cc_stockout_days),
                    "total_stockout_days": total_stockout_days,
                    "otif_pct": otif_pct,
                    "duration_sec": duration_sec,
                },
            )

    summary = {
        "run_label": run_label,
        "min_date": min_date,
        "max_date": max_date,
        "distinct_months": int(distinct_months),
        "sales_rows": int(sales_rows),
        "hospital_rows": int(hosp_rows),
        "total_nsv_usd": round(float(total_nsv), 2),
        "total_margin_usd": round(float(total_margin), 2),
        "unconstrained_demand_packs": unconstrained_total,
        "coldchain_stockout_days": int(cc_stockout_days),
        "mart_tables_published": {k: len(v) for k, v in tables.items()},
        "duration_sec": duration_sec,
    }
    print(f"[BI MART PUBLISHED] {summary}")
    return summary


if __name__ == "__main__":
    publish_bi_mart("cli_publish")
