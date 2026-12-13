"""
Phase 4 (Milestone 5 Bonus): 24/7 Multi-Threaded Real-Time Operations Simulator.
Executes 5 concurrent worker threads via ThreadPoolExecutor simulating continuous
24/7 pharmaceutical cold supply chain operations simultaneously across:
  Thread 1: Manufacturing batch releases      (02_manufacturing_data)
  Thread 2: Inbound carrier shipments         (03_manufacturer_delivery_data)
  Thread 3: Daily warehouse storage snapshots (04_warehouse_data)
  Thread 4: Pharmacy sales & Hospital demand  (05_pharmacy_sales + 06_hospital_demand)
  Thread 5: Real-Time IoT sensor streaming    (FastAPI /ingest/stream + 07_iot_streaming)

Drops validated batch CSVs into incoming/ & oversampled/, streams live IoT telemetry
through FastAPI, and records concurrency + throughput metrics in ops.efc_simulation_log.
"""
import calendar
import concurrent.futures
import datetime as dt
import os
import sys
import threading
import time
import numpy as np
import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj_config import BASE, INCOMING_DIR
from proj_db import engine, init_db
import generator as base_gen
import eet_generator
import stream_ingest

OVERSAMPLED_DIR = os.path.join(BASE, "oversampled")
_LOG_LOCK = threading.Lock()


def _next_ym_for_table(raw_table: str, date_col: str, default_ym: tuple[int, int]) -> tuple[int, int]:
    with engine.connect() as conn:
        max_ym = conn.execute(
            text(
                f'SELECT max(left(trim("{date_col}"), 7)) '
                f'FROM raw.{raw_table} WHERE nullif(trim("{date_col}"), \'\') IS NOT NULL'
            )
        ).scalar()
    if not max_ym or len(str(max_ym)) < 7:
        return default_ym
    y, m = int(str(max_ym)[:4]), int(str(max_ym)[5:7])
    m += 1
    if m > 12:
        y += 1
        m = 1
    return (y, m)


def _ym_bounds(y: int, m: int) -> tuple[str, str, str]:
    last_day = calendar.monthrange(y, m)[1]
    return f"{y}-{m:02d}-01", f"{y}-{m:02d}-{last_day:02d}", f"{y}{m:02d}"


def _write_csv_both(df: pd.DataFrame, out_name: str):
    os.makedirs(OVERSAMPLED_DIR, exist_ok=True)
    os.makedirs(INCOMING_DIR, exist_ok=True)
    df.to_csv(os.path.join(OVERSAMPLED_DIR, out_name), index=False)
    df.to_csv(os.path.join(INCOMING_DIR, out_name), index=False)


def _thread_manufacturing(run_label: str, y: int, m: int, seed: int) -> tuple[str, int]:
    p_start, p_end, ym_tag = _ym_bounds(y, m)
    rng = np.random.default_rng(seed + 101)
    _, df = base_gen._load_source("02_manufacturing_data")
    sample = base_gen._synthesize_manufacturing(df, 30, run_label, p_start, p_end, rng)
    out_name = f"02_manufacturing_data_{run_label}_{ym_tag}.csv"
    _write_csv_both(sample, out_name)
    return ("manufacturing", len(sample))


def _thread_delivery(run_label: str, y: int, m: int, seed: int) -> tuple[str, int]:
    p_start, p_end, ym_tag = _ym_bounds(y, m)
    rng = np.random.default_rng(seed + 202)
    _, df = base_gen._load_source("03_manufacturer_delivery_data")
    sample = base_gen._synthesize_delivery(df, 60, run_label, p_start, p_end, rng)
    out_name = f"03_manufacturer_delivery_data_{run_label}_{ym_tag}.csv"
    _write_csv_both(sample, out_name)
    return ("delivery", len(sample))


def _thread_warehouse(run_label: str, y: int, m: int, seed: int) -> tuple[str, int]:
    p_start, p_end, ym_tag = _ym_bounds(y, m)
    rng = np.random.default_rng(seed + 303)
    _, df = base_gen._load_source("04_warehouse_data")
    sample = base_gen._synthesize_warehouse(df, 3500, run_label, p_start, p_end, rng)
    out_name = f"04_warehouse_data_{run_label}_{ym_tag}.csv"
    _write_csv_both(sample, out_name)
    return ("warehouse", len(sample))


def _thread_sales_and_hospital(run_label: str, y: int, m: int, seed: int) -> tuple[str, tuple[int, int]]:
    p_start, p_end, ym_tag = _ym_bounds(y, m)
    rng = np.random.default_rng(seed + 404)
    _, df_s = base_gen._load_source("05_pharmacy_sales_data")
    s_sample = base_gen._synthesize_sales(df_s, 10000, run_label, p_start, p_end, rng)
    _write_csv_both(s_sample, f"05_pharmacy_sales_data_{run_label}_{ym_tag}.csv")

    _, df_h = base_gen._load_source("06_hospital_demand_data")
    h_sample = base_gen._synthesize_hospitals(df_h, run_label, p_start, rng)
    _write_csv_both(h_sample, f"06_hospital_demand_data_{run_label}_{ym_tag}.csv")
    return ("sales_hospital", (len(s_sample), len(h_sample)))


