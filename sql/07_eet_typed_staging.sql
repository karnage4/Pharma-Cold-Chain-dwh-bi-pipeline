-- Phase 3 (Milestone 4): End-to-End Traceability & Cold-Chain Performance (EET)
-- Silver Typed Staging Views with Dynamic Range Validation & SSCC18 Text Preservation

CREATE OR REPLACE VIEW staging.stg_iot_streaming AS
WITH dedup AS (
    SELECT
        trim("SensorReadingID") AS sensor_reading_id,
        upper(trim("DeviceID")) AS device_id,
        trim("DeviceType") AS device_type,
        trim("AssetType") AS asset_type,
        nullif(upper(trim("ShipmentID")), '') AS shipment_id,
        -- Preserve 18-digit SSCC18 strictly as text (strip accidental '.0' from CSV float coercion)
        regexp_replace(nullif(trim("SSCC18"), ''), '\.0+$', '') AS sscc18,
        nullif(upper(trim("WarehouseID")), '') AS warehouse_id,
        nullif(upper(trim("StorageZoneID")), '') AS storage_zone_id,
        CASE
            WHEN trim("EventTimestampUTC") ~ '^\d{4}-\d{2}-\d{2}'
            THEN replace(replace(trim("EventTimestampUTC"), 'T', ' '), 'Z', '')::timestamp
        END AS event_timestamp_utc,
        CASE
            WHEN trim("IngestionTimestampUTC") ~ '^\d{4}-\d{2}-\d{2}'
            THEN replace(replace(trim("IngestionTimestampUTC"), 'T', ' '), 'Z', '')::timestamp
        END AS ingestion_timestamp_utc,
        CASE WHEN trim("EventSequenceNumber") ~ '^\d+$' THEN trim("EventSequenceNumber")::int END AS event_sequence_number,
        CASE WHEN trim("TemperatureC") ~ '^-?\d+(\.\d+)?$' THEN trim("TemperatureC")::numeric(8,2) END AS temperature_c,
        CASE WHEN trim("RelativeHumidityPct") ~ '^-?\d+(\.\d+)?$' THEN trim("RelativeHumidityPct")::numeric(8,2) END AS relative_humidity_pct,
        CASE WHEN trim("Latitude") ~ '^-?\d+(\.\d+)?$' THEN trim("Latitude")::numeric(10,6) END AS latitude,
        CASE WHEN trim("Longitude") ~ '^-?\d+(\.\d+)?$' THEN trim("Longitude")::numeric(10,6) END AS longitude,
        upper(coalesce(nullif(trim("DoorOpenFlag"), ''), 'N')) AS door_open_flag,
        CASE WHEN trim("ShockG") ~ '^-?\d+(\.\d+)?$' THEN trim("ShockG")::numeric(8,3) ELSE 0.0 END AS shock_g,
        CASE WHEN trim("BatteryLevelPct") ~ '^-?\d+(\.\d+)?$' THEN trim("BatteryLevelPct")::numeric(6,2) END AS battery_level_pct,
        CASE WHEN trim("SignalStrengthDbm") ~ '^-?\d+(\.\d+)?$' THEN trim("SignalStrengthDbm")::int END AS signal_strength_dbm,
        CASE WHEN trim("StorageMinTempC") ~ '^-?\d+(\.\d+)?$' THEN trim("StorageMinTempC")::numeric(6,2) END AS storage_min_temp_c,
        CASE WHEN trim("StorageMaxTempC") ~ '^-?\d+(\.\d+)?$' THEN trim("StorageMaxTempC")::numeric(6,2) END AS storage_max_temp_c,
        CASE WHEN trim("MaxHumidityPct") ~ '^-?\d+(\.\d+)?$' THEN trim("MaxHumidityPct")::numeric(6,2) END AS max_humidity_pct,
        upper(coalesce(nullif(trim("TemperatureBreachFlag"), ''), 'N')) AS raw_temp_breach_flag,
        upper(coalesce(nullif(trim("HumidityBreachFlag"), ''), 'N')) AS raw_humidity_breach_flag,
        upper(coalesce(nullif(trim("ThresholdBreachFlag"), ''), 'N')) AS raw_threshold_breach_flag,
        coalesce(nullif(trim("AlertSeverity"), ''), 'Normal') AS alert_severity,
        coalesce(nullif(trim("ReadingQuality"), ''), 'Valid') AS reading_quality,
        CASE WHEN trim("DataLatencySeconds") ~ '^\d+(\.\d+)?$' THEN trim("DataLatencySeconds")::numeric(10,2) ELSE 0 END AS data_latency_seconds,
        upper(coalesce(nullif(trim("LateArrivalFlag"), ''), 'N')) AS late_arrival_flag,
        trim("SourceStream") AS source_stream,
        _batch_id,
        _source_file,
        _loaded_at_utc,
        ROW_NUMBER() OVER (
            PARTITION BY trim("SensorReadingID")
            ORDER BY _loaded_at_utc DESC NULLS LAST, _batch_id DESC NULLS LAST
        ) AS rn
    FROM raw.raw_iot_streaming
    WHERE nullif(trim("SensorReadingID"), '') IS NOT NULL
)
SELECT
    sensor_reading_id,
    device_id,
    device_type,
    asset_type,
    shipment_id,
    sscc18,
    warehouse_id,
    storage_zone_id,
    event_timestamp_utc,
    ingestion_timestamp_utc,
    event_timestamp_utc::date AS event_date,
    EXTRACT(HOUR FROM event_timestamp_utc)::int AS event_hour,
    event_sequence_number,
    temperature_c,
    relative_humidity_pct,
    latitude,
    longitude,
    door_open_flag,
    shock_g,
    battery_level_pct,
    signal_strength_dbm,
    storage_min_temp_c,
    storage_max_temp_c,
    max_humidity_pct,
    -- Dynamic range validation (verifies sensor telemetry directly against allowed storage limits)
    CASE
        WHEN temperature_c IS NOT NULL AND (temperature_c < storage_min_temp_c OR temperature_c > storage_max_temp_c)
        THEN 'Y' ELSE 'N'
    END AS dynamic_temp_breach_flag,
    CASE
        WHEN temperature_c < storage_min_temp_c THEN round((storage_min_temp_c - temperature_c)::numeric, 2)
        WHEN temperature_c > storage_max_temp_c THEN round((temperature_c - storage_max_temp_c)::numeric, 2)
        ELSE 0.00
    END AS temp_deviation_c,
    CASE
        WHEN relative_humidity_pct IS NOT NULL AND relative_humidity_pct > max_humidity_pct
        THEN 'Y' ELSE 'N'
    END AS dynamic_humidity_breach_flag,
    CASE
        WHEN relative_humidity_pct > max_humidity_pct THEN round((relative_humidity_pct - max_humidity_pct)::numeric, 2)
        ELSE 0.00
    END AS humidity_excess_pct,
    CASE
        WHEN shock_g >= 2.0 OR (raw_threshold_breach_flag = 'Y' AND raw_temp_breach_flag = 'N' AND raw_humidity_breach_flag = 'N')
        THEN 'Y' ELSE 'N'
    END AS shock_breach_flag,
    CASE
        WHEN (temperature_c < storage_min_temp_c OR temperature_c > storage_max_temp_c)
          OR (relative_humidity_pct > max_humidity_pct)
          OR raw_threshold_breach_flag = 'Y'
        THEN 'Y' ELSE 'N'
    END AS threshold_breach_flag,
    alert_severity,
    reading_quality,
    data_latency_seconds,
    late_arrival_flag,
    source_stream,
    _batch_id,
    _source_file,
    _loaded_at_utc
