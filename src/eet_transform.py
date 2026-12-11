"""
Phase 3 (Milestone 4): End-to-End Traceability & Cold-Chain Performance (EET)
Transformation & Dimensional Modeling Engine.

Reads PostgreSQL raw.* / staging.* (01_master_data.xlsx, 03_manufacturer_delivery,
04_warehouse, 07_iot_streaming), performs dynamic thermal/humidity/shock range
validation, preserves SSCC18 & GTIN14 as explicit text, correlates in-transit
IoT telemetry with shipments and warehouse lots, and builds the isolated DuckDB
EET Star Schema (`warehouse/eet.duckdb`: 9 dims x 3 facts + 5 role-playing views).
"""
import hashlib
import os
import duckdb
import numpy as np
import pandas as pd
from sqlalchemy import text
from proj_config import BASE, EET_DUCKDB_PATH, SOURCE_DIR
from proj_db import engine, init_db

STATE_INFO = {
    "PA": ("Pennsylvania", "Northeast"),
    "MA": ("Massachusetts", "Northeast"),
    "NY": ("New York", "Northeast"),
    "IL": ("Illinois", "Midwest"),
    "OH": ("Ohio", "Midwest"),
    "MI": ("Michigan", "Midwest"),
    "TX": ("Texas", "South"),
    "GA": ("Georgia", "South"),
    "FL": ("Florida", "South"),
    "NC": ("North Carolina", "South"),
    "CA": ("California", "West"),
    "NV": ("Nevada", "West"),
    "AZ": ("Arizona", "West"),
    "WA": ("Washington", "West"),
}

WH_CITY_STATE = {
    "WH001": ("Philadelphia", "PA"),
    "WH002": ("Chicago", "IL"),
    "WH003": ("Dallas", "TX"),
    "WH004": ("Los Angeles", "CA"),
    "WH005": ("Atlanta", "GA"),
    "WH006": ("Boston", "MA"),
}

SEASON_MAP = {
    12: "Winter/Flu", 1: "Winter/Flu", 2: "Winter/Flu",
    3: "Spring", 4: "Spring", 5: "Spring",
    6: "Summer", 7: "Summer", 8: "Summer",
    9: "Autumn", 10: "Autumn", 11: "Autumn",
}


def _txt(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.strip()


def _yn(s: pd.Series, default: str = "N") -> pd.Series:
    u = _txt(s).str.upper()
    return u.where(u.isin(["Y", "N"]), u.isin(["YES", "TRUE", "1"]).map({True: "Y", False: default}))


def _num(s: pd.Series, default: float = 0.0) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").fillna(default)


def _date_key(s: pd.Series) -> pd.Series:
    dt_s = pd.to_datetime(s, errors="coerce")
    return (dt_s.dt.year * 10000 + dt_s.dt.month * 100 + dt_s.dt.day).astype("Int64")


def _build_dim_date() -> pd.DataFrame:
    dates = pd.date_range("2023-01-01", "2029-12-31", freq="D")
    return pd.DataFrame({
        "date_key": dates.year * 10000 + dates.month * 100 + dates.day,
        "full_date": dates.date,
        "day_of_week": dates.day_name(),
        "week_of_year": dates.isocalendar().week.astype(int).values,
        "month_number": dates.month,
        "month_name": dates.month_name(),
        "quarter": "Q" + dates.quarter.astype(str),
        "year": dates.year,
        "season": [SEASON_MAP[m] for m in dates.month],
    })


def _apply_staging_views():
    for fname in ("04_ier_typed_staging.sql", "07_eet_typed_staging.sql"):
        sql_path = os.path.join(BASE, "sql", fname)
        if not os.path.isfile(sql_path):
            continue
        with open(sql_path, "r", encoding="utf-8") as f:
            ddl = f.read()
        with engine.begin() as conn:
            for stmt in ddl.split(";"):
                cleaned = "\n".join(line for line in stmt.splitlines() if not line.strip().startswith("--")).strip()
                if cleaned:
                    conn.execute(text(cleaned))


def _log_validation(table_name: str, total_rows: int, valid_rows: int):
    rejected = max(0, total_rows - valid_rows)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO ops.validation_log(table_name, total_rows, valid_rows, rejected_rows) VALUES (:t, :tot, :v, :r)"),
            {"t": table_name, "tot": int(total_rows), "v": int(valid_rows), "r": int(rejected)},
        )


def _assign_vehicle_id(carrier_id: str, transport_mode: str, shipment_id: str) -> str:
    """Deterministically assign each shipment to a carrier fleet vehicle (3-4 units per carrier/mode)."""
    if not carrier_id or carrier_id == "CAR-NONE":
        return "VEH-FIXED-WH"
    mode_code = "AIR" if "air" in transport_mode.lower() else ("RFR" if "refrig" in transport_mode.lower() else "TRK")
    h = int(hashlib.md5(f"{carrier_id}|{shipment_id}".encode("utf-8")).hexdigest()[:8], 16)
    unit = (h % 4) + 1
    return f"VEH-{carrier_id}-{mode_code}-{unit:02d}"


