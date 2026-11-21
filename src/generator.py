import glob
import os
import datetime as dt
import numpy as np
import pandas as pd
from proj_config import SOURCE_DIR, INCOMING_DIR

OVERSAMPLED_DIR = os.getenv("OVERSAMPLED_DIR", "./oversampled")


def _as_text(series: pd.Series) -> pd.Series:
    return series.astype(str).replace({"<NA>": "", "nan": "", "NaT": "", "None": ""})


def _parse_dates(series: pd.Series) -> pd.Series:
    d = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    missing = d.isna() & series.notna()
    if missing.any():
        d[missing] = pd.to_datetime(series[missing], format="%m/%d/%Y", errors="coerce")
    missing = d.isna() & series.notna()
    if missing.any():
        d[missing] = pd.to_datetime(series[missing], errors="coerce")
    return d


def _synthesize_sales(df: pd.DataFrame, n_rows: int, run_label: str, tag: str, rng: np.random.Generator) -> pd.DataFrame:
    new = df.sample(n=min(n_rows, len(df)), replace=True, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    n = len(new)
    new["SalesTransactionID"] = [f"{run_label.upper()}-{tag}-{i:06d}" for i in range(n)]

    offset = pd.to_timedelta(rng.integers(-30, 31, n), unit="D")
    for col in ("SalesDate", "PharmacyDeliveryDate"):
        if col in new.columns:
            d = _parse_dates(new[col]) + offset
            d = d.clip(lower=pd.Timestamp("2023-01-01"), upper=pd.Timestamp("2025-12-31"))
            new[col] = d.dt.strftime("%Y-%m-%d")

    if "QuantitySoldPacks" in new.columns:
        qty = pd.to_numeric(new["QuantitySoldPacks"], errors="coerce").fillna(1)
        qty_safe = qty.replace(0, 1)
        new_qty = np.maximum(1, np.round(qty_safe * rng.uniform(0.8, 1.2, n)))
        ratio = new_qty / qty_safe
        new["QuantitySoldPacks"] = _as_text(pd.Series(new_qty).astype("Int64"))

        if "ReturnedQuantityPacks" in new.columns:
            returned = pd.to_numeric(new["ReturnedQuantityPacks"], errors="coerce").fillna(0)
            new_ret = np.minimum(np.round(returned * ratio), new_qty)
            new["ReturnedQuantityPacks"] = _as_text(pd.Series(new_ret).astype("Int64"))

        money_cols = [
            "NetSalesAmountUSD",
            "DiscountAmountUSD",
            "CostOfGoodsSoldUSD",
            "GrossSalesAmountUSD",
            "GrossMarginUSD",
            "SalesTaxUSD",
        ]
        for col in money_cols:
            if col in new.columns:
                vals = pd.to_numeric(new[col], errors="coerce") * ratio
                new[col] = _as_text(vals.round(2))

    return new


def _synthesize_hospitals(df: pd.DataFrame, n_clones: int, run_label: str, tag: str, rng: np.random.Generator) -> pd.DataFrame:
    hospitals = df["HospitalID"].dropna().drop_duplicates().tolist()
    chosen = rng.choice(hospitals, size=min(n_clones, len(hospitals)), replace=False).tolist()
    short_tag = tag[-6:]
    parts = []
    for i, hid in enumerate(chosen):
        part = df[df["HospitalID"] == hid].copy().reset_index(drop=True)
        part["HospitalID"] = f"{hid}-G{short_tag}-{i + 1}"
        if "HospitalName" in part.columns:
            part["HospitalName"] = part["HospitalName"].astype(str) + f" Annex {short_tag}-{i + 1}"
        part["HospitalDemandRecordID"] = [
            f"{run_label.upper()}-{tag}-H{i + 1}-{j:05d}" for j in range(len(part))
        ]
        factor = rng.uniform(0.85, 1.15, len(part))
        for col in [c for c in part.columns if c.endswith("Packs")]:
            vals = np.maximum(0, np.round(pd.to_numeric(part[col], errors="coerce") * factor))
            part[col] = _as_text(pd.Series(vals).astype("Int64"))
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def _log_generation(tag: str, run_label: str, out_name: str, row_count: int):
    log_path = os.path.join(OVERSAMPLED_DIR, "generation_log.csv")
    write_header = not os.path.exists(log_path)
    with open(log_path, "a", encoding="utf-8") as f:
        if write_header:
            f.write("generated_at_utc,run_label,file_name,row_count\n")
        f.write(f"{tag},{run_label},{out_name},{row_count}\n")


def generate_run(run_label: str | None = None, n_sales: int = 10000, n_hospital_clones: int = 1):
    os.makedirs(OVERSAMPLED_DIR, exist_ok=True)
    os.makedirs(INCOMING_DIR, exist_ok=True)
    tag = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")
    label = run_label or f"run_{tag}"
    rng = np.random.default_rng()

    configs = [
        ("01_master_data", "MedicineID", 5),
        ("02_manufacturing_data", "ManufacturingOrderID", 30),
        ("03_manufacturer_delivery_data", "ShipmentID", 50),
        ("04_warehouse_data", "InventorySnapshotID", 2000),
        ("05_pharmacy_sales_data", "SalesTransactionID", n_sales),
        ("06_hospital_demand_data", "HospitalDemandRecordID", n_hospital_clones),
        ("07_iot_streaming_data", "SensorReadingID", 5000),
    ]

    for prefix, pk_col, n_rows in configs:
        matches = sorted(glob.glob(os.path.join(SOURCE_DIR, f"{prefix}.*")))
        if not matches:
            continue
        src_path = matches[0]
        df = pd.read_excel(src_path, dtype=str) if src_path.lower().endswith(".xlsx") else pd.read_csv(src_path, dtype=str)

        if prefix == "05_pharmacy_sales_data":
            sample = _synthesize_sales(df, n_rows, label, tag, rng)
        elif prefix == "06_hospital_demand_data":
            sample = _synthesize_hospitals(df, n_rows, label, tag, rng)
        else:
            sample = df.sample(
                n=min(n_rows, len(df)),
                replace=True,
                random_state=int(rng.integers(0, 2**31 - 1)),
            ).reset_index(drop=True)
            if pk_col in sample.columns:
                sample[pk_col] = [f"{label.upper()}-{tag}-{i:06d}" for i in range(len(sample))]

        out_name = f"{prefix}_{label}_{tag}.csv"
        sample.to_csv(os.path.join(OVERSAMPLED_DIR, out_name), index=False)
        sample.to_csv(os.path.join(INCOMING_DIR, out_name), index=False)
        _log_generation(tag, label, out_name, len(sample))
        print(f"[GENERATED] {out_name} -> {len(sample)} rows")


if __name__ == "__main__":
    generate_run()
