import os
import shutil
import time
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import text
from proj_config import BASE
from proj_db import engine, init_db, transition_batch

PROCESSED_ROOT = os.path.join(BASE, "data", "processed")
FAILED_ROOT = os.path.join(BASE, "data", "failed")


def _archive_file(file_path: str, target_root: str, source_name: str):
    if not os.path.exists(file_path):
        return
    dest_dir = os.path.join(target_root, source_name)
    os.makedirs(dest_dir, exist_ok=True)
    shutil.move(file_path, os.path.join(dest_dir, os.path.basename(file_path)))


def load_registered_batches():
    """
    Atomically loads all 'registered' batches into PostgreSQL raw.<source_name>,
    archives loaded files under data/processed/<source_name>/, quarantines failed
    files under data/failed/<source_name>/, logs storage metrics, and raises on
    any failed batch so Airflow accurately propagates task failure.
    """
    init_db()
    with engine.begin() as c:
        batches = c.execute(
            text(
                "SELECT batch_id, source_name, file_path, sheet_name "
                "FROM ops.batch_run WHERE status = 'registered' ORDER BY batch_id"
            )
        ).fetchall()

    failed_batches: list[str] = []

    for b in batches:
        start = time.time()
        transition_batch(b.batch_id, "loading", "Atomic file load started", started_at_utc=datetime.now(timezone.utc))
        total_rows = 0
        try:
            raw_table = f"raw_{b.source_name}"
            if not os.path.isfile(b.file_path):
                raise FileNotFoundError(f"Registered file missing on disk: {b.file_path}")

            # Atomic per-batch transaction: either all chunks commit or entire file rolls back
            with engine.begin() as conn:
                if b.file_path.lower().endswith(".xlsx"):
                    sheet = b.sheet_name if b.sheet_name else 0
                    df = pd.read_excel(b.file_path, sheet_name=sheet, dtype=str)
                    if df.empty:
                        raise ValueError("Excel sheet is empty (0 rows)")
                    df["_batch_id"] = str(b.batch_id)
                    df["_source_file"] = os.path.basename(b.file_path)
                    df["_loaded_at_utc"] = datetime.now(timezone.utc).isoformat()
                    df.to_sql(raw_table, conn, schema="raw", if_exists="append", index=False)
                    total_rows = len(df)
                else:
                    for chunk in pd.read_csv(b.file_path, dtype=str, chunksize=25000):
                        chunk["_batch_id"] = str(b.batch_id)
                        chunk["_source_file"] = os.path.basename(b.file_path)
                        chunk["_loaded_at_utc"] = datetime.now(timezone.utc).isoformat()
                        chunk.to_sql(raw_table, conn, schema="raw", if_exists="append", index=False)
                        total_rows += len(chunk)
                    if total_rows == 0:
                        raise ValueError("CSV file is empty (0 rows)")

            dur = round(time.time() - start, 3)
            transition_batch(
                b.batch_id,
                "loaded",
                f"Atomically loaded {total_rows} rows in {dur}s",
                ended_at_utc=datetime.now(timezone.utc),
                input_rows=total_rows,
                accepted_rows=total_rows,
                rejected_rows=0,
            )
            _archive_file(b.file_path, PROCESSED_ROOT, b.source_name)
            print(f"[LOADED] batch={b.batch_id} source={b.source_name} rows={total_rows} time={dur}s")
        except Exception as e:
            err_text = str(e)[:500]
            transition_batch(
                b.batch_id,
                "failed",
                "Load failed (rolled back atomically)",
                ended_at_utc=datetime.now(timezone.utc),
                error_msg=err_text,
            )
            _archive_file(b.file_path, FAILED_ROOT, b.source_name)
            failed_batches.append(f"batch={b.batch_id} ({b.source_name}): {err_text}")
            print(f"[FAILED] batch={b.batch_id}: {err_text}")

    with engine.begin() as c:
        tables = c.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'raw'")).fetchall()
        for (t,) in tables:
            n = c.execute(text(f"SELECT count(*) FROM raw.{t}")).scalar()
            mb = c.execute(text(f"SELECT pg_total_relation_size('raw.{t}') / 1048576.0")).scalar()
            c.execute(text("INSERT INTO ops.storage_log(table_name, row_count, size_mb) VALUES (:t, :n, :m)"), {"t": t, "n": n, "m": mb})

    if failed_batches:
        raise RuntimeError(f"{len(failed_batches)} batch(es) failed during raw load: " + "; ".join(failed_batches))


if __name__ == "__main__":
    load_registered_batches()
