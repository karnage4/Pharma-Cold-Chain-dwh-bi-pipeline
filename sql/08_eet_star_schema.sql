-- Phase 3 (Milestone 4): End-to-End Traceability & Cold-Chain Performance (EET) Star Schema DDL (DuckDB)
-- 9 Dimensions (6 Conformed + 3 New EET: dim_device, dim_vehicle, dim_eet_junk), 5 Role-Playing Views, 3 Fact Tables

CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER,
    full_date DATE,
    day_of_week VARCHAR,
    week_of_year TINYINT,
    month_number TINYINT,
    month_name VARCHAR,
    quarter VARCHAR,
    year SMALLINT,
    season VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_medicine (
    medicine_key INTEGER,
    medicine_id VARCHAR,
    internal_sku VARCHAR,
    gtin14 VARCHAR,
    med_name VARCHAR,
    fictional_brand_name VARCHAR,
    disease_category VARCHAR,
    therapeutic_class VARCHAR,
    dosage_form VARCHAR,
    strength VARCHAR,
    prescription_class VARCHAR,
    cold_chain_flag VARCHAR,
    shelf_life_months SMALLINT,
    storage_temp_min_c DECIMAL(6,2),
    storage_temp_max_c DECIMAL(6,2),
    unit_mfg_cost_usd DECIMAL(10,2),
    effective_from DATE,
    effective_to DATE,
    is_current VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_location (
    location_key INTEGER,
    city VARCHAR,
    state_code VARCHAR,
    state_name VARCHAR,
    region VARCHAR,
    country VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_warehouse (
    warehouse_key INTEGER,
    warehouse_id VARCHAR,
    warehouse_gln VARCHAR,
    warehouse_name VARCHAR,
    location_key INTEGER,
    warehouse_total_capacity_packs BIGINT
);

CREATE TABLE IF NOT EXISTS dim_storage_zone (
    storage_zone_key INTEGER,
    storage_zone_id VARCHAR,
    warehouse_id VARCHAR,
    storage_condition VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_carrier (
    carrier_key INTEGER,
    carrier_id VARCHAR,
    carrier_name VARCHAR,
    transport_mode VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_device (
    device_key INTEGER,
    device_id VARCHAR,
    device_type VARCHAR,
    asset_type VARCHAR,
    source_stream VARCHAR,
    storage_condition VARCHAR,
    allowed_min_temp_c DECIMAL(6,2),
    allowed_max_temp_c DECIMAL(6,2),
    max_humidity_pct DECIMAL(6,2)
);

CREATE TABLE IF NOT EXISTS dim_vehicle (
    vehicle_key INTEGER,
    vehicle_id VARCHAR,
    carrier_id VARCHAR,
    carrier_name VARCHAR,
    transport_mode VARCHAR,
    vehicle_type VARCHAR,
    refrigeration_grade VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_eet_junk (
    eet_junk_key INTEGER,
    asset_type VARCHAR,
    alert_severity VARCHAR,
    temp_breach_flag VARCHAR,
    humidity_breach_flag VARCHAR,
    shock_breach_flag VARCHAR,
    door_open_flag VARCHAR,
    threshold_breach_flag VARCHAR,
    reading_quality VARCHAR,
    late_arrival_flag VARCHAR,
    excursion_type VARCHAR
);

-- Fact Table 1: IoT Telemetry Sensor Event Fact (Transactional, ~293K+ rows)
CREATE TABLE IF NOT EXISTS fact_iot_telemetry (
    telemetry_key BIGINT,
    event_date_key INTEGER,
    event_hour TINYINT,
    device_key INTEGER,
    vehicle_key INTEGER,
    warehouse_key INTEGER,
    storage_zone_key INTEGER,
    location_key INTEGER,
    carrier_key INTEGER,
    medicine_key INTEGER,
    eet_junk_key INTEGER,
    sensor_reading_id VARCHAR,
    shipment_id VARCHAR,
    sscc18 VARCHAR,
    production_batch_id VARCHAR,
    temperature_c DECIMAL(8,2),
    relative_humidity_pct DECIMAL(8,2),
    allowed_min_temp_c DECIMAL(6,2),
    allowed_max_temp_c DECIMAL(6,2),
    temp_deviation_c DECIMAL(8,2),
    humidity_excess_pct DECIMAL(8,2),
    shock_g DECIMAL(8,3),
    battery_level_pct DECIMAL(6,2),
    signal_strength_dbm INTEGER,
    data_latency_seconds DECIMAL(10,2),
    exposure_duration_hours DECIMAL(6,2),
    temp_breach_count TINYINT,
    humidity_breach_count TINYINT,
    shock_breach_count TINYINT,
    excursion_count TINYINT
);

-- Fact Table 2: End-to-End Delivery Traceability Fact (Shipment Lines + Correlated IoT Excursion Metrics)
CREATE TABLE IF NOT EXISTS fact_traceability_delivery (
    delivery_trace_key BIGINT,
    dispatch_date_key INTEGER,
    promised_date_key INTEGER,
    actual_delivery_date_key INTEGER,
    medicine_key INTEGER,
    warehouse_key INTEGER,
    location_key INTEGER,
    carrier_key INTEGER,
    vehicle_key INTEGER,
    shipment_id VARCHAR,
    shipment_line_number INTEGER,
    sscc18 VARCHAR,
    production_batch_id VARCHAR,
    seal_number VARCHAR,
    epcis_event_type VARCHAR,
    cold_chain_required_flag VARCHAR,
    on_time_delivery_flag VARCHAR,
    in_full_delivery_flag VARCHAR,
    otif_flag VARCHAR,
    erp_temp_excursion_flag VARCHAR,
    iot_excursion_flag VARCHAR,
    delivery_exception_reason VARCHAR,
    shipped_quantity_packs INTEGER,
    received_quantity_packs INTEGER,
    damaged_quantity_packs INTEGER,
    short_quantity_packs INTEGER,
    distance_miles DECIMAL(10,2),
    transit_hours DECIMAL(10,2),
    delivery_delay_days INTEGER,
    freight_cost_usd DECIMAL(12,2),
    freight_cost_per_pack_usd DECIMAL(10,4),
    iot_reading_count INTEGER,
    iot_excursion_count INTEGER,
    iot_critical_count INTEGER,
    iot_max_temp_c DECIMAL(8,2),
    iot_max_shock_g DECIMAL(8,3),
    iot_exposure_hours DECIMAL(8,2)
);

-- Fact Table 3: Warehouse Lot Traceability & Thermal Exposure Fact
CREATE TABLE IF NOT EXISTS fact_warehouse_traceability (
    wh_trace_key BIGINT,
    snapshot_date_key INTEGER,
    expiry_date_key INTEGER,
    warehouse_key INTEGER,
    location_key INTEGER,
    storage_zone_key INTEGER,
    medicine_key INTEGER,
    inventory_snapshot_id VARCHAR,
    warehouse_lot_id VARCHAR,
    production_batch_id VARCHAR,
    inbound_shipment_id VARCHAR,
    fefo_compliance_flag VARCHAR,
    stockout_flag VARCHAR,
    days_to_expiry INTEGER,
    closing_quantity_packs INTEGER,
    quarantine_quantity_packs INTEGER,
    expired_quantity_packs INTEGER,
    damaged_quantity_packs INTEGER,
    inventory_value_usd DECIMAL(14,2),
    at_risk_90d_value_usd DECIMAL(14,2),
    zone_excursions_day INTEGER,
    zone_critical_excursions_day INTEGER
);

-- 5 Role-Playing Views for Conformed Date Dimension
CREATE OR REPLACE VIEW dim_event_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_dispatch_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_delivery_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_snapshot_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_expiry_date AS SELECT * FROM dim_date;
