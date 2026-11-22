# Milestone 1 Work Log

Record each meaningful change with date, branch or commit, result, verification, and next action. The handout summarizes the current checkpoint; this log preserves the sequence of work.

| Date | Work | Result and verification | Next action |
|---|---|---|---|
| 18 Nov 2026 | Reviewed project and milestone instructions | Milestone 1 deliverables listed in `handout.md` | Profile sources and define ingestion |
| 19 Nov 2026 | Profiled seven CSV files | 934,448 rows and 272 fields; zero duplicate source keys; generated dictionary and JSON profile | Build environment and pipeline |
| 19 Nov 2026 | Initialized and published GitHub repository | `main` pushed to `origin/main`; checkpoint commit `dfd3a4a` | Add milestone tracking |
| 19 Nov 2026 | Set up milestone branches and tracking | `main` commit `14168f0` includes handouts/logs; three milestone branches pushed; active branch `milestone/1-sdi` | Build environment, API/watcher, and staging |

### 2026-11-20 — Infrastructure, Ingestion, Oversampling & Monitoring Complete
- Deployed 4-container Docker Compose stack (`postgres:15`, `ingestion-api` FastAPI, `airflow:2.9.3`, `grafana:10.4.2`).
- Implemented SHA-256 idempotent batch registration (`POST /ingestion/batches`) with path-traversal validation and `ops.batch_run` / `ops.batch_state_history` audit logging.
- Loaded baseline Phase 1 datasets (`63` master rows, `500,000` pharmacy sales rows, `27,216` hospital demand rows) into PostgreSQL `raw` schema.
- Executed two end-to-end Airflow DAG runs (`phase1_sdi_pipeline`, `run_001` & `run_002`), generating 14 oversampled batch files in `oversampled/` and ingesting all 17 total batches at a 100% success rate (`520,000` total sales rows / `291.14 MB`).
- Built Grafana Data Engineering Dashboard monitoring batch ingestion row counts/durations, 100% batch success rate, and PostgreSQL storage footprint.

### 2026-11-21 — Teammate Integration, Excel Foundation & Scope Review
- Fast-forwarded to `94864b8` and recorded integration review in `docs/m1_integration_review.md`.
- Reviewed `DWH_Template_Filled_KHR.xlsx` (original SHA-256 unchanged: `6FB66B7855418C6229FA91051726A3BD838A0AE54EADF6C0A3111DF3A1EA375A`) and created reference copy `outputs/m1-excel-corrected/Milestone.1.SDI.DWH.Excel.xlsx`.
- Clarified Milestone 1 (SDI DWH through query layer + DE dashboards) vs. Phase 1 Milestone 2 (business BI + refreshes, tracked in `milestones/phase1-m2-bi/`).
- User selected `DWH_Template_Filled_KHR.xlsx` as the active Excel baseline.

### 2026-11-21 — DuckDB Star Schema, Query Optimization Layer & Full 6-Task Airflow DAG Complete
- Added `ops.validation_log` to `src/proj_db.py` and hardened `ingestion-api` startup in `docker-compose.yml` (`restart: unless-stopped`, pip retries, skip reinstall when cached).
- Upgraded `src/generator.py` with realistic date shifting (±30d within 2023–2025), consistent quantity/money scaling for sales, whole-hospital Annex cloning for hospital demand (resolving hospital grain duplicates), and `oversampled/generation_log.csv` tracking.
- Implemented `src/transform.py` and `src/check.py` to build the Phase 1 SDI Star Schema in `warehouse/sdi.duckdb` (7 dimensions with SCD Type 2 on medicine/pharmacy/hospital, 5 role-playing views, 2 incremental idempotent fact tables).
- Implemented `src/query_layer.py` (3 pre-aggregated summary tables, 3 indexes, partitioned Parquet exports, and 5 raw vs. optimized analytical queries logged to `ops.query_log`, achieving 1.6x–3.4x speedups with 0 errors across 108 logged runs).
- Wired all 6 tasks in `dags/phase1_sdi_dag.py` (`init_postgres_schemas >> oversample_batch_data >> watch_and_register_api >> chunk_load_to_postgres >> transform_star_schema >> optimize_and_query`) and verified 2 consecutive all-green Airflow DAG runs (`fact_pharmacy_sales`: 550,000 rows; `fact_hospital_demand`: 35,020 rows; 38/38 batches loaded at 100% success).

