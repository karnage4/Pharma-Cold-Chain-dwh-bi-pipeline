# Pharma Cold Supply Chain — Automated Data Warehouse & BI Pipeline

**Course:** Intelligent Data Architectures (Fall 2026)  
**Repository:** https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline  
**GitHub Profile Link File:** [`github-profile-link.txt`](github-profile-link.txt) (`https://github.com/karnage4`)

An end-to-end, containerized **Pharmaceutical Cold Supply Chain Automated Data Warehouse & Data Engineering Observability Pipeline** built across PostgreSQL 15, FastAPI, DuckDB, Apache Airflow 2.9.3, and Grafana 10.4.2.

### Project Scope & Roadmap
- **Phase 1 — Milestone 1 (Completed & Verified on `main` / `milestone/1-sdi`)**: **Sales & Demand Intelligence (SDI) Data Warehouse** — automated 7-domain oversampling, hardened batch & streaming ingestion, PostgreSQL Enterprise ODS & typed staging, DuckDB Kimball Star Schema (7 dimensions, 5 role-playing views, 2 incremental facts, true SCD Type 0/1/2, 12 validation gates), analytical query optimization (4 summary tables, 12 OLAP indexes, 43 Hive Parquet partitions), 8-task scheduled Apache Airflow DAG (`0 */6 * * *`), and 20-panel Grafana Data Engineering observability.
- **Phase 1 — Milestone 2 (Completed & Verified on `milestone/1-sdi-bi`)**: **SDI Business Intelligence & Live Refreshing** — full Medallion Gold BI Serving Layer (`mart_sdi.*` + `ops.bi_refresh_log`), Airflow Task 9 (`publish_bi_mart`), auto-advancing monthly synthesis (`2026-04..12`), containerized **Streamlit + Plotly F/Z-Pattern Executive BI Dashboard** (`bi_app/app.py` on `http://localhost:8501`), verified across **Baseline + 2 live Airflow refreshes** (`39 → 40 → 41 months`, `590k → 600k → 610k` sales, `$7.05M → $7.17M → $7.29M` NSV, `$0.00` DuckDB-to-BI reconciliation variance).
- **Phases 2 & 3 (Pre-Landed in ODS)**: Inventory & Replenishment Mart (`02`, `03`, `04`) and Cold-Chain Traceability & IoT Telemetry Mart (`07`), already ingested and audited in PostgreSQL `raw.*`.

---

## Group Members & Contributions

