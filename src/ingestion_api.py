import hashlib
import math
import os
import time
from datetime import datetime, timezone
from typing import Any, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from proj_config import INCOMING_DIR, APPROVED_DOMAINS
from proj_db import engine, init_db

app = FastAPI(title="Pharma Cold Chain Ingestion API")


class BatchRegisterRequest(BaseModel):
    source_name: str
    file_path: str
    sha256: str
    size_bytes: int
    detected_at_utc: datetime
    sheet_name: Optional[str] = None


class StreamWindowRequest(BaseModel):
    run_label: str
    window_seq: int
    events: list[dict[str, Any]]


def _file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_iot_event(rec: dict[str, Any]) -> tuple[bool, str | None]:
    """Validate an incoming IoT telemetry event inside a try/except schema guard."""
    try:
        sid = str(rec.get("SensorReadingID", "")).strip()
        if not sid or sid.lower() in ("nan", "none"):
            return False, "Missing SensorReadingID"
        temp = float(rec.get("TemperatureC", "nan"))
        if math.isnan(temp) or temp < -80.0 or temp > 60.0:
            return False, f"Out-of-range TemperatureC: {rec.get('TemperatureC')}"
        hum = float(rec.get("RelativeHumidityPct", "nan"))
        if math.isnan(hum) or hum < 0.0 or hum > 100.0:
            return False, f"Out-of-range RelativeHumidityPct: {rec.get('RelativeHumidityPct')}"
        return True, None
    except Exception as exc:
        return False, f"Schema parse error: {exc}"


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok", "service": "pharma-ingestion-api"}


@app.post("/ingestion/batches")
def register_batch(req: BatchRegisterRequest):
    if req.source_name not in APPROVED_DOMAINS.values():
        raise HTTPException(status_code=400, detail=f"Unapproved source_name: {req.source_name}")

    # Prevent path traversal while supporting cross-container mount paths
    if ".." in req.file_path or not req.file_path.replace("\\", "/").endswith(f"/incoming/{os.path.basename(req.file_path)}"):
        raise HTTPException(status_code=403, detail="Rejected: file_path outside configured incoming root")

    incoming_root = os.path.realpath(INCOMING_DIR)
    local_path = os.path.realpath(os.path.join(incoming_root, os.path.basename(req.file_path)))
    if not local_path.startswith(incoming_root + os.sep) or not os.path.isfile(local_path):
        raise HTTPException(status_code=403, detail="Rejected: file_path outside configured incoming root")

    # Server-side verification of actual file size & SHA-256 checksum
    actual_size = os.path.getsize(local_path)
    if actual_size != req.size_bytes:
        raise HTTPException(
            status_code=422,
            detail=f"File size mismatch: reported={req.size_bytes}, actual={actual_size}",
        )
    actual_sha = _file_sha256(local_path)
    if actual_sha.lower() != req.sha256.lower():
        raise HTTPException(
            status_code=422,
            detail="SHA-256 checksum mismatch between request metadata and file on disk",
        )

    # Atomic conflict-safe registration (eliminates select-then-insert race condition)
    with engine.begin() as c:
        inserted = c.execute(
            text("""
                INSERT INTO ops.batch_run(source_name, file_path, sheet_name, sha256, size_bytes, detected_at_utc, status)
                VALUES (:source_name, :file_path, :sheet_name, :sha256, :size_bytes, :detected_at_utc, 'registered')
                ON CONFLICT (source_name, sha256) DO NOTHING
                RETURNING batch_id, status, source_name
            """),
            req.model_dump(),
        ).fetchone()

        if inserted:
            c.execute(
                text("INSERT INTO ops.batch_state_history(batch_id, status, note) VALUES (:b, 'registered', 'Registered via API (checksum verified)')"),
                {"b": inserted.batch_id},
            )
            return {
                "batch_id": inserted.batch_id,
                "status": inserted.status,
                "source_name": inserted.source_name,
                "duplicate": False,
            }

        existing = c.execute(
            text("SELECT batch_id, status, source_name FROM ops.batch_run WHERE source_name = :s AND sha256 = :h"),
            {"s": req.source_name, "h": req.sha256},
        ).fetchone()
        return {
            "batch_id": existing.batch_id,
            "status": existing.status,
            "source_name": existing.source_name,
            "duplicate": True,
        }


@app.post("/ingestion/stream")
def ingest_stream_window(req: StreamWindowRequest):
    """Ingest a real-time IoT telemetry micro-batch via API with try/except schema guard."""
    win_start = time.time()
    valid_rows: list[dict[str, Any]] = []
    created_epochs: list[float] = []
    rejected: list[tuple[int, str, str]] = []

    for idx, raw_event in enumerate(req.events, start=1):
        rec = dict(raw_event)
        created_ep = float(rec.pop("_event_created_epoch", win_start))
        ok, reason = _validate_iot_event(rec)
        if ok:
            created_epochs.append(created_ep)
            valid_rows.append(rec)
        else:
            rejected.append((idx, reason or "Invalid event", str(rec)[:400]))

    commit_iso = datetime.now(timezone.utc).isoformat()
    with engine.begin() as c:
        if valid_rows:
            table_cols = [
                r[0]
                for r in c.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = 'raw' AND table_name = 'raw_iot_streaming' "
                        "ORDER BY ordinal_position"
                    )
                ).fetchall()
            ]
            if table_cols:
                cols_sql = ", ".join(f'"{col}"' for col in table_cols)
                params_sql = ", ".join(f":c_{i}" for i in range(len(table_cols)))
                insert_stmt = text(f"INSERT INTO raw.raw_iot_streaming ({cols_sql}) VALUES ({params_sql})")
                batch_params = []
                for row in valid_rows:
                    row["IngestionTimestampUTC"] = commit_iso
                    row["_batch_id"] = f"stream:{req.run_label}:w{req.window_seq:02d}"
                    row["_source_file"] = f"api_stream_{req.run_label}"
                    row["_loaded_at_utc"] = commit_iso
                    batch_params.append({f"c_{i}": (None if row.get(col) is None else str(row.get(col))) for i, col in enumerate(table_cols)})
                c.execute(insert_stmt, batch_params)

        for row_num, reason, payload in rejected:
            c.execute(
                text(
                    "INSERT INTO ops.rejected_rows(source_name, row_number, reason, raw_payload) "
                    "VALUES ('iot_streaming', :rn, :rs, :pl)"
                ),
                {"rn": row_num, "rs": reason, "pl": payload},
            )

        db_commit_ep = time.time()
        latencies = sorted(max(0.001, db_commit_ep - ep) for ep in created_epochs) if created_epochs else [0.0]
        avg_lat = round(sum(latencies) / len(latencies), 4)
        p95_idx = min(len(latencies) - 1, int(0.95 * (len(latencies) - 1)))
        p95_lat = round(latencies[p95_idx], 4)
        dur = max(0.01, round(db_commit_ep - win_start, 4))
        eps = round(len(valid_rows) / dur, 2)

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
                "rl": req.run_label,
                "ws": req.window_seq,
                "ev": len(valid_rows),
                "dr": len(rejected),
                "du": dur,
                "ep": eps,
                "al": avg_lat,
                "pl": p95_lat,
            },
        )

    return {
        "run_label": req.run_label,
        "window_seq": req.window_seq,
        "events_ingested": len(valid_rows),
        "dropped_records": len(rejected),
        "duration_sec": dur,
        "throughput_eps": eps,
        "avg_latency_sec": avg_lat,
        "p95_latency_sec": p95_lat,
    }
