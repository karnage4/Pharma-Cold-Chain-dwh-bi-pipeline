-- Phase 1 SDI Analytical Query Layer & Optimization SQL (DuckDB)
-- Aligned 100% with DWH_Template_KHR.xlsx (Star.Schema 3 Dimensional Queries + Fact.Table Indexes)

-- ============================================================================
-- 1. PRE-AGGREGATED SUMMARY TABLES (MATERIALIZED FOR SUB-SECOND OLAP)
-- ============================================================================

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

-- ============================================================================
-- 2. OLAP INDEXES (MATCHING Fact.Table SHEET)
-- ============================================================================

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
CREATE INDEX IF NOT EXISTS idx_demand_junk ON fact_hospital_demand(demand_junk_key);

-- ============================================================================
-- 3. FIVE DIMENSIONAL ANALYTICAL QUERIES (OPTIMIZED VARIANTS)
-- ============================================================================

-- Q1 (Star.Schema Query 1): Monthly NSV, Gross Margin %, ATV & Return Rate % by Channel, Rx/OTC, Region & Quarter
SELECT quarter, month_number, region, sales_channel, prescription_class,
       round(sum(net_sales), 2) AS nsv_usd,
       round(100.0 * sum(gross_margin) / nullif(sum(net_sales), 0), 1) AS gross_margin_pct,
       round(sum(net_sales) / nullif(sum(distinct_txns), 0), 2) AS atv_usd,
       round(100.0 * sum(returned_packs) / nullif(sum(packs_sold), 0), 2) AS return_rate_pct
FROM agg_sales_region_channel_rx
WHERE year = 2025
GROUP BY 1, 2, 3, 4, 5
ORDER BY 3, 1, 2, 4, 5;

-- Q2 (Star.Schema Query 2): Cold-Chain Stockout Days, Unfulfilled Demand, WAPE & Wastage by Trauma Level & Season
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
LIMIT 25;

-- Q3 (Star.Schema Query 3): Cross-Fact Unconstrained Demand + Retail Near-Expiry, Store OTIF & Shelf Dwell Time
SELECT city, year, month_number, med_name,
       unconstrained_demand_packs, critical_expiry_retail_packs,
       avg_shelf_dwell_days, store_delivery_otif_pct, hospital_wastage_packs
FROM agg_city_month_unconstrained_demand
WHERE city IN ('New York', 'Los Angeles', 'Chicago') AND year = 2025
ORDER BY unconstrained_demand_packs DESC, city, month_number, med_name
LIMIT 25;

-- Q4: Top 10 Products by Net Sales Value
SELECT m.med_name, round(sum(a.net_sales), 2) AS net_sales
FROM agg_medicine_month a
JOIN dim_medicine m ON m.medicine_key = a.medicine_key
GROUP BY 1
ORDER BY 2 DESC, 1
LIMIT 10;

-- Q5: Margin & Return Rate by Standardized Sales Channel
SELECT sales_channel,
       round(100.0 * sum(gross_margin) / nullif(sum(net_sales), 0), 1) AS margin_pct,
       round(100.0 * sum(returned_packs) / nullif(sum(packs_sold), 0), 2) AS return_rate_pct
FROM agg_sales_region_channel_rx
GROUP BY 1
ORDER BY 1;
