# Milestone 1 SDI Data Warehouse Handout

Updated 22 November 2026. This is the working handout for the Sales and Demand Intelligence (SDI) Data Warehouse. It records the current verified checkpoint, completed engineering layers, design baseline, and remaining submission deliverables. Dated activity belongs in `log.md`.

## Scope and acceptance

Current submission is Phase 1 Milestone 1 SDI DWH through the Analytical Query & Optimization layer: oversampling, batch + streaming ingestion, raw/ODS storage, validation, dimensional modeling in DuckDB, analytical SQL & optimization, and Data Engineering observability dashboards. Business BI and business dashboard refreshes belong to Phase 1 Milestone 2 (`milestones/phase1-m2-bi/`). See `docs/milestone_scope.md` and `m1-instructions.txt`.

## Current status

| Item | Status | Verified evidence / next action |
|---|---|---|
| Project and milestone instructions | Reviewed | `Pharma_Cold_Chain_DWH_BI_Project_Plan.docx`, `m1-instructions.txt`, `docs/milestone_scope.md` |
| Seven supplied CSVs & Data Dictionary | **Complete** | `src/profile_sources.py`, `docs/source_profile.json`, `docs/source_data_dictionary.md` (934,448 rows, 0 duplicate PKs) |
| Excel foundation | Original baseline selected (`DWH_Template_Filled_KHR.xlsx`) | Original SHA-256 unchanged; `outputs/m1-excel-corrected/Milestone.1.SDI.DWH.Excel.xlsx` retained as reference; cross-check against `src/transform.py` next |
| Data Oversampling Layer (2%) | **100% Complete & Zero-Defect Verified** | `src/generator.py`, `oversampled/` (`refresh_01` `2026-01` & `refresh_02` `2026-02`), `tests/audit_oversampling.py` (0 defects), `reports/Data_Oversampling_Methodology_Report.pdf`, Airflow `schedule="0 */6 * * *"` |
| Batch Data Ingestion Layer + Dashboard (2%) | **100% Complete & Hardened** | FastAPI `POST /ingestion/batches` (server-side SHA-256/size guard, atomic `ON CONFLICT`), `src/file_watcher.py`, atomic `src/raw_loader.py` (`sheet_name`, `data/processed/<domain>/`, `data/failed/<domain>/`, failure propagation), `tests/test_ingestion_layer.py` (6/6 passed) |
| Streaming Data Ingestion Layer + Dashboard (2%) | **100% Complete & Hardened** | `src/stream_ingest.py` -> FastAPI `POST /ingestion/stream` (`try/except` schema guard, `1,602–2,568 ev/s`, `0.27–0.35s` latency, malformed rows logged to `ops.rejected_rows` & `ops.stream_metrics`), Airflow task `stream_iot_events` |
| Storage & Staging Layer + Dashboard (2%) | **100% Complete & Verified** | PostgreSQL `raw.*` (7 domains) + typed `staging.*` views (`sql/01_typed_staging.sql`), `src/storage_metrics.py` (`os.path.getsize()` for DuckDB `48.76 MB` & Parquet `11.23 MB`, Postgres `353.65 MB`, 9 DWH dim/fact row counts, 38-month Date Coverage `2023-01-30..2026-02-28`), `tests/test_storage_layer.py` (5/5 passed), Donut Chart in Grafana Row 3 |
| Transformation & Dimensional Modeling Layer (2.5%) | **100% Complete & Verified** | `src/transform.py` (true SCD Type 0/1/2), `sql/02_duckdb_star_schema.sql`, `warehouse/sdi.duckdb` (7 dims, 5 role-playing views, 2 incremental facts: `520,000` sales & `28,728` hospital demand), `0` orphan FKs across 11 joins, exact `$0.00` Postgres-to-DuckDB reconciliation (`NSV=$6,213,697.93`), `tests/test_dimensional_model.py` (5/5 passed) |
| Analytical Query Layer & Optimization + Dashboard (2%) | **100% Complete & Verified** | `src/query_layer.py`, `sql/03_analytical_queries.sql`, `tests/test_query_layer.py` — 4 summary tables, 12 OLAP indexes, 38 monthly sales + 4 yearly hospital Parquet partitions, all 5 Excel queries verified `raw == optimized` with 0% error rate (Q1 **9.4x**, Q2 **1.7x**, Q3 cross-fact **7.0x**, Q4 **1.6x**, Q5 **2.3x** faster), Grafana Row 4 Column Chart |
| End-to-End Airflow DAG (`phase1_sdi_pipeline`) | **Complete & verified** | `dags/phase1_sdi_dag.py` — 8 modular tasks (`schedule="0 */6 * * *"`), 0 import errors |
| Grafana DE Observability Dashboard | **Complete & verified** | `dashboards/de_observability_dashboard.json` (all 4 DE sections imported and live on `http://localhost:3000`) |
| Written Reports & Demo Video | Pending | Produce `Milestone.1.SDI.DWH.Report.pdf` (max 5 pages), 1–2 page Oversampling PDF, and `Milestone.1.SDI.DWH.Video` (max 5 mins) |
| SDI Business BI | Deferred to Phase 1 Milestone 2 | Tracked in `milestones/phase1-m2-bi/` |

## Verified Warehouse & Observability Numbers (22 Nov 2026)

