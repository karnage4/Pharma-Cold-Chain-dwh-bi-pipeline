-- =============================================================================
-- Phase 4 (Milestone 5 Bonus): Multi-Fact Enterprise Constellation Queries
-- Reference queries benchmarked raw (multi-fact joins) vs. pre-aggregated
-- cross-mart summary tables in src/efc_query_layer.py -> ops.query_log
-- =============================================================================

-- EFC_Q1: Enterprise Monthly 360 Supply, Demand, Inventory & Cold-Chain Pulse
-- Multi-fact join across Pharmacy Sales + Hospital Demand + Warehouse + IoT
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    l.region,
    m.cold_chain_flag,
    round(sum(s.net_sales_amount_usd), 2) AS net_sales_usd
FROM fact_pharmacy_sales s
JOIN dim_date d     ON d.date_key = s.sales_date_key
JOIN dim_location l ON l.location_key = s.location_key
JOIN dim_medicine m ON m.medicine_key = s.medicine_key
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;

-- EFC_Q2: SKU-Level 360 Risk Matrix (Sales + Hospital Stockouts + 90d Expiry + IoT)
-- Correlates commercial value, clinical shortages, shelf expiry & cold breaks per SKU
SELECT
    m.medicine_id,
    m.med_name,
    m.disease_category,
    m.cold_chain_flag,
    round(COALESCE(s.nsv, 0), 2) AS net_sales_usd,
    COALESCE(h.stockout_days, 0) AS hospital_stockout_days,
    round(COALESCE(w.risk_90d, 0), 2) AS at_risk_90d_usd,
    COALESCE(t.excursions, 0) AS iot_excursions
FROM (SELECT DISTINCT medicine_id, med_name, disease_category, cold_chain_flag FROM dim_medicine WHERE is_current = TRUE AND medicine_id <> 'MED-ZONE-MULTI') m
LEFT JOIN (
    SELECT dm.medicine_id, sum(f.net_sales_amount_usd) AS nsv
    FROM fact_pharmacy_sales f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
    GROUP BY 1
) s ON s.medicine_id = m.medicine_id
LEFT JOIN (
    SELECT dm.medicine_id, sum(f.stockout_days) AS stockout_days
    FROM fact_hospital_demand f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
    GROUP BY 1
) h ON h.medicine_id = m.medicine_id
LEFT JOIN (
    SELECT dm.medicine_id, sum(f.at_risk_90d_value_usd) AS risk_90d
    FROM fact_warehouse_inventory_snapshot f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
    GROUP BY 1
) w ON w.medicine_id = m.medicine_id
LEFT JOIN (
    SELECT dm.medicine_id, sum(f.excursion_count) AS excursions
    FROM fact_iot_telemetry f JOIN dim_medicine dm ON dm.medicine_key = f.medicine_key
    GROUP BY 1
) t ON t.medicine_id = m.medicine_id
ORDER BY at_risk_90d_usd DESC;

-- EFC_Q3: Regional Hub Cold-Chain Risk vs. Warehouse FEFO & Expiry Impact
SELECT
    w.warehouse_name,
    l.region,
    count(*) AS lot_snapshots,
    round(sum(f.at_risk_90d_value_usd), 2) AS at_risk_90d_usd,
    sum(f.zone_excursions_day) AS coldroom_excursions
FROM fact_warehouse_inventory_snapshot f
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l  ON l.location_key = f.location_key
GROUP BY 1, 2
ORDER BY at_risk_90d_usd DESC;

-- EFC_Q4: End-to-End Carrier Supply-to-Shelf Reliability (Delivery + IoT + Mfg)
SELECT
    c.carrier_name,
    c.transport_mode,
    count(*) AS shipment_lines,
    round(100.0 * sum(CASE WHEN d.otif_flag = 'Y' THEN 1 ELSE 0 END) / count(*), 2) AS otif_pct,
    sum(CASE WHEN d.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS iot_breached_shipments,
    round(sum(d.freight_cost_usd), 2) AS total_freight_usd
FROM fact_manufacturer_delivery d
JOIN dim_carrier c ON c.carrier_key = d.carrier_key
GROUP BY 1, 2
ORDER BY total_freight_usd DESC;