| Group Member | Student ID | Assigned Role & Detailed Technical Contributions |
|---|---|---|
| **Karam Hussain** | `27857` | **Schema Design & Data Oversampling** — Designed the Kimball SDI Star Schema, bus matrix, fact grains, SCD Type 0/1/2 policy, role-playing views, and 3 core dimensional queries in [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx); architected and audited the zero-defect 7-domain oversampling generator ([`src/generator.py`](src/generator.py), [`tests/audit_oversampling.py`](tests/audit_oversampling.py)), authored [`oversampled/DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) and [`reports/Data_Oversampling_Methodology_Report.pdf`](reports/Data_Oversampling_Methodology_Report.pdf). |
| **Muhammad Ramz** | `28423` | **Query Optimization & DuckDB Warehouse** — Implemented the DuckDB analytical star schema ([`sql/02_duckdb_star_schema.sql`](sql/02_duckdb_star_schema.sql), [`src/transform.py`](src/transform.py)) including 12 pre-load validation gates, exact 14-digit `GTIN14` recovery, true SCD Type 0/1/2, and `$0.00` Postgres-to-DuckDB financial reconciliation ([`tests/test_dimensional_model.py`](tests/test_dimensional_model.py)); engineered the 3-tier analytical query optimization layer ([`src/query_layer.py`](src/query_layer.py), [`sql/03_analytical_queries.sql`](sql/03_analytical_queries.sql), [`tests/test_query_layer.py`](tests/test_query_layer.py)) delivering 4 summary tables, 12 OLAP indexes, 43 Hive Parquet files, and up to **9.4×** verified query speedups. |
| **Syed Hamza Ahsan** | `28903` | **Grafana Observability & Apache Airflow Orchestration** — Architected the 4-container Docker Compose stack ([`docker-compose.yml`](docker-compose.yml)), FastAPI batch & streaming ingestion endpoints ([`src/ingestion_api.py`](src/ingestion_api.py), [`src/file_watcher.py`](src/file_watcher.py), [`src/raw_loader.py`](src/raw_loader.py), [`src/stream_ingest.py`](src/stream_ingest.py), [`src/storage_metrics.py`](src/storage_metrics.py)), the 8-task scheduled Apache Airflow DAG ([`dags/phase1_sdi_dag.py`](dags/phase1_sdi_dag.py)), PostgreSQL `ops.*` audit telemetry, and the 4-row / 20-panel Grafana DE Observability dashboard ([`dashboards/de_observability_dashboard.json`](dashboards/de_observability_dashboard.json)) plus technical guides ([`docs/airflow/`](docs/airflow/), [`docs/grafana/`](docs/grafana/)). |

---

## Milestone 1 Submission Deliverables (`m1-instructions.txt`)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **0** | **GitHub Profile Link + Group Info** | [`github-profile-link.txt`](github-profile-link.txt) & this [`README.md`](README.md) | Complete |
| **1** | **Project Report PDF (≤ 5 pages)** | [`Milestone.1.SDI.DWH.Report.pdf`](Milestone.1.SDI.DWH.Report.pdf) *(also in [`reports/`](reports/Milestone.1.SDI.DWH.Report.pdf))* | Complete (5 pages exact) |
| **1b** | **Oversampling Methodology Report (1–2 pages)** | [`reports/Data_Oversampling_Methodology_Report.pdf`](reports/Data_Oversampling_Methodology_Report.pdf) | Complete (2 pages) |
| **2** | **Finalized DWH Design Excel Workbook** | [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx) | Complete (100% aligned with DuckDB) |
| **3** | **Demo Video (≤ 5 mins)** | [`Milestone.1.SDI.DWH.Video.txt`](Milestone.1.SDI.DWH.Video.txt) ([Watch on Google Drive](https://drive.google.com/drive/folders/1tuaZ3KUv2LiOoC1XIsqdgFE9X_YoUxGa?usp=drive_link)) + [`demo/Milestone.1.SDI.DWH.Demo.pptx`](demo/Milestone.1.SDI.DWH.Demo.pptx) | Complete |
| **4** | **All Code (Airflow, FastAPI, ETL, SQL, Tests, Grafana)** | [`dags/`](dags/), [`src/`](src/), [`sql/`](sql/), [`tests/`](tests/), [`dashboards/`](dashboards/), [`docker-compose.yml`](docker-compose.yml) | Complete (5/5 test suites passing; 6/6 Airflow runs green) |
| **5** | **Oversampled Data Folder + Data Dictionary** | [`oversampled/`](oversampled/) & [`oversampled/DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) | Complete (all 7 domains + `generation_log.csv` + full dictionary) |
| **6** | **Architecture Diagrams, Airflow & Grafana Guides** | [`docs/architecture/`](docs/architecture/), [`docs/airflow/`](docs/airflow/), [`docs/grafana/`](docs/grafana/) | Complete with live UI screenshots |

---

## Phase 1 — Milestone 2 Submission Deliverables (`m2-instructions.txt`)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **1** | **BI Project Report PDF (≤ 5 pages)** | [`Milestone.1.SDI.BI.Report.pdf`](Milestone.1.SDI.BI.Report.pdf) *(also in [`reports/`](reports/Milestone.1.SDI.BI.Report.pdf))* | Complete (5 pages exact; problems/solutions, BI approach, KPI contracts, 2× live refresh proof) |
| **2** | **Complete DWH + BI Excel Workbook** | [`Milestone.1.SDI.BI.Excel.xlsx`](Milestone.1.SDI.BI.Excel.xlsx) | Complete (all 6 DWH tabs + completed `BI.Dynamics` tab with 3 embedded visuals) |
| **3** | **Live Executive SDI Business BI Dashboard** | [`bi_app/app.py`](bi_app/app.py) (`http://localhost:8501` in Docker) + [`src/bi_publisher.py`](src/bi_publisher.py) | Complete (F/Z-pattern: 6 slicers, 5 KPIs, 4 charts, action report table + CSV export + Refresh Audit tab) |
| **4** | **Airflow Task 9 & 2× Live Refresh Proof** | [`dags/phase1_sdi_dag.py`](dags/phase1_sdi_dag.py) (`publish_bi_mart`) + [`tests/test_bi_mart.py`](tests/test_bi_mart.py) | Verified 5/5 PASS (`39 → 40 → 41 months`, `$7.05M → $7.17M → $7.29M` NSV, `$0.00` variance) |
| **5** | **BI Demo Video (`Milestone.2.SDI.BI.Video`, ≤ 5 mins)** | [`demo/Milestone_2_BI_Demo_Video_Script.md`](demo/Milestone_2_BI_Demo_Video_Script.md) | Script ready for 5-minute live recording |