def _thread_iot_stream_and_batch(run_label: str) -> tuple[str, int]:
    # Generates next sequential IoT micro-batch (6,000 rows) + live FastAPI telemetry burst (~1,700 events)
    eet_generator.generate_eet_run(run_label=run_label)
    stream_res = stream_ingest.run_stream_simulation(run_label=run_label)
    streamed = int(stream_res.get("accepted", 1700)) if isinstance(stream_res, dict) else 1700
    return ("iot_stream", 6000 + streamed)


def run_24x7_simulation(run_label: str = "efc_sim_01"):
    """Launch 5 concurrent threads simulating 24/7 end-to-end supply chain operations."""
    init_db()
    t0 = time.time()

    # Determine next non-overlapping sequential month for IER (mfg/delivery/wh) and SDI (sales/hospital)
    ier_ym = _next_ym_for_table("raw_warehouse", "SnapshotDate", (2026, 5))
    sdi_ym = _next_ym_for_table("raw_pharmacy_sales", "SalesDate", (2026, 9))
    seed = abs(hash(f"{run_label}_{ier_ym}_{sdi_ym}")) % (2**31 - 1)

    print(
        f"[24x7 SIMULATOR START] run={run_label} | 5 Concurrent Threads | "
        f"IER target={ier_ym[0]}-{ier_ym[1]:02d} | SDI target={sdi_ym[0]}-{sdi_ym[1]:02d} | IoT=auto+FastAPI"
    )

    counts = {"manufacturing": 0, "delivery": 0, "warehouse": 0, "sales": 0, "hospital": 0, "iot": 0}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5, thread_name_prefix="efc-24x7") as pool:
        futs = [
            pool.submit(_thread_manufacturing, run_label, ier_ym[0], ier_ym[1], seed),
            pool.submit(_thread_delivery, run_label, ier_ym[0], ier_ym[1], seed),
            pool.submit(_thread_warehouse, run_label, ier_ym[0], ier_ym[1], seed),
            pool.submit(_thread_sales_and_hospital, run_label, sdi_ym[0], sdi_ym[1], seed),
            pool.submit(_thread_iot_stream_and_batch, run_label),
        ]
        for fut in concurrent.futures.as_completed(futs):
            k, val = fut.result()
            if k == "sales_hospital":
                counts["sales"], counts["hospital"] = val
            elif k == "iot_stream":
                counts["iot"] = val
            else:
                counts[k] = val

    dur = round(time.time() - t0, 3)
    tot_events = sum(counts.values())
    eps = round(tot_events / max(dur, 0.01), 1)
    target_tag = f"IER:{ier_ym[0]}-{ier_ym[1]:02d}|SDI:{sdi_ym[0]}-{sdi_ym[1]:02d}"

    with engine.begin() as pg:
        pg.execute(
            text("""
                INSERT INTO ops.efc_simulation_log (
                    run_label, target_ym, threads_used,
                    mfg_generated, delivery_generated, warehouse_generated,
                    sales_generated, hospital_generated, iot_streamed,
                    total_events, duration_sec, throughput_eps, status
                ) VALUES (
                    :run_label, :target_ym, 5,
                    :mfg, :deliv, :wh, :sales, :hosp, :iot,
                    :tot, :dur, :eps, 'completed'
                )
            """),
            {
                "run_label": run_label, "target_ym": target_tag,
                "mfg": counts["manufacturing"], "deliv": counts["delivery"],
                "wh": counts["warehouse"], "sales": counts["sales"],
                "hosp": counts["hospital"], "iot": counts["iot"],
                "tot": tot_events, "dur": dur, "eps": eps,
            },
        )

    log_csv = os.path.join(OVERSAMPLED_DIR, "efc_generation_log.csv")
    write_hdr = not os.path.exists(log_csv)
    with _LOG_LOCK, open(log_csv, "a", encoding="utf-8") as f:
        if write_hdr:
            f.write("utc_ts,run_label,target_ym,threads,mfg,delivery,warehouse,sales,hospital,iot,total_events,duration_sec,eps\n")
        ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        f.write(
            f"{ts},{run_label},{target_tag},5,{counts['manufacturing']},{counts['delivery']},"
            f"{counts['warehouse']},{counts['sales']},{counts['hospital']},{counts['iot']},"
            f"{tot_events},{dur},{eps}\n"
        )

    print(
        f"[24x7 SIMULATOR DONE] {run_label} in {dur:.2f}s ({eps:,.1f} events/s across 5 threads) | "
        f"mfg={counts['manufacturing']}, deliv={counts['delivery']}, wh={counts['warehouse']}, "
        f"sales={counts['sales']}, hosp={counts['hospital']}, iot={counts['iot']}"
    )
    return counts


if __name__ == "__main__":
    run_24x7_simulation("efc_sim_manual")
