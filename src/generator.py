import glob
import os
import datetime as dt
import numpy as np
import pandas as pd
from proj_config import SOURCE_DIR, INCOMING_DIR

OVERSAMPLED_DIR = os.getenv("OVERSAMPLED_DIR", "./oversampled")

# Explicit non-overlapping future refresh periods (baseline covers 2023-01-01 to 2025-12-31)
REFRESH_PERIODS = {
    "refresh_01": ("2026-01-01", "2026-01-31", 101),
    "refresh_02": ("2026-02-01", "2026-02-28", 202),
    "refresh_03": ("2026-03-01", "2026-03-31", 303),
    "refresh_04": ("2026-04-01", "2026-04-30", 404),
    "refresh_05": ("2026-05-01", "2026-05-31", 505),
    "refresh_06": ("2026-06-01", "2026-06-30", 606),
    "refresh_07": ("2026-07-01", "2026-07-31", 707),
    "refresh_08": ("2026-08-01", "2026-08-31", 808),
    "refresh_09": ("2026-09-01", "2026-09-30", 909),
    "refresh_10": ("2026-10-01", "2026-10-31", 1010),
    "refresh_11": ("2026-11-01", "2026-11-30", 1111),
    "refresh_12": ("2026-12-01", "2026-12-31", 1212),
}


def _next_unallocated_month() -> tuple[str, str]:
    """
    Inspect oversampled/generation_log.csv and advance to the next calendar month
    within 2026 (capped at 2026-12) so every automated Airflow refresh adds a
    distinct, visible non-overlapping month to the DWH and BI dashboard.
    """
    log_path = os.path.join(OVERSAMPLED_DIR, "generation_log.csv")
    last_end = dt.date(2025, 12, 31)
    if os.path.exists(log_path):
        try:
            ldf = pd.read_csv(log_path)
            if "period_end" in ldf.columns and not ldf.empty:
                parsed = pd.to_datetime(ldf["period_end"], errors="coerce").dropna()
                if not parsed.empty:
                    last_end = parsed.max().date()
        except Exception:
            pass
    next_start = last_end + dt.timedelta(days=1)
    if next_start.year > 2026:
        next_start = dt.date(2026, 12, 1)
    # First day of month to last day of month
    y, m = next_start.year, next_start.month
    first_day = dt.date(y, m, 1)
    if m == 12:
        last_day = dt.date(y, 12, 31)
    else:
        last_day = dt.date(y, m + 1, 1) - dt.timedelta(days=1)
    return first_day.strftime("%Y-%m-%d"), last_day.strftime("%Y-%m-%d")


def _as_text(series: pd.Series) -> pd.Series:
    return series.astype(str).replace({"<NA>": "", "nan": "", "NaT": "", "None": ""})


def _parse_dates(series: pd.Series) -> pd.Series:
    d = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    missing = d.isna() & series.notna()
    if missing.any():
        d[missing] = pd.to_datetime(series[missing], errors="coerce")
    return d


def _load_source(prefix: str) -> tuple[str, pd.DataFrame] | tuple[None, None]:
    matches = sorted(glob.glob(os.path.join(SOURCE_DIR, f"{prefix}.*")))
    if not matches:
        return None, None
    src_path = matches[0]
    df = pd.read_excel(src_path, dtype=str) if src_path.lower().endswith(".xlsx") else pd.read_csv(src_path, dtype=str)
    return src_path, df


