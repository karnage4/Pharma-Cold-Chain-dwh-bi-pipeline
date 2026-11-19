import os
from datetime import datetime
from typing import Optional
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

@app.on_event("startup")
def startup():
    init_db()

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

    with engine.begin() as c:
        existing = c.execute(
            text("SELECT batch_id, status, source_name FROM ops.batch_run WHERE source_name = :s AND sha256 = :h"),
            {"s": req.source_name, "h": req.sha256},
        ).fetchone()

        if existing:
            return {
                "batch_id": existing.batch_id,
                "status": existing.status,
                "source_name": existing.source_name,
                "duplicate": True,
            }

        row = c.execute(
            text("""
                INSERT INTO ops.batch_run(source_name, file_path, sheet_name, sha256, size_bytes, detected_at_utc, status)
                VALUES (:source_name, :file_path, :sheet_name, :sha256, :size_bytes, :detected_at_utc, 'registered')
                RETURNING batch_id, status, source_name
            """),
            req.model_dump(),
        ).fetchone()

        c.execute(
            text("INSERT INTO ops.batch_state_history(batch_id, status, note) VALUES (:b, 'registered', 'Registered via API')"),
            {"b": row.batch_id},
        )

        return {
            "batch_id": row.batch_id,
            "status": row.status,
            "source_name": row.source_name,
            "duplicate": False,
        }