---

## Pipeline Architecture & Enterprise ODS Data Flow

### Simplified Architecture Overview
![Simplified SDI Pipeline Overview](docs/architecture/phase1_sdi_pipeline_simple.png)

### Detailed End-to-End Technical Architecture
![Detailed Phase 1 SDI Pipeline Architecture](docs/architecture/phase1_sdi_pipeline_architecture.png)

Our pipeline implements an **Enterprise Operational Data Store (ODS) / Medallion pattern**:

1. **Read-Only Source Isolation (`Pharma.Supply.Chain.Dataset/`, mounted `:ro`)**: All 7 supplied baseline datasets (`2023-01` to `2025-12`, `934,448` rows) remain strictly read-only and unmodified.
2. **Data Oversampling Layer (`src/generator.py`)**: Synthesizes coherent, non-overlapping future refresh batches (`refresh_01`: `2026-01`, `refresh_02`: `2026-02`, and scheduled Airflow runs `2026-03`; `17,839` rows/refresh) across **all 7 source domains**, saving versioned CSVs to [`oversampled/`](oversampled/) (manifest in [`oversampled/generation_log.csv`](oversampled/generation_log.csv)) and dropping ingestion copies into `incoming/`.
3. **Batch & Streaming Ingestion (`src/file_watcher.py`, `src/ingestion_api.py`, `src/raw_loader.py`, `src/stream_ingest.py`)**:
   - **Batch**: File watcher verifies file stability, computes SHA-256 & byte size, and registers via FastAPI `POST /ingestion/batches` (enforcing HTTP 403 path-traversal protection, HTTP 422 checksum/size validation, and atomic `ON CONFLICT (source_name, sha256) DO NOTHING`). The chunked loader writes 25k-row chunks in **one atomic transaction per file** into PostgreSQL `raw.*` (`38/38` batches loaded, **100% success**, `616,474` raw rows), archiving succeeded files to `data/processed/<domain>/` and quarantining errors to `data/failed/<domain>/`.
   - **Streaming**: Live IoT telemetry streams through FastAPI `POST /ingestion/stream` at **~2.88K events/sec** (`280 ms` avg latency), catching malformed events (`110` dropped records) cleanly inside `try/except` schema/range guards into `ops.rejected_rows`.
   - *Why all 7 domains land in `raw.*`*: Powers the 7-domain Batch & Storage observability dashboards (including the 7-domain Storage Breakdown Donut Chart) and establishes an Enterprise ODS so Phase 2 (Inventory Mart: `02`, `03`, `04`) and Phase 3 (Cold-Chain Telemetry Mart: `07`) read directly from `raw.*`.
4. **Phase 1 SDI Filter (`01_master_data`, `05_pharmacy_sales_data`, `06_hospital_demand_data` ONLY)**:
   - Per [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx), **only these 3 SDI domains** are promoted from `raw.*` into typed PostgreSQL staging (`sql/01_typed_staging.sql` → `staging.*`), the DuckDB Star Schema (`warehouse/sdi.duckdb` via `src/transform.py`), and the Analytical Query & Optimization layer (`src/query_layer.py`). The other 4 domains stay parked in `raw.*` for Phases 2 & 3.
5. **DE Observability (`ops.*` → Grafana `:3000`)**: Every layer logs structured operational telemetry (`ops.batch_run`, `ops.batch_state_history`, `ops.stream_metrics`, `ops.rejected_rows`, `ops.validation_log`, `ops.storage_log`, `ops.query_log`) driving all 4 Grafana dashboard rows.

---

## Apache Airflow Orchestration (`dags/phase1_sdi_dag.py`)

