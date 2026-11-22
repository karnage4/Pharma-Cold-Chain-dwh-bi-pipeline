# Pharma Cold Chain Data Warehouse and BI

Course project for an automated pharmaceutical supply chain data warehouse and BI pipeline. The implementation has three phases: Sales and Demand Intelligence, Inventory and Replenishment, and Traceability and Cold Chain, followed by an optional enterprise fact constellation. Within Phase 1, Milestone 1 ends at the query layer; Milestone 2 adds business BI and refreshes. See [the scope clarification](docs/milestone_scope.md) for the existing branch naming.

## Current status

**Milestone 1 (Phase 1 — Sales & Demand Intelligence Data Mart)** engineering pipeline and Data Engineering observability dashboards are implemented and verified on branch `milestone/1-sdi`:
- **4-container Docker Compose stack**: PostgreSQL 15 (`raw`/`staging`/`ops` ODS & audit), FastAPI Ingestion API (`:8000` — `POST /ingestion/batches` + `POST /ingestion/stream`), Apache Airflow 2.9.3 (`:8080` — `schedule="0 */6 * * *"`), and Grafana 10.4.2 (`:3000`, persistent `grafanadata` volume).
- **8-task modular Airflow DAG** (`dags/phase1_sdi_dag.py`): schema init → 7-domain zero-defect oversampling (`src/generator.py`: `2026-01` & `2026-02` future refreshes) → file watcher & SHA-256 verified FastAPI registration (`src/file_watcher.py`, `src/ingestion_api.py`) → atomic chunked Postgres raw load (`src/raw_loader.py`) → live IoT streaming via FastAPI (`src/stream_ingest.py`) → DuckDB star schema & true SCD Type 0/1/2 transform (`src/transform.py`) → 4 pre-aggregated summary tables, 12 OLAP indexes, 42 Hive-partitioned Parquet files & 5 Excel-aligned queries (`src/query_layer.py`) → typed Postgres staging views & multi-layer `os.path.getsize()` storage telemetry (`src/storage_metrics.py`).
- **Grafana DE Observability Dashboard** (`dashboards/de_observability_dashboard.json`): 20/20 live-verified SQL panels covering Batch Ingestion, Streaming Ingestion, Storage & Staging, and Analytical Query Optimization.
- **Excel Baseline**: `DWH_Template_KHR.xlsx` (aligned 100% with DuckDB schema, SCD 0/1/2 policy, `69/69` unique 14-digit `GTIN14`s, and all 3 Star Schema queries).
- **Verified Reports & Tests**: `reports/Milestone.1.SDI.DWH.Report.pdf`, `reports/Data_Oversampling_Methodology_Report.pdf`, and 5 automated test suites in `tests/` (all passing with `0` defects). Business BI is deferred to Phase 1 Milestone 2 (`milestones/phase1-m2-bi/`).

See [the worklist](MILESTONE_WORKLIST.md) and [Milestone 1 handout](milestones/m1/handout.md) for verified checkpoints and remaining submission items.

## Pipeline Architecture & Enterprise ODS Data Flow

![Phase 1 SDI Pipeline Architecture](docs/architecture/phase1_sdi_pipeline_architecture.png)

Our pipeline follows an **Enterprise Operational Data Store (ODS) / Medallion pattern**:

1. **Read-Only Source Isolation (`Pharma.Supply.Chain.Dataset/`, mounted `:ro`)**: All 7 supplied historical files (`2023–2025`, `934,448` rows) remain strictly untouched on disk.
2. **Data Oversampling Layer (`src/generator.py`)**: Synthesizes coherent, non-overlapping future refresh batches (`refresh_01`: `2026-01`, `refresh_02`: `2026-02`; `17,839` rows/refresh) across **all 7 source domains**, saving submission copies to `oversampled/` (logged in `oversampled/generation_log.csv`) and dropping ingestion copies into `incoming/`.
3. **Batch & Streaming Ingestion (`src/file_watcher.py`, `src/ingestion_api.py`, `src/raw_loader.py`, `src/stream_ingest.py`)**:
   - **Batch**: All 7 domains are SHA-256 verified via FastAPI `POST /ingestion/batches` (atomic `ON CONFLICT`) and loaded atomically into PostgreSQL `raw.*` (archiving loaded files to `data/processed/<domain>/` and quarantining failures to `data/failed/<domain>/`).
   - **Streaming**: Live IoT telemetry from `07_iot_streaming_data.csv` streams through FastAPI `POST /ingestion/stream` with a `try/except` schema guard logging valid events to `raw.raw_iot_streaming` and malformed rows to `ops.rejected_rows`.
   - *Why all 7 domains land in `raw.*`*: Satisfies the 7-domain Batch/Storage observability dashboards (including the 7-domain Storage Breakdown Donut Chart) and prepares the Enterprise ODS so Phase 2 (Inventory Mart: `02`, `03`, `04`) and Phase 3 (Cold-Chain Telemetry Mart: `07`) read directly from `raw.*` without rebuilding ingestion.
