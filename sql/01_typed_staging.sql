-- Typed and deduplicated PostgreSQL Staging Views (Phase 1 SDI)
-- Separates raw unmodified text landing (raw.*) from typed analytical staging (staging.*)

CREATE SCHEMA IF NOT EXISTS staging;

CREATE OR REPLACE VIEW staging.stg_master AS
WITH latest_master AS (
    SELECT DISTINCT ON (UPPER(TRIM("MedicineID")))
        UPPER(TRIM("MedicineID")) AS medicine_id,
        UPPER(TRIM("InternalSKU")) AS internal_sku,
        TRIM("GTIN14") AS raw_gtin14,
        INITCAP(TRIM("GenericName")) AS med_name,
        COALESCE(NULLIF(TRIM("FictionalBrandName"), ''), 'Generic / Unbranded') AS fictional_brand_name,
        INITCAP(TRIM("DiseaseCategory")) AS disease_category,
        COALESCE(NULLIF(UPPER(TRIM("ICD10Category")), ''), 'UNKNOWN') AS icd10_category,
        INITCAP(TRIM("TherapeuticClass")) AS therapeutic_class,
        INITCAP(TRIM("DosageForm")) AS dosage_form,
        TRIM("Strength") AS strength,
        INITCAP(TRIM("RouteOfAdministration")) AS route_of_administration,
        NULLIF(TRIM("PackSize"), '')::INT AS pack_size,
        TRIM("PrescriptionClass") AS prescription_class,
        CASE WHEN UPPER(TRIM("ColdChainFlag")) IN ('Y', 'YES', 'TRUE', '1') THEN 'Y' ELSE 'N' END AS cold_chain_flag,
        NULLIF(TRIM("ShelfLifeMonths"), '')::INT AS shelf_life_months,
        NULLIF(TRIM("WholesalePriceUSD"), '')::NUMERIC(10,2) AS wholesale_price_usd,
        NULLIF(TRIM("RecommendedRetailPriceUSD"), '')::NUMERIC(10,2) AS recommended_retail_price_usd,
        LEFT(TRIM("EffectiveFromDate"), 10)::DATE AS effective_from_date,
        _source_file,
        _loaded_at_utc
    FROM raw.raw_master
    WHERE NULLIF(TRIM("MedicineID"), '') IS NOT NULL
    ORDER BY UPPER(TRIM("MedicineID")), _loaded_at_utc DESC
),
precise_gtin AS (
    SELECT DISTINCT ON (UPPER(TRIM("MedicineID")))
        UPPER(TRIM("MedicineID")) AS medicine_id,
        TRIM("GTIN14") AS exact_gtin14
    FROM raw.raw_pharmacy_sales
    WHERE NULLIF(TRIM("GTIN14"), '') IS NOT NULL
      AND TRIM("GTIN14") NOT LIKE '%0000000'
    ORDER BY UPPER(TRIM("MedicineID")), _loaded_at_utc DESC
)
SELECT
    m.medicine_id,
    m.internal_sku,
    LPAD(
        CASE
            WHEN m.raw_gtin14 LIKE '%0000000' OR NULLIF(m.raw_gtin14, '') IS NULL
                THEN COALESCE(g.exact_gtin14, m.raw_gtin14)
            ELSE m.raw_gtin14
        END,
        14,
        '0'
    ) AS gtin14,
    m.med_name,
    m.fictional_brand_name,
    m.disease_category,
    m.icd10_category,
    m.therapeutic_class,
    m.dosage_form,
    m.strength,
    m.route_of_administration,
    m.pack_size,
    m.prescription_class,
    m.cold_chain_flag,
    m.shelf_life_months,
    m.wholesale_price_usd,
    m.recommended_retail_price_usd,
    m.effective_from_date,
    m._source_file,
    m._loaded_at_utc
FROM latest_master m
LEFT JOIN precise_gtin g ON g.medicine_id = m.medicine_id;