`phase1_sdi_pipeline` runs on **`schedule="0 */6 * * *"`** (every 6 hours, `catchup=False`, `retries=1`, `retry_delay=20s`) with **0 DAG import errors** and **6/6 consecutive all-green runs** across all 8 sequential `PythonOperator` tasks (sequential execution honors DuckDB's single-writer concurrency model):

| # | Task ID | Python Module | Responsibility |
|---:|---|---|---|
| 1 | `init_postgres_schemas` | `src/proj_db.py` | Ensures `raw`, `staging`, `ops` schemas & all 7 operational audit tables exist. |
| 2 | `oversample_batch_data` | `src/generator.py` | Synthesizes coherent 7-domain refresh CSVs into `oversampled/` + `incoming/`. |
| 3 | `watch_and_register_api` | `src/file_watcher.py` | Verifies file stability, computes SHA-256, calls FastAPI `POST /ingestion/batches`. |
| 4 | `chunk_load_to_postgres` | `src/raw_loader.py` | Atomically loads chunks into Postgres `raw.*`, logs `ops.batch_run`, archives/quarantines files. |
| 5 | `stream_iot_events` | `src/stream_ingest.py` | Streams live IoT micro-batches via FastAPI `POST /ingestion/stream` with schema/range guard. |
| 6 | `transform_star_schema` | `src/transform.py` | Filters strictly to `01`/`05`/`06`, runs 12 validation gates, recovers `GTIN14`, SCD 0/1/2 → `warehouse/sdi.duckdb`. |
| 7 | `optimize_and_query` | `src/query_layer.py` | Builds 4 summary tables, 12 OLAP indexes, 43 Hive Parquet files & benchmarks 5 SQL queries. |
| 8 | `collect_storage_metrics` | `src/storage_metrics.py` | Applies `staging.*` views & logs Postgres/DuckDB/Parquet sizes (`os.path.getsize`) to `ops.storage_log`. |

![Airflow 8-Task Graph View](docs/airflow/screenshots/03_airflow_8task_graph_view.png)  
*Detailed guide & screenshots: [`docs/airflow/AIRFLOW_WORKFLOW_AND_ARCHITECTURE.md`](docs/airflow/AIRFLOW_WORKFLOW_AND_ARCHITECTURE.md)*

---

## Dimensional Model, Data Quality & Query Optimization (DuckDB)

Aligned 100% with [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx) (`warehouse/sdi.duckdb`):
- **2 Incremental Fact Tables**: `fact_pharmacy_sales` (`540,000+` rows; transactional grain) and `fact_hospital_demand` (`30,240+` rows; periodic monthly snapshot grain).
- **7 Dimensions**: `dim_date` (`1,461` days, 2023–2026 with `week_of_year` & epidemiological `season`), `dim_medicine` (14-digit `GTIN14` recovered), `dim_pharmacy`, `dim_hospital`, `dim_location`, `dim_sales_junk` (11 flags), `dim_demand_junk` (3 flags).
- **5 Role-Playing Views**: `dim_sales_date`, `dim_delivery_date`, `dim_demand_month_date`, `dim_pharmacy_location`, `dim_hospital_location`.
- **True SCD Type 0 / 1 / 2**: Immutable keys/barcodes (Type 0), descriptive overwrites (Type 1), and versioned history rows for price/tier/regulatory/capacity changes (Type 2).
- **12 Automated Validation Gates (`ops.validation_log`)**: Enforces `price > 0`, `qty > 0`, `0 <= returned <= qty`, `delivery <= sale`, 14-digit `GTIN14` regex, `stockout_days` (`0..31`), `occupancy` (`0..100%`), non-null IDs, and valid dates (`2023–2026`) — **0 rejections** across all valid loads, **`$0.00` Postgres-to-DuckDB reconciliation variance**, and **0 orphan FKs** across all 11 joins.

### Analytical Query Optimization Benchmarks (`src/query_layer.py`)
Accelerated using **4 Pre-Aggregated Summary Tables** (`agg_sales_region_channel_rx`, `agg_medicine_month`, `agg_coldchain_hospital_season`, `agg_city_month_unconstrained_demand`), **12 OLAP Indexes**, and **43 Hive-Partitioned Parquet Files** (`11.67 MB` vs `91.26 MB` DuckDB):

| Analytical Query (Aligned to `Star.Schema`) | Raw (ms) | Optimized (ms) | Speedup | Row Parity |
|---|---:|---:|---:|---|
| **Q1:** Monthly NSV, Gross Margin %, ATV & Return Rate by Region/Channel/Rx | 40.01 | 4.24 | **9.4×** | 100% Exact |
| **Q2:** Cold-Chain Stockouts, Forecast Error (WAPE) & Wastage by Hospital | 5.68 | 3.38 | **1.7×** | 100% Exact |
| **Q3:** Cross-Fact Unconstrained Demand, Near-Expiry, OTIF & Shelf Dwell | 28.63 | 4.08 | **7.0×** | 100% Exact |
| **Q4:** Top-10 Products by Net Sales Value & Pack Volume | 4.51 | 2.79 | **1.6×** | 100% Exact |
| **Q5:** Gross Margin & Return Rate Performance by Sales Channel | 6.34 | 2.79 | **2.3×** | 100% Exact |

---

## Grafana Data Engineering Observability (`dashboards/de_observability_dashboard.json`)

20 live SQL panels organized into 4 rows backed by PostgreSQL `ops.*` (auto-refresh `30s`, persistent `grafanadata` Docker volume):
- **Row 1 — Batch Ingestion**: **100%** success rate across **38 batches** (`616,474` rows, `5.45s` mean load) + per-domain duration horizontal bar chart.
- **Row 2 — Streaming IoT Telemetry**: **2.88K ops/s** avg throughput, **280 ms** avg latency, **110** malformed records quarantined to `ops.rejected_rows`.
- **Row 3 — Storage & Staging**: **1,210,243** rows, **471 MB** footprint (Postgres + DuckDB + Parquet via `os.path.getsize()`), **2023-01-30 to 2026-03-31 (39 Months)** span, and 7-domain storage breakdown donut (`raw_pharmacy_sales` = 92%).
- **Row 4 — Analytical Query Layer**: **222** queries logged, **0%** error rate, **3.70 ms** avg optimized latency + Raw vs. Optimized bar chart.

| Row 1: Batch Ingestion | Row 2: Streaming IoT |
|---|---|
| ![Grafana Row 1](docs/grafana/screenshots/01_grafana_row1_batch_ingestion.png) | ![Grafana Row 2](docs/grafana/screenshots/02_grafana_row2_streaming_iot.png) |
| **Row 3: Storage & Staging** | **Row 4: Query Optimization** |
| ![Grafana Row 3](docs/grafana/screenshots/03_grafana_row3_storage_staging.png) | ![Grafana Row 4](docs/grafana/screenshots/04_grafana_row4_query_optimization.png) |

*Detailed guide & import instructions: [`docs/grafana/GRAFANA_DASHBOARDS_AND_ARCHITECTURE.md`](docs/grafana/GRAFANA_DASHBOARDS_AND_ARCHITECTURE.md)*

---

## Oversampling Progression & Automated Verification (`tests/`)

| Stage | Date Coverage | Months | Pharmacy Sales | Hospital Demand | Verification |
|---|---|---:|---:|---:|---|
| **Baseline (7 Originals, `:ro`)** | `2023-01` → `2025-12` | 36 | 510,000 | 27,216 | Read-Only Source |
| **+ Refresh 1 (`refresh_01`)** | `2026-01-01` → `2026-01-31` | 37 | 520,000 (+10k) | 27,972 (+756) | 0 Audit Defects |
| **+ Refresh 2 (`refresh_02`)** | `2026-02-01` → `2026-02-28` | 38 | 530,000 (+10k) | 28,728 (+756) | 0 Audit Defects |
| **+ Scheduled Airflow Runs** | `2026-03-01` → `2026-03-31` | 39 | 540,000+ (+10k/run) | 30,240+ (+756/run) | 6/6 Airflow Green |

All **5 automated test suites** in [`tests/`](tests/) pass: `audit_oversampling.py` (0 date/expiry/stock defects), `test_ingestion_layer.py` (6/6 PASS: 403/422/idempotency/quarantine/stream), `test_storage_layer.py` (5/5 PASS), `test_dimensional_model.py` (5/5 PASS: `$0.00` variance, 0 orphan FKs, live SCD 0/1/2), and `test_query_layer.py` (5/5 exact raw == optimized parity).

### Key Engineering Problems Solved
1. **Truncated `GTIN14` Scientific Notation**: Recovered exact 14-digit barcodes from `05_pharmacy_sales_data` into `CHAR(14)` across staging and `dim_medicine`.
2. **Oversampling Integrity Defects**: Fixed stale UTC timestamps, post-expiry sales, and hospital stock-balance errors (`Opening + Received - Dispensed - Wastage == Closing`, `0` defects verified).
3. **`DatetimeIndex` AttributeError**: Wrapped offset-generated dates in `pd.Series(...)` in `src/generator.py`; confirmed 6/6 subsequent Airflow runs all-green.
4. **FastAPI Startup & Security Hardening**: Added `restart: unless-stopped`, import-skip guard, HTTP 403 path-traversal block, HTTP 422 checksum verification, and atomic `ON CONFLICT` deduplication.
5. **Grafana Rendering & Persistence**: Fixed text-stat field matching, pie-chart value reduction, XY window streaming charts, and added persistent `grafanadata` Docker volume.

---

## Repository Layout

| Path | Purpose |
|---|---|
| `Milestone.1.SDI.DWH.Report.pdf` | **Final 5-Page Project Report** (also stored in `reports/`) |
| `Milestone.1.SDI.DWH.Excel.xlsx` | **Finalized Milestone 1 DWH Design Workbook** (Business X-Ray, OLTP X-Ray, Dim/Fact specs, Star Schema) |
| `Milestone.1.SDI.DWH.Video.txt` | **Demo Video Link (≤ 5 mins)** — Google Drive link to `Milestone.1.SDI.DWH.Video` |
| `github-profile-link.txt` | Instructor-required GitHub profile link file (`https://github.com/karnage4`) |
| `docker-compose.yml` | 4-container stack: PostgreSQL 15, FastAPI (`:8000`), Airflow 2.9.3 (`:8080`), Grafana 10.4.2 (`:3000`) |
| `dags/` | Apache Airflow 8-task DAG (`phase1_sdi_dag.py`) |
| `src/` | Python pipeline modules (`generator.py`, `file_watcher.py`, `ingestion_api.py`, `raw_loader.py`, `stream_ingest.py`, `transform.py`, `query_layer.py`, `storage_metrics.py`, `proj_db.py`, `proj_config.py`, `profile_sources.py`, `check.py`) |
| `sql/` | Typed PostgreSQL staging views (`01_typed_staging.sql`), DuckDB star schema DDL (`02_duckdb_star_schema.sql`), analytical queries (`03_analytical_queries.sql`) |
| `tests/` | 5 automated end-to-end verification suites |
| `oversampled/` | Versioned 7-domain refresh CSVs, `generation_log.csv` manifest, and full [`DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) |
| `reports/` | `Milestone.1.SDI.DWH.Report.pdf` (5 pages) and `Data_Oversampling_Methodology_Report.pdf` (2 pages) |
| `dashboards/` | Exported 20-panel Grafana DE Observability dashboard JSON (`de_observability_dashboard.json`) |
| `docs/` | Architecture diagrams (`docs/architecture/`), Airflow guide & screenshots (`docs/airflow/`), Grafana guide & screenshots (`docs/grafana/`), source data dictionary & contracts |
| `demo/` | 10-slide Demo Presentation (`Milestone.1.SDI.DWH.Demo.pptx`), generator script, and 5-minute video script (`Milestone_1_Demo_Video_Script.md`) |
| `milestones/m1/` | Dated progress log (`log.md`) and verification handout (`handout.md`) |

---

## Quick Start (Reproduce Locally in One Command)

```powershell
# 1. Start PostgreSQL, FastAPI Ingestion API, Apache Airflow, and Grafana
docker compose up -d

# 2. Access web interfaces
#    Executive BI App (M2) : http://localhost:8501  (Streamlit + Plotly F/Z SDI Business BI)
#    Airflow UI            : http://localhost:8080  (password: docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt)
#    Grafana DE Monitor    : http://localhost:3000  (import dashboards/de_observability_dashboard.json)
#    FastAPI Ingestion     : http://localhost:8000/health

# 3. Run all 6 automated verification suites inside the Airflow container
docker compose exec airflow python /opt/airflow/tests/audit_oversampling.py
docker compose exec airflow python /opt/airflow/tests/test_ingestion_layer.py
docker compose exec airflow python /opt/airflow/tests/test_storage_layer.py
docker compose exec airflow python /opt/airflow/tests/test_dimensional_model.py
docker compose exec airflow python /opt/airflow/tests/test_query_layer.py
docker compose exec airflow python /opt/airflow/tests/test_bi_mart.py
```

> **Local Dataset Note**: Place the 7 supplied baseline files in `Pharma.Supply.Chain.Dataset/` at the repository root (excluded from Git via `.gitignore` due to size; mounted read-only `:ro` into Docker). Use `docker compose stop` / `docker compose start` instead of `down` to preserve Airflow run history and Grafana settings.