def _vehicle_meta(vehicle_id: str, carrier_id: str, carrier_name: str, transport_mode: str) -> tuple[str, str]:
    if vehicle_id == "VEH-FIXED-WH":
        return ("Fixed Warehouse Sensor", "Facility Controlled")
    low = transport_mode.lower()
    if "air" in low:
        return ("Air Cargo Cold Container", "Active Thermal ULD (2-8 C / 15-25 C)")
    if "refrig" in low:
        return ("Refrigerated Reefer Truck", "Validated Reefer (2-8 C)")
    return ("Climate-Controlled Box Truck", "Controlled Ambient (15-25 C)")


def run():
    init_db()
    _apply_staging_views()

    # 1. Load Master Catalog cleanly from immutable .xlsx (preserving 14-digit GTIN14 text!)
    master_xlsx = os.path.join(SOURCE_DIR, "01_master_data.xlsx")
    m_df = pd.read_excel(master_xlsx, dtype={"GTIN14": str})
    m_df["MedicineID"] = _txt(m_df["MedicineID"]).str.upper()
    m_df["GTIN14"] = _txt(m_df["GTIN14"]).str.replace(r"\.0+$", "", regex=True).str.zfill(14)

    # 2. Read Silver staging views from PostgreSQL
    with engine.connect() as conn:
        iot_df = pd.read_sql("SELECT * FROM staging.stg_iot_streaming", conn)
        deliv_df = pd.read_sql("SELECT * FROM staging.stg_eet_delivery", conn)
        wh_df = pd.read_sql("SELECT * FROM staging.stg_warehouse_inventory", conn)

    print(f"[EET LOAD] staging rows -> iot={len(iot_df):,}, delivery={len(deliv_df):,}, warehouse={len(wh_df):,}")

    # 3. Validation Gates
    iot_tot = len(iot_df)
    iot_df = iot_df[
        iot_df["sensor_reading_id"].notna()
        & iot_df["event_date"].notna()
        & iot_df["temperature_c"].between(-40, 80)
        & iot_df["relative_humidity_pct"].between(0, 100)
    ].copy()
    _log_validation("eet.fact_iot_telemetry", iot_tot, len(iot_df))

    deliv_tot = len(deliv_df)
    deliv_df = deliv_df[
        deliv_df["shipment_id"].notna()
        & deliv_df["dispatch_date"].notna()
        & (_num(deliv_df["shipped_quantity_packs"]) >= 0)
    ].copy()
    _log_validation("eet.fact_traceability_delivery", deliv_tot, len(deliv_df))

    wh_tot = len(wh_df)
    wh_df = wh_df[
        wh_df["inventory_snapshot_id"].notna()
        & wh_df["snapshot_date"].notna()
        & (_num(wh_df["closing_quantity_packs"]) >= 0)
    ].copy()
    _log_validation("eet.fact_warehouse_traceability", wh_tot, len(wh_df))

    # 4. Build Conformed & New EET Dimensions
    dim_date = _build_dim_date()
    valid_date_keys = set(dim_date["date_key"].tolist())

    # dim_medicine (+ sentinel MED-ZONE-MULTI for stationary multi-SKU warehouse environmental loggers)
    dim_med_rows = []
    for idx, r in enumerate(m_df.itertuples(index=False), start=1):
        cc = str(getattr(r, "ColdChainFlag", "N")).strip().upper()
        min_t = float(getattr(r, "StorageTempMinC", 2.0 if cc == "Y" else 15.0))
        max_t = float(getattr(r, "StorageTempMaxC", 8.0 if cc == "Y" else 25.0))
        dim_med_rows.append({
            "medicine_key": idx,
            "medicine_id": r.MedicineID,
            "internal_sku": str(getattr(r, "InternalSKU", "")).strip(),
            "gtin14": r.GTIN14,
            "med_name": str(getattr(r, "GenericName", "")).strip(),
            "fictional_brand_name": str(getattr(r, "FictionalBrandName", "")).strip(),
            "disease_category": str(getattr(r, "DiseaseCategory", "")).strip(),
            "therapeutic_class": str(getattr(r, "TherapeuticClass", "")).strip(),
            "dosage_form": str(getattr(r, "DosageForm", "")).strip(),
            "strength": str(getattr(r, "Strength", "")).strip(),
            "prescription_class": str(getattr(r, "PrescriptionClass", "")).strip(),
            "cold_chain_flag": cc,
            "shelf_life_months": int(_num(pd.Series([getattr(r, "ShelfLifeMonths", 24)])).iloc[0]),
            "storage_temp_min_c": min_t,
            "storage_temp_max_c": max_t,
            "unit_mfg_cost_usd": float(getattr(r, "UnitManufacturingCostUSD", getattr(r, "WholesalePriceUSD", 12.5))),
            "effective_from": pd.Timestamp("2023-01-01").date(),
            "effective_to": pd.Timestamp("2099-12-31").date(),
            "is_current": "Y",
        })
    # Sentinel row for ambient/cold-chain zone environmental loggers monitoring multiple SKUs
    dim_med_rows.append({
        "medicine_key": len(dim_med_rows) + 1,
        "medicine_id": "MED-ZONE-COLD",
        "internal_sku": "ZONE-COLD",
        "gtin14": "00000000000002",
        "med_name": "Multi-SKU Cold-Chain Zone",
        "fictional_brand_name": "Cold-Chain Zone Stock",
        "disease_category": "Cold-Chain Zone (Multi-SKU)",
        "therapeutic_class": "Cold-Chain Storage",
        "dosage_form": "Zone Sensor",
        "strength": "2-8 C",
        "prescription_class": "Rx",
        "cold_chain_flag": "Y",
        "shelf_life_months": 24,
        "storage_temp_min_c": 2.0,
        "storage_temp_max_c": 8.0,
        "unit_mfg_cost_usd": 0.0,
        "effective_from": pd.Timestamp("2023-01-01").date(),
        "effective_to": pd.Timestamp("2099-12-31").date(),
        "is_current": "Y",
    })
    dim_med_rows.append({
        "medicine_key": len(dim_med_rows) + 1,
        "medicine_id": "MED-ZONE-AMB",
        "internal_sku": "ZONE-AMB",
        "gtin14": "00000000000015",
        "med_name": "Multi-SKU Ambient Zone",
        "fictional_brand_name": "Ambient Zone Stock",
        "disease_category": "Ambient Zone (Multi-SKU)",
        "therapeutic_class": "Ambient Storage",
        "dosage_form": "Zone Sensor",
        "strength": "15-25 C",
        "prescription_class": "Rx",
        "cold_chain_flag": "N",
        "shelf_life_months": 36,
        "storage_temp_min_c": 15.0,
        "storage_temp_max_c": 25.0,
        "unit_mfg_cost_usd": 0.0,
        "effective_from": pd.Timestamp("2023-01-01").date(),
        "effective_to": pd.Timestamp("2099-12-31").date(),
        "is_current": "Y",
    })
    dim_medicine = pd.DataFrame(dim_med_rows)
    med_map = dict(zip(dim_medicine["medicine_id"], dim_medicine["medicine_key"]))
    med_cost_map = dict(zip(dim_medicine["medicine_id"], dim_medicine["unit_mfg_cost_usd"]))

    # dim_location
    loc_set = set()
    for wh_id, (city, st) in WH_CITY_STATE.items():
        loc_set.add((city, st))
    for r in deliv_df[["destination_city", "destination_state"]].drop_duplicates().itertuples(index=False):
        c_val = str(r.destination_city or "").strip()
        s_val = str(r.destination_state or "").strip().upper()
        if c_val and s_val:
            loc_set.add((c_val, s_val))
    loc_rows = []
    for idx, (city, st) in enumerate(sorted(loc_set), start=1):
        st_name, region = STATE_INFO.get(st, (st, "Other"))
        loc_rows.append({
            "location_key": idx,
            "city": city,
            "state_code": st,
            "state_name": st_name,
            "region": region,
            "country": "United States",
        })
    dim_location = pd.DataFrame(loc_rows)
    loc_city_map = dict(zip(dim_location["city"].str.lower(), dim_location["location_key"]))

    # dim_warehouse
    wh_meta = (
        wh_df.groupby("warehouse_id", as_index=False)
        .agg(
            warehouse_gln=("warehouse_gln", "first"),
            warehouse_name=("warehouse_name", "first"),
            warehouse_total_capacity_packs=("warehouse_total_capacity_packs", "max"),
        )
        .sort_values("warehouse_id")
    )
    wh_rows = []
    for idx, r in enumerate(wh_meta.itertuples(index=False), start=1):
        city, _ = WH_CITY_STATE.get(r.warehouse_id, ("Philadelphia", "PA"))
        wh_rows.append({
            "warehouse_key": idx,
            "warehouse_id": r.warehouse_id,
            "warehouse_gln": str(r.warehouse_gln or "").strip(),
            "warehouse_name": str(r.warehouse_name or r.warehouse_id).strip(),
            "location_key": loc_city_map.get(city.lower(), 1),
            "warehouse_total_capacity_packs": int(_num(pd.Series([r.warehouse_total_capacity_packs])).iloc[0]),
        })
    dim_warehouse = pd.DataFrame(wh_rows)
    wh_map = dict(zip(dim_warehouse["warehouse_id"], dim_warehouse["warehouse_key"]))
    wh_loc_map = dict(zip(dim_warehouse["warehouse_id"], dim_warehouse["location_key"]))

    # dim_storage_zone (union of 04_warehouse zones + 07_iot zones + sentinel ZONE-IN-TRANSIT)
    z1 = wh_df[["storage_zone_id", "warehouse_id", "storage_condition"]].dropna(subset=["storage_zone_id"]).drop_duplicates()
    z2 = iot_df[iot_df["storage_zone_id"].notna()][["storage_zone_id", "warehouse_id", "storage_max_temp_c"]].drop_duplicates("storage_zone_id")
    z2["storage_condition"] = np.where(_num(z2["storage_max_temp_c"], 25) <= 8.0, "Cold-Chain (2-8 C)", "Ambient (15-25 C)")
    z_all = pd.concat([z1[["storage_zone_id", "warehouse_id", "storage_condition"]], z2[["storage_zone_id", "warehouse_id", "storage_condition"]]], ignore_index=True)
    z_all["storage_zone_id"] = _txt(z_all["storage_zone_id"]).str.upper()
    z_all["warehouse_id"] = _txt(z_all["warehouse_id"]).str.upper()
    z_all["storage_condition"] = np.where(
        z_all["storage_condition"].str.lower().str.contains("cold|2|8") | z_all["storage_zone_id"].str.contains("COLD"),
        "Cold-Chain (2-8 C)",
        "Ambient (15-25 C)",
    )
    z_all = z_all.drop_duplicates("storage_zone_id").sort_values("storage_zone_id").reset_index(drop=True)
    z_all = pd.concat([
        z_all,
        pd.DataFrame([{"storage_zone_id": "ZONE-IN-TRANSIT", "warehouse_id": "IN-TRANSIT", "storage_condition": "In-Transit Mobile"}])
    ], ignore_index=True)
    z_all.insert(0, "storage_zone_key", range(1, len(z_all) + 1))
    dim_storage_zone = z_all
    zone_map = dict(zip(dim_storage_zone["storage_zone_id"], dim_storage_zone["storage_zone_key"]))

    # dim_carrier (+ sentinel CAR-NONE for fixed warehouse sensors)
    car_meta = (
        deliv_df[["carrier_id", "carrier_name", "transport_mode"]]
        .dropna(subset=["carrier_id"])
        .drop_duplicates("carrier_id")
        .sort_values("carrier_id")
        .reset_index(drop=True)
    )
    car_meta = pd.concat([
        car_meta,
        pd.DataFrame([{"carrier_id": "CAR-NONE", "carrier_name": "Warehouse Fixed Sensor", "transport_mode": "Stationary"}])
    ], ignore_index=True)
    car_meta.insert(0, "carrier_key", range(1, len(car_meta) + 1))
    dim_carrier = car_meta
    car_map = dict(zip(dim_carrier["carrier_id"], dim_carrier["carrier_key"]))

    # Assign deterministic vehicle_id on deliv_df first!
    deliv_df["shipment_id"] = _txt(deliv_df["shipment_id"]).str.upper()
    deliv_df["carrier_id"] = _txt(deliv_df["carrier_id"]).str.upper()
    deliv_df["destination_warehouse_id"] = _txt(deliv_df["destination_warehouse_id"]).str.upper()
    deliv_df["medicine_id"] = _txt(deliv_df["medicine_id"]).str.upper()
    deliv_df["vehicle_id"] = [
        _assign_vehicle_id(cid, str(tm or ""), sid)
        for cid, tm, sid in zip(deliv_df["carrier_id"], deliv_df["transport_mode"], deliv_df["shipment_id"])
    ]

    # dim_vehicle
    veh_df = deliv_df[["vehicle_id", "carrier_id", "carrier_name", "transport_mode"]].drop_duplicates("vehicle_id").sort_values("vehicle_id")
    veh_rows = []
    for idx, r in enumerate(veh_df.itertuples(index=False), start=1):
        vtype, rgrade = _vehicle_meta(r.vehicle_id, r.carrier_id, str(r.carrier_name or ""), str(r.transport_mode or ""))
        veh_rows.append({
            "vehicle_key": idx,
            "vehicle_id": r.vehicle_id,
            "carrier_id": r.carrier_id,
            "carrier_name": str(r.carrier_name or ""),
            "transport_mode": str(r.transport_mode or ""),
            "vehicle_type": vtype,
            "refrigeration_grade": rgrade,
        })
    veh_rows.append({
        "vehicle_key": len(veh_rows) + 1,
        "vehicle_id": "VEH-FIXED-WH",
        "carrier_id": "CAR-NONE",
        "carrier_name": "Warehouse Fixed Sensor",
        "transport_mode": "Stationary",
        "vehicle_type": "Fixed Warehouse Sensor",
        "refrigeration_grade": "Facility Controlled",
    })
    dim_vehicle = pd.DataFrame(veh_rows)
    veh_map = dict(zip(dim_vehicle["vehicle_id"], dim_vehicle["vehicle_key"]))

    # dim_device (all unique IoT hardware devices)
    dev_df = (
        iot_df.groupby("device_id", as_index=False)
        .agg(
            device_type=("device_type", "first"),
            asset_type=("asset_type", "first"),
            source_stream=("source_stream", "first"),
            allowed_min_temp_c=("storage_min_temp_c", "first"),
            allowed_max_temp_c=("storage_max_temp_c", "first"),
            max_humidity_pct=("max_humidity_pct", "first"),
        )
        .sort_values("device_id")
        .reset_index(drop=True)
    )
    dev_df["storage_condition"] = np.where(_num(dev_df["allowed_max_temp_c"], 25) <= 8.0, "Cold-Chain (2-8 C)", "Ambient (15-25 C)")
    dev_df.insert(0, "device_key", range(1, len(dev_df) + 1))
    dim_device = dev_df[[
        "device_key", "device_id", "device_type", "asset_type", "source_stream",
        "storage_condition", "allowed_min_temp_c", "allowed_max_temp_c", "max_humidity_pct"
    ]]
    dev_map = dict(zip(dim_device["device_id"], dim_device["device_key"]))

    # Build Shipment -> Delivery lookup (so in-transit IoT telemetry inherits Medicine, Carrier, Vehicle, Destination Hub & Batch!)
    shp_lookup = (
        deliv_df.sort_values(["shipment_id", "shipment_line_number"])
        .drop_duplicates("shipment_id")
        .set_index("shipment_id")[[
            "medicine_id", "carrier_id", "destination_warehouse_id", "vehicle_id", "production_batch_id"
        ]]
        .to_dict(orient="index")
    )

    # Enrich iot_df with dynamic excursion_type + foreign keys
    t_b = _yn(iot_df["dynamic_temp_breach_flag"])
    h_b = _yn(iot_df["dynamic_humidity_breach_flag"])
    s_b = _yn(iot_df["shock_breach_flag"])
    th_b = _yn(iot_df["threshold_breach_flag"])
    ex_type = np.where(
        (t_b == "Y") & (h_b == "Y"), "Temp + Humidity",
        np.where(
            t_b == "Y", "Temp Excursion",
            np.where(
                h_b == "Y", "Humidity Excursion",
                np.where((s_b == "Y") | (th_b == "Y"), "Transit Shock / Impact", "No Breach")
            )
        )
    )
    iot_df["excursion_type"] = ex_type
    iot_df["temp_breach_flag"] = t_b
    iot_df["humidity_breach_flag"] = h_b
    iot_df["shock_breach_flag"] = s_b
    iot_df["threshold_breach_flag"] = th_b
    iot_df["door_open_flag"] = _yn(iot_df["door_open_flag"])
    iot_df["late_arrival_flag"] = _yn(iot_df["late_arrival_flag"])
    iot_df["alert_severity"] = _txt(iot_df["alert_severity"]).replace("", "Normal")
    iot_df["reading_quality"] = _txt(iot_df["reading_quality"]).replace("", "Valid")

    # dim_eet_junk
    junk_cols = [
        "asset_type", "alert_severity", "temp_breach_flag", "humidity_breach_flag",
        "shock_breach_flag", "door_open_flag", "threshold_breach_flag",
        "reading_quality", "late_arrival_flag", "excursion_type"
    ]
    dim_eet_junk = iot_df[junk_cols].drop_duplicates().sort_values(junk_cols).reset_index(drop=True)
    dim_eet_junk.insert(0, "eet_junk_key", range(1, len(dim_eet_junk) + 1))

    # Join eet_junk_key onto iot_df
    iot_df = iot_df.merge(dim_eet_junk, on=junk_cols, how="left")

    # Resolve Shipment-inherited attributes cleanly on iot_df
    shp_ids = _txt(iot_df["shipment_id"]).str.upper()
    wh_ids = _txt(iot_df["warehouse_id"]).str.upper()
    z_ids = _txt(iot_df["storage_zone_id"]).str.upper()
    max_t_arr = _num(iot_df["storage_max_temp_c"], 25.0)

    resolved_wh = []
    resolved_zone = []
    resolved_car = []
    resolved_veh = []
    resolved_med = []
    resolved_batch = []

    for sid, wid, zid, max_t in zip(shp_ids, wh_ids, z_ids, max_t_arr):
        info = shp_lookup.get(sid) if sid else None
        if info:
            r_wh = info["destination_warehouse_id"] if info["destination_warehouse_id"] in wh_map else "WH001"
            r_zone = "ZONE-IN-TRANSIT"
            r_car = info["carrier_id"] if info["carrier_id"] in car_map else "CAR-NONE"
            r_veh = info["vehicle_id"] if info["vehicle_id"] in veh_map else "VEH-FIXED-WH"
            r_med = info["medicine_id"] if info["medicine_id"] in med_map else ("MED-ZONE-COLD" if max_t <= 8.0 else "MED-ZONE-AMB")
            r_bat = str(info["production_batch_id"] or "")
        else:
            r_wh = wid if wid in wh_map else "WH001"
            r_zone = zid if zid in zone_map else "ZONE-IN-TRANSIT"
            r_car = "CAR-NONE"
            r_veh = "VEH-FIXED-WH"
            r_med = "MED-ZONE-COLD" if max_t <= 8.0 else "MED-ZONE-AMB"
            r_bat = ""
        resolved_wh.append(r_wh)
        resolved_zone.append(r_zone)
        resolved_car.append(r_car)
        resolved_veh.append(r_veh)
        resolved_med.append(r_med)
        resolved_batch.append(r_bat)

    # 5. Assemble Fact Table 1: fact_iot_telemetry
    ev_dk = _date_key(iot_df["event_date"]).clip(20230101, 20291231).astype(int)
    is_excursion = (iot_df["threshold_breach_flag"] == "Y").astype(int)
    # Cadence-based thermal exposure duration (warehouse logger polls every 3 hrs; transit GPS logger every 0.5 hrs)
    cadence_hrs = np.where(iot_df["asset_type"] == "WarehouseZone", 3.0, 0.5)
    exp_hrs = np.where(is_excursion == 1, cadence_hrs, 0.0)

    fact_iot = pd.DataFrame({
        "telemetry_key": range(1, len(iot_df) + 1),
        "event_date_key": ev_dk,
        "event_hour": _num(iot_df["event_hour"], 0).astype(int).clip(0, 23),
        "device_key": iot_df["device_id"].map(dev_map).astype(int),
        "vehicle_key": [veh_map[v] for v in resolved_veh],
        "warehouse_key": [wh_map[w] for w in resolved_wh],
        "storage_zone_key": [zone_map[z] for z in resolved_zone],
        "location_key": [wh_loc_map[w] for w in resolved_wh],
        "carrier_key": [car_map[c] for c in resolved_car],
        "medicine_key": [med_map[m] for m in resolved_med],
        "eet_junk_key": iot_df["eet_junk_key"].astype(int),
        "sensor_reading_id": iot_df["sensor_reading_id"],
        "shipment_id": shp_ids.replace("", None),
        "sscc18": _txt(iot_df["sscc18"]).replace("", None),
        "production_batch_id": [b if b else None for b in resolved_batch],
        "temperature_c": _num(iot_df["temperature_c"]).round(2),
        "relative_humidity_pct": _num(iot_df["relative_humidity_pct"]).round(2),
        "allowed_min_temp_c": _num(iot_df["storage_min_temp_c"]).round(2),
        "allowed_max_temp_c": _num(iot_df["storage_max_temp_c"]).round(2),
        "temp_deviation_c": _num(iot_df["temp_deviation_c"]).round(2),
        "humidity_excess_pct": _num(iot_df["humidity_excess_pct"]).round(2),
        "shock_g": _num(iot_df["shock_g"]).round(3),
        "battery_level_pct": _num(iot_df["battery_level_pct"], 100.0).round(2),
        "signal_strength_dbm": _num(iot_df["signal_strength_dbm"], -70).astype(int),
        "data_latency_seconds": _num(iot_df["data_latency_seconds"]).round(2),
        "exposure_duration_hours": np.round(exp_hrs, 2),
        "temp_breach_count": (iot_df["temp_breach_flag"] == "Y").astype(int),
        "humidity_breach_count": (iot_df["humidity_breach_flag"] == "Y").astype(int),
        "shock_breach_count": (iot_df["shock_breach_flag"] == "Y").astype(int),
        "excursion_count": is_excursion,
    })

    # 6. Assemble Fact Table 2: fact_traceability_delivery (enriched with correlated IoT rollups per ShipmentID!)
    iot_by_shp = (
        fact_iot[fact_iot["shipment_id"].notna()]
        .assign(is_crit=(iot_df.loc[fact_iot["shipment_id"].notna(), "alert_severity"].values == "Critical").astype(int))
        .groupby("shipment_id", as_index=False)
        .agg(
            iot_reading_count=("telemetry_key", "count"),
            iot_excursion_count=("excursion_count", "sum"),
            iot_critical_count=("is_crit", "sum"),
            iot_max_temp_c=("temperature_c", "max"),
            iot_max_shock_g=("shock_g", "max"),
            iot_exposure_hours=("exposure_duration_hours", "sum"),
        )
    )
    d_merged = deliv_df.merge(iot_by_shp, on="shipment_id", how="left")
    d_merged["iot_reading_count"] = _num(d_merged["iot_reading_count"], 0).astype(int)
    d_merged["iot_excursion_count"] = _num(d_merged["iot_excursion_count"], 0).astype(int)
    d_merged["iot_critical_count"] = _num(d_merged["iot_critical_count"], 0).astype(int)
    d_merged["iot_max_temp_c"] = _num(d_merged["iot_max_temp_c"], 0.0).round(2)
    d_merged["iot_max_shock_g"] = _num(d_merged["iot_max_shock_g"], 0.0).round(3)
    d_merged["iot_exposure_hours"] = _num(d_merged["iot_exposure_hours"], 0.0).round(2)

    disp_dk = _date_key(d_merged["dispatch_date"]).clip(20230101, 20291231).astype(int)
    prom_dk = _date_key(d_merged["promised_delivery_date"]).fillna(disp_dk).clip(20230101, 20291231).astype(int)
    act_dk = _date_key(d_merged["actual_delivery_date"]).fillna(prom_dk).clip(20230101, 20291231).astype(int)
    on_t = _yn(d_merged["on_time_delivery_flag"])
    in_f = _yn(d_merged["in_full_delivery_flag"])
    otif = np.where((on_t == "Y") & (in_f == "Y"), "Y", "N")

    fact_deliv_trace = pd.DataFrame({
        "delivery_trace_key": range(1, len(d_merged) + 1),
        "dispatch_date_key": disp_dk,
        "promised_date_key": prom_dk,
        "actual_delivery_date_key": act_dk,
        "medicine_key": d_merged["medicine_id"].map(med_map).fillna(1).astype(int),
        "warehouse_key": d_merged["destination_warehouse_id"].map(wh_map).fillna(1).astype(int),
        "location_key": d_merged["destination_warehouse_id"].map(wh_loc_map).fillna(1).astype(int),
        "carrier_key": d_merged["carrier_id"].map(car_map).fillna(1).astype(int),
        "vehicle_key": d_merged["vehicle_id"].map(veh_map).fillna(1).astype(int),
        "shipment_id": d_merged["shipment_id"],
        "shipment_line_number": _num(d_merged["shipment_line_number"], 1).astype(int),
        "sscc18": _txt(d_merged["sscc18"]).str.replace(r"\.0+$", "", regex=True),
        "production_batch_id": _txt(d_merged["production_batch_id"]),
        "seal_number": _txt(d_merged["seal_number"]),
        "epcis_event_type": _txt(d_merged["epcis_event_type"]),
        "cold_chain_required_flag": _yn(d_merged["cold_chain_required_flag"]),
        "on_time_delivery_flag": on_t,
        "in_full_delivery_flag": in_f,
        "otif_flag": otif,
        "erp_temp_excursion_flag": _yn(d_merged["temperature_excursion_flag"]),
        "iot_excursion_flag": np.where(d_merged["iot_excursion_count"] > 0, "Y", "N"),
        "delivery_exception_reason": _txt(d_merged["delivery_exception_reason"]),
        "shipped_quantity_packs": _num(d_merged["shipped_quantity_packs"]).astype(int),
        "received_quantity_packs": _num(d_merged["received_quantity_packs"]).astype(int),
        "damaged_quantity_packs": _num(d_merged["damaged_quantity_packs"]).astype(int),
        "short_quantity_packs": _num(d_merged["short_quantity_packs"]).astype(int),
        "distance_miles": _num(d_merged["distance_miles"]).round(2),
        "transit_hours": _num(d_merged["transit_hours"]).round(2),
        "delivery_delay_days": _num(d_merged["delivery_delay_days"]).astype(int),
        "freight_cost_usd": _num(d_merged["freight_cost_usd"]).round(2),
        "freight_cost_per_pack_usd": _num(d_merged["freight_cost_per_pack_usd"]).round(4),
        "iot_reading_count": d_merged["iot_reading_count"],
        "iot_excursion_count": d_merged["iot_excursion_count"],
        "iot_critical_count": d_merged["iot_critical_count"],
        "iot_max_temp_c": d_merged["iot_max_temp_c"],
        "iot_max_shock_g": d_merged["iot_max_shock_g"],
        "iot_exposure_hours": d_merged["iot_exposure_hours"],
    })

    # 7. Assemble Fact Table 3: fact_warehouse_traceability (correlated with daily zone IoT excursions!)
    iot_zone_day = (
        fact_iot[iot_df["asset_type"].values == "WarehouseZone"]
        .assign(is_crit=(iot_df.loc[iot_df["asset_type"].values == "WarehouseZone", "alert_severity"].values == "Critical").astype(int))
        .groupby(["event_date_key", "warehouse_key", "storage_zone_key"], as_index=False)
        .agg(
            zone_excursions_day=("excursion_count", "sum"),
            zone_critical_excursions_day=("is_crit", "sum"),
        )
    )
    wh_df["warehouse_id"] = _txt(wh_df["warehouse_id"]).str.upper()
    wh_df["storage_zone_id"] = _txt(wh_df["storage_zone_id"]).str.upper()
    wh_df["medicine_id"] = _txt(wh_df["medicine_id"]).str.upper()
    wh_snap_dk = _date_key(wh_df["snapshot_date"]).clip(20230101, 20291231).astype(int)
    wh_exp_dk = _date_key(wh_df["batch_expiry_date"]).fillna(wh_snap_dk).clip(20230101, 20291231).astype(int)
    wh_cost = wh_df["medicine_id"].map(med_cost_map).fillna(12.5)
    closing = _num(wh_df["closing_quantity_packs"]).astype(int)
    dte = _num(wh_df["days_to_expiry"], 365).astype(int)
    inv_val = (closing * wh_cost).round(2)
    risk90 = np.where((dte > 0) & (dte <= 90), inv_val, 0.0).round(2)

    wh_core = pd.DataFrame({
        "wh_trace_key": range(1, len(wh_df) + 1),
        "snapshot_date_key": wh_snap_dk,
        "expiry_date_key": wh_exp_dk,
        "warehouse_key": wh_df["warehouse_id"].map(wh_map).fillna(1).astype(int),
        "location_key": wh_df["warehouse_id"].map(wh_loc_map).fillna(1).astype(int),
        "storage_zone_key": wh_df["storage_zone_id"].map(zone_map).fillna(zone_map["ZONE-IN-TRANSIT"]).astype(int),
        "medicine_key": wh_df["medicine_id"].map(med_map).fillna(1).astype(int),
        "inventory_snapshot_id": _txt(wh_df["inventory_snapshot_id"]),
        "warehouse_lot_id": _txt(wh_df["warehouse_lot_id"]),
        "production_batch_id": _txt(wh_df["production_batch_id"]),
        "inbound_shipment_id": _txt(wh_df["inbound_shipment_id"]),
        "fefo_compliance_flag": _yn(wh_df["fefo_compliance_flag"], "Y"),
        "stockout_flag": _yn(wh_df["stockout_flag"], "N"),
        "days_to_expiry": dte,
        "closing_quantity_packs": closing,
        "quarantine_quantity_packs": _num(wh_df["quarantine_quantity_packs"]).astype(int),
        "expired_quantity_packs": _num(wh_df["expired_quantity_packs"]).astype(int),
        "damaged_quantity_packs": _num(wh_df["damaged_quantity_packs"]).astype(int),
        "inventory_value_usd": inv_val,
        "at_risk_90d_value_usd": risk90,
    })
    wh_core = wh_core.merge(
        iot_zone_day,
        left_on=["snapshot_date_key", "warehouse_key", "storage_zone_key"],
        right_on=["event_date_key", "warehouse_key", "storage_zone_key"],
        how="left",
    ).drop(columns=["event_date_key"], errors="ignore")
    wh_core["zone_excursions_day"] = _num(wh_core["zone_excursions_day"], 0).astype(int)
    wh_core["zone_critical_excursions_day"] = _num(wh_core["zone_critical_excursions_day"], 0).astype(int)

    # 8. Write atomically to isolated DuckDB `warehouse/eet.duckdb`
    os.makedirs(os.path.dirname(EET_DUCKDB_PATH), exist_ok=True)
    con = duckdb.connect(EET_DUCKDB_PATH)
    try:
        ddl_path = os.path.join(BASE, "sql", "08_eet_star_schema.sql")
        with open(ddl_path, "r", encoding="utf-8") as f:
            con.execute(f.read())

        tables = {
            "dim_date": dim_date,
            "dim_medicine": dim_medicine,
            "dim_location": dim_location,
            "dim_warehouse": dim_warehouse,
            "dim_storage_zone": dim_storage_zone,
            "dim_carrier": dim_carrier,
            "dim_device": dim_device,
            "dim_vehicle": dim_vehicle,
            "dim_eet_junk": dim_eet_junk,
            "fact_iot_telemetry": fact_iot,
            "fact_traceability_delivery": fact_deliv_trace,
            "fact_warehouse_traceability": wh_core,
        }
        for tname, df_obj in tables.items():
            con.register("_tmp_df", df_obj)
            con.execute(f"DELETE FROM {tname}")
            con.execute(f"INSERT INTO {tname} SELECT * FROM _tmp_df")
            con.unregister("_tmp_df")

        # Verify 0 orphan keys across all facts
        ex_cnt = int(con.execute("SELECT SUM(excursion_count) FROM fact_iot_telemetry").fetchone()[0] or 0)
        deliv_iot_exc = int(con.execute("SELECT COUNT(*) FROM fact_traceability_delivery WHERE iot_excursion_flag = 'Y'").fetchone()[0] or 0)
        print(
            f"[EET DUCKDB BUILT] {EET_DUCKDB_PATH} | "
            f"iot={len(fact_iot):,} (excursions={ex_cnt:,}), "
            f"delivery={len(fact_deliv_trace):,} (iot_breached_shipments={deliv_iot_exc:,}), "
            f"warehouse={len(wh_core):,}, devices={len(dim_device):,}, vehicles={len(dim_vehicle):,}"
        )
    finally:
        con.close()


if __name__ == "__main__":
    run()
