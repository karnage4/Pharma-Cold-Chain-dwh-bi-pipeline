"""
Phase 3 (Milestone 4): Coherent EET IoT Telemetry & Traceability Micro-Batch Generator.
Auto-advances sequentially from 2026-01 -> 2026-02 -> 2026-03 -> 2026-04 ...
Generates ~6,000 realistic IoT telemetry events per refresh (4,200 WarehouseZone +
1,800 In-Transit Shipment readings linked directly to real ShipmentIDs in raw_manufacturer_delivery),
with dynamic temperature, humidity, and mechanical shock excursions, drops CSVs into `incoming/`
and logs every run in `oversampled/eet_generation_log.csv`.
"""
import calendar
import csv
import os
import shutil
import numpy as np
import pandas as pd
from sqlalchemy import text
from proj_config import BASE, INCOMING_DIR, SOURCE_DIR
from proj_db import engine, init_db

OVERSAMPLED_DIR = os.path.join(BASE, "oversampled")
EET_LOG_PATH = os.path.join(OVERSAMPLED_DIR, "eet_generation_log.csv")

WH_COORDS = {
    "WH001": (40.0583, -75.1652),
    "WH002": (41.8781, -87.6298),
    "WH003": (32.7767, -96.7970),
    "WH004": (34.0522, -118.2437),
    "WH005": (33.7490, -84.3880),
    "WH006": (42.3601, -71.0589),
}


def _next_target_ym() -> tuple[int, int]:
    """Determine the next sequential 2026+ (year, month) after max EventTimestampUTC in raw_iot_streaming."""
    with engine.connect() as conn:
        max_ym = conn.execute(
            text(
                "SELECT max(left(trim(\"EventTimestampUTC\"), 7)) "
                "FROM raw.raw_iot_streaming "
                "WHERE nullif(trim(\"EventTimestampUTC\"), '') IS NOT NULL "
                "  AND COALESCE(_source_file, '') LIKE '07_iot_streaming_data%'"
            )
        ).scalar()
    if not max_ym or len(str(max_ym)) < 7:
        return (2026, 1)
    y, m = int(str(max_ym)[:4]), int(str(max_ym)[5:7])
    m += 1
    if m > 12:
        y += 1
        m = 1
    return (y, m)


def _next_reading_seq() -> int:
    with engine.connect() as conn:
        cnt = int(conn.execute(text("SELECT count(*) FROM raw.raw_iot_streaming")).scalar() or 0)
    return max(293426, cnt + 1)