### 2026-11-22 — Streaming Ingestion Layer & All 4 Grafana DE Observability Dashboards Complete
- Added `ops.stream_metrics` table to `src/proj_db.py` and implemented `src/stream_ingest.py` to simulate live IoT telemetry streaming from `07_iot_streaming_data.csv` with `try/except` schema validation (`1,757` events ingested across `12` windows, `518.7 ev/s` avg throughput, `0.290s` avg latency, `25` malformed records caught and logged to `ops.rejected_rows`).
- Wired `stream_iot_events` into `dags/phase1_sdi_dag.py` (now 7 modular tasks, 0 Airflow import errors).
- Created and verified `dashboards/de_observability_dashboard.json` covering all 4 required DE observability dashboards in Grafana: (1) Batch Ingestion (Horizontal Bar Chart of load duration, 100% success rate, 620,508 rows), (2) Streaming Ingestion (Throughput & Latency Line Charts, dropped record counter), (3) Storage & Staging (Donut Chart breakdown by domain, 339 MB total, Date Coverage Span 2023–2025), and (4) Analytical Query Optimization (Raw vs. Optimized Column Bar Chart, 108 queries, 0% error rate).

### 2026-11-22 — Full Alignment to Final DWH Excel Workbook
- Aligned `src/transform.py` 100% to the final DWH Excel workbook: added `dosage_form`, `strength`, `dosage_strength_label`, `shelf_life_months`, `'Y'/'N'` `cold_chain_flag`, and 6 SCD2 attributes on `dim_medicine`; 4 SCD2 attributes on `dim_hospital`; `week_of_year` and epidemiological `season` (`Winter/Flu`, `Spring`, `Summer`, `Autumn`) on `dim_date`; all 11 flags (`delivery_otif_flag`, `promo_applied_flag`, `<90 Days (Critical)`/`90-180 Days`/`>180 Days (Safe)` expiry bands, 3-way `sales_channel`) on `dim_sales_junk`; 3 flags (`stockout_occurred_flag`) on `dim_demand_junk`; `gross_sales_amount_usd`, `gross_margin_usd`, `wholesale_price_usd`, `recommended_sales_price_usd` on `fact_pharmacy_sales`; and `stockout_days`, `wastage_quantity_packs`, `occupancy_rate_pct` on `fact_hospital_demand`.
- Aligned `src/query_layer.py` to all 3 Star Schema business queries from the final Excel workbook (plus Q4/Q5) and rebuilt `warehouse/sdi.duckdb` cleanly (`550,000` sales, `35,020` hospital demand, 0 rejected, 0 query errors; Q1 `39.87 ms -> 4.56 ms` = **8.7x speedup**, Q2 `5.44 -> 3.52 ms`, Q3 cross-fact `27.71 ms`, Q4 `4.56 -> 2.59 ms`, Q5 `5.24 -> 2.22 ms`).

### 2026-11-22 — Step 1 Oversampling Audit Fixes, Zero-Defect Verification & PDF Report
- Fixed all data consistency defects in `src/generator.py`: explicit non-overlapping future refresh periods (`refresh_01` = `2026-01`, `refresh_02` = `2026-02`), synchronized `SalesTimestampUTC` / `PharmacyDeliveryDate` / `BatchExpiryDate` / `DaysToExpiryAtSale` (0 stale timestamps, 0 post-expiry sales), exact financial math, and exact hospital stock balance identity (`Opening + Received - Dispensed - Wastage == Closing`, 756 unique rows/month across the 12 real hospitals, 0 duplicate keys).
- Added continuous Airflow scheduling (`schedule="0 */6 * * *"`, `catchup=False`) in `dags/phase1_sdi_dag.py`, extended `dim_date` and validation bounds in `src/transform.py` through `2026-12-31`, and updated `src/raw_loader.py` to archive processed batches into `data/processed/` while keeping `Pharma.Supply.Chain.Dataset/` read-only.
- Cleaned legacy defective batches and verified clean Baseline (`500,000` sales, `27,216` hospital) -> Refresh 1 (`510,000` / `27,972`) -> Refresh 2 (`520,000` / `28,728`) progression with `tests/audit_oversampling.py` (`0` defects across `20,000` sales & `1,512` hospital rows).
- Generated `reports/Data_Oversampling_Methodology_Report.pdf` (1–2 page required oversampling methodology & verified statistics report).

