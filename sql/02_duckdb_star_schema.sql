-- Phase 1: Sales & Demand Intelligence (SDI) Star Schema DDL (DuckDB)
-- Aligned 100% with DWH_Template_KHR.xlsx (7 Dimensions, 5 Role-Playing Views, 2 Fact Tables)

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
    icd10_category VARCHAR,
    therapeutic_class VARCHAR,
    dosage_form VARCHAR,
    strength VARCHAR,
    dosage_strength_label VARCHAR,
    route_of_administration VARCHAR,
    pack_size SMALLINT,
    prescription_class VARCHAR,
    cold_chain_flag VARCHAR,
    shelf_life_months SMALLINT,
    effective_from DATE,
    effective_to DATE,
    is_current VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_pharmacy (
    pharmacy_key INTEGER,
    pharmacy_id VARCHAR,
    pharmacy_gln VARCHAR,
    pharmacy_name VARCHAR,
    pharmacy_type VARCHAR,
    effective_from DATE,
    effective_to DATE,
    is_current VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_hospital (
    hospital_key INTEGER,
    hospital_id VARCHAR,
    hospital_gln VARCHAR,
    hospital_name VARCHAR,
    hospital_type VARCHAR,
    hospital_pharmacy_id VARCHAR,
    licensed_beds SMALLINT,
    icu_beds SMALLINT,
    average_occupancy_rate_pct DECIMAL(5,2),
    trauma_level VARCHAR,
    catchment_population INTEGER,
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

CREATE TABLE IF NOT EXISTS dim_sales_junk (
    sales_junk_key INTEGER,
    customer_segment VARCHAR,
    payer_type VARCHAR,
    payment_method VARCHAR,
    promo_applied_flag VARCHAR,
    prescription_required_flag VARCHAR,
    sale_status VARCHAR,
    expiry_band_at_sale VARCHAR,
    ecommerce_delivery_status VARCHAR,
    delivery_otif_flag VARCHAR,
    return_flag VARCHAR,
    sales_channel VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_demand_junk (
    demand_junk_key INTEGER,
    medication_request_status VARCHAR,
    formulary_status VARCHAR,
    stockout_occurred_flag VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_pharmacy_sales (
    pharmacy_sales_key BIGINT,
    medicine_key INTEGER,
    pharmacy_key INTEGER,
    location_key INTEGER,
    sales_date_key INTEGER,
    delivery_date_key INTEGER,
    sales_junk_key INTEGER,
    sales_transaction_id VARCHAR,
    quantity_sold_packs INTEGER,
    returned_quantity_packs INTEGER,
    gross_sales_amount_usd DECIMAL(12,2),
    discount_amount_usd DECIMAL(12,2),
    net_sales_amount_usd DECIMAL(12,2),
    cost_of_goods_sold_usd DECIMAL(12,2),
    gross_margin_usd DECIMAL(12,2),
    wholesale_price_usd DECIMAL(10,2),
    recommended_sales_price_usd DECIMAL(10,2)
);

CREATE TABLE IF NOT EXISTS fact_hospital_demand (
    demand_key BIGINT,
    hospital_key INTEGER,
    medicine_key INTEGER,
    demand_month_date_key INTEGER,
    location_key INTEGER,
    demand_junk_key INTEGER,
    hospital_demand_record_id VARCHAR,
    forecast_demand_packs INTEGER,
    requested_quantity_packs INTEGER,
    consumed_quantity_packs INTEGER,
    unfulfilled_demand_packs INTEGER,
    closing_stock_packs INTEGER,
    stockout_days INTEGER,
    wastage_quantity_packs INTEGER,
    occupancy_rate_pct DECIMAL(5,2)
);

-- Role-Playing Dimension Views
CREATE OR REPLACE VIEW dim_sale_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_delivery_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_demand_month AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_pharmacy_location AS SELECT * FROM dim_location;
CREATE OR REPLACE VIEW dim_hospital_location AS SELECT * FROM dim_location;