def generate_eet_run(run_label: str = "eet_manual_refresh", target_ym: tuple[int, int] | None = None):
    init_db()
    os.makedirs(INCOMING_DIR, exist_ok=True)
    os.makedirs(OVERSAMPLED_DIR, exist_ok=True)

    y, m = target_ym if target_ym else _next_target_ym()
    ym_tag = f"{y}{m:02d}"
    ym_dash = f"{y}-{m:02d}"
    days_in_m = calendar.monthrange(y, m)[1]
    rng = np.random.default_rng(seed=int(ym_tag) * 37 + 19)

    # Fetch real ShipmentIDs (prefer shipments from this month or latest available in raw_manufacturer_delivery)
    with engine.connect() as conn:
        shp_df = pd.read_sql(
            text(
                'SELECT DISTINCT upper(trim("ShipmentID")) AS shipment_id, '
                'regexp_replace(trim("SSCC18"), \'\\.0+$\', \'\') AS sscc18, '
                'upper(trim("DestinationWarehouseID")) AS wh_id, '
                'upper(trim("ColdChainRequiredFlag")) AS cc_flag, '
                'left(trim("DispatchDate"), 7) AS disp_ym '
                'FROM raw.raw_manufacturer_delivery '
                'WHERE nullif(trim("ShipmentID"), \'\') IS NOT NULL'
            ),
            conn,
        )
    if shp_df.empty:
        raise RuntimeError("raw_manufacturer_delivery is empty; cannot generate linked shipment telemetry.")

    # Prefer shipments from the target month or latest 2026 shipments
    sub_shp = shp_df[shp_df["disp_ym"] == ym_dash]
    if len(sub_shp) < 25:
        sub_shp = shp_df.tail(min(80, len(shp_df)))
    shp_records = sub_shp.to_dict(orient="records")

    start_seq = _next_reading_seq()
    rows = []
    seq = start_seq

    # 1. Generate 4,200 WarehouseZone readings (24 zones x ~175 readings evenly spaced across month)
    zones = []
    for wh_id in sorted(WH_COORDS.keys()):
        for ztype, min_t, max_t, max_h in [("AMB-01", 15, 25, 65), ("AMB-02", 15, 25, 65), ("COLD-01", 2, 8, 75), ("COLD-02", 2, 8, 75)]:
            zones.append((wh_id, f"{wh_id}-{ztype}", min_t, max_t, max_h))

    per_zone = 175  # 24 * 175 = 4,200
    for wh_id, zone_id, min_t, max_t, max_h in zones:
        lat, lon = WH_COORDS[wh_id]
        is_cold = (max_t <= 8)
        # Higher cold-chain excursion likelihood on WH006 New England Cold Hub & WH002 Midwest Hub
        excursion_prob = 0.011 if (is_cold and wh_id in ("WH006", "WH002")) else (0.006 if is_cold else 0.0035)
        for i in range(per_zone):
            day = (i % days_in_m) + 1
            hour = int((i * 3) % 24)
            minute = int(rng.choice([0, 15, 30, 45]))
            ev_ts = pd.Timestamp(year=y, month=m, day=day, hour=hour, minute=minute)
            lat_sec = int(rng.integers(5, 95))
            ing_ts = ev_ts + pd.Timedelta(seconds=lat_sec)

            is_exc = rng.random() < excursion_prob
            if is_exc:
                if is_cold:
                    temp = round(float(rng.uniform(8.4, 13.8)), 2) if rng.random() < 0.85 else round(float(rng.uniform(0.4, 1.8)), 2)
                else:
                    temp = round(float(rng.uniform(25.5, 29.8)), 2)
                hum_breach = rng.random() < 0.30
                hum = round(float(rng.uniform(max_h + 1.5, max_h + 12.0)), 2) if hum_breach else round(float(rng.uniform(44.0, max_h - 3.0)), 2)
                t_flag = "Y"
                h_flag = "Y" if hum_breach else "N"
                th_flag = "Y"
                sev = "Critical" if (abs(temp - max_t) > 2.2 or abs(temp - min_t) > 1.2 or hum_breach) else "Warning"
            else:
                temp = round(float(rng.uniform(min_t + 0.8, max_t - 0.8)), 2)
                hum = round(float(rng.uniform(42.0, max_h - 4.0)), 2)
                t_flag, h_flag, th_flag, sev = "N", "N", "N", "Normal"

            rows.append({
                "SensorReadingID": f"IOTR-{seq:010d}",
                "DeviceID": f"IOT-{zone_id}",
                "DeviceType": "Temperature-humidity logger",
                "AssetType": "WarehouseZone",
                "ShipmentID": "",
                "SSCC18": "",
                "WarehouseID": wh_id,
                "StorageZoneID": zone_id,
                "EventTimestampUTC": ev_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "IngestionTimestampUTC": ing_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "EventSequenceNumber": i + 1,
                "TemperatureC": temp,
                "RelativeHumidityPct": hum,
                "Latitude": lat,
                "Longitude": lon,
                "DoorOpenFlag": "Y" if rng.random() < 0.018 else "N",
                "ShockG": round(float(rng.uniform(0.02, 0.14)), 3),
                "BatteryLevelPct": round(float(rng.uniform(86.0, 100.0)), 1),
                "SignalStrengthDbm": int(rng.integers(-88, -50)),
                "StorageMinTempC": min_t,
                "StorageMaxTempC": max_t,
                "MaxHumidityPct": max_h,
                "TemperatureBreachFlag": t_flag,
                "HumidityBreachFlag": h_flag,
                "ThresholdBreachFlag": th_flag,
                "AlertSeverity": sev,
                "ReadingQuality": "Suspect" if rng.random() < 0.007 else "Valid",
                "DataLatencySeconds": lat_sec,
                "LateArrivalFlag": "Y" if lat_sec > 75 else "N",
                "SourceStream": "mqtt/pharma/warehouse/environment",
            })
            seq += 1

    # 2. Generate 1,800 In-Transit Shipment telemetry readings linked to real ShipmentIDs
    for i in range(1800):
        srec = shp_records[i % len(shp_records)]
        sid = srec["shipment_id"]
        sscc = srec["sscc18"] or f"950600100080{i:06d}"
        wh_id = srec["wh_id"] if srec["wh_id"] in WH_COORDS else "WH001"
        is_cold = (srec["cc_flag"] == "Y")
        min_t, max_t, max_h = (2, 8, 75) if is_cold else (15, 25, 65)
        base_lat, base_lon = WH_COORDS[wh_id]

        day = (i % days_in_m) + 1
        hour = int(rng.integers(0, 24))
        minute = int(rng.choice([0, 30]))
        ev_ts = pd.Timestamp(year=y, month=m, day=day, hour=hour, minute=minute)
        lat_sec = int(rng.integers(8, 140))
        ing_ts = ev_ts + pd.Timedelta(seconds=lat_sec)

        roll = rng.random()
        if roll < 0.012:
            # In-transit shock / vibration excursion
            temp = round(float(rng.uniform(min_t + 0.6, max_t - 0.6)), 2)
            hum = round(float(rng.uniform(44.0, max_h - 4.0)), 2)
            shock = round(float(rng.uniform(2.35, 4.40)), 3)
            t_flag, h_flag, th_flag = "N", "N", "Y"
            sev = "Critical" if shock >= 3.2 else "Warning"
        elif roll < 0.020:
            # In-transit thermal excursion
            temp = round(float(rng.uniform(max_t + 0.8, max_t + 4.5)), 2)
            hum = round(float(rng.uniform(46.0, max_h - 2.0)), 2)
            shock = round(float(rng.uniform(0.08, 0.45)), 3)
            t_flag, h_flag, th_flag = "Y", "N", "Y"
            sev = "Critical" if (temp - max_t) > 2.0 else "Warning"
        else:
            temp = round(float(rng.uniform(min_t + 0.6, max_t - 0.6)), 2)
            hum = round(float(rng.uniform(43.0, max_h - 4.0)), 2)
            shock = round(float(rng.uniform(0.05, 0.55)), 3)
            t_flag, h_flag, th_flag, sev = "N", "N", "N", "Normal"

        num_suffix = "".join(ch for ch in sid if ch.isdigit())[-7:].zfill(7)
        rows.append({
            "SensorReadingID": f"IOTR-{seq:010d}",
            "DeviceID": f"IOT-TRN-{num_suffix}",
            "DeviceType": "Multi-sensor GPS logger",
            "AssetType": "Shipment",
            "ShipmentID": sid,
            "SSCC18": sscc,
            "WarehouseID": "",
            "StorageZoneID": "",
            "EventTimestampUTC": ev_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "IngestionTimestampUTC": ing_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "EventSequenceNumber": (i // len(shp_records)) + 1,
            "TemperatureC": temp,
            "RelativeHumidityPct": hum,
            "Latitude": round(base_lat + float(rng.uniform(-1.2, 1.2)), 6),
            "Longitude": round(base_lon + float(rng.uniform(-1.2, 1.2)), 6),
            "DoorOpenFlag": "Y" if rng.random() < 0.012 else "N",
            "ShockG": shock,
            "BatteryLevelPct": round(float(rng.uniform(84.5, 100.0)), 1),
            "SignalStrengthDbm": int(rng.integers(-94, -52)),
            "StorageMinTempC": min_t,
            "StorageMaxTempC": max_t,
            "MaxHumidityPct": max_h,
            "TemperatureBreachFlag": t_flag,
            "HumidityBreachFlag": h_flag,
            "ThresholdBreachFlag": th_flag,
            "AlertSeverity": sev,
            "ReadingQuality": "Suspect" if rng.random() < 0.008 else "Valid",
            "DataLatencySeconds": lat_sec,
            "LateArrivalFlag": "Y" if lat_sec > 90 else "N",
            "SourceStream": "mqtt/pharma/transport/telemetry",
        })
        seq += 1

    df_out = pd.DataFrame(rows)
    safe_label = "".join(ch if (ch.isalnum() or ch in ("_", "-")) else "_" for ch in run_label)
    fname = f"07_iot_streaming_data_{safe_label}_{ym_tag}.csv"
    over_path = os.path.join(OVERSAMPLED_DIR, fname)
    inc_path = os.path.join(INCOMING_DIR, fname)
    df_out.to_csv(over_path, index=False)
    shutil.copy2(over_path, inc_path)

    # Append audit row to oversampled/eet_generation_log.csv
    log_exists = os.path.isfile(EET_LOG_PATH)
    with open(EET_LOG_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not log_exists:
            w.writerow(["generated_at_utc", "run_label", "target_ym", "file_name", "rows_generated", "excursion_rows"])
        w.writerow([
            pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            run_label,
            ym_dash,
            fname,
            len(df_out),
            int((df_out["ThresholdBreachFlag"] == "Y").sum()),
        ])

    print(f"[EET GENERATOR] {fname} -> {len(df_out):,} IoT readings ({int((df_out['ThresholdBreachFlag']=='Y').sum())} excursions) for {ym_dash}")
    return inc_path


if __name__ == "__main__":
    generate_eet_run()
