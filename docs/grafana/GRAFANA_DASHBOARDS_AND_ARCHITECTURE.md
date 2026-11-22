# Grafana — Data Engineering Observability Architecture & Dashboard Guide

This folder documents the Grafana observability layer monitoring all four required Data Engineering pillars for **Phase 1: Sales & Demand Intelligence (SDI)**, along with live dashboard screenshots (`screenshots/`).

> **Scope Note**: These Grafana dashboards strictly monitor **Data Engineering pipeline health** (Batch, Streaming, Storage, Query). Business BI dashboards belong to Phase 1 Milestone 2 (`milestones/phase1-m2-bi/`).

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

## 2. Dashboard Breakdown & Live Screenshots (All 4 Required DE Pillars — 20/20 Live Panels)

### Row 1: Batch Data Ingestion Layer (Weightage: 2%)
Reads from `ops.batch_run` (`ended_at_utc - started_at_utc`, `accepted_rows`, `status`):
- **KPIs**: **100%** Batch Success Rate • **38** Batches Loaded • **616,474** Rows Processed • **5.45 s** Avg Batch Load Duration
- **Horizontal Bar Chart (`Batch Load Duration per Source Domain`)**: Identifies `pharmacy_sales` (`32.3 s` avg) as the primary batch load bottleneck compared to `hospital_demand` (`1.55 s`) and `manufacturer_delivery` (`30 ms`).
- **Table (`Recent Batch Loads`)**: Live audit log of recent batches with exact rows, duration, status, and UTC timestamps.

![Grafana Row 1 — Batch Data Ingestion](screenshots/01_grafana_row1_batch_ingestion.png)

---

### Row 2: Streaming Data Ingestion Layer — IoT Telemetry (Weightage: 2%)
Reads from `ops.stream_metrics` and `ops.rejected_rows` (populated via FastAPI `POST /ingestion/stream`):
- **KPIs**: **2.88K ops/s** Avg Stream Throughput • **280 ms** Avg End-to-End Latency • **110** Malformed / Dropped Records caught inside `try/except` schema & range guards and quarantined in `ops.rejected_rows`.
- **XY Charts**: Tracks per-window streaming throughput (`events/sec`) and Avg vs. P95 latency stability across simulation runs.

![Grafana Row 2 — Streaming IoT Telemetry](screenshots/02_grafana_row2_streaming_iot.png)

---

### Row 3: Storage & Staging Layer (Weightage: 2%)
Reads from `ops.storage_log` (populated by `src/storage_metrics.py` using `pg_total_relation_size()` and Python `os.path.getsize()`):
- **KPIs**: **1,210,243** Total Staging + DWH Rows • **471 MB** Total Storage Footprint (Postgres + DuckDB + Parquet) • **2023-01-30 to 2026-03-31 (39 Months)** verified date coverage span.
- **7-Domain Storage Breakdown Donut Chart**: Highlights `raw_pharmacy_sales` (`337 MB`, 92%) vs. `raw_hospital_demand` (`13.0 MB`, 4%), `raw_iot_streaming` (`12.8 MB`, 3%), `raw_warehouse` (`4.29 MB`, 1%), and the remaining domains.
- **Storage Inventory Table**: Tracks every PostgreSQL raw table, DuckDB dimension/fact table, DuckDB file size, and Hive-partitioned Parquet lake directory.

![Grafana Row 3 — Storage & Staging Layer](screenshots/03_grafana_row3_storage_staging.png)

---

### Row 4: Analytical Query Layer & Optimization (Weightage: 2%)
Reads from `ops.query_log` (populated by `src/query_layer.py` using a `time.perf_counter()` / `time.time()` wrapper):
- **KPIs**: **222** Analytical Queries Logged • **0%** Query Error Rate • **3.70 ms** Avg Optimized Execution Time.
- **Column Bar Chart (`Raw Star Schema vs. Optimized Summary Tables`)**: Side-by-side latency comparison across all 5 Excel-aligned queries showing dramatic acceleration (`45.6 ms → 5.51 ms` on Q1, `33.6 ms → 5.00 ms` on Cross-Fact Q3, `6.52 ms → 3.83 ms` on Q2, `4.67 ms → 2.97 ms` on Q4, `6.29 ms → 2.75 ms` on Q5) with 100% row-for-row result parity.

![Grafana Row 4 — Analytical Query Layer & Optimization](screenshots/04_grafana_row4_query_optimization.png)

---

## 3. Reproducing / Importing the Dashboard

1. Open **`http://localhost:3000`** and log in.
2. Add PostgreSQL datasource (`postgres:5432`, DB `pharma_dwh`, user `pharma`, password `pharma_pass`, TLS `disable`).
3. Go to **Dashboards → New → Import**, upload `dashboards/de_observability_dashboard.json`, select your PostgreSQL datasource, and click **Import**.
