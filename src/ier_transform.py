"""
Phase 2 (Milestone 3): Inventory, Expiry & Replenishment (IER) Transformation & Dimensional Modeling
Reads PostgreSQL raw.* (01_master, 02_manufacturing, 03_manufacturer_delivery, 04_warehouse),
applies typed staging views (sql/04_ier_typed_staging.sql), executes 12 pre-load validation gates,
and builds/updates the DuckDB IER Kimball Star Schema (warehouse/ier.duckdb).
"""
import os
import duckdb
import numpy as np
import pandas as pd
from sqlalchemy import text
from proj_config import BASE, IER_DUCKDB_PATH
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
    sql_path = os.path.join(BASE, "sql", "04_ier_typed_staging.sql")
    with open(sql_path, "r", encoding="utf-8") as f:
        ddl = f.read()
    with engine.begin() as conn:
        for stmt in ddl.split(";"):
            if stmt.strip():
                conn.execute(text(stmt))


def _log_validation(table_name: str, total_rows: int, valid_rows: int):
    rejected = max(0, total_rows - valid_rows)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO ops.validation_log(table_name, total_rows, valid_rows, rejected_rows) VALUES (:t, :tot, :v, :r)"),
            {"t": table_name, "tot": int(total_rows), "v": int(valid_rows), "r": int(rejected)},
        )