### 2026-11-22 — Step 2 Ingestion Layer Hardening, Streaming API & GTIN14 Precision Recovery
- Hardened `src/ingestion_api.py`: added `GET /health`, server-side file size & SHA-256 verification (HTTP 422 on mismatch), atomic `ON CONFLICT DO NOTHING` batch registration, and new `POST /ingestion/stream` endpoint with `try/except` IoT schema validation logging directly to `ops.stream_metrics` & `ops.rejected_rows`.
- Routed `src/stream_ingest.py` through `POST /ingestion/stream` (`1,602–2,568 ev/s`, `0.27–0.35s` avg/P95 latency).
- Hardened `src/raw_loader.py`: honors Excel `sheet_name`, wraps each batch load in a single atomic transaction, archives loaded files under `data/processed/<domain>/`, quarantines failed files under `data/failed/<domain>/`, and raises `RuntimeError` so Airflow propagates task failures.
- Protected original 7 source files by mounting `Pharma.Supply.Chain.Dataset` as `:ro` (read-only) in `docker-compose.yml`, added `./tests:ro` mount and persistent `grafanadata` volume.
- Recovered all 63 distinct baseline `GTIN14`s from `raw.raw_pharmacy_sales` in `src/transform.py` (`69/69` unique 14-digit GTIN14s in `dim_medicine`, matching `DWH_Template_KHR.xlsx`).
- Verified all 6 ingestion guarantees via `tests/test_ingestion_layer.py` (6/6 passed).

### 2026-11-22 — Step 3 Storage & Staging Layer Hardening, Typed Staging & Telemetry Verification
- Created `sql/01_typed_staging.sql` defining typed, deduplicated PostgreSQL staging views (`staging.stg_master` with 69/69 unique GTIN14s, `staging.stg_pharmacy_sales` 520,000 rows, `staging.stg_hospital_demand` 28,728 rows), clearly separating raw text landing (`raw.*`) from typed staging (`staging.*`).
- Extended `ops.storage_log` in `src/proj_db.py` with `storage_layer`, `min_date`, `max_date`, and `distinct_months`.
- Implemented `src/storage_metrics.py` tracking 20 storage objects across all layers: 7 Postgres `raw.*` tables (`565,441` rows, `353.65 MB` DB total), 9 DuckDB dim/fact tables (`553,742` cumulative DWH rows), and physical OS file sizes via `os.path.getsize()` for `warehouse/sdi.duckdb` (`48.76 MB`), `fact_pharmacy_sales_parquet` (`10.77 MB`), and `fact_hospital_demand_parquet` (`0.46 MB`), plus verified 38-month Date Coverage Span (`2023-01-30` to `2026-02-28`).
- Wired `collect_storage_metrics` as task #8 in `dags/phase1_sdi_dag.py` (0 Airflow import errors), updated Row 3 of `dashboards/de_observability_dashboard.json`, and verified all 5 storage checks via `tests/test_storage_layer.py` (5/5 passed).

### 2026-11-22 — Step 4 Transformation & Dimensional Modeling Hardening & Verification
- Added `sql/02_duckdb_star_schema.sql` versioning the exact DuckDB Star Schema DDL (7 dimensions, 5 role-playing views, 2 fact tables) aligned 100% with `DWH_Template_KHR.xlsx`.
- Upgraded `scd_load()` in `src/transform.py` to enforce true **SCD Type 0 (fixed) / Type 1 (overwrite) / Type 2 (version history)** separation matching `DWH_Template_KHR.xlsx`.
- Created and passed `tests/test_dimensional_model.py` (5/5 passed): idempotent reload (`520,000` sales, `28,728` hospital demand, `69` medicines), all 14 Star Schema objects verified, `0` orphan FKs across all 11 joins, exact `$0.00` / `0`-pack Postgres `staging.*` ↔ DuckDB `fact_*` reconciliation (`NSV=$6,213,697.93`, `Margin=$1,453,226.33`), and live SCD Type 0/1/2 simulation proof.

