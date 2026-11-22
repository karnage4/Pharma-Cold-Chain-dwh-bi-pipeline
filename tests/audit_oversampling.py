import glob
import os
import pandas as pd

OVERSAMPLED_DIR = os.getenv("OVERSAMPLED_DIR", "/opt/airflow/oversampled")


def audit_all():
    sales_files = sorted(glob.glob(os.path.join(OVERSAMPLED_DIR, "05_pharmacy_sales_data_*.csv")))
    hosp_files = sorted(glob.glob(os.path.join(OVERSAMPLED_DIR, "06_hospital_demand_data_*.csv")))

    print("=== OVERSAMPLING ZERO-DEFECT AUDIT ===")
    total_stale_ts = 0
    total_post_expiry = 0
    total_dte_mismatch = 0
    total_sales = 0

    for sf in sales_files:
        df = pd.read_csv(sf, dtype=str)
        total_sales += len(df)
        sdate = pd.to_datetime(df["SalesDate"])
        ts_date = df["SalesTimestampUTC"].str.slice(0, 10)
        stale = (df["SalesDate"] != ts_date).sum()
        exp = pd.to_datetime(df["BatchExpiryDate"])
        post_exp = (sdate >= exp).sum()
        dte_calc = (exp - sdate).dt.days
        dte_col = pd.to_numeric(df["DaysToExpiryAtSale"], errors="coerce")
        dte_mis = (dte_calc != dte_col).sum()
        total_stale_ts += int(stale)
        total_post_expiry += int(post_exp)
        total_dte_mismatch += int(dte_mis)
        print(
            f"[SALES] {os.path.basename(sf)}: rows={len(df)} range={df['SalesDate'].min()}..{df['SalesDate'].max()} "
            f"stale_ts={stale} post_expiry={post_exp} dte_mismatch={dte_mis}"
        )

    total_hosp = 0
    total_balance_err = 0
    seen_keys = set()
    total_dup_keys = 0

    for hf in hosp_files:
        df = pd.read_csv(hf, dtype=str)
        total_hosp += len(df)
        op = pd.to_numeric(df["OpeningStockPacks"])
        rc = pd.to_numeric(df["ReceivedQuantityPacks"])
        dp = pd.to_numeric(df["DispensedQuantityPacks"])
        ws = pd.to_numeric(df["WastageQuantityPacks"])
        cl = pd.to_numeric(df["ClosingStockPacks"])
        bal_err = int(((op + rc - dp - ws) != cl).sum())
        total_balance_err += bal_err

        keys = list(zip(df["HospitalID"], df["MedicineID"], df["DemandMonth"]))
        file_dups = len(keys) - len(set(keys))
        cross_dups = sum(1 for k in keys if k in seen_keys)
        seen_keys.update(keys)
        total_dup_keys += file_dups + cross_dups
        print(
            f"[HOSP]  {os.path.basename(hf)}: rows={len(df)} month={df['DemandMonth'].unique().tolist()} "
            f"balance_err={bal_err} dup_keys={file_dups + cross_dups}"
        )

    print("--------------------------------------")
    print(f"Sales audited: {total_sales:,} | stale_ts={total_stale_ts} | post_expiry={total_post_expiry} | dte_mismatch={total_dte_mismatch}")
    print(f"Hosp audited:  {total_hosp:,} | balance_err={total_balance_err} | dup_keys={total_dup_keys}")
    assert total_stale_ts == 0, "Stale timestamps detected!"
    assert total_post_expiry == 0, "Post-expiry sales detected!"
    assert total_dte_mismatch == 0, "DaysToExpiryAtSale mismatch detected!"
    assert total_balance_err == 0, "Hospital stock balance mismatch detected!"
    assert total_dup_keys == 0, "Duplicate (HospitalID, MedicineID, DemandMonth) keys detected!"
    print("[PASS] ALL OVERSAMPLED REFRESH BATCHES PASSED ZERO-DEFECT AUDIT!")


if __name__ == "__main__":
    audit_all()