CREATE OR REPLACE VIEW staging.stg_pharmacy_sales AS
SELECT DISTINCT ON (TRIM("SalesTransactionID"))
    TRIM("SalesTransactionID") AS sales_transaction_id,
    LEFT(TRIM("SalesDate"), 10)::DATE AS sales_date,
    NULLIF(LEFT(TRIM("PharmacyDeliveryDate"), 10), '')::DATE AS delivery_date,
    UPPER(TRIM("MedicineID")) AS medicine_id,
    UPPER(TRIM("PharmacyID")) AS pharmacy_id,
    TRIM("SalesChannel") AS sales_channel,
    TRIM("PharmacyType") AS pharmacy_type,
    INITCAP(TRIM("PharmacyCity")) AS city,
    UPPER(TRIM("PharmacyState")) AS state_code,
    NULLIF(TRIM("QuantitySoldPacks"), '')::INT AS quantity_sold_packs,
    COALESCE(NULLIF(TRIM("ReturnedQuantityPacks"), '')::INT, 0) AS returned_quantity_packs,
    NULLIF(TRIM("GrossSalesAmountUSD"), '')::NUMERIC(12,2) AS gross_sales_amount_usd,
    COALESCE(NULLIF(TRIM("DiscountAmountUSD"), '')::NUMERIC(12,2), 0) AS discount_amount_usd,
    NULLIF(TRIM("NetSalesAmountUSD"), '')::NUMERIC(12,2) AS net_sales_amount_usd,
    NULLIF(TRIM("CostOfGoodsSoldUSD"), '')::NUMERIC(12,2) AS cost_of_goods_sold_usd,
    NULLIF(TRIM("GrossMarginUSD"), '')::NUMERIC(12,2) AS gross_margin_usd,
    _source_file,
    _loaded_at_utc
FROM raw.raw_pharmacy_sales
WHERE NULLIF(TRIM("SalesTransactionID"), '') IS NOT NULL
ORDER BY TRIM("SalesTransactionID"), _loaded_at_utc DESC;

CREATE OR REPLACE VIEW staging.stg_hospital_demand AS
SELECT DISTINCT ON (TRIM("HospitalDemandRecordID"))
    TRIM("HospitalDemandRecordID") AS hospital_demand_record_id,
    LEFT(TRIM("DemandMonth"), 10)::DATE AS demand_month,
    UPPER(TRIM("HospitalID")) AS hospital_id,
    UPPER(TRIM("MedicineID")) AS medicine_id,
    INITCAP(TRIM("City")) AS city,
    UPPER(TRIM("State")) AS state_code,
    COALESCE(NULLIF(TRIM("ForecastDemandPacks"), '')::INT, 0) AS forecast_demand_packs,
    COALESCE(NULLIF(TRIM("RequestedQuantityPacks"), '')::INT, 0) AS requested_quantity_packs,
    COALESCE(NULLIF(TRIM("ConsumedQuantityPacks"), '')::INT, 0) AS consumed_quantity_packs,
    COALESCE(NULLIF(TRIM("UnfulfilledDemandPacks"), '')::INT, 0) AS unfulfilled_demand_packs,
    COALESCE(NULLIF(TRIM("ClosingStockPacks"), '')::INT, 0) AS closing_stock_packs,
    COALESCE(NULLIF(TRIM("StockoutDays"), '')::INT, 0) AS stockout_days,
    COALESCE(NULLIF(TRIM("WastageQuantityPacks"), '')::INT, 0) AS wastage_quantity_packs,
    COALESCE(NULLIF(TRIM("AverageOccupancyRatePct"), '')::NUMERIC(5,2), 0) AS occupancy_rate_pct,
    _source_file,
    _loaded_at_utc
FROM raw.raw_hospital_demand
WHERE NULLIF(TRIM("HospitalDemandRecordID"), '') IS NOT NULL
ORDER BY TRIM("HospitalDemandRecordID"), _loaded_at_utc DESC;
