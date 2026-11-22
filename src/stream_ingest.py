import glob
import os
import time
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import requests
from proj_config import SOURCE_DIR, API_URL


def run_stream_simulation(
    run_label: str | None = None,
    windows: int = 12,
    events_per_window: int = 150,
    malformed_rate: float = 0.015,
):
    """
    Simulates real-time IoT streaming producer reading from 07_iot_streaming_data.csv
    and pushing micro-batch event windows to the FastAPI Ingestion API (POST /ingestion/stream).
    """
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
        batch_size = int(rng.integers(int(events_per_window * 0.8), int(events_per_window * 1.2) + 1))
        sample = src_df.sample(n=min(batch_size, len(src_df)), replace=True).reset_index(drop=True)
        sample["SensorReadingID"] = [f"STRM-{tag}-W{w:02d}-{i:05d}" for i in range(len(sample))]

        events = []
        for idx, rec in enumerate(sample.fillna("").to_dict(orient="records")):
            now_ep = time.time()
            rec["EventTimestampUTC"] = datetime.fromtimestamp(now_ep, tz=timezone.utc).isoformat()
            rec["_event_created_epoch"] = now_ep

            # Inject small realistic malformed rate to test API schema/null validation guard
            if rng.random() < malformed_rate:
                if idx % 2 == 0:
                    rec["SensorReadingID"] = ""
                else:
                    rec["TemperatureC"] = "CORRUPT_TEMP"
            events.append(rec)

        # Simulate brief broker/network transit before API delivery
        time.sleep(float(rng.uniform(0.15, 0.30)))

        resp = requests.post(
            f"{API_URL}/ingestion/stream",
            json={"run_label": label, "window_seq": w, "events": events},
            timeout=30,
        )
        resp.raise_for_status()
        res = resp.json()

        total_ingested += res["events_ingested"]
        total_dropped += res["dropped_records"]
        print(
            f"[API STREAM W{w:02d}] ingested={res['events_ingested']} dropped={res['dropped_records']} "
            f"throughput={res['throughput_eps']} ev/s avg_lat={res['avg_latency_sec']}s p95_lat={res['p95_latency_sec']}s"
        )

    print(f"[STREAM DONE] run={label} total_ingested={total_ingested} total_dropped={total_dropped}")


if __name__ == "__main__":
    run_stream_simulation()
