import glob
import os
import time
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from sqlalchemy import text
from proj_config import SOURCE_DIR
from proj_db import engine, init_db


def _validate_event(row: dict) -> tuple[bool, str | None]:
    """Validate a single IoT streaming event inside a try/except schema guard."""
    try:
        sid = str(row.get("SensorReadingID", "")).strip()
        if not sid or sid.lower() in ("nan", "none"):
            return False, "Missing SensorReadingID"
        temp = float(row.get("TemperatureC", "nan"))
        if np.isnan(temp) or temp < -80.0 or temp > 60.0:
            return False, f"Out-of-range TemperatureC: {row.get('TemperatureC')}"
        hum = float(row.get("RelativeHumidityPct", "nan"))
        if np.isnan(hum) or hum < 0.0 or hum > 100.0:
            return False, f"Out-of-range RelativeHumidityPct: {row.get('RelativeHumidityPct')}"
        return True, None
    except Exception as exc:
        return False, f"Schema parse error: {exc}"


def run_stream_simulation(
    run_label: str | None = None,
    windows: int = 12,
    events_per_window: int = 150,
    malformed_rate: float = 0.015,
):
    """
    Simulates real-time IoT streaming ingestion from 07_iot_streaming_data.csv.
    Logs per-window Stream Throughput (events/sec), End-to-End Latency (sec),
    and Malformed/Dropped Record Count into ops.stream_metrics and ops.rejected_rows.
    """
    init_db()
    tag = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    label = run_label or f"stream_{tag}"

    matches = sorted(glob.glob(os.path.join(SOURCE_DIR, "07_iot_streaming_data.*")))
    if not matches:
        raise FileNotFoundError(f"07_iot_streaming_data not found in {SOURCE_DIR}")

    src_df = pd.read_csv(matches[0], dtype=str, nrows=max(5000, windows * events_per_window * 2))
    rng = np.random.default_rng()

    total_ingested = 0
    total_dropped = 0

    for w in range(1, windows + 1):
        win_start = time.time()
        batch_size = int(rng.integers(int(events_per_window * 0.8), int(events_per_window * 1.2) + 1))
        sample = src_df.sample(n=min(batch_size, len(src_df)), replace=True).reset_index(drop=True)

        # Assign fresh unique IDs and simulated creation timestamps
        sample["SensorReadingID"] = [f"STRM-{tag}-W{w:02d}-{i:05d}" for i in range(len(sample))]
        created_ts = []
        valid_rows = []
        rejected_payloads = []

        for idx, rec in enumerate(sample.to_dict(orient="records")):
            event_created = time.time()
            rec["EventTimestampUTC"] = datetime.fromtimestamp(event_created, tz=timezone.utc).isoformat()

            # Inject a small realistic malformed rate to test schema/null guard
            if rng.random() < malformed_rate:
                if idx % 2 == 0:
                    rec["SensorReadingID"] = ""
                else:
                    rec["TemperatureC"] = "CORRUPT_TEMP"

            ok, reason = _validate_event(rec)
            if ok:
                created_ts.append(event_created)
                valid_rows.append(rec)
            else:
                rejected_payloads.append((idx + 1, reason, str(rec)[:400]))

        # Simulate brief network/broker transit jitter before DB commit
        time.sleep(float(rng.uniform(0.18, 0.35)))

        ingested_count = len(valid_rows)
        dropped_count = len(rejected_payloads)

        if valid_rows:
            out_df = pd.DataFrame(valid_rows)
            commit_iso = datetime.now(timezone.utc).isoformat()
            out_df["IngestionTimestampUTC"] = commit_iso
            out_df["_batch_id"] = f"stream:{label}:w{w:02d}"
            out_df["_source_file"] = f"iot_stream_{label}"
            out_df["_loaded_at_utc"] = commit_iso
            out_df.to_sql("raw_iot_streaming", engine, schema="raw", if_exists="append", index=False)

        db_commit_ts = time.time()
        latencies = [max(0.001, db_commit_ts - t0) for t0 in created_ts] if created_ts else [0.0]
        avg_lat = round(float(np.mean(latencies)), 4)
        p95_lat = round(float(np.percentile(latencies, 95)), 4)
        dur = max(0.01, round(db_commit_ts - win_start, 4))
        eps = round(ingested_count / dur, 2)

        with engine.begin() as c:
            c.execute(
                text(
                    """
                    INSERT INTO ops.stream_metrics(
                        run_label, window_seq, events_ingested, dropped_records,
                        duration_sec, throughput_eps, avg_latency_sec, p95_latency_sec
                    ) VALUES (:rl, :ws, :ev, :dr, :du, :ep, :al, :pl)
                    """
                ),
                {
                    "rl": label,
                    "ws": w,
                    "ev": ingested_count,
                    "dr": dropped_count,
                    "du": dur,
                    "ep": eps,
                    "al": avg_lat,
                    "pl": p95_lat,
                },
            )
            for row_num, reason, payload in rejected_payloads:
                c.execute(
                    text(
                        """
                        INSERT INTO ops.rejected_rows(source_name, row_number, reason, raw_payload)
                        VALUES ('iot_streaming', :rn, :rs, :pl)
                        """
                    ),
                    {"rn": row_num, "rs": reason, "pl": payload},
                )

        total_ingested += ingested_count
        total_dropped += dropped_count
        print(
            f"[STREAM W{w:02d}] ingested={ingested_count} dropped={dropped_count} "
            f"throughput={eps} ev/s avg_lat={avg_lat}s p95_lat={p95_lat}s"
        )

    print(f"[STREAM DONE] run={label} total_ingested={total_ingested} total_dropped={total_dropped}")


if __name__ == "__main__":
    run_stream_simulation()