def run() -> dict:
    init_db()
    _apply_staging_views()

    with engine.connect() as conn:
        master_df = pd.read_sql(text("SELECT * FROM raw.raw_master"), conn)
        mfg_df = pd.read_sql(text("SELECT * FROM staging.stg_manufacturing"), conn)
        deliv_df = pd.read_sql(text("SELECT * FROM staging.stg_manufacturer_delivery"), conn)
        wh_df = pd.read_sql(text("SELECT * FROM staging.stg_warehouse_inventory"), conn)

    # Deduplicate raw_master by latest _loaded_at_utc per MedicineID
    master_df = master_df.sort_values("_loaded_at_utc", ascending=False).drop_duplicates("MedicineID").reset_index(drop=True)

    # Recover clean 14-digit GTIN14 from delivery/warehouse where Excel master truncated it
    gtin_map = {}
    for src_df, id_c, g_c in [(mfg_df, "medicine_id", "gtin14_raw"), (master_df, "MedicineID", "GTIN14")]:
        if id_c in src_df.columns and g_c in src_df.columns:
            tmp = src_df[[id_c, g_c]].dropna()
            for mid, g in zip(tmp[id_c], tmp[g_c]):
                gs = str(g).strip()
                if len(gs) == 14 and gs.isdigit() and mid not in gtin_map:
                    gtin_map[mid] = gs

    # --- 12 IER DATA QUALITY VALIDATION GATES ---
    # Manufacturing gates (1-4): non-null OrderID/MedicineID/PlantID, actual_qty > 0, yield 0..105, valid dates
    mfg_tot = len(mfg_df)
    mfg_df = mfg_df.drop_duplicates(subset=["manufacturing_order_id"], keep="last").reset_index(drop=True)
    mfg_valid_mask = (
        (_txt(mfg_df["manufacturing_order_id"]) != "")
        & (_txt(mfg_df["medicine_id"]) != "")
        & (_txt(mfg_df["plant_id"]) != "")
        & (_num(mfg_df["actual_quantity_packs"]) > 0)
        & (_num(mfg_df["yield_pct"]).between(0, 105))
        & mfg_df["order_date"].notna()
        & mfg_df["expiry_date"].notna()
    )
    mfg_valid = mfg_df[mfg_valid_mask].copy().reset_index(drop=True)
    _log_validation("ier_manufacturing", mfg_tot, len(mfg_valid))

    # Delivery gates (5-8): non-null ShipmentID/WarehouseID/MedicineID, shipped > 0, freight >= 0, valid dispatch/actual dates
    deliv_tot = len(deliv_df)
    deliv_df = deliv_df.drop_duplicates(subset=["shipment_id", "shipment_line_number"], keep="last").reset_index(drop=True)
    deliv_valid_mask = (
        (_txt(deliv_df["shipment_id"]) != "")
        & (_txt(deliv_df["destination_warehouse_id"]) != "")
        & (_txt(deliv_df["medicine_id"]) != "")
        & (_num(deliv_df["shipped_quantity_packs"]) > 0)
        & (_num(deliv_df["freight_cost_usd"]) >= 0)
        & deliv_df["dispatch_date"].notna()
        & deliv_df["actual_delivery_date"].notna()
    )
    deliv_valid = deliv_df[deliv_valid_mask].copy().reset_index(drop=True)
    _log_validation("ier_manufacturer_delivery", deliv_tot, len(deliv_valid))

    # Warehouse snapshot gates (9-12): non-null SnapshotID/WarehouseID/MedicineID, closing >= 0, bin_cap > 0, valid dates
    wh_tot = len(wh_df)
    wh_df = wh_df.drop_duplicates(subset=["inventory_snapshot_id"], keep="last").reset_index(drop=True)
    wh_valid_mask = (
        (_txt(wh_df["inventory_snapshot_id"]) != "")
        & (_txt(wh_df["warehouse_id"]) != "")
        & (_txt(wh_df["medicine_id"]) != "")
        & (_num(wh_df["closing_quantity_packs"]) >= 0)
        & (_num(wh_df["allocated_bin_capacity_packs"]) > 0)
        & wh_df["snapshot_date"].notna()
        & wh_df["batch_expiry_date"].notna()
    )
    wh_valid = wh_df[wh_valid_mask].copy().reset_index(drop=True)
    _log_validation("ier_warehouse_inventory", wh_tot, len(wh_valid))

    # --- BUILD DIMENSIONS ---
    dim_date = _build_dim_date()

    # Conformed dim_medicine
    dim_med = pd.DataFrame({
        "medicine_key": range(1, len(master_df) + 1),
        "medicine_id": _txt(master_df["MedicineID"]),
        "internal_sku": _txt(master_df["InternalSKU"]),
        "gtin14": [gtin_map.get(m, str(g).strip()[:14]) for m, g in zip(master_df["MedicineID"], master_df["GTIN14"])],
        "med_name": _txt(master_df["GenericName"]),
        "fictional_brand_name": _txt(master_df["FictionalBrandName"]),
        "disease_category": _txt(master_df["DiseaseCategory"]),
        "therapeutic_class": _txt(master_df["TherapeuticClass"]),
        "dosage_form": _txt(master_df["DosageForm"]),
        "strength": _txt(master_df["Strength"]),
        "prescription_class": _txt(master_df["PrescriptionClass"]),
        "cold_chain_flag": _yn(master_df["ColdChainFlag"], "N"),
        "shelf_life_months": _num(master_df["ShelfLifeMonths"], 24).astype(int),
        "min_remaining_shelf_life_days": _num(master_df["MinimumRemainingShelfLifeDays"], 90).astype(int),
        "safety_stock_days": _num(master_df["SafetyStockDays"], 14).astype(int),
        "reorder_review_cycle_days": _num(master_df["ReorderReviewCycleDays"], 7).astype(int),
        "unit_mfg_cost_usd": _num(master_df["UnitManufacturingCostUSD"], 5.0).round(2),
        "wholesale_price_usd": _num(master_df["WholesalePriceUSD"], 10.0).round(2),
        "recommended_retail_price_usd": _num(master_df["RecommendedRetailPriceUSD"], 15.0).round(2),
        "effective_from": pd.to_datetime(master_df["EffectiveFromDate"], errors="coerce").fillna(pd.Timestamp("2023-01-01")).dt.date,
        "effective_to": pd.Timestamp("2099-12-31").date(),
        "is_current": "Y",
    })
    med_key_map = dict(zip(dim_med["medicine_id"], dim_med["medicine_key"]))
    med_price_map = dict(zip(dim_med["medicine_id"], dim_med["wholesale_price_usd"]))

    # Conformed dim_location (from delivery destination cities/states)
    loc_raw = deliv_valid[["destination_city", "destination_state", "destination_country_code"]].drop_duplicates().sort_values(["destination_state", "destination_city"]).reset_index(drop=True)
    dim_loc = pd.DataFrame({
        "location_key": range(1, len(loc_raw) + 1),
        "city": _txt(loc_raw["destination_city"]),
        "state_code": _txt(loc_raw["destination_state"]),
        "state_name": [STATE_INFO.get(st, (st, "Other"))[0] for st in _txt(loc_raw["destination_state"])],
        "region": [STATE_INFO.get(st, (st, "Other"))[1] for st in _txt(loc_raw["destination_state"])],
        "country": "United States",
    })
    loc_key_map = {(c, s): k for c, s, k in zip(dim_loc["city"], dim_loc["state_code"], dim_loc["location_key"])}

    # dim_warehouse (join capacity from wh_valid + city/state from deliv_valid)
    wh_loc = deliv_valid[["destination_warehouse_id", "destination_warehouse_gln", "destination_warehouse_name", "destination_city", "destination_state"]].drop_duplicates("destination_warehouse_id")
    wh_cap = wh_valid.groupby("warehouse_id")["warehouse_total_capacity_packs"].max().reset_index()
    wh_m = wh_loc.merge(wh_cap, left_on="destination_warehouse_id", right_on="warehouse_id", how="left").sort_values("destination_warehouse_id").reset_index(drop=True)
    dim_wh = pd.DataFrame({
        "warehouse_key": range(1, len(wh_m) + 1),
        "warehouse_id": _txt(wh_m["destination_warehouse_id"]),
        "warehouse_gln": _txt(wh_m["destination_warehouse_gln"]),
        "warehouse_name": _txt(wh_m["destination_warehouse_name"]),
        "location_key": [loc_key_map.get((c, s), 1) for c, s in zip(_txt(wh_m["destination_city"]), _txt(wh_m["destination_state"]))],
        "warehouse_total_capacity_packs": _num(wh_m["warehouse_total_capacity_packs"], 500000).astype(int),
        "effective_from": pd.Timestamp("2023-01-01").date(),
        "effective_to": pd.Timestamp("2099-12-31").date(),
        "is_current": "Y",
    })
    wh_key_map = dict(zip(dim_wh["warehouse_id"], dim_wh["warehouse_key"]))
    wh_loc_map = dict(zip(dim_wh["warehouse_id"], dim_wh["location_key"]))

    # dim_plant
    plt_raw = deliv_valid[["origin_plant_id", "origin_plant_gln", "origin_plant_name"]].drop_duplicates("origin_plant_id").sort_values("origin_plant_id").reset_index(drop=True)
    dim_plant = pd.DataFrame({
        "plant_key": range(1, len(plt_raw) + 1),
        "plant_id": _txt(plt_raw["origin_plant_id"]),
        "plant_gln": _txt(plt_raw["origin_plant_gln"]),
        "plant_name": _txt(plt_raw["origin_plant_name"]),
    })
    plant_key_map = dict(zip(dim_plant["plant_id"], dim_plant["plant_key"]))

    # dim_carrier
    car_raw = deliv_valid[["carrier_id", "carrier_name", "transport_mode"]].drop_duplicates().sort_values(["carrier_id", "transport_mode"]).reset_index(drop=True)
    dim_carrier = pd.DataFrame({
        "carrier_key": range(1, len(car_raw) + 1),
        "carrier_id": _txt(car_raw["carrier_id"]),
        "carrier_name": _txt(car_raw["carrier_name"]),
        "transport_mode": _txt(car_raw["transport_mode"]),
    })
    car_key_map = {(cid, tm): k for cid, tm, k in zip(dim_carrier["carrier_id"], dim_carrier["transport_mode"], dim_carrier["carrier_key"])}

    # dim_storage_zone
    sz_raw = wh_valid[["storage_zone_id", "warehouse_id", "storage_condition"]].drop_duplicates().sort_values(["warehouse_id", "storage_zone_id"]).reset_index(drop=True)
    dim_sz = pd.DataFrame({
        "storage_zone_key": range(1, len(sz_raw) + 1),
        "storage_zone_id": _txt(sz_raw["storage_zone_id"]),
        "warehouse_id": _txt(sz_raw["warehouse_id"]),
        "storage_condition": _txt(sz_raw["storage_condition"]),
    })
    sz_key_map = {(z, w): k for z, w, k in zip(dim_sz["storage_zone_id"], dim_sz["warehouse_id"], dim_sz["storage_zone_key"])}

    # Enrich warehouse derived IER flags for dim_ier_junk & fact_warehouse_inventory_snapshot
    dte = _num(wh_valid["days_to_expiry"], 180).astype(int)
    closing = _num(wh_valid["closing_quantity_packs"], 0).astype(int)
    alloc_bin = _num(wh_valid["allocated_bin_capacity_packs"], 10000).clip(lower=1).astype(int)
    overstock_flag = np.where(closing > (0.85 * alloc_bin), "Y", "N")
    stockout_flag = _yn(wh_valid["stockout_flag"], "N")
    near_exp_flag = _yn(wh_valid["near_expiry_flag"], "N")
    fefo_flag = _yn(wh_valid["fefo_compliance_flag"], "Y")

    expiry_band = np.where(
        dte <= 0, "Expired (<=0d)",
        np.where(dte <= 30, "Critical (1-30d)",
        np.where(dte <= 60, "High Risk (31-60d)",
        np.where(dte <= 90, "Watch (61-90d)", "Healthy (>90d)")))
    )
    stock_health = np.where(
        stockout_flag == "Y", "Stockout",
        np.where(overstock_flag == "Y", "Overstock (>85% Bin)",
        np.where(closing < (0.15 * alloc_bin), "Low Stock (<15% Bin)", "Healthy"))
    )

    wh_valid["_expiry_risk_band"] = expiry_band
    wh_valid["_stock_health_status"] = stock_health
    wh_valid["_fefo_flag"] = fefo_flag
    wh_valid["_stockout_flag"] = stockout_flag
    wh_valid["_near_expiry_flag"] = near_exp_flag
    wh_valid["_overstock_flag"] = overstock_flag
    wh_valid["_inv_status"] = _txt(wh_valid["inventory_status"])
    wh_valid["_act_status"] = _txt(wh_valid["warehouse_activity_status"])

    junk_cols = [
        "_expiry_risk_band", "_stock_health_status", "_fefo_flag",
        "_stockout_flag", "_near_expiry_flag", "_overstock_flag",
        "_inv_status", "_act_status",
    ]
    junk_raw = wh_valid[junk_cols].drop_duplicates().sort_values(junk_cols).reset_index(drop=True)
    dim_junk = pd.DataFrame({
        "ier_junk_key": range(1, len(junk_raw) + 1),
        "expiry_risk_band": junk_raw["_expiry_risk_band"],
        "stock_health_status": junk_raw["_stock_health_status"],
        "fefo_compliance_flag": junk_raw["_fefo_flag"],
        "stockout_flag": junk_raw["_stockout_flag"],
        "near_expiry_flag": junk_raw["_near_expiry_flag"],
        "overstock_flag": junk_raw["_overstock_flag"],
        "inventory_status": junk_raw["_inv_status"],
        "warehouse_activity_status": junk_raw["_act_status"],
    })
    junk_map = {tuple(row): idx + 1 for idx, row in enumerate(junk_raw.itertuples(index=False, name=None))}

    # --- BUILD FACT 1: fact_manufacturing_batch ---
    fact_mfg = pd.DataFrame({
        "mfg_batch_key": range(1, len(mfg_valid) + 1),
        "medicine_key": mfg_valid["medicine_id"].map(med_key_map).fillna(1).astype(int),
        "plant_key": mfg_valid["plant_id"].map(plant_key_map).fillna(1).astype(int),
        "order_date_key": _date_key(mfg_valid["order_date"]).astype(int),
        "release_date_key": _date_key(mfg_valid["batch_release_date"].fillna(mfg_valid["order_date"])).astype(int),
        "expiry_date_key": _date_key(mfg_valid["expiry_date"]).astype(int),
        "manufacturing_order_id": _txt(mfg_valid["manufacturing_order_id"]),
        "production_batch_id": _txt(mfg_valid["production_batch_id"]),
        "demand_signal_source": _txt(mfg_valid["demand_signal_source"]),
        "manufacturing_priority": _txt(mfg_valid["manufacturing_priority"]),
        "batch_status": _txt(mfg_valid["batch_status"]),
        "quality_test_status": _txt(mfg_valid["quality_test_status"]),
        "deviation_flag": _yn(mfg_valid["deviation_flag"], "N"),
        "delay_reason": _txt(mfg_valid["delay_reason"]),
        "planned_quantity_packs": _num(mfg_valid["planned_quantity_packs"]).astype(int),
        "actual_quantity_packs": _num(mfg_valid["actual_quantity_packs"]).astype(int),
        "rejected_quantity_packs": _num(mfg_valid["rejected_quantity_packs"]).astype(int),
        "released_quantity_packs": _num(mfg_valid["released_quantity_packs"]).astype(int),
        "yield_pct": _num(mfg_valid["yield_pct"]).round(2),
        "manufacturing_lead_time_days": _num(mfg_valid["manufacturing_lead_time_days"]).astype(int),
        "downtime_hours": _num(mfg_valid["downtime_hours"]).round(2),
        "delay_days": _num(mfg_valid["delay_days"]).astype(int),
        "total_manufacturing_cost_usd": _num(mfg_valid["total_manufacturing_cost_usd"]).round(2),
        "cost_per_released_pack_usd": _num(mfg_valid["cost_per_released_pack_usd"]).round(2),
    })

    # --- BUILD FACT 2: fact_manufacturer_delivery ---
    prom_dt = pd.to_datetime(deliv_valid["promised_delivery_date"], errors="coerce")
    act_dt = pd.to_datetime(deliv_valid["actual_delivery_date"], errors="coerce")
    deliv_delay = (act_dt - prom_dt).dt.days.fillna(0).clip(lower=0).astype(int)

    fact_deliv = pd.DataFrame({
        "delivery_line_key": range(1, len(deliv_valid) + 1),
        "medicine_key": deliv_valid["medicine_id"].map(med_key_map).fillna(1).astype(int),
        "plant_key": deliv_valid["origin_plant_id"].map(plant_key_map).fillna(1).astype(int),
        "warehouse_key": deliv_valid["destination_warehouse_id"].map(wh_key_map).fillna(1).astype(int),
        "location_key": [loc_key_map.get((c, s), 1) for c, s in zip(_txt(deliv_valid["destination_city"]), _txt(deliv_valid["destination_state"]))],
        "carrier_key": [car_key_map.get((cid, tm), 1) for cid, tm in zip(_txt(deliv_valid["carrier_id"]), _txt(deliv_valid["transport_mode"]))],
        "dispatch_date_key": _date_key(deliv_valid["dispatch_date"]).astype(int),
        "promised_date_key": _date_key(deliv_valid["promised_delivery_date"]).astype(int),
        "actual_delivery_date_key": _date_key(deliv_valid["actual_delivery_date"]).astype(int),
        "shipment_id": _txt(deliv_valid["shipment_id"]),
        "shipment_line_number": _num(deliv_valid["shipment_line_number"], 1).astype(int),
        "manufacturing_order_id": _txt(deliv_valid["manufacturing_order_id"]),
        "production_batch_id": _txt(deliv_valid["production_batch_id"]),
        "cold_chain_required_flag": _yn(deliv_valid["cold_chain_required_flag"], "N"),
        "on_time_delivery_flag": _yn(deliv_valid["on_time_delivery_flag"], "N"),
        "in_full_delivery_flag": _yn(deliv_valid["in_full_delivery_flag"], "N"),
        "otif_flag": _yn(deliv_valid["otif_flag"], "N"),
        "temperature_excursion_flag": _yn(deliv_valid["temperature_excursion_flag"], "N"),
        "delivery_exception_reason": _txt(deliv_valid["delivery_exception_reason"]),
        "shipped_quantity_packs": _num(deliv_valid["shipped_quantity_packs"]).astype(int),
        "received_quantity_packs": _num(deliv_valid["received_quantity_packs"]).astype(int),
        "damaged_quantity_packs": _num(deliv_valid["damaged_quantity_packs"]).astype(int),
        "short_quantity_packs": _num(deliv_valid["short_quantity_packs"]).astype(int),
        "distance_miles": _num(deliv_valid["distance_miles"]).round(2),
        "transit_hours": _num(deliv_valid["transit_hours"]).round(2),
        "delivery_delay_days": deliv_delay,
        "freight_cost_usd": _num(deliv_valid["freight_cost_usd"]).round(2),
        "freight_cost_per_pack_usd": _num(deliv_valid["freight_cost_per_pack_usd"]).round(4),
    })

    # --- BUILD FACT 3: fact_warehouse_inventory_snapshot ---
    unit_val = wh_valid["medicine_id"].map(med_price_map).fillna(10.0).astype(float)
    inv_val = np.round(closing * unit_val, 2)
    at_risk_30 = np.where((dte > 0) & (dte <= 30), inv_val, 0.0)
    at_risk_60 = np.where((dte > 30) & (dte <= 60), inv_val, 0.0)
    at_risk_90 = np.where((dte > 0) & (dte <= 90), inv_val, 0.0)
    exp_packs = _num(wh_valid["expired_quantity_packs"]).astype(int)
    exp_loss = np.round(np.where(dte <= 0, inv_val, exp_packs * unit_val), 2)
    bin_util = np.round(closing / alloc_bin * 100.0, 2)

    fact_wh = pd.DataFrame({
        "inventory_snapshot_key": range(1, len(wh_valid) + 1),
        "snapshot_date_key": _date_key(wh_valid["snapshot_date"]).astype(int),
        "expiry_date_key": _date_key(wh_valid["batch_expiry_date"]).astype(int),
        "warehouse_key": wh_valid["warehouse_id"].map(wh_key_map).fillna(1).astype(int),
        "location_key": wh_valid["warehouse_id"].map(wh_loc_map).fillna(1).astype(int),
        "storage_zone_key": [sz_key_map.get((z, w), 1) for z, w in zip(_txt(wh_valid["storage_zone_id"]), _txt(wh_valid["warehouse_id"]))],
        "medicine_key": wh_valid["medicine_id"].map(med_key_map).fillna(1).astype(int),
        "ier_junk_key": [junk_map[row] for row in wh_valid[junk_cols].itertuples(index=False, name=None)],
        "inventory_snapshot_id": _txt(wh_valid["inventory_snapshot_id"]),
        "warehouse_lot_id": _txt(wh_valid["warehouse_lot_id"]),
        "production_batch_id": _txt(wh_valid["production_batch_id"]),
        "inbound_shipment_id": _txt(wh_valid["inbound_shipment_id"]),
        "days_to_expiry": dte,
        "opening_quantity_packs": _num(wh_valid["opening_quantity_packs"]).astype(int),
        "received_quantity_packs": _num(wh_valid["received_quantity_packs"]).astype(int),
        "available_quantity_packs": _num(wh_valid["available_quantity_packs"]).astype(int),
        "quarantine_quantity_packs": _num(wh_valid["quarantine_quantity_packs"]).astype(int),
        "reserved_quantity_packs": _num(wh_valid["reserved_quantity_packs"]).astype(int),
        "shipped_quantity_packs": _num(wh_valid["shipped_quantity_packs"]).astype(int),
        "damaged_quantity_packs": _num(wh_valid["damaged_quantity_packs"]).astype(int),
        "expired_quantity_packs": exp_packs,
        "closing_quantity_packs": closing,
        "allocated_bin_capacity_packs": alloc_bin,
        "bin_utilization_pct": bin_util,
        "dock_to_stock_hours": _num(wh_valid["dock_to_stock_hours"]).round(2),
        "order_picking_accuracy_pct": _num(wh_valid["order_picking_accuracy_pct"]).round(2),
        "cycle_count_variance_packs": _num(wh_valid["cycle_count_variance_packs"]).astype(int),
        "inventory_value_usd": inv_val,
        "at_risk_30d_value_usd": np.round(at_risk_30, 2),
        "at_risk_60d_value_usd": np.round(at_risk_60, 2),
        "at_risk_90d_value_usd": np.round(at_risk_90, 2),
        "expired_loss_value_usd": exp_loss,
    })

    # --- WRITE TO DUCKDB (warehouse/ier.duckdb) ---
    os.makedirs(os.path.dirname(IER_DUCKDB_PATH), exist_ok=True)
    con = duckdb.connect(IER_DUCKDB_PATH)
    try:
        ddl_path = os.path.join(BASE, "sql", "05_ier_star_schema.sql")
        with open(ddl_path, "r", encoding="utf-8") as f:
            con.execute(f.read())

        table_frames = {
            "dim_date": dim_date,
            "dim_medicine": dim_med,
            "dim_location": dim_loc,
            "dim_warehouse": dim_wh,
            "dim_plant": dim_plant,
            "dim_carrier": dim_carrier,
            "dim_storage_zone": dim_sz,
            "dim_ier_junk": dim_junk,
            "fact_manufacturing_batch": fact_mfg,
            "fact_manufacturer_delivery": fact_deliv,
            "fact_warehouse_inventory_snapshot": fact_wh,
        }
        for tname, df_out in table_frames.items():
            con.execute(f"DELETE FROM {tname}")
            con.register("_tmp_df", df_out)
            con.execute(f"INSERT INTO {tname} SELECT * FROM _tmp_df")
            con.unregister("_tmp_df")

        # Verify 0 orphan FKs across core joins
        orphans = con.execute("""
            SELECT
                (SELECT COUNT(*) FROM fact_warehouse_inventory_snapshot f LEFT JOIN dim_date d ON d.date_key = f.snapshot_date_key WHERE d.date_key IS NULL)
              + (SELECT COUNT(*) FROM fact_warehouse_inventory_snapshot f LEFT JOIN dim_date d ON d.date_key = f.expiry_date_key WHERE d.date_key IS NULL)
              + (SELECT COUNT(*) FROM fact_warehouse_inventory_snapshot f LEFT JOIN dim_warehouse w ON w.warehouse_key = f.warehouse_key WHERE w.warehouse_key IS NULL)
              + (SELECT COUNT(*) FROM fact_warehouse_inventory_snapshot f LEFT JOIN dim_medicine m ON m.medicine_key = f.medicine_key WHERE m.medicine_key IS NULL)
              + (SELECT COUNT(*) FROM fact_manufacturer_delivery f LEFT JOIN dim_carrier c ON c.carrier_key = f.carrier_key WHERE c.carrier_key IS NULL)
              + (SELECT COUNT(*) FROM fact_manufacturing_batch f LEFT JOIN dim_plant p ON p.plant_key = f.plant_key WHERE p.plant_key IS NULL)
        """).fetchone()[0]
        assert orphans == 0, f"Detected {orphans} orphan foreign keys in warehouse/ier.duckdb!"
    finally:
        con.close()

    summary = {
        "mfg_valid": len(fact_mfg),
        "delivery_valid": len(fact_deliv),
        "warehouse_valid": len(fact_wh),
        "dims": {k: len(v) for k, v in table_frames.items() if k.startswith("dim_")},
        "orphans": 0,
    }
    print(f"[IER TRANSFORM DONE] {summary}")
    return summary


if __name__ == "__main__":
    run()
