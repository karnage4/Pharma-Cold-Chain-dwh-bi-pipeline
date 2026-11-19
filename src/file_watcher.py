import hashlib
import os
import time
from datetime import datetime, timezone
import requests
from proj_config import INCOMING_DIR, API_URL, resolve_domain

def is_file_stable(path: str, wait_sec: float = 1.5) -> bool:
    try:
        s1 = os.stat(path)
        time.sleep(wait_sec)
        s2 = os.stat(path)
        return s1.st_size > 0 and s1.st_size == s2.st_size and s1.st_mtime == s2.st_mtime
    except FileNotFoundError:
        return False

def compute_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def scan_once():
    os.makedirs(INCOMING_DIR, exist_ok=True)
    for fname in sorted(os.listdir(INCOMING_DIR)):
        fpath = os.path.join(INCOMING_DIR, fname)
        if not os.path.isfile(fpath) or not fname.lower().endswith((".csv", ".xlsx")):
            continue
        source_name = resolve_domain(fname)
        if not source_name:
            print(f"[SKIP] Unknown domain for file: {fname}")
            continue
        if not is_file_stable(fpath):
            continue

        payload = {
            "source_name": source_name,
            "file_path": os.path.abspath(fpath),
            "sha256": compute_sha256(fpath),
            "size_bytes": os.path.getsize(fpath),
            "detected_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        try:
            resp = requests.post(f"{API_URL}/ingestion/batches", json=payload, timeout=10)
            print(f"[API {resp.status_code}] {fname} -> {resp.json()}")
        except Exception as e:
            print(f"[ERROR] Failed registering {fname}: {e}")

if __name__ == "__main__":
    print(f"Watching {INCOMING_DIR} -> {API_URL}/ingestion/batches")
    while True:
        scan_once()
        time.sleep(3)