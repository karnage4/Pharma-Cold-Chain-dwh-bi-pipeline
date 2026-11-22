import os
import shutil
import time
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import text
from proj_config import BASE
from proj_db import engine, init_db, transition_batch

PROCESSED_DIR = os.path.join(BASE, "data", "processed")

def load_registered_batches():
    init_db()
    with engine.begin() as c:
        batches = c.execute(
            text("SELECT batch_id, source_name, file_path FROM ops.batch_run WHERE status = 'registered' ORDER BY batch_id")
        ).fetchall()

    for b in batches:
        start = time.time()
        transition_batch(b.batch_id, "loading", "File load started", started_at_utc=datetime.now(timezone.utc))
        total_rows = 0
        try:
            raw_table = f"raw_{b.source_name}"
            if b.file_path.lower().endswith(".xlsx"):
                df = pd.read_excel(b.file_path, dtype=str)
                df["_batch_id"] = str(b.batch_id)
                df["_source_file"] = os.path.basename(b.file_path)
                df["_loaded_at_utc"] = datetime.now(timezone.utc).isoformat()
                df.to_sql(raw_table, engine, schema="raw", if_exists="append", index=False)
                total_rows = len(df)
            else:
                for chunk in pd.read_csv(b.file_path, dtype=str, chunksize=25000):
                    chunk["_batch_id"] = str(b.batch_id)
                    chunk["_source_file"] = os.path.basename(b.file_path)
                    chunk["_loaded_at_utc"] = datetime.now(timezone.utc).isoformat()
                    chunk.to_sql(raw_table, engine, schema="raw", if_exists="append", index=False)
                    total_rows += len(chunk)

            dur = round(time.time() - start, 3)
            transition_batch(
                b.batch_id,
                "loaded",
                f"Loaded {total_rows} rows in {dur}s",
                ended_at_utc=datetime.now(timezone.utc),
                input_rows=total_rows,
                accepted_rows=total_rows,
                rejected_rows=0,
            )
            os.makedirs(PROCESSED_DIR, exist_ok=True)
            shutil.move(b.file_path, os.path.join(PROCESSED_DIR, os.path.basename(b.file_path)))
            print(f"[LOADED] batch={b.batch_id} source={b.source_name} rows={total_rows} time={dur}s")
        except Exception as e:
            transition_batch(
                b.batch_id,
                "failed",
                "Load failed",
                ended_at_utc=datetime.now(timezone.utc),
                error_msg=str(e)[:500],
            )
            print(f"[FAILED] batch={b.batch_id}: {e}")

    with engine.begin() as c:
        tables = c.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'raw'")).fetchall()
        for (t,) in tables:
            n = c.execute(text(f"SELECT count(*) FROM raw.{t}")).scalar()
            mb = c.execute(text(f"SELECT pg_total_relation_size('raw.{t}') / 1048576.0")).scalar()
            c.execute(text("INSERT INTO ops.storage_log(table_name, row_count, size_mb) VALUES (:t, :n, :m)"), {"t": t, "n": n, "m": mb})