- **DuckDB Star Schema (`src/check.py`, 100% aligned to `DWH_Template_KHR.xlsx`)**:
  - `dim_date`: `1,461` (2023–2026) | `dim_medicine` (SCD0/1/2): `69` (`69/69` unique `GTIN14`s) | `dim_pharmacy` (SCD0/1/2): `60` | `dim_hospital` (SCD0/1/2): `12` | `dim_location`: `18` | `dim_sales_junk`: `3,390` | `dim_demand_junk`: `4`
  - `fact_pharmacy_sales`: `520,000` (Baseline `500,000` -> Refresh 1 `510,000` -> Refresh 2 `520,000`, `$0.00` variance)
  - `fact_hospital_demand`: `28,728` (Baseline `27,216` -> Refresh 1 `27,972` -> Refresh 2 `28,728`, `0` variance)
- **Query Optimization (`ops.query_log`, all 5 Excel Star Schema queries, `raw == optimized` exact match, 0% error rate)**:
  - `q1_nsv_margin_atv_return_by_channel_rx`: `40.01 ms -> 4.24 ms` (**9.4x faster**, 286 rows)
  - `q2_coldchain_stockouts_wape_wastage`: `5.68 ms -> 3.38 ms` (**1.7x faster**, 25 rows)
  - `q3_unconstrained_demand_otif_dwell_top_cities` (cross-fact): `28.63 ms -> 4.08 ms` (**7.0x faster**, 25 rows)
  - `q4_top10_products_by_net_sales`: `4.51 ms -> 2.79 ms` (**1.6x faster**, 10 rows)
  - `q5_margin_and_return_rate_by_channel`: `6.34 ms -> 2.79 ms` (**2.3x faster**, 3 channels)

## Current design decision

- Use `DWH_Template_Filled_KHR.xlsx` as the user-selected Excel baseline; keep `outputs/m1-excel-corrected/Milestone.1.SDI.DWH.Excel.xlsx` as a reference copy.
- Use the design workbook for specifications; ingest operational data from `Pharma.Supply.Chain.Dataset/`.
- Prepare and verify changes locally, then ask the user once before each push to GitHub.

## Submission evidence checklist (`m1-instructions.txt`)

- [x] All project code in GitHub, including modular 7-task Airflow DAG (`dags/phase1_sdi_dag.py`).
- [x] Oversampled data folder (`oversampled/`) + `generation_log.csv` + source data dictionary (`docs/source_data_dictionary.md`).
- [x] Baseline plus two+ appended refresh runs with preserved historical data and updated DWH/Grafana metrics.
- [x] All 4 Data Engineering observability dashboards implemented and exported (`dashboards/de_observability_dashboard.json`).
- [ ] Group member names/IDs filled into `README.md` + verify `github-profile-link.txt`.
- [ ] Final `Milestone.1.SDI.DWH.Excel.xlsx` cross-checked against `src/transform.py` and packaged for submission.
- [ ] `Milestone.1.SDI.DWH.Report.pdf` (five pages maximum) + 1–2 page Oversampling Methodology PDF.
- [ ] `Milestone.1.SDI.DWH.Video` (five minutes maximum) explaining the pipeline and live refreshes.

## Checkpoint log

| Date | Checkpoint | Verification | Remaining work |
|---|---|---|---|
| 18 Nov 2026 | Requirements and source review | Instructions read; source row counts and grains checked | Environment, ingestion, generator, mart, dashboards, report, demo |
| 19 Nov 2026 | Source dictionary and ingestion design | Full scan of 934,448 source rows; 0 duplicate PKs; generated JSON and Markdown dictionary | Environment, API/watcher, staging, Airflow, generator, mart, dashboards |
| 19 Nov 2026 | GitHub repository & branch workflow | `main` and 3 milestone branches pushed; active branch `milestone/1-sdi` | Implement Milestone 1 environment and pipeline |
| 20 Nov 2026 | Docker stack, Ingestion API, Watcher, Raw Loader | 4-container stack live; baseline + 2 oversampled runs loaded (100% success) | DuckDB star schema, query layer, streaming, dashboards |
| 21 Nov 2026 | Teammate integration & Excel foundation review | Reviewed `DWH_Template_Filled_KHR.xlsx` (selected as active baseline) & created reference copy; clarified M1 DWH vs M2 BI scope | Align code with baseline workbook, complete DWH & DE dashboards |
| 21 Nov 2026 | DuckDB Star Schema, Query Optimization & 6-task DAG | 2 all-green Airflow runs; `550,000` sales & `35,020` hospital demand; 1.6x–3.4x query speedups | Streaming ingestion, Grafana all-in-one dashboard, Excel/Report/Video |
| 22 Nov 2026 | Streaming Ingestion & All 4 Grafana DE Dashboards | `src/stream_ingest.py` verified (518.7 ev/s, 0.290s lat, 25 dropped); 7-task DAG; `dashboards/de_observability_dashboard.json` imported & live | Cross-check `DWH_Template_Filled_KHR.xlsx`, write PDF reports, record 5-min demo video |

## Next actions

1. Cross-check `DWH_Template_Filled_KHR.xlsx` against `src/transform.py` and reconcile any differences.
2. Fill in group member details in `README.md`.
3. Produce the 1–2 page Oversampling Report PDF, 5-page `Milestone.1.SDI.DWH.Report.pdf`, and 5-minute `Milestone.1.SDI.DWH.Video`.