FROM dedup
WHERE rn = 1
  AND event_timestamp_utc IS NOT NULL;

CREATE OR REPLACE VIEW staging.stg_eet_delivery AS
SELECT
    TRIM("ShipmentID") AS shipment_id,
    CAST(NULLIF(TRIM("ShipmentLineNumber"), '') AS NUMERIC)::INT AS shipment_line_number,
    regexp_replace(COALESCE(NULLIF(TRIM("SSCC18"), ''), ''), '\.0+$', '') AS sscc18,
    TRIM("ProductionBatchID") AS production_batch_id,
    TRIM("MedicineID") AS medicine_id,
    TRIM("DestinationWarehouseID") AS destination_warehouse_id,
    TRIM("DestinationCity") AS destination_city,
    TRIM("DestinationState") AS destination_state,
    TRIM("CarrierID") AS carrier_id,
    TRIM("CarrierName") AS carrier_name,
    TRIM("TransportMode") AS transport_mode,
    UPPER(COALESCE(NULLIF(TRIM("ColdChainRequiredFlag"), ''), 'N')) AS cold_chain_required_flag,
    CAST(NULLIF(TRIM("DispatchDate"), '') AS DATE) AS dispatch_date,
    CAST(NULLIF(TRIM("PromisedDeliveryDate"), '') AS DATE) AS promised_delivery_date,
    CAST(NULLIF(TRIM("ActualDeliveryDate"), '') AS DATE) AS actual_delivery_date,
    CAST(NULLIF(TRIM("ShippedQuantityPacks"), '') AS NUMERIC)::BIGINT AS shipped_quantity_packs,
    CAST(NULLIF(TRIM("ReceivedQuantityPacks"), '') AS NUMERIC)::BIGINT AS received_quantity_packs,
    CAST(NULLIF(TRIM("DamagedQuantityPacks"), '') AS NUMERIC)::BIGINT AS damaged_quantity_packs,
    CAST(NULLIF(TRIM("ShortQuantityPacks"), '') AS NUMERIC)::BIGINT AS short_quantity_packs,
    CAST(NULLIF(TRIM("DistanceMiles"), '') AS NUMERIC(10,2)) AS distance_miles,
    CAST(NULLIF(TRIM("TransitHours"), '') AS NUMERIC(10,2)) AS transit_hours,
    GREATEST(0, COALESCE(CAST(NULLIF(TRIM("ActualDeliveryDate"), '') AS DATE) - CAST(NULLIF(TRIM("PromisedDeliveryDate"), '') AS DATE), 0)) AS delivery_delay_days,
    UPPER(COALESCE(NULLIF(TRIM("OnTimeDeliveryFlag"), ''), 'N')) AS on_time_delivery_flag,
    UPPER(COALESCE(NULLIF(TRIM("InFullDeliveryFlag"), ''), 'N')) AS in_full_delivery_flag,
    UPPER(COALESCE(NULLIF(TRIM("OTIFFlag"), ''), 'N')) AS otif_flag,
    CAST(NULLIF(TRIM("FreightCostUSD"), '') AS NUMERIC(12,2)) AS freight_cost_usd,
    CAST(NULLIF(TRIM("FreightCostPerPackUSD"), '') AS NUMERIC(10,4)) AS freight_cost_per_pack_usd,
    COALESCE(NULLIF(TRIM("SealNumber"), ''), '') AS seal_number,
    UPPER(COALESCE(NULLIF(TRIM("TemperatureExcursionFlag"), ''), 'N')) AS temperature_excursion_flag,
    COALESCE(NULLIF(TRIM("DeliveryExceptionReason"), ''), 'None') AS delivery_exception_reason,
    COALESCE(NULLIF(TRIM("EPCISEventType"), ''), 'ObjectEvent') AS epcis_event_type
FROM raw.raw_manufacturer_delivery;