def _synthesize_master(df: pd.DataFrame, n_rows: int, run_label: str, period_start: str, rng: np.random.Generator) -> pd.DataFrame:
    sample = df.sample(n=min(n_rows, len(df)), replace=False, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    run_num = "".join(ch for ch in run_label if ch.isdigit())[-2:] or "01"
    sample["MedicineID"] = [f"MED-R{run_num}-{i + 1:03d}" for i in range(len(sample))]
    if "InternalSKU" in sample.columns:
        sample["InternalSKU"] = [f"SKU-R{run_num}-{i + 1:04d}" for i in range(len(sample))]
    if "GTIN14" in sample.columns:
        base_gtin = 95060000000000 + int(run_num) * 10000
        sample["GTIN14"] = [f"{base_gtin + i + 1:014d}" for i in range(len(sample))]
    if "EffectiveFromDate" in sample.columns:
        sample["EffectiveFromDate"] = period_start
    return sample


def _synthesize_sales(
    df: pd.DataFrame,
    n_rows: int,
    run_label: str,
    period_start: str,
    period_end: str,
    rng: np.random.Generator,
) -> pd.DataFrame:
    new = df.sample(n=min(n_rows, len(df)), replace=True, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    n = len(new)
    new["SalesTransactionID"] = [f"{run_label.upper()}-SAL-{i + 1:06d}" for i in range(n)]

    # Original relative offsets so shelf dwell time and remaining shelf-life stay realistic & valid
    orig_sale = _parse_dates(new["SalesDate"])
    orig_deliv = _parse_dates(new["PharmacyDeliveryDate"])
    dwell_days = (orig_sale - orig_deliv).dt.days.fillna(14).clip(lower=1, upper=90).astype(int)

    orig_dte = pd.to_numeric(new["DaysToExpiryAtSale"], errors="coerce").fillna(365).clip(lower=30, upper=900).astype(int)

    # Generate new SalesDate uniformly inside [period_start, period_end]
    start_ts = pd.Timestamp(period_start)
    end_ts = pd.Timestamp(period_end)
    span_days = max(1, (end_ts - start_ts).days + 1)
    new_sale = pd.Series(start_ts + pd.to_timedelta(rng.integers(0, span_days, n), unit="D"))
    new_deliv = new_sale - pd.to_timedelta(dwell_days.values, unit="D")
    new_expiry = new_sale + pd.to_timedelta(orig_dte.values, unit="D")

    # Preserve time-of-day in SalesTimestampUTC while matching the new SalesDate exactly
    orig_tod = new["SalesTimestampUTC"].astype(str).str.extract(r"T(\d{2}:\d{2}:\d{2}Z?)")[0].fillna("12:00:00Z")
    orig_tod = orig_tod.where(orig_tod.str.endswith("Z"), orig_tod + "Z")

    new["SalesDate"] = new_sale.dt.strftime("%Y-%m-%d")
    new["SalesTimestampUTC"] = new_sale.dt.strftime("%Y-%m-%d") + "T" + orig_tod
    new["PharmacyDeliveryDate"] = new_deliv.dt.strftime("%Y-%m-%d")
    new["BatchExpiryDate"] = new_expiry.dt.strftime("%Y-%m-%d")
    new["DaysToExpiryAtSale"] = _as_text((new_expiry - new_sale).dt.days.astype("Int64"))

    # Consistent quantity, return, and financial math
    qty_orig = pd.to_numeric(new["QuantitySoldPacks"], errors="coerce").fillna(1).clip(lower=1)
    new_qty = np.maximum(1, np.round(qty_orig * rng.uniform(0.85, 1.15, n))).astype(int)
    ratio = new_qty / qty_orig

    unit_price = pd.to_numeric(new["UnitRetailPriceUSD"], errors="coerce").fillna(10.0)
    gross = np.round(new_qty * unit_price, 2)
    disc_orig = pd.to_numeric(new["DiscountAmountUSD"], errors="coerce").fillna(0.0)
    disc_rate = np.where(pd.to_numeric(new["GrossSalesAmountUSD"], errors="coerce").fillna(1) > 0,
                         disc_orig / pd.to_numeric(new["GrossSalesAmountUSD"], errors="coerce").replace(0, 1), 0.0)
    disc = np.round(np.clip(gross * disc_rate, 0, gross), 2)
    net = np.round(gross - disc, 2)
    cogs_orig = pd.to_numeric(new["CostOfGoodsSoldUSD"], errors="coerce").fillna(0.0)
    cogs = np.round(cogs_orig * ratio, 2)
    margin = np.round(net - cogs, 2)
    tax_orig = pd.to_numeric(new["SalesTaxUSD"], errors="coerce").fillna(0.0)
    tax = np.round(tax_orig * ratio, 2)

    ret_orig = pd.to_numeric(new["ReturnedQuantityPacks"], errors="coerce").fillna(0)
    new_ret = np.minimum(np.round(ret_orig * ratio).astype(int), new_qty)

    new["QuantitySoldPacks"] = _as_text(pd.Series(new_qty).astype("Int64"))
    new["ReturnedQuantityPacks"] = _as_text(pd.Series(new_ret).astype("Int64"))
    new["GrossSalesAmountUSD"] = _as_text(pd.Series(gross).round(2))
    new["DiscountAmountUSD"] = _as_text(pd.Series(disc).round(2))
    new["NetSalesAmountUSD"] = _as_text(pd.Series(net).round(2))
    new["CostOfGoodsSoldUSD"] = _as_text(pd.Series(cogs).round(2))
    new["GrossMarginUSD"] = _as_text(pd.Series(margin).round(2))
    if "SalesTaxUSD" in new.columns:
        new["SalesTaxUSD"] = _as_text(pd.Series(tax).round(2))

    return new


def _synthesize_hospitals(
    df: pd.DataFrame,
    run_label: str,
    period_start: str,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """
    Generate exactly 1 complete future month (12 hospitals x 63 medicines = 756 rows)
    for DemandMonth = period_start with ZERO duplicate (HospitalID, MedicineID, DemandMonth)
    keys and ZERO stock-balance mismatches:
      ClosingStockPacks == OpeningStockPacks + ReceivedQuantityPacks - DispensedQuantityPacks - WastageQuantityPacks
    """
    work = df.copy()
    work["_dm"] = _parse_dates(work["DemandMonth"])
    latest_month = work["_dm"].max()
    base = work[work["_dm"] == latest_month].copy().reset_index(drop=True)
    n = len(base)

    base["HospitalDemandRecordID"] = [f"{run_label.upper()}-HOSP-{i + 1:05d}" for i in range(n)]
    base["DemandMonth"] = period_start

    # Carry forward OpeningStockPacks from prior month's ClosingStockPacks
    opening = pd.to_numeric(base["ClosingStockPacks"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    factor = rng.uniform(0.88, 1.12, n)

    forecast = np.maximum(0, np.round(pd.to_numeric(base["ForecastDemandPacks"], errors="coerce").fillna(0) * factor)).astype(int)
    requested = np.maximum(0, np.round(pd.to_numeric(base["RequestedQuantityPacks"], errors="coerce").fillna(0) * factor)).astype(int)
    approved = np.minimum(requested, np.maximum(0, np.round(pd.to_numeric(base["ApprovedQuantityPacks"], errors="coerce").fillna(0) * factor)).astype(int))
    received = np.minimum(approved, np.maximum(0, np.round(pd.to_numeric(base["ReceivedQuantityPacks"], errors="coerce").fillna(0) * factor)).astype(int))

    available = opening + received
    wastage_raw = np.maximum(0, np.round(pd.to_numeric(base["WastageQuantityPacks"], errors="coerce").fillna(0) * factor)).astype(int)
    wastage = np.minimum(wastage_raw, available)

    disp_raw = np.maximum(0, np.round(pd.to_numeric(base["DispensedQuantityPacks"], errors="coerce").fillna(0) * factor)).astype(int)
    dispensed = np.minimum(disp_raw, available - wastage)
    consumed = np.minimum(dispensed, np.maximum(0, np.round(pd.to_numeric(base["ConsumedQuantityPacks"], errors="coerce").fillna(0) * factor)).astype(int))

    # Exact stock balance identity (0 mismatch guaranteed)
    closing = available - dispensed - wastage
    unfulfilled = np.maximum(0, requested - received)

    base["OpeningStockPacks"] = _as_text(pd.Series(opening).astype("Int64"))
    base["ForecastDemandPacks"] = _as_text(pd.Series(forecast).astype("Int64"))
    base["RequestedQuantityPacks"] = _as_text(pd.Series(requested).astype("Int64"))
    base["ApprovedQuantityPacks"] = _as_text(pd.Series(approved).astype("Int64"))
    base["ReceivedQuantityPacks"] = _as_text(pd.Series(received).astype("Int64"))
    base["DispensedQuantityPacks"] = _as_text(pd.Series(dispensed).astype("Int64"))
    base["ConsumedQuantityPacks"] = _as_text(pd.Series(consumed).astype("Int64"))
    base["WastageQuantityPacks"] = _as_text(pd.Series(wastage).astype("Int64"))
    base["ClosingStockPacks"] = _as_text(pd.Series(closing).astype("Int64"))
    base["UnfulfilledDemandPacks"] = _as_text(pd.Series(unfulfilled).astype("Int64"))

    # Dynamic StockoutDays so 2026 refreshes reflect genuine Ambient + Cold-Chain shortage risk
    orig_so = pd.to_numeric(base.get("StockoutDays", 0), errors="coerce").fillna(0).clip(lower=0).astype(int)
    unfulfilled_ratio = unfulfilled / np.maximum(1, requested)
    severe_shortage = (unfulfilled > 0) & (
        (unfulfilled_ratio >= 0.08) | (closing <= np.maximum(2, np.round(consumed * 0.03)))
    )
    dyn_so = np.where(severe_shortage, rng.integers(1, 5, n), 0)
    stockout_days = np.where(orig_so > 0, orig_so, dyn_so)
    base["StockoutDays"] = _as_text(pd.Series(stockout_days).astype("Int64"))

    base = base.drop(columns=["_dm"])
    return base


def _synthesize_manufacturing(
    df: pd.DataFrame,
    n_rows: int,
    run_label: str,
    period_start: str,
    period_end: str,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Coherent manufacturing batch refresh with valid date ordering, yield, and cost math."""
    new = df.sample(n=min(n_rows, len(df)), replace=True, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    n = len(new)
    tag = run_label.upper()
    new["ManufacturingOrderID"] = [f"{tag}-MFG-{i + 1:05d}" for i in range(n)]
    new["ProductionBatchID"] = [f"{tag}-BAT-{i + 1:05d}" for i in range(n)]

    start_ts = pd.Timestamp(period_start)
    end_ts = pd.Timestamp(period_end)
    span_days = max(1, (end_ts - start_ts).days + 1)
    order_dt = pd.Series(start_ts + pd.to_timedelta(rng.integers(0, span_days, n), unit="D"))
    lead_days = pd.to_numeric(new["ManufacturingLeadTimeDays"], errors="coerce").fillna(21).clip(7, 45).astype(int)
    delay_days = pd.to_numeric(new["DelayDays"], errors="coerce").fillna(0).clip(0, 10).astype(int)

    planned_start = order_dt + pd.to_timedelta(rng.integers(2, 6, n), unit="D")
    planned_comp = planned_start + pd.to_timedelta(lead_days.values, unit="D")
    actual_start = planned_start + pd.to_timedelta(rng.integers(0, 2, n), unit="D")
    actual_comp = planned_comp + pd.to_timedelta(delay_days.values, unit="D")
    qc_sample = actual_comp + pd.to_timedelta(1, unit="D")
    release_dt = actual_comp + pd.to_timedelta(rng.integers(2, 5, n), unit="D")
    shelf_days = rng.integers(540, 1095, n)
    expiry_dt = release_dt + pd.to_timedelta(shelf_days, unit="D")

    new["OrderDate"] = order_dt.dt.strftime("%Y-%m-%d")
    new["PlannedStartDate"] = planned_start.dt.strftime("%Y-%m-%d")
    new["PlannedCompletionDate"] = planned_comp.dt.strftime("%Y-%m-%d")
    new["ActualStartDate"] = actual_start.dt.strftime("%Y-%m-%d")
    new["ActualCompletionDate"] = actual_comp.dt.strftime("%Y-%m-%d")
    new["QualitySampleDate"] = qc_sample.dt.strftime("%Y-%m-%d")
    new["BatchReleaseDate"] = release_dt.dt.strftime("%Y-%m-%d")
    new["ExpiryDate"] = expiry_dt.dt.strftime("%Y-%m-%d")
    new["RecordCreatedTimestampUTC"] = order_dt.dt.strftime("%Y-%m-%d") + "T08:00:00Z"

    planned_qty = pd.to_numeric(new["PlannedQuantityPacks"], errors="coerce").fillna(10000).clip(lower=1000).astype(int)
    actual_qty = np.maximum(500, np.round(planned_qty * rng.uniform(0.92, 1.03, n))).astype(int)
    rej_rate = rng.uniform(0.005, 0.045, n)
    rejected = np.minimum(actual_qty - 1, np.round(actual_qty * rej_rate).astype(int))
    released = actual_qty - rejected
    yield_pct = np.round(released / np.maximum(1, actual_qty) * 100.0, 2)

    labor = np.round(pd.to_numeric(new["LaborCostUSD"], errors="coerce").fillna(5000) * rng.uniform(0.95, 1.06, n), 2)
    mat = np.round(pd.to_numeric(new["MaterialCostUSD"], errors="coerce").fillna(25000) * rng.uniform(0.95, 1.06, n), 2)
    ovh = np.round(pd.to_numeric(new["OverheadCostUSD"], errors="coerce").fillna(8000) * rng.uniform(0.95, 1.06, n), 2)
    tot_cost = np.round(labor + mat + ovh, 2)
    cost_per_pack = np.round(tot_cost / np.maximum(1, released), 2)

    new["PlannedQuantityPacks"] = _as_text(pd.Series(planned_qty).astype("Int64"))
    new["ActualQuantityPacks"] = _as_text(pd.Series(actual_qty).astype("Int64"))
    new["RejectedQuantityPacks"] = _as_text(pd.Series(rejected).astype("Int64"))
    new["ReleasedQuantityPacks"] = _as_text(pd.Series(released).astype("Int64"))
    new["YieldPct"] = _as_text(pd.Series(yield_pct))
    new["LaborCostUSD"] = _as_text(pd.Series(labor))
    new["MaterialCostUSD"] = _as_text(pd.Series(mat))
    new["OverheadCostUSD"] = _as_text(pd.Series(ovh))
    new["TotalManufacturingCostUSD"] = _as_text(pd.Series(tot_cost))
    new["CostPerReleasedPackUSD"] = _as_text(pd.Series(cost_per_pack))
    return new


def _synthesize_delivery(
    df: pd.DataFrame,
    n_rows: int,
    run_label: str,
    period_start: str,
    period_end: str,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Coherent manufacturer-to-warehouse delivery lines with valid dates, OTIF, and pack balance."""
    new = df.sample(n=min(n_rows, len(df)), replace=True, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    n = len(new)
    tag = run_label.upper()
    new["ShipmentID"] = [f"{tag}-SHP-{i + 1:05d}" for i in range(n)]
    new["ShipmentLineNumber"] = "1"
    new["ManufacturingOrderID"] = [f"{tag}-MFG-{(i % 30) + 1:05d}" for i in range(n)]
    new["ProductionBatchID"] = [f"{tag}-BAT-{(i % 30) + 1:05d}" for i in range(n)]

    start_ts = pd.Timestamp(period_start)
    end_ts = pd.Timestamp(period_end)
    span_days = max(1, (end_ts - start_ts).days + 1)
    disp_dt = pd.Series(start_ts + pd.to_timedelta(rng.integers(0, span_days, n), unit="D"))
    promised_dt = disp_dt + pd.to_timedelta(rng.integers(1, 5, n), unit="D")
    late_flag = rng.random(n) < 0.14
    delay_d = np.where(late_flag, rng.integers(1, 4, n), 0)
    actual_dt = promised_dt + pd.to_timedelta(delay_d, unit="D")

    shipped = np.maximum(100, np.round(pd.to_numeric(new["ShippedQuantityPacks"], errors="coerce").fillna(5000) * rng.uniform(0.88, 1.12, n))).astype(int)
    damaged = np.where(rng.random(n) < 0.08, rng.integers(5, 60, n), 0)
    short = np.where(rng.random(n) < 0.07, rng.integers(10, 80, n), 0)
    received = np.maximum(0, shipped - damaged - short)

    on_time = np.where(actual_dt <= promised_dt, "Y", "N")
    in_full = np.where((damaged == 0) & (short == 0), "Y", "N")
    otif = np.where((on_time == "Y") & (in_full == "Y"), "Y", "N")

    freight = np.round(pd.to_numeric(new["FreightCostUSD"], errors="coerce").fillna(1200) * rng.uniform(0.92, 1.12, n), 2)
    freight_pp = np.round(freight / np.maximum(1, shipped), 4)

    new["DispatchDate"] = disp_dt.dt.strftime("%Y-%m-%d")
    new["PromisedDeliveryDate"] = promised_dt.dt.strftime("%Y-%m-%d")
    new["ActualDeliveryDate"] = actual_dt.dt.strftime("%Y-%m-%d")
    new["ShippedQuantityPacks"] = _as_text(pd.Series(shipped).astype("Int64"))
    new["ReceivedQuantityPacks"] = _as_text(pd.Series(received).astype("Int64"))
    new["DamagedQuantityPacks"] = _as_text(pd.Series(damaged).astype("Int64"))
    new["ShortQuantityPacks"] = _as_text(pd.Series(short).astype("Int64"))
    new["OnTimeDeliveryFlag"] = on_time
    new["InFullDeliveryFlag"] = in_full
    new["OTIFFlag"] = otif
    new["FreightCostUSD"] = _as_text(pd.Series(freight))
    new["FreightCostPerPackUSD"] = _as_text(pd.Series(freight_pp))
    return new


def _synthesize_warehouse(
    df: pd.DataFrame,
    n_rows: int,
    run_label: str,
    period_start: str,
    period_end: str,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Coherent warehouse daily lot snapshots with realistic expiry buckets, stockouts, overstocks, and FEFO."""
    new = df.sample(n=min(n_rows, len(df)), replace=True, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    n = len(new)
    tag = run_label.upper()
    new["InventorySnapshotID"] = [f"{tag}-WH-{i + 1:06d}" for i in range(n)]

    start_ts = pd.Timestamp(period_start)
    end_ts = pd.Timestamp(period_end)
    span_days = max(1, (end_ts - start_ts).days + 1)
    # Deterministic uniform daily coverage across every day of the month (so EOM has full ~115-lot balance)
    day_offsets = np.resize(np.arange(span_days), n)
    rng.shuffle(day_offsets)
    snap_dt = pd.Series(start_ts + pd.to_timedelta(day_offsets, unit="D"))

    # Preserve realistic DaysToExpiry distribution including 1-30d, 31-60d, 61-90d near-expiry lots (cap <=1000d within dim_date 2029)
    orig_dte = pd.to_numeric(new["DaysToExpiry"], errors="coerce").fillna(240).clip(95, 1000).astype(int)
    # Inject a realistic ~6.5% near-expiry (<90d) cohort + ~1.5% critical (<30d)
    r_exp = rng.random(n)
    dte = np.where(
        r_exp < 0.015, rng.integers(5, 30, n),
        np.where(r_exp < 0.038, rng.integers(31, 60, n),
        np.where(r_exp < 0.065, rng.integers(61, 90, n), orig_dte))
    )
    expiry_dt = snap_dt + pd.to_timedelta(dte, unit="D")

    alloc_bin = pd.to_numeric(new["AllocatedBinCapacityPacks"], errors="coerce").fillna(10000).clip(lower=1000).astype(int)
    closing_orig = pd.to_numeric(new["ClosingQuantityPacks"], errors="coerce").fillna(4500).clip(lower=0).astype(int)
    closing = np.minimum(alloc_bin, np.maximum(0, np.round(closing_orig * rng.uniform(0.85, 1.15, n)).astype(int)))

    # Inject realistic ~1.8% stockouts and ~5% overstocks (>85% of allocated bin capacity)
    so_mask = rng.random(n) < 0.018
    closing = np.where(so_mask, 0, closing)
    ov_mask = (~so_mask) & (rng.random(n) < 0.05)
    closing = np.where(ov_mask, np.round(alloc_bin * rng.uniform(0.86, 0.99, n)).astype(int), closing)

    near_exp_flag = np.where(dte <= 90, "Y", "N")
    stockout_flag = np.where(closing == 0, "Y", "N")
    fefo_flag = np.where(rng.random(n) < 0.045, "N", "Y")
    inv_status = np.where(
        dte <= 0, "Expired",
        np.where(closing == 0, "Depleted",
        np.where(dte <= 90, "Near expiry", "Available"))
    )

    new["SnapshotDate"] = snap_dt.dt.strftime("%Y-%m-%d")
    new["BatchExpiryDate"] = expiry_dt.dt.strftime("%Y-%m-%d")
    new["DaysToExpiry"] = _as_text(pd.Series(dte).astype("Int64"))
    new["ClosingQuantityPacks"] = _as_text(pd.Series(closing).astype("Int64"))
    new["AvailableQuantityPacks"] = _as_text(pd.Series(np.maximum(0, closing)).astype("Int64"))
    new["StockoutFlag"] = stockout_flag
    new["NearExpiryFlag"] = near_exp_flag
    new["FEFOComplianceFlag"] = fefo_flag
    new["InventoryStatus"] = inv_status
    return new


def _next_unallocated_ier_month() -> tuple[str, str]:
    """Advance cleanly month-by-month for Phase 2 IER refreshes starting at 2026-01."""
    log_path = os.path.join(OVERSAMPLED_DIR, "ier_generation_log.csv")
    last_end = dt.date(2025, 12, 31)
    if os.path.exists(log_path):
        try:
            ldf = pd.read_csv(log_path)
            if "period_end" in ldf.columns and not ldf.empty:
                parsed = pd.to_datetime(ldf["period_end"], errors="coerce").dropna()
                if not parsed.empty:
                    last_end = parsed.max().date()
        except Exception:
            pass
    next_start = last_end + dt.timedelta(days=1)
    if next_start.year > 2026:
        next_start = dt.date(2026, 12, 1)
    y, m = next_start.year, next_start.month
    first_day = dt.date(y, m, 1)
    last_day = dt.date(y, 12, 31) if m == 12 else dt.date(y, m + 1, 1) - dt.timedelta(days=1)
    return first_day.strftime("%Y-%m-%d"), last_day.strftime("%Y-%m-%d")


def _log_ier_generation(tag: str, run_label: str, period_start: str, period_end: str, out_name: str, row_count: int):
    log_path = os.path.join(OVERSAMPLED_DIR, "ier_generation_log.csv")
    write_header = not os.path.exists(log_path)
    with open(log_path, "a", encoding="utf-8") as f:
        if write_header:
            f.write("generated_at_utc,run_label,period_start,period_end,file_name,row_count\n")
        f.write(f"{tag},{run_label},{period_start},{period_end},{out_name},{row_count}\n")


def generate_ier_run(
    run_label: str = "ier_refresh_01",
    period_start: str | None = None,
    period_end: str | None = None,
    seed: int | None = None,
):
    """
    Generate one coherent, defect-free Phase 2 IER refresh batch across
    02_manufacturing, 03_manufacturer_delivery, and 04_warehouse (3,500+ warehouse snapshots).
    """
    os.makedirs(OVERSAMPLED_DIR, exist_ok=True)
    os.makedirs(INCOMING_DIR, exist_ok=True)
    tag = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")

    if not period_start or not period_end:
        auto_start, auto_end = _next_unallocated_ier_month()
        period_start = period_start or auto_start
        period_end = period_end or auto_end
    seed = seed if seed is not None else abs(hash(f"{run_label}_{period_start}")) % (2**31 - 1)
    rng = np.random.default_rng(seed)

    ier_configs = [
        ("02_manufacturing_data", 30),
        ("03_manufacturer_delivery_data", 60),
        ("04_warehouse_data", 3500),
    ]
    for prefix, n_rows in ier_configs:
        _, df = _load_source(prefix)
        if df is None:
            continue
        if prefix == "02_manufacturing_data":
            sample = _synthesize_manufacturing(df, n_rows, run_label, period_start, period_end, rng)
        elif prefix == "03_manufacturer_delivery_data":
            sample = _synthesize_delivery(df, n_rows, run_label, period_start, period_end, rng)
        else:
            sample = _synthesize_warehouse(df, n_rows, run_label, period_start, period_end, rng)

        out_name = f"{prefix}_{run_label}_{period_start[:7].replace('-', '')}.csv"
        sample.to_csv(os.path.join(OVERSAMPLED_DIR, out_name), index=False)
        sample.to_csv(os.path.join(INCOMING_DIR, out_name), index=False)
        _log_ier_generation(tag, run_label, period_start, period_end, out_name, len(sample))
        print(f"[IER GENERATED] {out_name} ({period_start}..{period_end}) -> {len(sample)} rows")


def _shift_generic_dates(df: pd.DataFrame, period_start: str, period_end: str, rng: np.random.Generator) -> pd.DataFrame:
    start_ts = pd.Timestamp(period_start)
    end_ts = pd.Timestamp(period_end)
    span_days = max(1, (end_ts - start_ts).days + 1)
    n = len(df)
    new_dates = pd.Series(start_ts + pd.to_timedelta(rng.integers(0, span_days, n), unit="D"))
    for col in df.columns:
        low = col.lower()
        if "timestamp" in low:
            df[col] = new_dates.dt.strftime("%Y-%m-%d") + "T12:00:00Z"
        elif low.endswith("date") and "expiry" not in low:
            df[col] = new_dates.dt.strftime("%Y-%m-%d")
    return df


def _log_generation(tag: str, run_label: str, period_start: str, period_end: str, out_name: str, row_count: int):
    log_path = os.path.join(OVERSAMPLED_DIR, "generation_log.csv")
    write_header = not os.path.exists(log_path)
    with open(log_path, "a", encoding="utf-8") as f:
        if write_header:
            f.write("generated_at_utc,run_label,period_start,period_end,file_name,row_count\n")
        f.write(f"{tag},{run_label},{period_start},{period_end},{out_name},{row_count}\n")


def generate_run(
    run_label: str = "refresh_01",
    period_start: str | None = None,
    period_end: str | None = None,
    n_sales: int = 10000,
    seed: int | None = None,
):
    """
    Generate one coherent, defect-free refresh batch across all 7 source domains
    for a dedicated non-overlapping future period (e.g., refresh_01 = 2026-01, refresh_02 = 2026-02).
    Never modifies Pharma.Supply.Chain.Dataset/.
    """
    os.makedirs(OVERSAMPLED_DIR, exist_ok=True)
    os.makedirs(INCOMING_DIR, exist_ok=True)
    tag = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")

    if run_label in REFRESH_PERIODS:
        def_start, def_end, def_seed = REFRESH_PERIODS[run_label]
        period_start = period_start or def_start
        period_end = period_end or def_end
        seed = seed if seed is not None else def_seed
    else:
        if not period_start or not period_end:
            auto_start, auto_end = _next_unallocated_month()
            period_start = period_start or auto_start
            period_end = period_end or auto_end
        seed = seed if seed is not None else abs(hash(run_label)) % (2**31 - 1)

    rng = np.random.default_rng(seed)

    configs = [
        ("01_master_data", "MedicineID", 3),
        ("02_manufacturing_data", "ManufacturingOrderID", 30),
        ("03_manufacturer_delivery_data", "ShipmentID", 50),
        ("04_warehouse_data", "InventorySnapshotID", 2000),
        ("05_pharmacy_sales_data", "SalesTransactionID", n_sales),
        ("06_hospital_demand_data", "HospitalDemandRecordID", 756),
        ("07_iot_streaming_data", "SensorReadingID", 5000),
    ]

    for prefix, pk_col, n_rows in configs:
        src_path, df = _load_source(prefix)
        if df is None:
            continue

        if prefix == "01_master_data":
            sample = _synthesize_master(df, n_rows, run_label, period_start, rng)
        elif prefix == "02_manufacturing_data":
            sample = _synthesize_manufacturing(df, n_rows, run_label, period_start, period_end, rng)
        elif prefix == "03_manufacturer_delivery_data":
            sample = _synthesize_delivery(df, n_rows, run_label, period_start, period_end, rng)
        elif prefix == "04_warehouse_data":
            sample = _synthesize_warehouse(df, n_rows, run_label, period_start, period_end, rng)
        elif prefix == "05_pharmacy_sales_data":
            sample = _synthesize_sales(df, n_rows, run_label, period_start, period_end, rng)
        elif prefix == "06_hospital_demand_data":
            sample = _synthesize_hospitals(df, run_label, period_start, rng)
        else:
            sample = df.sample(
                n=min(n_rows, len(df)),
                replace=True,
                random_state=int(rng.integers(0, 2**31 - 1)),
            ).reset_index(drop=True)
            sample = _shift_generic_dates(sample, period_start, period_end, rng)
            if pk_col in sample.columns:
                sample[pk_col] = [f"{run_label.upper()}-{i + 1:06d}" for i in range(len(sample))]

        out_name = f"{prefix}_{run_label}_{period_start[:7].replace('-', '')}.csv"
        sample.to_csv(os.path.join(OVERSAMPLED_DIR, out_name), index=False)
        sample.to_csv(os.path.join(INCOMING_DIR, out_name), index=False)
        _log_generation(tag, run_label, period_start, period_end, out_name, len(sample))
        print(f"[GENERATED] {out_name} ({period_start}..{period_end}) -> {len(sample)} rows")


if __name__ == "__main__":
    generate_run("refresh_01")
