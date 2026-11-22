# Grafana — Data Engineering Observability Architecture & Dashboard Guide

This folder documents the Grafana observability layer monitoring all four required Data Engineering pillars for **Phase 1: Sales & Demand Intelligence (SDI)**, along with live dashboard screenshots (`screenshots/`).

---

## 1. Architecture Overview

| Component | Configuration |
|---|---|
| **Image & Version** | `grafana/grafana:10.4.2` (`docker-compose.yml` service `grafana`) |
| **Web UI** | `http://localhost:3000` |
| **Persistent Storage** | Named Docker volume `grafanadata:/var/lib/grafana` (preserves datasources, login, and imported dashboards across restarts) |
| **Data Source** | PostgreSQL (`host: postgres:5432`, `db: pharma_dwh`, `user: pharma`, `TLS/SSL: disable`) |
| **Versioned Export** | `dashboards/de_observability_dashboard.json` (20 live SQL panels organized into 4 rows) |
| **Auto-Refresh** | `30s` polling interval so dashboards update automatically during live Airflow DAG refreshes |

### Telemetry Data Flow
```text
Airflow Tasks & FastAPI (:8000)
   ├── src/raw_loader.py       ──► ops.batch_run, ops.batch_state_history
   ├── src/ingestion_api.py    ──► ops.stream_metrics, ops.rejected_rows
   ├── src/storage_metrics.py  ──► ops.storage_log (Postgres + DuckDB + Parquet os.path.getsize)
   ├── src/transform.py        ──► ops.validation_log (Master / Sales / Hospital gates)
   └── src/query_layer.py      ──► ops.query_log (Raw vs. Optimized exec_ms & error_rate)
                                         │
                                         ▼ (SQL over Docker internal network postgres:5432)
                          Grafana 10.4.2 (:3000) — 4 Rows / 20 Live Panels
```

---

## 2. Dashboard Breakdown (All 4 Required DE Pillars — 20/20 Live Panels)

### Row 1: Batch Data Ingestion Layer (Weightage: 2%)
Reads from `ops.batch_run` (`ended_at_utc - started_at_utc`, `accepted_rows`, `status`):
- **Stat Panels**:
  - **Batch Success Rate (%)**: `100.0 * count(*) FILTER (WHERE status = 'loaded') / count(*)` → **100.00%**
  - **Total Batches Loaded**: Cumulative completed batch count across all 7 domains.
  - **Total Rows Processed (Batch)**: `sum(accepted_rows)` across loaded batches.
  - **Avg Batch Load Duration (sec)**: Mean file-to-Postgres load latency.
- **Recommended Chart — Horizontal Bar Chart (`Batch Load Duration per Source Domain`)**: Plots average load seconds per domain sorted descending, immediately highlighting `pharmacy_sales` (`63.49s` avg; `188.50s` baseline max) as the primary bottleneck compared to `hospital_demand` (`3.01s`) and `manufacturing` (`0.02s`).
- **Table (`Recent Batch Loads`)**: Live audit trail of the 15 most recent batches with row counts, duration, status, and UTC timestamps.

### Row 2: Streaming Data Ingestion Layer — IoT Telemetry (Weightage: 2%)
Reads from `ops.stream_metrics` and `ops.rejected_rows` (populated via `POST /ingestion/stream`):
- **Stat Panels**:
  - **Avg Stream Throughput (Events/Sec)**: `events_ingested / duration_sec` → **~990.6 events/sec**
  - **Avg End-to-End Latency (Seconds)**: `Timestamp_db_insert - Timestamp_source_row_creation` → **~0.296 sec**
  - **Malformed / Dropped Record Count**: Counter incremented inside `try/except` schema validation (`Missing SensorReadingID`, corrupt `TemperatureC`, out-of-range humidity) → **34 dropped records caught & quarantined**.
- **Recommended Chart — XY Line Chart (`Stream Throughput Over Simulation Run`)**: Tracks events/sec across consecutive micro-batch windows to verify stream stability.
- **XY Line Chart (`End-to-End Latency — Avg vs. P95`)**: Monitors tail latency stability across windows.

### Row 3: Storage & Staging Layer (Weightage: 2%)
Reads from `ops.storage_log` (populated by `src/storage_metrics.py`):
- **Stat Panels**:
  - **Total Staging + DWH Rows**: Cumulative rows across all 7 Postgres `raw.*` tables and all 9 DuckDB dim/fact tables (**1.12M+ rows**).
  - **Total Storage Footprint (MB)**: Combined physical storage across Postgres (`pg_total_relation_size`), DuckDB (`os.path.getsize('warehouse/sdi.duckdb')` = `48.76 MB`), and Hive-partitioned Parquet (`os.path.getsize()` = `11.23 MB`) → **405+ MB**.
  - **Date Coverage Span**: Validates full `2023–2025` historical baseline plus `2026` refresh periods (`2023-01-30 to 2026-02-28`, **38+ Months**).
- **Recommended Chart — Donut Chart (`Storage Breakdown % MB by 7 Source Domains`)**: Shows the exact storage contribution of every source domain (`raw_pharmacy_sales` ~92.8% of raw RDBMS footprint).
- **Table (`Storage Inventory`)**: Lists every tracked object across `postgres_raw`, `duckdb_dwh`, `duckdb_file`, and `parquet_lake` with row counts, MB, and date spans.

### Row 4: Analytical Query Layer & Optimization (Weightage: 2%)
Reads from `ops.query_log` (populated by `src/query_layer.py` using a `time.time()` wrapper):
- **Stat Panels**:
  - **Daily Active Query Count**: Cumulative analytical queries executed (**132+ runs**).
  - **Query Error Rate (%)**: `100.0 * count(*) FILTER (WHERE status = 'ERROR') / count(*)` → **0.00%**.
  - **Avg Optimized Execution Time (ms)**: Mean latency on pre-aggregated summary tables → **3.14 ms**.
- **Recommended Chart — Column Bar Chart (`Raw Star Schema vs. Optimized Summary Tables`)**: Side-by-side comparison across all 5 Excel-aligned queries proving sub-5ms response times (**9.4× speedup on Q1**, **7.0× speedup on Cross-Fact Q3**).

---

## 3. Importing / Reproducing the Dashboard

1. Open **`http://localhost:3000`** and log in.
2. Add PostgreSQL datasource (`postgres:5432`, DB `pharma_dwh`, user `pharma`, password `pharma_pass`, TLS `disable`).
3. Go to **Dashboards → New → Import**, upload `dashboards/de_observability_dashboard.json`, select your PostgreSQL datasource, and click **Import**.

---

## 4. Grafana Dashboard Screenshots

### Row 1 (Batch Data Ingestion) & Row 2 (Streaming Data Ingestion)
![Grafana Batch and Streaming Ingestion](screenshots/01_grafana_batch_and_streaming.jpg)

### Row 3 (Storage & Staging Layer) & Row 4 (Analytical Query Stats)
![Grafana Storage and Staging](screenshots/02_grafana_storage_and_query_stats.png)

### Row 4 (Raw Star Schema vs. Optimized Summary Tables Column Chart)
![Grafana Query Optimization](screenshots/03_grafana_query_optimization_bars.png)
