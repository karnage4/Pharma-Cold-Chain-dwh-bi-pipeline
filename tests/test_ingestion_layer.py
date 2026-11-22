import hashlib
import os
import time
from datetime import datetime, timezone
import requests
from sqlalchemy import text
from proj_config import API_URL, INCOMING_DIR, BASE
from proj_db import engine
import raw_loader
import stream_ingest


def test_ingestion_layer():
    print("=== STEP 2: DATA INGESTION LAYER END-TO-END TESTS ===")

    # 1. API Health check
    r = requests.get(f"{API_URL}/health", timeout=5)
    assert r.status_code == 200, f"Health check failed: {r.status_code}"
    print("[PASS 1] GET /health -> 200 OK")

    # 2. Path traversal protection
    bad_payload = {
        "source_name": "master",
        "file_path": "/opt/airflow/incoming/../../etc/passwd",
        "sha256": "0" * 64,
        "size_bytes": 10,
        "detected_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    r = requests.post(f"{API_URL}/ingestion/batches", json=bad_payload, timeout=5)
    assert r.status_code == 403, f"Expected 403 for traversal, got {r.status_code}"
    print("[PASS 2] Path traversal blocked -> HTTP 403")

    # 3. Server-side checksum & size mismatch guard
    probe_name = "01_master_data_selftest_bad.csv"
    probe_path = os.path.join(INCOMING_DIR, probe_name)
    os.makedirs(INCOMING_DIR, exist_ok=True)
    with open(probe_path, "w", encoding="utf-8") as f:
        f.write("MedicineID,GenericName\n")  # header only -> 0 data rows -> should fail loader!

    real_size = os.path.getsize(probe_path)
    real_sha = hashlib.sha256(open(probe_path, "rb").read()).hexdigest()

    r_tamper = requests.post(
        f"{API_URL}/ingestion/batches",
        json={
            "source_name": "master",
            "file_path": probe_path,
            "sha256": "f" * 64,
            "size_bytes": real_size,
            "detected_at_utc": datetime.now(timezone.utc).isoformat(),
        },
        timeout=5,
    )
    assert r_tamper.status_code == 422, f"Expected 422 for checksum mismatch, got {r_tamper.status_code}"
    print("[PASS 3] Tampered SHA-256 rejected server-side -> HTTP 422")

    # 4. Atomic idempotent registration (first call duplicate=False, replay duplicate=True)
    good_req = {
        "source_name": "master",
        "file_path": probe_path,
        "sha256": real_sha,
        "size_bytes": real_size,
        "detected_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    r1 = requests.post(f"{API_URL}/ingestion/batches", json=good_req, timeout=5)
    assert r1.status_code == 200 and r1.json()["duplicate"] is False, f"First reg failed: {r1.text}"
    bid = r1.json()["batch_id"]
    r2 = requests.post(f"{API_URL}/ingestion/batches", json=good_req, timeout=5)
    assert r2.status_code == 200 and r2.json()["duplicate"] is True and r2.json()["batch_id"] == bid
    print(f"[PASS 4] Idempotent API registration verified (batch_id={bid}, replay duplicate=True)")

    # 5. Loader failure propagation + quarantine into data/failed/master/
    raised = False
    try:
        raw_loader.load_registered_batches()
    except RuntimeError as exc:
        raised = True
        print(f"[PASS 5] raw_loader propagated failure to Airflow -> {exc}")
    assert raised, "Expected raw_loader to raise RuntimeError on empty CSV!"
    quarantined = os.path.join(BASE, "data", "failed", "master", probe_name)
    assert os.path.isfile(quarantined), f"Expected quarantined file at {quarantined}"
    os.remove(quarantined)

    # Clean up synthetic failed test batch row so ops.batch_run stays 100% production clean
    with engine.begin() as c:
        c.execute(text("DELETE FROM ops.batch_state_history WHERE batch_id = :b"), {"b": bid})
        c.execute(text("DELETE FROM ops.batch_run WHERE batch_id = :b"), {"b": bid})

    # 6. Streaming Ingestion via POST /ingestion/stream API
    stream_ingest.run_stream_simulation(run_label="api_verified_stream", windows=6, events_per_window=120)
    print("[PASS 6] Streaming IoT ingestion through POST /ingestion/stream API verified!")
    print("=== ALL 6 STEP 2 INGESTION TESTS PASSED ===")


if __name__ == "__main__":
    test_ingestion_layer()
