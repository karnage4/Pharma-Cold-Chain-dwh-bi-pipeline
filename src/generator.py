import glob
import os
import datetime as dt
import pandas as pd
from proj_config import SOURCE_DIR, INCOMING_DIR

OVERSAMPLED_DIR = os.getenv("OVERSAMPLED_DIR", "./oversampled")

def generate_run(run_label: str = "run_001"):
    os.makedirs(OVERSAMPLED_DIR, exist_ok=True)
    os.makedirs(INCOMING_DIR, exist_ok=True)
    tag = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")

    configs = [
        ("01_master_data", "MedicineID", 5),
        ("02_manufacturing_data", "ManufacturingOrderID", 30),
        ("03_manufacturer_delivery_data", "ShipmentID", 50),
        ("04_warehouse_data", "InventorySnapshotID", 2000),
        ("05_pharmacy_sales_data", "SalesTransactionID", 10000),
        ("06_hospital_demand_data", "HospitalDemandRecordID", 500),
        ("07_iot_streaming_data", "SensorReadingID", 5000),
    ]

    for prefix, pk_col, n_rows in configs:
        matches = sorted(glob.glob(os.path.join(SOURCE_DIR, f"{prefix}.*")))
        if not matches:
            continue
        src_path = matches[0]
        df = pd.read_excel(src_path, dtype=str) if src_path.lower().endswith(".xlsx") else pd.read_csv(src_path, dtype=str)

        sample = df.sample(n=min(n_rows, len(df)), replace=True, random_state=42).reset_index(drop=True)
        if pk_col in sample.columns:
            sample[pk_col] = [f"{run_label.upper()}-{tag}-{i:06d}" for i in range(len(sample))]

        out_name = f"{prefix}_{run_label}_{tag}.csv"
        sample.to_csv(os.path.join(OVERSAMPLED_DIR, out_name), index=False)
        sample.to_csv(os.path.join(INCOMING_DIR, out_name), index=False)
        print(f"[GENERATED] {out_name} -> {len(sample)} rows")

if __name__ == "__main__":
    generate_run("run_001")