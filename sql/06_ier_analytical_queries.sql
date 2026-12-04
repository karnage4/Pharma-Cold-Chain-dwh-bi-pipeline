-- Phase 2 (Milestone 3): IER Analytical SQL Queries (Aligned to Warehouse Stockout/Overstock, Near-Expiry 30/60/90d, FEFO & Replenishment)

-- Q1: Monthly Warehouse Stockout, Overstock & Inventory Value
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    w.warehouse_name,
    l.region,
    m.cold_chain_flag,
    COUNT(*) AS lot_snapshots,
    SUM(CASE WHEN j.stockout_flag = 'Y' THEN 1 ELSE 0 END) AS stockout_events,
    SUM(CASE WHEN j.overstock_flag = 'Y' THEN 1 ELSE 0 END) AS overstock_events,
    ROUND(AVG(f.bin_utilization_pct), 2) AS avg_bin_util_pct,
    ROUND(SUM(f.inventory_value_usd), 2) AS total_inventory_value_usd
FROM fact_warehouse_inventory_snapshot f
JOIN dim_date d ON d.date_key = f.snapshot_date_key
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_location l ON l.location_key = f.location_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 4;

-- Q2: Near-Expiry 30/60/90-Day Financial Risk Matrix by Warehouse & Expiry Band
SELECT
    w.warehouse_name,
    m.cold_chain_flag,
    j.expiry_risk_band,
    COUNT(*) AS lot_snapshots,
    SUM(f.closing_quantity_packs) AS closing_packs,
    ROUND(SUM(f.at_risk_30d_value_usd), 2) AS risk_30d_usd,
    ROUND(SUM(f.at_risk_60d_value_usd), 2) AS risk_60d_usd,
    ROUND(SUM(f.at_risk_90d_value_usd), 2) AS risk_90d_usd,
    ROUND(SUM(f.expired_loss_value_usd), 2) AS expired_loss_usd
FROM fact_warehouse_inventory_snapshot f
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2, 3
ORDER BY risk_90d_usd DESC;

-- Q3: FEFO Compliance Score & Picking Accuracy per Warehouse and Storage Condition
SELECT
    w.warehouse_name,
    sz.storage_condition,
    COUNT(*) AS total_snapshots,
    SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) AS fefo_compliant,
    ROUND(SUM(CASE WHEN j.fefo_compliance_flag = 'Y' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS fefo_compliance_pct,
    ROUND(AVG(f.dock_to_stock_hours), 2) AS avg_dock_to_stock_hrs,
    ROUND(AVG(f.order_picking_accuracy_pct), 2) AS avg_picking_acc_pct
FROM fact_warehouse_inventory_snapshot f
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_storage_zone sz ON sz.storage_zone_key = f.storage_zone_key
JOIN dim_ier_junk j ON j.ier_junk_key = f.ier_junk_key
GROUP BY 1, 2
ORDER BY fefo_compliance_pct ASC;

-- Q4: Carrier OTIF Delivery Performance & Freight Efficiency
SELECT
    c.carrier_name,
    c.transport_mode,
    COUNT(*) AS shipment_lines,
    ROUND(SUM(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS otif_pct,
    ROUND(AVG(f.transit_hours), 2) AS avg_transit_hrs,
    ROUND(AVG(f.delivery_delay_days), 2) AS avg_delay_days,
    ROUND(SUM(f.freight_cost_usd), 2) AS total_freight_usd,
    SUM(f.damaged_quantity_packs + f.short_quantity_packs) AS exception_packs
FROM fact_manufacturer_delivery f
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
GROUP BY 1, 2
ORDER BY otif_pct ASC;

-- Q5: Manufacturing Plant Yield, Lead Time & Delay Performance
SELECT
    p.plant_name,
    m.cold_chain_flag,
    COUNT(*) AS total_batches,
    ROUND(AVG(f.yield_pct), 2) AS avg_yield_pct,
    ROUND(AVG(f.manufacturing_lead_time_days), 1) AS avg_lead_days,
    ROUND(AVG(f.delay_days), 2) AS avg_delay_days,
    SUM(f.rejected_quantity_packs) AS rejected_packs,
    ROUND(SUM(f.total_manufacturing_cost_usd), 2) AS total_mfg_cost_usd
FROM fact_manufacturing_batch f
JOIN dim_plant p ON p.plant_key = f.plant_key
JOIN dim_medicine m ON m.medicine_key = f.medicine_key
GROUP BY 1, 2
ORDER BY avg_yield_pct ASC;
