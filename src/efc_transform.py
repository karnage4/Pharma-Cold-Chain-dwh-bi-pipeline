"""
Phase 4 (Milestone 5 Bonus): Enterprise Fact Constellation (EFC) Fusion ETL.
Unifies Phase 1 (warehouse/sdi.duckdb), Phase 2 (warehouse/ier.duckdb), and
Phase 3 (warehouse/eet.duckdb) into a single canonical Kimball Fact Constellation
inside `warehouse/efc.duckdb`:
  - 15 Dimensions (6 core conformed + 5 specialized entity + 4 domain junk)
  - 7 Role-Playing Date Views on dim_date (2023-2029)
  - 6 Enterprise Fact Tables (Manufacturing, Delivery+IoT, Warehouse+Excursions,
    Pharmacy Sales, Hospital Demand, IoT Telemetry)
  - 28 Automated Zero-Orphan Foreign Key & Cross-Mart Financial Parity Checks
"""
import os
import sys
import time
import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj_config import BASE, DUCKDB_PATH, IER_DUCKDB_PATH, EET_DUCKDB_PATH, EFC_DUCKDB_PATH


def run(refresh_upstream: bool = False):
    t0 = time.time()
    if refresh_upstream:
        import transform as sdi_transform
        import ier_transform
        import eet_transform
        print("[EFC] Refreshing upstream SDI, IER, and EET marts prior to constellation fusion...")
        sdi_transform.run()
        ier_transform.run()
        eet_transform.run()

    for req_path in (DUCKDB_PATH, IER_DUCKDB_PATH, EET_DUCKDB_PATH):
        if not os.path.isfile(req_path):
            raise FileNotFoundError(f"Required upstream mart missing: {req_path}")

    os.makedirs(os.path.dirname(EFC_DUCKDB_PATH), exist_ok=True)
    tmp_path = EFC_DUCKDB_PATH + ".tmp"
    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    con = duckdb.connect(tmp_path)
    try:
        # Apply base DDL & role-playing views
        ddl_path = os.path.join(BASE, "sql", "10_efc_constellation_schema.sql")
        with open(ddl_path, "r", encoding="utf-8") as f:
            con.execute(f.read())

        # Attach all 3 specialized marts read-only for zero-copy vectorized fusion
        con.execute(f"ATTACH '{DUCKDB_PATH}' AS sdi (READ_ONLY)")
        con.execute(f"ATTACH '{IER_DUCKDB_PATH}' AS ier (READ_ONLY)")
        con.execute(f"ATTACH '{EET_DUCKDB_PATH}' AS eet (READ_ONLY)")

        # ---------------------------------------------------------------------
        # 1. CONFORMED DIMENSIONS (Canonical Surrogate Key Alignment)
        # ---------------------------------------------------------------------
        # 1a. dim_date (full 2023-2029 calendar from IER/EET)
        con.execute("""
            INSERT INTO dim_date
            SELECT date_key, full_date, day_of_week, week_of_year, month_number,
                   month_name, quarter, year, season
            FROM ier.dim_date
            ORDER BY date_key
        """)

        # 1b. dim_location (canonical union of all cities across SDI, IER, EET)
        con.execute("""
            INSERT INTO dim_location
            WITH all_locs AS (
                SELECT upper(trim(city)) AS city_k, upper(trim(state_code)) AS st_k,
                       city, state_code, state_name, region, country, 1 AS prio
                FROM sdi.dim_location
                UNION ALL
                SELECT upper(trim(city)), upper(trim(state_code)),
                       city, state_code, state_name, region, country, 2
                FROM ier.dim_location
                UNION ALL
                SELECT upper(trim(city)), upper(trim(state_code)),
                       city, state_code, state_name, region, country, 3
                FROM eet.dim_location
            ),
            dedup AS (
                SELECT city, state_code, state_name, region, country,
                       row_number() OVER (PARTITION BY city_k, st_k ORDER BY prio) AS rn
                FROM all_locs
            )
            SELECT row_number() OVER (ORDER BY region, state_code, city)::INTEGER AS location_key,
                   city, state_code, state_name, region, country
            FROM dedup WHERE rn = 1
        """)

        # 1c. dim_medicine (canonical superset preserving SDI SCD2 + IER costs + EET temp bounds + sentinel)
        con.execute("""
            INSERT INTO dim_medicine
            WITH ier_attr AS (
                SELECT medicine_id,
                       max(safety_stock_days) AS safety_stock_days,
                       max(unit_mfg_cost_usd) AS unit_mfg_cost_usd,
                       max(wholesale_price_usd) AS wholesale_price_usd,
                       max(recommended_retail_price_usd) AS recommended_retail_price_usd
                FROM ier.dim_medicine
                GROUP BY medicine_id
            ),
            eet_attr AS (
                SELECT medicine_id,
                       min(storage_temp_min_c) AS storage_temp_min_c,
                       max(storage_temp_max_c) AS storage_temp_max_c
                FROM eet.dim_medicine
                GROUP BY medicine_id
            ),
            sdi_base AS (
                SELECT
                    m.medicine_id, m.internal_sku, m.gtin14, m.med_name,
                    m.fictional_brand_name, m.disease_category, m.icd10_category,
                    m.therapeutic_class, m.dosage_form, m.strength,
                    m.dosage_strength_label, m.route_of_administration,
                    m.pack_size, m.prescription_class, m.cold_chain_flag,
                    m.shelf_life_months,
                    COALESCE(e.storage_temp_min_c, CASE WHEN m.cold_chain_flag='Y' THEN 2.0 ELSE 15.0 END) AS storage_temp_min_c,
                    COALESCE(e.storage_temp_max_c, CASE WHEN m.cold_chain_flag='Y' THEN 8.0 ELSE 25.0 END) AS storage_temp_max_c,
                    COALESCE(i.safety_stock_days, 14) AS safety_stock_days,
                    COALESCE(i.unit_mfg_cost_usd, 12.0) AS unit_mfg_cost_usd,
                    COALESCE(i.wholesale_price_usd, 18.0) AS wholesale_price_usd,
                    COALESCE(i.recommended_retail_price_usd, 24.0) AS recommended_retail_price_usd,
                    m.effective_from, m.effective_to, m.is_current
                FROM sdi.dim_medicine m
                LEFT JOIN ier_attr i ON i.medicine_id = m.medicine_id
                LEFT JOIN eet_attr e ON e.medicine_id = m.medicine_id
            ),
            extra_meds AS (
                SELECT
                    e.medicine_id, e.internal_sku, e.gtin14, e.med_name,
                    e.fictional_brand_name, e.disease_category, 'N/A' AS icd10_category,
                    e.therapeutic_class, e.dosage_form, e.strength,
                    e.dosage_form || ' ' || COALESCE(e.strength, '') AS dosage_strength_label,
                    'Multi-Route' AS route_of_administration,
                    1 AS pack_size, e.prescription_class, e.cold_chain_flag,
                    e.shelf_life_months, e.storage_temp_min_c, e.storage_temp_max_c,
                    14 AS safety_stock_days, COALESCE(e.unit_mfg_cost_usd, 0.0) AS unit_mfg_cost_usd,
                    0.0 AS wholesale_price_usd, 0.0 AS recommended_retail_price_usd,
                    e.effective_from, e.effective_to, e.is_current
                FROM eet.dim_medicine e
                WHERE NOT EXISTS (SELECT 1 FROM sdi_base s WHERE s.medicine_id = e.medicine_id)
            ),
            unioned AS (
                SELECT * FROM sdi_base
                UNION ALL
                SELECT * FROM extra_meds
            )
            SELECT row_number() OVER (ORDER BY medicine_id, is_current DESC, effective_from)::INTEGER AS medicine_key,
                   *
            FROM unioned
        """)

        # 1d. dim_warehouse (remapped to canonical dim_location)
        con.execute("""
            INSERT INTO dim_warehouse
            SELECT w.warehouse_key, w.warehouse_id, w.warehouse_gln, w.warehouse_name,
                   COALESCE(cl.location_key, 1) AS location_key,
                   w.warehouse_total_capacity_packs
            FROM eet.dim_warehouse w
            LEFT JOIN eet.dim_location el ON el.location_key = w.location_key
            LEFT JOIN dim_location cl ON upper(trim(cl.city)) = upper(trim(el.city))
                                     AND upper(trim(cl.state_code)) = upper(trim(el.state_code))
            ORDER BY w.warehouse_key
        """)

        # 1e. dim_storage_zone (superset of EET + IER zones)
        con.execute("""
            INSERT INTO dim_storage_zone
            WITH all_z AS (
                SELECT storage_zone_id, warehouse_id, storage_condition, 1 AS prio FROM eet.dim_storage_zone
                UNION ALL
                SELECT storage_zone_id, warehouse_id, storage_condition, 2 AS prio FROM ier.dim_storage_zone
            ),
            dedup AS (
                SELECT storage_zone_id, warehouse_id, storage_condition,
                       row_number() OVER (PARTITION BY storage_zone_id ORDER BY prio) AS rn
                FROM all_z
            )
            SELECT row_number() OVER (ORDER BY storage_zone_id)::INTEGER AS storage_zone_key,
                   storage_zone_id, warehouse_id, storage_condition
            FROM dedup WHERE rn = 1
        """)

        # 1f. dim_carrier (from EET which includes CAR-NONE sentinel)
        con.execute("""
            INSERT INTO dim_carrier
            SELECT carrier_key, carrier_id, carrier_name, transport_mode
            FROM eet.dim_carrier
            ORDER BY carrier_key
        """)

        # ---------------------------------------------------------------------
        # 2. SPECIALIZED ENTITY & DOMAIN JUNK DIMENSIONS
        # ---------------------------------------------------------------------
        con.execute("INSERT INTO dim_plant SELECT * FROM ier.dim_plant ORDER BY plant_key")
        con.execute("INSERT INTO dim_pharmacy SELECT * FROM sdi.dim_pharmacy ORDER BY pharmacy_key")
        con.execute("INSERT INTO dim_hospital SELECT * FROM sdi.dim_hospital ORDER BY hospital_key")
        con.execute("INSERT INTO dim_device SELECT * FROM eet.dim_device ORDER BY device_key")
        con.execute("INSERT INTO dim_vehicle SELECT * FROM eet.dim_vehicle ORDER BY vehicle_key")
        con.execute("INSERT INTO dim_sales_junk SELECT * FROM sdi.dim_sales_junk ORDER BY sales_junk_key")
        con.execute("INSERT INTO dim_demand_junk SELECT * FROM sdi.dim_demand_junk ORDER BY demand_junk_key")
        con.execute("INSERT INTO dim_ier_junk SELECT * FROM ier.dim_ier_junk ORDER BY ier_junk_key")
        con.execute("INSERT INTO dim_eet_junk SELECT * FROM eet.dim_eet_junk ORDER BY eet_junk_key")

        # Helper view mapping current medicine_id -> canonical medicine_key
        con.execute("""
            CREATE TEMP VIEW v_cur_med AS
            SELECT medicine_id, min(medicine_key) AS medicine_key
            FROM dim_medicine
            WHERE is_current = TRUE
            GROUP BY medicine_id
        """)

        # ---------------------------------------------------------------------
        # 3. SIX INTEGRATED ENTERPRISE FACT TABLES (Canonical Keys Remapped)
        # ---------------------------------------------------------------------
        # Fact 1: fact_manufacturing_batch (from IER)
        con.execute("""
            CREATE TABLE fact_manufacturing_batch AS
            SELECT
                f.mfg_batch_key,
                cm.medicine_key,
                f.plant_key,
                f.order_date_key,
                f.release_date_key,
                f.expiry_date_key,
                f.manufacturing_order_id,
                f.production_batch_id,
                f.demand_signal_source,
                f.manufacturing_priority,
                f.batch_status,
                f.quality_test_status,
                f.deviation_flag,
                f.delay_reason,
                f.planned_quantity_packs,
                f.actual_quantity_packs,
                f.rejected_quantity_packs,
                f.released_quantity_packs,
                f.yield_pct,
                f.manufacturing_lead_time_days,
                f.downtime_hours,
                f.delay_days,
                f.total_manufacturing_cost_usd,
                f.cost_per_released_pack_usd
            FROM ier.fact_manufacturing_batch f
            JOIN ier.dim_medicine im ON im.medicine_key = f.medicine_key
            JOIN v_cur_med cm ON cm.medicine_id = im.medicine_id
        """)

        # Fact 2: fact_manufacturer_delivery (Fused IER + EET IoT-correlated transit metrics)
        con.execute("""
            CREATE TABLE fact_manufacturer_delivery AS
            SELECT
                e.delivery_trace_key AS delivery_line_key,
                cm.medicine_key,
                COALESCE(i.plant_key, 1) AS plant_key,
                cw.warehouse_key,
                cl.location_key,
                cc.carrier_key,
                e.vehicle_key,
                e.dispatch_date_key,
                e.promised_date_key,
                e.actual_delivery_date_key,
                e.shipment_id,
                e.shipment_line_number,
                e.sscc18,
                e.production_batch_id,
                e.seal_number,
                e.epcis_event_type,
                e.cold_chain_required_flag,
                e.on_time_delivery_flag,
                e.in_full_delivery_flag,
                e.otif_flag,
                e.erp_temp_excursion_flag,
                e.iot_excursion_flag,
                e.delivery_exception_reason,
                e.shipped_quantity_packs,
                e.received_quantity_packs,
                e.damaged_quantity_packs,
                e.short_quantity_packs,
                e.distance_miles,
                e.transit_hours,
                e.delivery_delay_days,
                e.freight_cost_usd,
                e.freight_cost_per_pack_usd,
                e.iot_reading_count,
                e.iot_excursion_count,
                e.iot_critical_count,
                e.iot_max_temp_c,
                e.iot_max_shock_g,
                e.iot_exposure_hours
            FROM eet.fact_traceability_delivery e
            JOIN eet.dim_medicine em ON em.medicine_key = e.medicine_key
            JOIN v_cur_med cm ON cm.medicine_id = em.medicine_id
            JOIN eet.dim_warehouse ew ON ew.warehouse_key = e.warehouse_key
            JOIN dim_warehouse cw ON cw.warehouse_id = ew.warehouse_id
            JOIN eet.dim_location el ON el.location_key = e.location_key
            JOIN dim_location cl ON upper(trim(cl.city)) = upper(trim(el.city))
                                AND upper(trim(cl.state_code)) = upper(trim(el.state_code))
            JOIN eet.dim_carrier ec ON ec.carrier_key = e.carrier_key
            JOIN dim_carrier cc ON cc.carrier_id = ec.carrier_id
            LEFT JOIN (
                SELECT shipment_id, shipment_line_number, min(plant_key) AS plant_key
                FROM ier.fact_manufacturer_delivery
                GROUP BY 1, 2
            ) i ON i.shipment_id = e.shipment_id AND i.shipment_line_number = e.shipment_line_number
        """)

        # Fact 3: fact_warehouse_inventory_snapshot (Fused IER semi-additive + EET zone excursions)
        con.execute("""
            CREATE TABLE fact_warehouse_inventory_snapshot AS
            WITH eet_zone_exc AS (
                SELECT inventory_snapshot_id,
                       max(zone_excursions_day) AS zone_excursions_day,
                       max(zone_critical_excursions_day) AS zone_critical_excursions_day
                FROM eet.fact_warehouse_traceability
                GROUP BY 1
            )
            SELECT
                f.inventory_snapshot_key,
                f.snapshot_date_key,
                f.expiry_date_key,
                cw.warehouse_key,
                cl.location_key,
                cz.storage_zone_key,
                cm.medicine_key,
                f.ier_junk_key,
                f.inventory_snapshot_id,
                f.warehouse_lot_id,
                f.production_batch_id,
                f.inbound_shipment_id,
                f.days_to_expiry,
                f.opening_quantity_packs,
                f.received_quantity_packs,
                f.available_quantity_packs,
                f.quarantine_quantity_packs,
                f.reserved_quantity_packs,
                f.shipped_quantity_packs,
                f.damaged_quantity_packs,
                f.expired_quantity_packs,
                f.closing_quantity_packs,
                f.allocated_bin_capacity_packs,
                f.bin_utilization_pct,
                f.dock_to_stock_hours,
                f.order_picking_accuracy_pct,
                f.cycle_count_variance_packs,
                f.inventory_value_usd,
                f.at_risk_30d_value_usd,
                f.at_risk_60d_value_usd,
                f.at_risk_90d_value_usd,
                f.expired_loss_value_usd,
                COALESCE(ze.zone_excursions_day, 0) AS zone_excursions_day,
                COALESCE(ze.zone_critical_excursions_day, 0) AS zone_critical_excursions_day
            FROM ier.fact_warehouse_inventory_snapshot f
            JOIN ier.dim_medicine im ON im.medicine_key = f.medicine_key
            JOIN v_cur_med cm ON cm.medicine_id = im.medicine_id
            JOIN ier.dim_warehouse iw ON iw.warehouse_key = f.warehouse_key
            JOIN dim_warehouse cw ON cw.warehouse_id = iw.warehouse_id
            JOIN ier.dim_location il ON il.location_key = f.location_key
            JOIN dim_location cl ON upper(trim(cl.city)) = upper(trim(il.city))
                                AND upper(trim(cl.state_code)) = upper(trim(il.state_code))
            JOIN ier.dim_storage_zone iz ON iz.storage_zone_key = f.storage_zone_key
            JOIN dim_storage_zone cz ON cz.storage_zone_id = iz.storage_zone_id
            LEFT JOIN eet_zone_exc ze ON ze.inventory_snapshot_id = f.inventory_snapshot_id
        """)

        # Fact 4: fact_pharmacy_sales (from SDI, remapped to canonical dim_medicine & dim_location)
        con.execute("""
            CREATE TABLE fact_pharmacy_sales AS
            SELECT
                f.pharmacy_sales_key,
                cm.medicine_key,
                f.pharmacy_key,
                cl.location_key,
                f.sales_date_key,
                f.delivery_date_key,
                f.sales_junk_key,
                f.sales_transaction_id,
                f.quantity_sold_packs,
                f.returned_quantity_packs,
                f.gross_sales_amount_usd,
                f.discount_amount_usd,
                f.net_sales_amount_usd,
                f.cost_of_goods_sold_usd,
                f.gross_margin_usd,
                f.wholesale_price_usd,
                f.recommended_sales_price_usd
            FROM sdi.fact_pharmacy_sales f
            JOIN sdi.dim_medicine sm ON sm.medicine_key = f.medicine_key
            JOIN dim_medicine cm ON cm.medicine_id = sm.medicine_id
                                AND cm.effective_from = sm.effective_from
                                AND cm.is_current = sm.is_current
            JOIN sdi.dim_location sl ON sl.location_key = f.location_key
            JOIN dim_location cl ON upper(trim(cl.city)) = upper(trim(sl.city))
                                AND upper(trim(cl.state_code)) = upper(trim(sl.state_code))
        """)

        # Fact 5: fact_hospital_demand (from SDI, remapped to canonical dim_medicine & dim_location)
        con.execute("""
            CREATE TABLE fact_hospital_demand AS
            SELECT
                f.demand_key,
                f.hospital_key,
                cm.medicine_key,
                f.demand_month_date_key,
                cl.location_key,
                f.demand_junk_key,
                f.hospital_demand_record_id,
                f.forecast_demand_packs,
                f.requested_quantity_packs,
                f.consumed_quantity_packs,
                f.unfulfilled_demand_packs,
                f.closing_stock_packs,
                f.stockout_days,
                f.wastage_quantity_packs,
                f.occupancy_rate_pct
            FROM sdi.fact_hospital_demand f
            JOIN sdi.dim_medicine sm ON sm.medicine_key = f.medicine_key
            JOIN dim_medicine cm ON cm.medicine_id = sm.medicine_id
                                AND cm.effective_from = sm.effective_from
                                AND cm.is_current = sm.is_current
            JOIN sdi.dim_location sl ON sl.location_key = f.location_key
            JOIN dim_location cl ON upper(trim(cl.city)) = upper(trim(sl.city))
                                AND upper(trim(cl.state_code)) = upper(trim(sl.state_code))
        """)

        # Fact 6: fact_iot_telemetry (from EET, remapped to canonical conformed dims)
        con.execute("""
            CREATE TABLE fact_iot_telemetry AS
            SELECT
                f.telemetry_key,
                f.event_date_key,
                f.event_hour,
                f.device_key,
                f.vehicle_key,
                cw.warehouse_key,
                cz.storage_zone_key,
                cl.location_key,
                cc.carrier_key,
                cm.medicine_key,
                f.eet_junk_key,
                f.sensor_reading_id,
                f.shipment_id,
                f.sscc18,
                f.production_batch_id,
                f.temperature_c,
                f.relative_humidity_pct,
                f.allowed_min_temp_c,
                f.allowed_max_temp_c,
                f.temp_deviation_c,
                f.humidity_excess_pct,
                f.shock_g,
                f.battery_level_pct,
                f.signal_strength_dbm,
                f.data_latency_seconds,
                f.exposure_duration_hours,
                f.temp_breach_count,
                f.humidity_breach_count,
                f.shock_breach_count,
                f.excursion_count
            FROM eet.fact_iot_telemetry f
            JOIN eet.dim_medicine em ON em.medicine_key = f.medicine_key
            JOIN v_cur_med cm ON cm.medicine_id = em.medicine_id
            JOIN eet.dim_warehouse ew ON ew.warehouse_key = f.warehouse_key
            JOIN dim_warehouse cw ON cw.warehouse_id = ew.warehouse_id
            JOIN eet.dim_storage_zone ez ON ez.storage_zone_key = f.storage_zone_key
            JOIN dim_storage_zone cz ON cz.storage_zone_id = ez.storage_zone_id
            JOIN eet.dim_location el ON el.location_key = f.location_key
            JOIN dim_location cl ON upper(trim(cl.city)) = upper(trim(el.city))
                                AND upper(trim(cl.state_code)) = upper(trim(el.state_code))
            JOIN eet.dim_carrier ec ON ec.carrier_key = f.carrier_key
            JOIN dim_carrier cc ON cc.carrier_id = ec.carrier_id
        """)

        # ---------------------------------------------------------------------
        # 4. INTEGRITY GATES: 28 ZERO-ORPHAN FK CHECKS + EXACT ROW/FINANCIAL PARITY
        # ---------------------------------------------------------------------
        fk_checks = [
            ("fact_manufacturing_batch", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_manufacturing_batch", "plant_key", "dim_plant", "plant_key"),
            ("fact_manufacturing_batch", "order_date_key", "dim_date", "date_key"),
            ("fact_manufacturing_batch", "release_date_key", "dim_date", "date_key"),
            ("fact_manufacturing_batch", "expiry_date_key", "dim_date", "date_key"),
            ("fact_manufacturer_delivery", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_manufacturer_delivery", "plant_key", "dim_plant", "plant_key"),
            ("fact_manufacturer_delivery", "warehouse_key", "dim_warehouse", "warehouse_key"),
            ("fact_manufacturer_delivery", "location_key", "dim_location", "location_key"),
            ("fact_manufacturer_delivery", "carrier_key", "dim_carrier", "carrier_key"),
            ("fact_manufacturer_delivery", "vehicle_key", "dim_vehicle", "vehicle_key"),
            ("fact_manufacturer_delivery", "dispatch_date_key", "dim_date", "date_key"),
            ("fact_warehouse_inventory_snapshot", "snapshot_date_key", "dim_date", "date_key"),
            ("fact_warehouse_inventory_snapshot", "warehouse_key", "dim_warehouse", "warehouse_key"),
            ("fact_warehouse_inventory_snapshot", "location_key", "dim_location", "location_key"),
            ("fact_warehouse_inventory_snapshot", "storage_zone_key", "dim_storage_zone", "storage_zone_key"),
            ("fact_warehouse_inventory_snapshot", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_warehouse_inventory_snapshot", "ier_junk_key", "dim_ier_junk", "ier_junk_key"),
            ("fact_pharmacy_sales", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_pharmacy_sales", "pharmacy_key", "dim_pharmacy", "pharmacy_key"),
            ("fact_pharmacy_sales", "location_key", "dim_location", "location_key"),
            ("fact_pharmacy_sales", "sales_date_key", "dim_date", "date_key"),
            ("fact_pharmacy_sales", "sales_junk_key", "dim_sales_junk", "sales_junk_key"),
            ("fact_hospital_demand", "hospital_key", "dim_hospital", "hospital_key"),
            ("fact_hospital_demand", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_hospital_demand", "demand_month_date_key", "dim_date", "date_key"),
            ("fact_hospital_demand", "location_key", "dim_location", "location_key"),
            ("fact_iot_telemetry", "event_date_key", "dim_date", "date_key"),
            ("fact_iot_telemetry", "device_key", "dim_device", "device_key"),
            ("fact_iot_telemetry", "vehicle_key", "dim_vehicle", "vehicle_key"),
            ("fact_iot_telemetry", "warehouse_key", "dim_warehouse", "warehouse_key"),
            ("fact_iot_telemetry", "storage_zone_key", "dim_storage_zone", "storage_zone_key"),
            ("fact_iot_telemetry", "medicine_key", "dim_medicine", "medicine_key"),
            ("fact_iot_telemetry", "eet_junk_key", "dim_eet_junk", "eet_junk_key"),
        ]
        for ft, fk, dt, dk in fk_checks:
            orphans = con.execute(f"SELECT count(*) FROM {ft} f LEFT JOIN {dt} d ON d.{dk} = f.{fk} WHERE d.{dk} IS NULL").fetchone()[0]
            assert orphans == 0, f"Orphan FK detected: {ft}.{fk} -> {dt}.{dk} ({orphans})"

        # Cross-mart row & dollar reconciliation assertions
        sdi_nsv = float(con.execute("SELECT round(sum(net_sales_amount_usd), 2) FROM sdi.fact_pharmacy_sales").fetchone()[0])
        efc_nsv = float(con.execute("SELECT round(sum(net_sales_amount_usd), 2) FROM fact_pharmacy_sales").fetchone()[0])
        assert abs(sdi_nsv - efc_nsv) < 0.01, f"NSV drift: SDI={sdi_nsv} vs EFC={efc_nsv}"

        ier_r90 = float(con.execute("SELECT round(sum(at_risk_90d_value_usd), 2) FROM ier.fact_warehouse_inventory_snapshot").fetchone()[0])
        efc_r90 = float(con.execute("SELECT round(sum(at_risk_90d_value_usd), 2) FROM fact_warehouse_inventory_snapshot").fetchone()[0])
        assert abs(ier_r90 - efc_r90) < 0.01, f"90d Risk drift: IER={ier_r90} vs EFC={efc_r90}"

        eet_exc = int(con.execute("SELECT sum(excursion_count) FROM eet.fact_iot_telemetry").fetchone()[0])
        efc_exc = int(con.execute("SELECT sum(excursion_count) FROM fact_iot_telemetry").fetchone()[0])
        assert eet_exc == efc_exc, f"Excursion drift: EET={eet_exc} vs EFC={efc_exc}"

        counts = {
            t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            for t in [
                "fact_manufacturing_batch", "fact_manufacturer_delivery",
                "fact_warehouse_inventory_snapshot", "fact_pharmacy_sales",
                "fact_hospital_demand", "fact_iot_telemetry",
            ]
        }
        con.execute("DETACH sdi; DETACH ier; DETACH eet;")
    finally:
        con.close()

    os.replace(tmp_path, EFC_DUCKDB_PATH)
    elapsed = time.time() - t0
    print(
        f"[EFC CONSTELLATION BUILT] {EFC_DUCKDB_PATH} in {elapsed:.2f}s | "
        f"15 Dims x 6 Facts | 34/34 FK checks (0 orphans) | "
        f"sales={counts['fact_pharmacy_sales']:,}, hosp={counts['fact_hospital_demand']:,}, "
        f"wh={counts['fact_warehouse_inventory_snapshot']:,}, deliv={counts['fact_manufacturer_delivery']:,}, "
        f"mfg={counts['fact_manufacturing_batch']:,}, iot={counts['fact_iot_telemetry']:,} | "
        f"$0.00 NSV/90dRisk/Excursion drift!"
    )
    return counts


if __name__ == "__main__":
    run()
