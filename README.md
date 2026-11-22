# Pharma Cold Supply Chain — Automated Data Warehouse & BI Pipeline

Course project for **Intelligent Data Architectures (Fall 2026)** implementing an automated pharmaceutical cold supply chain Data Warehouse and Data Engineering observability platform.

- **Phase 1 — Milestone 1 (Completed on `milestone/1-sdi`)**: **Sales & Demand Intelligence (SDI) Data Warehouse** — covers data oversampling, batch & streaming ingestion, PostgreSQL ODS/staging, DuckDB star schema & SCD Type 0/1/2, analytical query optimization, Apache Airflow orchestration, and Grafana Data Engineering observability.
- **Phase 1 — Milestone 2 (`milestones/phase1-m2-bi/`)**: Executive Business BI Dashboards and live BI refreshes on top of our pre-aggregated DuckDB tables and Parquet lake.
- **Phases 2 & 3**: Inventory & Replenishment Mart (`02`, `03`, `04`) and Cold-Chain Traceability & IoT Mart (`07`), already pre-landed in PostgreSQL `raw.*`.

---

## Group Members & Contributions

| Group Member | Student ID | Primary Focus & Key Deliverables |
|---|---|---|
| **Karam Hussain** | `27857` | **Schema Design & Data Oversampling** — Designed the Kimball SDI Star Schema, bus matrix, grain definitions, SCD Type 0/1/2 policy, and 3 core analytical queries in [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx); architected and audited the zero-defect 7-domain oversampling layer ([`src/generator.py`](src/generator.py), [`tests/audit_oversampling.py`](tests/audit_oversampling.py), [`oversampled/DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md), and [`reports/Data_Oversampling_Methodology_Report.pdf`](reports/Data_Oversampling_Methodology_Report.pdf)). |
| **Muhammad Ramz** | `28423` | **Query Optimization & DuckDB Warehouse** — Implemented the DuckDB analytical star schema ([`sql/02_duckdb_star_schema.sql`](sql/02_duckdb_star_schema.sql), [`src/transform.py`](src/transform.py)) with 7 dimensions, 5 role-playing views, 2 incremental facts, 12 validation gates, 14-digit `GTIN14` recovery, true SCD 0/1/2, and `$0.00` Postgres-to-DuckDB reconciliation ([`tests/test_dimensional_model.py`](tests/test_dimensional_model.py)); engineered the query optimization layer ([`src/query_layer.py`](src/query_layer.py), [`sql/03_analytical_queries.sql`](sql/03_analytical_queries.sql), [`tests/test_query_layer.py`](tests/test_query_layer.py)) delivering 4 summary tables, 12 OLAP indexes, 43 Hive-partitioned Parquet files, and up to **9.4×** query speedups. |
| **Syed Hamza Ahsan** | `28903` | **Grafana Observability & Apache Airflow Orchestration** — Built the 4-container Docker Compose stack ([`docker-compose.yml`](docker-compose.yml)), FastAPI batch/streaming ingestion service ([`src/ingestion_api.py`](src/ingestion_api.py), [`src/file_watcher.py`](src/file_watcher.py), [`src/raw_loader.py`](src/raw_loader.py), [`src/stream_ingest.py`](src/stream_ingest.py), [`src/storage_metrics.py`](src/storage_metrics.py)), the 8-task scheduled Apache Airflow DAG ([`dags/phase1_sdi_dag.py`](dags/phase1_sdi_dag.py), `schedule="0 */6 * * *"`), and the 4-row, 20-panel Grafana Data Engineering Observability dashboard ([`dashboards/de_observability_dashboard.json`](dashboards/de_observability_dashboard.json)) plus architecture/runbook documentation ([`docs/airflow/`](docs/airflow/), [`docs/grafana/`](docs/grafana/)). |

- **GitHub Profile Link File**: [`github-profile-link.txt`](github-profile-link.txt) (`https://github.com/karnage4`)

---

## Milestone 1 Submission Artifacts (`m1-instructions.txt`)

| # | Required Deliverable | Repository Path | Status |
|---|---|---|---|
| 1 | **Project Report (PDF, ≤ 5 pages)** | [`reports/Milestone.1.SDI.DWH.Report.pdf`](reports/Milestone.1.SDI.DWH.Report.pdf) | Complete (5 pages; includes Airflow design, problems/solutions, DE dashboards + live screenshots, DWH approach, oversampling & assumptions) |
| 1b | **Oversampling Methodology Report (PDF, 1–2 pages)** | [`reports/Data_Oversampling_Methodology_Report.pdf`](reports/Data_Oversampling_Methodology_Report.pdf) | Complete (2 pages) |
| 2 | **Finalized DWH Design Excel Workbook** | [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx) | Complete (aligned 100% with DuckDB schema & queries) |
| 3 | **Demo Video Package (≤ 5 mins)** | [`demo/Milestone.1.SDI.DWH.Demo.pptx`](demo/Milestone.1.SDI.DWH.Demo.pptx) & [`demo/Milestone_1_Demo_Video_Script.md`](demo/Milestone_1_Demo_Video_Script.md) | Script & 10-slide deck ready for `Milestone.1.SDI.DWH.Video` recording |
| 4 | **All Code (Airflow, FastAPI, ETL, SQL, Tests, Grafana)** | [`dags/`](dags/), [`src/`](src/), [`sql/`](sql/), [`tests/`](tests/), [`dashboards/`](dashboards/), [`docker-compose.yml`](docker-compose.yml) | Complete & verified (5/5 test suites passing; 6/6 Airflow runs green) |
| 5 | **Oversampled Data Folder + Data Dictionary** | [`oversampled/`](oversampled/) & [`oversampled/DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) | Complete (all 7 domains + `generation_log.csv` + full dictionary) |
| 6 | **Airflow & Grafana Architecture Guides + Screenshots** | [`docs/airflow/`](docs/airflow/) & [`docs/grafana/`](docs/grafana/) | Complete (live UI screenshots & technical docs) |

---

## Pipeline Architecture & Enterprise ODS Data Flow

### Simplified Architecture Overview
![Simplified SDI Pipeline Overview](docs/architecture/phase1_sdi_pipeline_simple.png)

### Detailed Technical Pipeline Architecture
![Detailed Phase 1 SDI Pipeline Architecture](docs/architecture/phase1_sdi_pipeline_architecture.png)

Our pipeline implements an **Enterprise Operational Data Store (ODS) / Medallion pattern**:

1. **Read-Only Source Isolation (`Pharma.Supply.Chain.Dataset/`, mounted `:ro`)**: All 7 supplied baseline files (`2023–2025`, `934,448` rows) remain strictly read-only and untouched.
2. **Data Oversampling Layer (`src/generator.py`)**: Synthesizes coherent, non-overlapping future refresh batches (`refresh_01`: `2026-01`, `refresh_02`: `2026-02`, and scheduled Airflow runs `2026-03`; `17,839` rows/refresh) across **all 7 source domains**, saving versioned CSVs to [`oversampled/`](oversampled/) (manifest in [`oversampled/generation_log.csv`](oversampled/generation_log.csv)) and dropping ingestion copies into `incoming/`.
3. **Batch & Streaming Ingestion (`src/file_watcher.py`, `src/ingestion_api.py`, `src/raw_loader.py`, `src/stream_ingest.py`)**:
   - **Batch**: File watcher verifies stability, hashes SHA-256, and registers files via FastAPI `POST /ingestion/batches` (path-traversal HTTP 403 guard, checksum/size HTTP 422 guard, atomic `ON CONFLICT (source_name, sha256) DO NOTHING`). The raw loader writes 25k-row chunks in **one atomic transaction per file** into PostgreSQL `raw.*` (`38/38` batches loaded, **100% success**, `616,474` raw rows), archiving loaded files to `data/processed/<domain>/` and quarantining errors to `data/failed/<domain>/`.
   - **Streaming**: Live IoT telemetry streams through FastAPI `POST /ingestion/stream` at **~2.88K events/sec** (`280 ms` avg latency), catching malformed payloads (`110` dropped records) cleanly inside `try/except` schema/range guards into `ops.rejected_rows`.
   - *Why all 7 domains land in `raw.*`*: Powers the 7-domain Batch & Storage observability dashboards (including the 7-domain Storage Breakdown Donut Chart) and establishes an Enterprise ODS so Phase 2 (Inventory: `02`, `03`, `04`) and Phase 3 (Cold-Chain Telemetry: `07`) read directly from `raw.*` without rebuilding ingestion.
4. **Phase 1 SDI Filter (`01_master_data`, `05_pharmacy_sales_data`, `06_hospital_demand_data` ONLY)**:
   - Per [`Milestone.1.SDI.DWH.Excel.xlsx`](Milestone.1.SDI.DWH.Excel.xlsx), **only these 3 SDI domains** are promoted from `raw.*` into typed PostgreSQL staging (`sql/01_typed_staging.sql` → `staging.*`), the DuckDB Star Schema (`warehouse/sdi.duckdb` via `src/transform.py` — 7 dimensions, 5 role-playing views, 2 incremental facts, 12 validation gates, 14-digit `GTIN14` recovery, true SCD Type 0/1/2), and the Analytical Query & Optimization layer (`src/query_layer.py` — 4 summary tables, 12 OLAP indexes, 43 Hive-partitioned Parquet files, up to **9.4×** faster with 100% row parity and `0%` error rate).
5. **Apache Airflow & Grafana DE Observability**:
   - **Airflow (`:8080`)**: 8 sequential `PythonOperator` tasks in [`dags/phase1_sdi_dag.py`](dags/phase1_sdi_dag.py) scheduled every 6 hours (`0 */6 * * *`), verified **6/6 all-green runs** and `0` import errors. See [`docs/airflow/AIRFLOW_WORKFLOW_AND_ARCHITECTURE.md`](docs/airflow/AIRFLOW_WORKFLOW_AND_ARCHITECTURE.md).
   - **Grafana (`:3000`)**: 4 rows / 20 live SQL panels backed by PostgreSQL `ops.*` (`ops.batch_run`, `ops.stream_metrics`, `ops.storage_log`, `ops.validation_log`, `ops.query_log`) — `1,210,243` rows, `471 MB` across Postgres/DuckDB/Parquet, `2023-01-30 to 2026-03-31 (39 Months)`, `222` queries logged (`0%` error, `3.70 ms` avg optimized). See [`docs/grafana/GRAFANA_DASHBOARDS_AND_ARCHITECTURE.md`](docs/grafana/GRAFANA_DASHBOARDS_AND_ARCHITECTURE.md).

---

## Repository Layout

| Path | Purpose |
|---|---|
| `Milestone.1.SDI.DWH.Excel.xlsx` | Finalized Milestone 1 DWH design workbook (Business X-Ray, OLTP X-Ray, Dim/Fact specs, Star Schema & 3 analytical queries) |
| `dags/` | Apache Airflow 8-task DAG (`phase1_sdi_dag.py`) |
| `src/` | Python pipeline modules (generator, watcher, FastAPI API, raw loader, IoT streamer, DuckDB transformer, query optimizer, storage metrics) |
| `sql/` | Typed PostgreSQL staging views (`01_typed_staging.sql`), DuckDB star schema DDL (`02_duckdb_star_schema.sql`), and analytical queries (`03_analytical_queries.sql`) |
| `tests/` | 5 automated verification suites (`audit_oversampling.py`, `test_ingestion_layer.py`, `test_storage_layer.py`, `test_dimensional_model.py`, `test_query_layer.py`) |
| `oversampled/` | Versioned 7-domain refresh CSVs, `generation_log.csv` manifest, and full [`DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) |
| `reports/` | `Milestone.1.SDI.DWH.Report.pdf` (5 pages) and `Data_Oversampling_Methodology_Report.pdf` (2 pages) |
| `dashboards/` | Exported 20-panel Grafana DE Observability dashboard JSON (`de_observability_dashboard.json`) |
| `docs/` | Architecture diagrams (`docs/architecture/`), Airflow guide & screenshots (`docs/airflow/`), Grafana guide & screenshots (`docs/grafana/`), source profile & contracts |
| `demo/` | 10-slide Demo Presentation (`Milestone.1.SDI.DWH.Demo.pptx`) & 5-minute time-boxed video script (`Milestone_1_Demo_Video_Script.md`) |
| `milestones/m1/` | Milestone 1 progress log (`log.md`) and verification handout (`handout.md`) |

---

## Quick Start (Reproduce Locally in One Command)

```powershell
# 1. Start PostgreSQL, FastAPI Ingestion API, Apache Airflow, and Grafana
docker compose up -d

# 2. Access web interfaces
#    Airflow UI : http://localhost:8080  (admin password: docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt)
#    Grafana UI : http://localhost:3000  (import dashboards/de_observability_dashboard.json)
#    FastAPI    : http://localhost:8000/health

# 3. Run all 5 automated verification suites inside the Airflow container
docker compose exec airflow python /opt/airflow/tests/audit_oversampling.py
docker compose exec airflow python /opt/airflow/tests/test_ingestion_layer.py
docker compose exec airflow python /opt/airflow/tests/test_storage_layer.py
docker compose exec airflow python /opt/airflow/tests/test_dimensional_model.py
docker compose exec airflow python /opt/airflow/tests/test_query_layer.py
```

> **Note**: Place the 7 supplied baseline files in `Pharma.Supply.Chain.Dataset/` at the repository root (excluded from Git via `.gitignore` due to size; mounted `:ro` into Docker). Use `docker compose stop` / `docker compose start` instead of `down` to preserve Airflow run history and Grafana settings.
