-- Phase 2 (Milestone 3): Inventory, Expiry & Replenishment (IER) Star Schema DDL (DuckDB)
-- 8 Dimensions (3 Conformed + 5 IER), 5 Role-Playing Views, 3 Fact Tables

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
    min_remaining_shelf_life_days SMALLINT,
    safety_stock_days SMALLINT,
    reorder_review_cycle_days SMALLINT,
    unit_mfg_cost_usd DECIMAL(10,2),
    wholesale_price_usd DECIMAL(10,2),
    recommended_retail_price_usd DECIMAL(10,2),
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
    warehouse_total_capacity_packs BIGINT,
    effective_from DATE,
    effective_to DATE,
    is_current VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_plant (
    plant_key INTEGER,
    plant_id VARCHAR,
    plant_gln VARCHAR,
    plant_name VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_carrier (
    carrier_key INTEGER,
    carrier_id VARCHAR,
    carrier_name VARCHAR,
    transport_mode VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_storage_zone (
    storage_zone_key INTEGER,
    storage_zone_id VARCHAR,
    warehouse_id VARCHAR,
    storage_condition VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_ier_junk (
    ier_junk_key INTEGER,
    expiry_risk_band VARCHAR,
    stock_health_status VARCHAR,
    fefo_compliance_flag VARCHAR,
    stockout_flag VARCHAR,
    near_expiry_flag VARCHAR,
    overstock_flag VARCHAR,
    inventory_status VARCHAR,
    warehouse_activity_status VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_manufacturing_batch (
    mfg_batch_key BIGINT,
    medicine_key INTEGER,
    plant_key INTEGER,
    order_date_key INTEGER,
    release_date_key INTEGER,
    expiry_date_key INTEGER,
    manufacturing_order_id VARCHAR,
    production_batch_id VARCHAR,
    demand_signal_source VARCHAR,
    manufacturing_priority VARCHAR,
    batch_status VARCHAR,
    quality_test_status VARCHAR,
    deviation_flag VARCHAR,
    delay_reason VARCHAR,
    planned_quantity_packs INTEGER,
    actual_quantity_packs INTEGER,
    rejected_quantity_packs INTEGER,
    released_quantity_packs INTEGER,
    yield_pct DECIMAL(6,2),
    manufacturing_lead_time_days INTEGER,
    downtime_hours DECIMAL(8,2),
    delay_days INTEGER,
    total_manufacturing_cost_usd DECIMAL(14,2),
    cost_per_released_pack_usd DECIMAL(10,2)
);

CREATE TABLE IF NOT EXISTS fact_manufacturer_delivery (
    delivery_line_key BIGINT,
    medicine_key INTEGER,
    plant_key INTEGER,
    warehouse_key INTEGER,
    location_key INTEGER,
    carrier_key INTEGER,
    dispatch_date_key INTEGER,
    promised_date_key INTEGER,
    actual_delivery_date_key INTEGER,
    shipment_id VARCHAR,
    shipment_line_number INTEGER,
    manufacturing_order_id VARCHAR,
    production_batch_id VARCHAR,
    cold_chain_required_flag VARCHAR,
    on_time_delivery_flag VARCHAR,
    in_full_delivery_flag VARCHAR,
    otif_flag VARCHAR,
    temperature_excursion_flag VARCHAR,
    delivery_exception_reason VARCHAR,
    shipped_quantity_packs INTEGER,
    received_quantity_packs INTEGER,
    damaged_quantity_packs INTEGER,
    short_quantity_packs INTEGER,
    distance_miles DECIMAL(10,2),
    transit_hours DECIMAL(10,2),
    delivery_delay_days INTEGER,
    freight_cost_usd DECIMAL(12,2),
    freight_cost_per_pack_usd DECIMAL(10,4)
);

CREATE TABLE IF NOT EXISTS fact_warehouse_inventory_snapshot (
    inventory_snapshot_key BIGINT,
    snapshot_date_key INTEGER,
    expiry_date_key INTEGER,
    warehouse_key INTEGER,
    location_key INTEGER,
    storage_zone_key INTEGER,
    medicine_key INTEGER,
    ier_junk_key INTEGER,
    inventory_snapshot_id VARCHAR,
    warehouse_lot_id VARCHAR,
    production_batch_id VARCHAR,
    inbound_shipment_id VARCHAR,
    days_to_expiry INTEGER,
    opening_quantity_packs INTEGER,
    received_quantity_packs INTEGER,
    available_quantity_packs INTEGER,
    quarantine_quantity_packs INTEGER,
    reserved_quantity_packs INTEGER,
    shipped_quantity_packs INTEGER,
    damaged_quantity_packs INTEGER,
    expired_quantity_packs INTEGER,
    closing_quantity_packs INTEGER,
    allocated_bin_capacity_packs INTEGER,
    bin_utilization_pct DECIMAL(6,2),
    dock_to_stock_hours DECIMAL(8,2),
    order_picking_accuracy_pct DECIMAL(6,2),
    cycle_count_variance_packs INTEGER,
    inventory_value_usd DECIMAL(14,2),
    at_risk_30d_value_usd DECIMAL(14,2),
    at_risk_60d_value_usd DECIMAL(14,2),
    at_risk_90d_value_usd DECIMAL(14,2),
    expired_loss_value_usd DECIMAL(14,2)
);

-- Role-Playing Views for Conformed Date Dimension
CREATE OR REPLACE VIEW dim_snapshot_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_expiry_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_mfg_order_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_dispatch_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_delivery_date AS SELECT * FROM dim_date;
