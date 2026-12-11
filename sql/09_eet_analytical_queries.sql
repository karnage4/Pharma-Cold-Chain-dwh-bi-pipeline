-- Phase 3 (Milestone 4): EET Analytical Queries (Raw Star Schema vs Pre-Aggregated Summary Cubes)
-- Benchmark Queries EET_Q1 .. EET_Q4

-- EET_Q1_RAW: Monthly IoT Excursion Events, Thermal Exposure Hours & Compliance % by Asset Type
SELECT
    strftime(d.full_date, '%Y-%m') AS year_month,
    j.asset_type,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(f.temp_breach_count) AS temp_breaches,
    SUM(f.humidity_breach_count) AS humidity_breaches,
    SUM(f.shock_breach_count) AS shock_breaches,
    ROUND(SUM(f.exposure_duration_hours), 2) AS total_exposure_hrs,
    ROUND(100.0 * (COUNT(*) - SUM(f.excursion_count)) / NULLIF(COUNT(*), 0), 2) AS compliance_pct
FROM fact_iot_telemetry f
JOIN dim_date d ON d.date_key = f.event_date_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1, 2
ORDER BY 1, 2;

-- EET_Q2_RAW: Warehouse Zone & In-Transit Vehicle Excursion Heatmap by Hub & Storage Condition
SELECT
    w.warehouse_id,
    w.warehouse_name,
    z.storage_zone_id,
    dev.storage_condition,
    j.asset_type,
    COUNT(*) AS total_readings,
    SUM(f.excursion_count) AS excursion_events,
    SUM(CASE WHEN j.alert_severity = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    ROUND(MAX(f.temperature_c), 2) AS peak_temp_c,
    ROUND(MAX(f.temp_deviation_c), 2) AS max_temp_dev_c
FROM fact_iot_telemetry f
JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key
JOIN dim_storage_zone z ON z.storage_zone_key = f.storage_zone_key
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1, 2, 3, 4, 5
ORDER BY excursion_events DESC, warehouse_id;

-- EET_Q3_RAW: Carrier OTIF (%), Freight Cost Efficiency & Correlated In-Transit IoT Excursions
SELECT
    c.carrier_id,
    c.carrier_name,
    c.transport_mode,
    COUNT(*) AS total_shipments,
    ROUND(100.0 * SUM(CASE WHEN f.otif_flag = 'Y' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS otif_pct,
    ROUND(SUM(f.freight_cost_usd), 2) AS total_freight_usd,
    ROUND(AVG(f.transit_hours), 2) AS avg_transit_hrs,
    SUM(CASE WHEN f.iot_excursion_flag = 'Y' THEN 1 ELSE 0 END) AS iot_breached_shipments,
    SUM(f.iot_excursion_count) AS total_iot_excursions
FROM fact_traceability_delivery f
JOIN dim_carrier c ON c.carrier_key = f.carrier_key
GROUP BY 1, 2, 3
ORDER BY total_freight_usd DESC;

-- EET_Q4_RAW: Hourly Thermal Exposure Aggregation (Peak Excursion Hours Across Network)
SELECT
    f.event_hour,
    j.asset_type,
    dev.storage_condition,
    COUNT(*) AS readings,
    SUM(f.excursion_count) AS excursions,
    ROUND(AVG(f.temperature_c), 2) AS avg_temp_c,
    ROUND(SUM(f.exposure_duration_hours), 2) AS exposure_hrs
FROM fact_iot_telemetry f
JOIN dim_device dev ON dev.device_key = f.device_key
JOIN dim_eet_junk j ON j.eet_junk_key = f.eet_junk_key
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