### 2026-11-22 — Step 5 Analytical Query Layer & Optimization Hardening & Verification
- Added pre-aggregated cross-fact summary table `agg_city_month_unconstrained_demand` + `Q3_OPT` and all 12 OLAP indexes matching `DWH_Template_KHR.xlsx` (`Fact.Table`) in `src/query_layer.py`.
- Created `sql/03_analytical_queries.sql` versioning all 4 summary tables, 12 OLAP indexes, and 5 analytical SQL queries cleanly.
- Cleaned legacy pre-Excel draft query names from `ops.query_log` so Grafana Row 4 shows only the 5 final Excel-aligned queries.
- Created and passed `tests/test_query_layer.py`: verified exact row-for-row value equality (`raw == optimized`) on all 5 queries, Hive-partitioned Parquet reconciliation (`520,000` sales across 38 monthly partitions, `28,728` hospital demand across 4 yearly partitions), error-rate logging guard, and sub-5ms optimized performance across all 5 queries (Q1 **9.4x** `40.01->4.24 ms`, Q2 **1.7x** `5.68->3.38 ms`, Q3 cross-fact **7.0x** `28.63->4.08 ms`, Q4 **1.6x** `4.51->2.79 ms`, Q5 **2.3x** `6.34->2.79 ms`, `0%` error rate).

### 2026-11-22 — Enterprise ODS Data-Flow Documentation, Architecture Diagram & Milestone 1 Report PDF
- Live-verified all 20/20 SQL panel queries in `dashboards/de_observability_dashboard.json` against PostgreSQL (0 errors across Batch, Streaming, Storage & Query sections) and confirmed manual dashboard inspection in Grafana.
- Documented and finalized the **Enterprise ODS Data Flow Architecture**: all 7 source domains (`01`–`07`, read-only `Pharma.Supply.Chain.Dataset/`) are oversampled (`2026-01`, `2026-02`) and ingested into PostgreSQL `raw.*` ODS (powering the 7-domain Batch/Storage & IoT Streaming dashboards and preserving future readiness for Phases 2 & 3), then **filtered strictly to the 3 Excel-specified Phase 1 SDI domains (`01_master_data`, `05_pharmacy_sales_data`, `06_hospital_demand_data`)** for typed `staging.*` views, the DuckDB SDI Star Schema (`warehouse/sdi.duckdb`), and the 5 Analytical Queries / 42 Parquet partitions.
- Generated high-resolution architecture pipeline diagrams (`docs/architecture/phase1_sdi_pipeline_architecture.png` and `.svg`) and embedded the diagram + full data flow in `README.md` and `reports/Milestone.1.SDI.DWH.Report.pdf` (4 balanced pages, strictly within the 5-page limit).
- Strengthened automated Data Validation Gates in `src/transform.py` (`m_ok`, `s_ok`, `h_ok` logged to `ops.validation_log`) to explicitly enforce: `price > 0` (`gross_sales > 0`, `net_sales > 0`, `wholesale_price_usd > 0`, `recommended_sales_price_usd > 0`), `qty > 0`, `0 <= returned_qty <= qty`, `discount >= 0`, `cogs >= 0`, `delivery_date <= sales_date`, non-null SKU/Transaction/Pharmacy/Hospital IDs, 14-digit numeric `GTIN14` regex, `pack_size > 0`, `shelf_life_months > 0`, `stockout_days BETWEEN 0 AND 31`, `occupancy_rate_pct BETWEEN 0 AND 100`, non-negative hospital pack counts, and valid dates (`2023-01-01..2026-12-31`); documented all validation rules in `reports/Milestone.1.SDI.DWH.Report.pdf`.

- Completed final Milestone 1 submission audit & packaging:
  - Renamed `DWH_Template_KHR.xlsx` → `Milestone.1.SDI.DWH.Excel.xlsx` per `m1-instructions.txt`.
  - Generated full star-schema & 7-domain oversampled data dictionary at `oversampled/DATA_DICTIONARY.md` directly from `Milestone.1.SDI.DWH.Excel.xlsx`.
  - Replaced legacy Grafana screenshots with live v2 Row 1–4 captures (`docs/grafana/screenshots/01..04*.png`) and added Airflow 8-task Graph View (`docs/airflow/screenshots/03_airflow_8task_graph_view.png`, 6/6 all-green runs).
  - Rebuilt `reports/Milestone.1.SDI.DWH.Report.pdf` (verified **5 pages**, strictly ≤ 5 pages) embedding the simplified architecture diagram, live Airflow & Grafana screenshots, and complete group member details (`Karam Hussain 27857`, `Muhammad Ramz 28423`, `Syed Hamza Ahsan 28903`).
  - Updated `README.md`, `docs/airflow/`, `docs/grafana/`, and `demo/Milestone.1.SDI.DWH.Demo.pptx` with group member contributions, updated screenshots, and verified live metrics.
