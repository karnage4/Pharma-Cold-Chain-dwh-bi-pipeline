"""
Bootstrap immutable Phase 3 baseline (`07_iot_streaming_data.csv`, 293,425 rows, 2023-2025)
into PostgreSQL `raw.raw_iot_streaming` via high-speed COPY and run `eet_transform.run()`.
"""
import io
import os
import sys
import time
import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj_config import SOURCE_DIR
from proj_db import engine, init_db


def load_iot_baseline():
    init_db()
    t0 = time.time()
    csv_path = os.path.join(SOURCE_DIR, "07_iot_streaming_data.csv")
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE raw.raw_iot_streaming"))
        conn.execute(text("TRUNCATE TABLE ops.eet_refresh_log RESTART IDENTITY"))

    raw_conn = engine.raw_connection()
    try:
        cur = raw_conn.cursor()
        total = 0
        now_ts = pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        for chunk in pd.read_csv(csv_path, dtype=str, chunksize=50000, keep_default_na=False):
            chunk["_batch_id"] = "0"
            chunk["_source_file"] = "07_iot_streaming_data.csv"
            chunk["_loaded_at_utc"] = now_ts
            cols = ", ".join(f'"{c}"' for c in chunk.columns)
            buf = io.StringIO()
            chunk.to_csv(buf, index=False, header=False)
            buf.seek(0)
            cur.copy_expert(f"COPY raw.raw_iot_streaming ({cols}) FROM STDIN WITH (FORMAT CSV)", buf)
            total += len(chunk)
        raw_conn.commit()
        print(f"[EET BASELINE LOADED] raw.raw_iot_streaming = {total:,} rows in {time.time() - t0:.2f}s")
    finally:
        raw_conn.close()


if __name__ == "__main__":
    load_iot_baseline()
    import eet_transform
    eet_transform.run()
