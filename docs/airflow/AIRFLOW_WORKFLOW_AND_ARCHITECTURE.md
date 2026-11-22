# Apache Airflow — Workflow & Architecture Guide

This folder documents the Apache Airflow orchestration layer powering **Phase 1: Sales & Demand Intelligence (SDI) Data Warehouse**, along with UI screenshots (`screenshots/`).

---

## 1. Architecture Overview

| Component | Configuration |
|---|---|
| **Image & Version** | `apache/airflow:2.9.3` (`docker-compose.yml` service `airflow`) |
| **Execution Mode** | `command: standalone` (bundles Webserver, Scheduler, Triggerer, and SQLite metadata DB for portable single-command reproduction) |
| **Web UI** | `http://localhost:8080` (`admin` / password in `/opt/airflow/standalone_admin_password.txt`) |
| **DAG File** | `dags/phase1_sdi_dag.py` (`dag_id="phase1_sdi_pipeline"`) |
| **Schedule** | `schedule="0 */6 * * *"` (every 6 hours — continuous 24/7 automation), `catchup=False` |
| **Retry Policy** | `retries=1`, `retry_delay=timedelta(seconds=20)` |
| **Mounted Volumes** | `./dags`, `./src` (`PYTHONPATH=/opt/airflow/src`), `./sql`, `./tests:ro`, `./Pharma.Supply.Chain.Dataset:ro`, `./incoming`, `./oversampled`, `./data`, `./warehouse` |

### Key Design Principles
1. **Lazy Module Imports**: Each `PythonOperator` imports its Python module inside its callable function so the Airflow Scheduler parses the DAG in milliseconds without loading Pandas/DuckDB on every heartbeat (`airflow dags list-import-errors` = **0 errors**).
2. **Strict Source Isolation**: The original 7 supplied datasets (`Pharma.Supply.Chain.Dataset/`) are mounted **read-only (`:ro`)**, physically preventing any DAG task from altering or deleting baseline source files.
3. **Failure Propagation & Idempotency**: Every task is safe to retry — `init_postgres_schemas` uses `IF NOT EXISTS`, `watch_and_register_api` uses atomic `ON CONFLICT (source_name, sha256) DO NOTHING`, `chunk_load_to_postgres` wraps each file in a single atomic transaction and raises `RuntimeError` on failure, and `transform_star_schema` loads facts incrementally via `WHERE NOT EXISTS`.
4. **Sequential Execution Fit**: Because DuckDB allows a single active writer at a time, sequential task orchestration in Airflow standalone guarantees conflict-free warehouse writes and deterministic telemetry logging.

---

## 2. End-to-End 8-Task DAG Workflow

```text
init_postgres_schemas
        │
        ▼
oversample_batch_data       ──► Generates coherent 7-domain refresh CSVs (oversampled/ + incoming/)
        │
        ▼
watch_and_register_api      ──► Scans incoming/, hashes SHA-256, calls FastAPI POST /ingestion/batches
        │
        ▼
chunk_load_to_postgres      ──► Atomic 25k-chunk load into Postgres raw.* + archives to data/processed/<domain>/
        │
        ▼
stream_iot_events           ──► Streams live IoT micro-batches via FastAPI POST /ingestion/stream (try/except guard)
        │
        ▼
transform_star_schema       ──► Filters to 01/05/06 ONLY, runs 12 validation gates, SCD 0/1/2 → warehouse/sdi.duckdb
        │
        ▼
optimize_and_query          ──► Builds 4 summary tables, 12 OLAP indexes, 42 Parquet partitions & benchmarks 5 SQL queries
        │
        ▼
collect_storage_metrics     ──► Applies typed staging.* views & logs Postgres/DuckDB/Parquet sizes (os.path.getsize)
```

### Detailed Task Breakdown

| # | Task ID | Python Module | Inputs | Outputs / Side Effects |
|---|---|---|---|---|
| 1 | `init_postgres_schemas` | `src/proj_db.py` | PostgreSQL connection | Ensures `raw`, `staging`, `ops` schemas & all 7 operational audit tables exist. |
| 2 | `oversample_batch_data` | `src/generator.py` | `Pharma.Supply.Chain.Dataset/:ro` | Synthesizes all 7 domains (`refresh_01`, `refresh_02`, or scheduled `2026-03`+), writes to `oversampled/` + `oversampled/generation_log.csv` + `incoming/`. |
| 3 | `watch_and_register_api` | `src/file_watcher.py` | `incoming/*.csv`, `.xlsx` | Verifies file stability, computes SHA-256 & size, calls `POST http://ingestion-api:8000/ingestion/batches`. |
| 4 | `chunk_load_to_postgres` | `src/raw_loader.py` | `ops.batch_run` (`registered`) | Atomically loads chunks into `raw.raw_<domain>`, logs duration/rows to `ops.batch_run`, archives to `data/processed/<domain>/` (or `data/failed/` + raises). |
| 5 | `stream_iot_events` | `src/stream_ingest.py` | `07_iot_streaming_data.csv` | Sends live micro-batch windows to `POST /ingestion/stream`; logs throughput, latency & malformed drops to `ops.stream_metrics` & `ops.rejected_rows`. |
| 6 | `transform_star_schema` | `src/transform.py` | `raw_master`, `raw_pharmacy_sales`, `raw_hospital_demand` | Recovers exact 14-digit `GTIN14`, runs 12 validation gates (`ops.validation_log`), enforces true SCD Type 0/1/2, incrementally loads 7 dims + 2 facts into `warehouse/sdi.duckdb`. |
| 7 | `optimize_and_query` | `src/query_layer.py` | `warehouse/sdi.duckdb` | Materializes 4 summary tables, creates 12 OLAP indexes, exports 42 Hive-partitioned Parquet files, benchmarks 5 Excel queries (`raw` vs `optimized`) into `ops.query_log`. |
| 8 | `collect_storage_metrics` | `src/storage_metrics.py` | Postgres + DuckDB + Parquet | Applies `sql/01_typed_staging.sql` (`staging.*` views) and logs 20 storage objects (including `os.path.getsize()` MB & 38-month date coverage) to `ops.storage_log`. |

---

## 3. Operating & Verifying Airflow

```powershell
# Start stack (or resume without wiping run history)
docker compose start

# Retrieve Airflow admin password
docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt

# Verify zero DAG import errors and list all 8 tasks
docker compose exec airflow airflow dags list-import-errors
docker compose exec airflow airflow tasks list phase1_sdi_pipeline
```

---

## 4. Airflow UI Screenshots

### Full 8-Task `phase1_sdi_pipeline` Graph View & 6/6 All-Green Run History
![Airflow 8-Task Graph View](screenshots/03_airflow_8task_graph_view.png)

### Full 8-Task `phase1_sdi_pipeline` Grid & Summary Details View
![Airflow 8-Task Grid View](screenshots/02_airflow_8task_grid_view.png)

### Earlier 6-Task Baseline Grid View (All-Green Verification)
![Airflow Grid View Green](screenshots/01_airflow_grid_view_green.png)
