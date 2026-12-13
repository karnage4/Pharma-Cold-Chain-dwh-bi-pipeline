-- =============================================================================
-- Phase 4 (Milestone 5 Bonus): Enterprise Fact Constellation (EFC) Star Schema
-- Unifies Phase 1 (SDI), Phase 2 (IER) & Phase 3 (EET) inside warehouse/efc.duckdb
--   * 15 Dimensions (6 Core Conformed + 5 Entity Dims + 4 Domain Junk Dims)
--   * 7 Role-Playing Date Views on dim_date (2023-01-01 .. 2029-12-31)
--   * 6 Integrated Fact Tables covering Factory -> Carrier -> Warehouse ->
--     Pharmacy Sales -> Hospital Demand -> Real-Time IoT Telemetry
-- =============================================================================

-- 1. Core Conformed Dimensions (Shared Across All 3 Phases)
CREATE TABLE IF NOT EXISTS dim_date (
    date_key        INTEGER PRIMARY KEY,
    full_date       DATE NOT NULL,
    day_of_week     VARCHAR,
    week_of_year    INTEGER,
    month_number    INTEGER,
    month_name      VARCHAR,
    quarter         VARCHAR,
    year            INTEGER,
    season          VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_medicine (
    medicine_key                INTEGER PRIMARY KEY,
    medicine_id                 VARCHAR NOT NULL,
    internal_sku                VARCHAR,
    gtin14                      VARCHAR,
    med_name                    VARCHAR,
    fictional_brand_name        VARCHAR,
    disease_category            VARCHAR,
    icd10_category              VARCHAR,
    therapeutic_class           VARCHAR,
    dosage_form                 VARCHAR,
    strength                    VARCHAR,
    dosage_strength_label       VARCHAR,
    route_of_administration     VARCHAR,
    pack_size                   INTEGER,
    prescription_class          VARCHAR,
    cold_chain_flag             VARCHAR,
    shelf_life_months           INTEGER,
    storage_temp_min_c          DOUBLE,
    storage_temp_max_c          DOUBLE,
    safety_stock_days           INTEGER,
    unit_mfg_cost_usd           DOUBLE,
    wholesale_price_usd         DOUBLE,
    recommended_retail_price_usd DOUBLE,
    effective_from              DATE,
    effective_to                DATE,
    is_current                  BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_location (
    location_key    INTEGER PRIMARY KEY,
    city            VARCHAR,
    state_code      VARCHAR,
    state_name      VARCHAR,
    region          VARCHAR,
    country         VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_warehouse (
    warehouse_key                   INTEGER PRIMARY KEY,
    warehouse_id                    VARCHAR NOT NULL,
    warehouse_gln                   VARCHAR,
    warehouse_name                  VARCHAR,
    location_key                    INTEGER,
    warehouse_total_capacity_packs  BIGINT
);

CREATE TABLE IF NOT EXISTS dim_storage_zone (
    storage_zone_key    INTEGER PRIMARY KEY,
    storage_zone_id     VARCHAR NOT NULL,
    warehouse_id        VARCHAR,
    storage_condition   VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_carrier (
    carrier_key     INTEGER PRIMARY KEY,
    carrier_id      VARCHAR NOT NULL,
    carrier_name    VARCHAR,
    transport_mode  VARCHAR
);

-- 2. Specialized Entity Dimensions
CREATE TABLE IF NOT EXISTS dim_plant (
    plant_key       INTEGER PRIMARY KEY,
    plant_id        VARCHAR NOT NULL,
    plant_gln       VARCHAR,
    plant_name      VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_pharmacy (
    pharmacy_key    INTEGER PRIMARY KEY,
    pharmacy_id     VARCHAR NOT NULL,
    pharmacy_gln    VARCHAR,
    pharmacy_name   VARCHAR,
    pharmacy_type   VARCHAR,
    effective_from  DATE,
    effective_to    DATE,
    is_current      BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_hospital (
    hospital_key                INTEGER PRIMARY KEY,
    hospital_id                 VARCHAR NOT NULL,
    hospital_gln                VARCHAR,
    hospital_name               VARCHAR,
    hospital_type               VARCHAR,
    hospital_pharmacy_id        VARCHAR,
    licensed_beds               INTEGER,
    icu_beds                    INTEGER,
    average_occupancy_rate_pct  DOUBLE,
    trauma_level                VARCHAR,
    catchment_population        INTEGER,
    effective_from              DATE,
    effective_to                DATE,
    is_current                  BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_device (
    device_key          INTEGER PRIMARY KEY,
    device_id           VARCHAR NOT NULL,
    device_type         VARCHAR,
    asset_type          VARCHAR,
    source_stream       VARCHAR,
    storage_condition   VARCHAR,
    allowed_min_temp_c  DOUBLE,
    allowed_max_temp_c  DOUBLE,
    max_humidity_pct    DOUBLE
);

CREATE TABLE IF NOT EXISTS dim_vehicle (
    vehicle_key         INTEGER PRIMARY KEY,
    vehicle_id          VARCHAR NOT NULL,
    carrier_id          VARCHAR,
    carrier_name        VARCHAR,
    transport_mode      VARCHAR,
    vehicle_type        VARCHAR,
    refrigeration_grade VARCHAR
);

-- 3. Domain Junk Dimensions (4)
CREATE TABLE IF NOT EXISTS dim_sales_junk (
    sales_junk_key              INTEGER PRIMARY KEY,
    customer_segment            VARCHAR,
    payer_type                  VARCHAR,
    payment_method              VARCHAR,
    promo_applied_flag          VARCHAR,
    prescription_required_flag  VARCHAR,
    sale_status                 VARCHAR,
    expiry_band_at_sale         VARCHAR,
    ecommerce_delivery_status   VARCHAR,
    delivery_otif_flag          VARCHAR,
    return_flag                 VARCHAR,
    sales_channel               VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_demand_junk (
    demand_junk_key             INTEGER PRIMARY KEY,
    medication_request_status   VARCHAR,
    formulary_status            VARCHAR,
    stockout_occurred_flag      VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_ier_junk (
    ier_junk_key                INTEGER PRIMARY KEY,
    expiry_risk_band            VARCHAR,
    stock_health_status         VARCHAR,
    fefo_compliance_flag        VARCHAR,
    stockout_flag               VARCHAR,
    near_expiry_flag            VARCHAR,
    overstock_flag              VARCHAR,
    inventory_status            VARCHAR,
    warehouse_activity_status   VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_eet_junk (
    eet_junk_key            INTEGER PRIMARY KEY,
    asset_type              VARCHAR,
    alert_severity          VARCHAR,
    temp_breach_flag        VARCHAR,
    humidity_breach_flag    VARCHAR,
    shock_breach_flag       VARCHAR,
    door_open_flag          VARCHAR,
    threshold_breach_flag   VARCHAR,
    reading_quality         VARCHAR,
    late_arrival_flag       VARCHAR,
    excursion_type          VARCHAR
);

-- 4. Seven Role-Playing Views on Conformed dim_date
CREATE OR REPLACE VIEW dim_sales_date      AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_delivery_date   AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_demand_date     AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_snapshot_date   AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_expiry_date     AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_production_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_event_date      AS SELECT * FROM dim_date;