4. **Phase 1 SDI Filter (`01_master_data`, `05_pharmacy_sales_data`, `06_hospital_demand_data` ONLY)**:
   - Per `DWH_Template_KHR.xlsx`, **only these 3 SDI domains** are promoted from `raw.*` into typed PostgreSQL staging (`sql/01_typed_staging.sql` → `staging.*`), the DuckDB Star Schema (`warehouse/sdi.duckdb` via `src/transform.py` — 7 dimensions, 5 role-playing views, 2 incremental facts), and the Analytical Query & Optimization layer (`src/query_layer.py` — 4 summary tables, 12 OLAP indexes, 42 Hive-partitioned Parquet files). The other 4 domains (`02`, `03`, `04`, `07`) stay parked in `raw.*` for Phases 2 & 3.
5. **DE Observability (`ops.*` → Grafana `:3000`)**: Every layer logs operational metrics (`ops.batch_run`, `ops.stream_metrics`, `ops.storage_log`, `ops.validation_log`, `ops.query_log`) powering all 4 Grafana DE dashboard rows.

## Repository layout

| Path | Purpose |
|---|---|
| `src/` | Python ingestion, profiling, generation, and transformation code |
| `docs/` | Source dictionary, profile, contracts, architecture, and runbooks |
| `milestones/m1/` | Milestone 1 handout and dated work log; matching folders exist for Milestones 2 and 3 |
| `dags/` | Airflow DAGs when implemented |
| `sql/` | PostgreSQL DDL and dimensional transformations when implemented |
| `tests/` | Data quality and pipeline tests when implemented |
| `oversampled/` | Versioned generated batches and manifest for submission |
| `reports/` | Milestone reports and presentations |
| `dashboards/` | BI and operations dashboard definitions or exports |

The supplied `Pharma.Supply.Chain.Dataset/` directory is excluded from Git because it contains a large workbook and CSVs. The code expects it locally at the repository root. Do not commit credentials or runtime database files. Keep generated submission batches small enough for normal Git; use Git LFS or an approved external link if a required artifact exceeds GitHub's file limits.

## Reproduce the source profile

From the repository root, with Python 3 installed:

```powershell
python src/profile_sources.py
```

This writes `docs/source_profile.json` and `docs/source_data_dictionary.md`. It scans all supplied CSV rows and checks key uniqueness, blank values, and date coverage.

## Milestone 1 submission

The instructions require one GitHub profile link per group, with group member information visible on the GitHub page. Add the member names and identifiers below before publishing the submission link.

| Group member | Student identifier | Role |
|---|---|---|
| To be filled by group | To be filled by group | To be filled by group |

Required artifacts are the five-page maximum `Milestone.1.SDI.DWH.Report.pdf`, the Milestone 1 Excel file, a video of at most five minutes, all code, and an oversampled data folder with dictionary. The precise evidence checklist lives in the [handout](milestones/m1/handout.md).

## GitHub and branch workflow

The repository is at https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline. `main` is the reviewed integration branch. Active work belongs on a milestone branch, beginning with `milestone/1-sdi`. See [the branch workflow](docs/branch_workflow.md) for names and merge steps.

Each milestone has a `handout.md` for its current checkpoint and a `log.md` for dated progress. Update both while work proceeds. The GitHub profile link required by the instructor is in `github-profile-link.txt`. Replace the group-member placeholders above before submission.
