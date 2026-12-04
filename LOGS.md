# Pharma Cold Supply Chain DWH + BI — Project Progress & Engineering Log (`LOGS.md`)

> **Living Tracker**: Append a new dated entry at the **top of Section 2** after every engineering milestone, live refresh test, bug fix, or Git push.  
> **Companion Reference**: [`PROJECT_REFERENCE.md`](PROJECT_REFERENCE.md) | **Per-Milestone Handouts**: [`milestones/`](milestones/)

---

## 1. Current Status Snapshot (5 December 2026)

| Milestone / Phase | Branch | Status | HEAD Commit | Key Verified Metrics / Next Gate |
|---|---|---|---|---|
| **Phase 1 — Milestone 1 (SDI DWH + DE)** | `milestone/1-sdi` → `main` | **100% DONE** | `6986e15` | 5/5 test suites PASS; `$0.00` variance; 9.4× query speedup; 20-panel Grafana live; PDF + Excel + Video submitted |
| **Phase 1 — Milestone 2 (SDI BI + Refresh)** | `milestone/1-sdi-bi` → `main` | **99% DONE** | `504cad4` | 2-page Power BI `.pbix` (`Refresh #5 \| 41 Months`, `$6.57M`, `23.4%`, `7.27M`, `92.8%`, `2,967` stockouts), 34 TMDL measures, 9-task Airflow DAG, 5-page PDF, Excel `BI.Dynamics`, README live on `main` *(Only pending: `Milestone.2.SDI.BI.Video.txt` Drive link)* |
| **Phase 2 — Milestone 3 (IER DWH + BI)** | `milestone/3-inventory` | **95% DONE** *(Code, DWH, 2× Airflow Refresh, Tests, Both Excels, 5-Page PDF, TMDL & Demo Script Complete)* | *Ready to commit/push* | `warehouse/ier.duckdb` + `mart_ier.*` verified (`Refresh #2 \| 38 Months`, `119,184` wh rows, `$6.31M` EOM stock, `$1.86M` 90d risk, `0` orphans, `$0.00` drift, `7.38×` speedup, `4.92×` Parquet compression). *(Remaining: save `.pbix` in Power BI Desktop & record ≤5 min video)* |
| **Phase 3 — Milestone 4 (Traceability & IoT)** | `milestone/3-traceability` | **~20% READY** | *Planned* | FastAPI `/ingestion/stream` + Grafana Row 2 ready; awaits Phase 2 IER completion |
| **Phase 4 — Bonus (Fact Constellation)** | `phase4-constellation` | **PLANNED** | *Planned* | Unified 360° Fact Constellation + master Airflow DAG + 24/7 simulator |

### Log Entry Template (Copy for New Entries)
```markdown
### YYYY-MM-DD — [Phase / Milestone] Short Checkpoint Title
- **Branch / Commit**: `<branch>` (`<hash>` or local uncommitted)
- **Completed**:
  - Bullet summary of concrete changes & files touched
- **Verified**:
  - Test results, row counts, reconciliation variance, screenshots/PDF page checks
- **Issues & Fixes**:
  - Any bugs caught and exact resolution
- **Next Action**:
  - Immediate next concrete step
```

---

## 2. Chronological Engineering & Milestone Log (Newest First)

### 2026-12-08 — [Phase 2 — Milestone 3] Built & Polished 2-Page Power BI PBIP/PBIR App, Live Refresh `#4 | 40 Months`, Updated Report & `README.md`
- **Branch / Commit**: `milestone/3-inventory` (ready to commit & push on top of `68508af`)
- **Completed**:
  - Built native Power BI Desktop `2.160` PBIP project (`dashboards/Milestone.3.IER.BI.Dashboard.pbip` + `.SemanticModel/` TMDL + `.Report/` PBIR `2.0.0`) with **41 DAX measures**, 15 clean `1:*` relationships, synced Left Checkbox Filter Sidebar (`Region`, `Storage Regime`, `Expiry Risk Band`, `Warehouse Hub` without `Select all`, enlarged `+2 pt`) + horizontal Time Slider, sleek top-right `↺ Refresh #4 | 40 Months` pill, enlarged `+3 pt` KPI refresh delta arrows (`UNICHAR`), zoomed `94%–100%` Plant Yield bars, and DAX-driven Red/Amber/Green Action Workbench table.
  - Cleared stale `/opt/airflow/airflow-webserver.pid` to restore Airflow `:8080` (`5/5` green `phase2_ier_pipeline` runs, mean `54s`).
  - Saved 4 live UI screenshots into `docs/powerbi/screenshots/ier/` (`01_ier_powerbi_page1_overview.jpg`, `02_ier_powerbi_page2_action_queue.jpg`, `03_ier_airflow_grid_details.png`, `04_ier_airflow_8task_graph.png`).
  - Rebuilt & visually verified **5-page exact** `Milestone.3.Report.pdf` (root & `reports/`) and updated `README.md` with all 4 real Airflow & Power BI screenshots plus the verified Refresh `#0 → #4` (`36 → 40 months`, `126,184` warehouse rows, `$5.44M` EOM stock, `$2.25M` 90d risk, `906` stockouts, `5,258` overstocks, `96.34%` FEFO, `87.49%` OTIF, `97.22%` yield) progression.
- **Next Action**:
  1. Save Power BI Desktop workbook as `dashboards/Milestone.3.IER.BI.Dashboard.pbix`, commit & push all updated Milestone 3 assets to `origin/milestone/3-inventory`.
  2. Record ≤ 5-min demo video (`Milestone.3.IER.DWH.BI.Video`) and add Drive link in `Milestone.3.IER.DWH.BI.Video.txt`.

---

### 2026-12-05 — [Phase 2 — Milestone 3] Full End-to-End IER DWH, 8-Task Airflow DAG, 2× Live Refreshes, Power BI TMDL, Both Excels & 5-Page PDF Report
- **Branch / Commit**: `milestone/3-inventory` (local verified, ready to commit & push upon user approval)
- **Completed**:
  - **Clean Original `02`/`03`/`04` Baselines & Coherent Generator**: Replaced stale test rows in Postgres `raw_manufacturing`, `raw_manufacturer_delivery`, `raw_warehouse` with immutable `2023–2025` baselines (`561` mfg, `999` delivery, `112,184` warehouse rows); added coherent `_synthesize_manufacturing`, `_synthesize_delivery`, `_synthesize_warehouse`, and `generate_ier_run()` in `src/generator.py` with uniform daily spacing and `dte <= 1000` bounds.
  - **Silver Staging + Isolated DuckDB IER Star Schema**: Created `sql/04_ier_typed_staging.sql`, `sql/05_ier_star_schema.sql`, and `src/ier_transform.py` building `warehouse/ier.duckdb` (8 dims incl. conformed `dim_date` `2023–2029` [2,557], `dim_medicine`, `dim_location`; 5 role-playing date views; `dim_ier_junk` with `>85%` bin-cap overstock flag; 3 facts).
  - **Query Optimization & Hive Parquet**: Created `sql/06_ier_analytical_queries.sql` and `src/ier_query_layer.py` (4 pre-aggregated summary tables, 10 OLAP indexes, 38 Hive Parquet partitions `warehouse/parquet_ier/` achieving `4.92×` compression: `25.262 MB → 5.132 MB`, and `2.29×–7.38×` OLAP query speedups).
  - **Kimball Semi-Additive Gold BI Serving Mart**: Updated `src/proj_db.py` (`mart_ier`, `ops.ier_refresh_log`) and created `src/ier_bi_publisher.py` publishing 6 conformed slicer dims + 4 monthly EOM cubes (`eom_inventory_value_usd`, `eom_at_risk_30d/60d/90d_value_usd`, `avg_daily_inventory_value_usd`) eliminating 30× daily snapshot double-counting.
  - **Airflow DAG & Automated Verification**: Created 8-task `dags/phase2_ier_dag.py` (`phase2_ier_pipeline`), `tests/test_ier_dwh.py`, and `tests/test_ier_bi_mart.py`. Executed 2 live manual Airflow refreshes (`ier_refresh_01` → `2026-01`, `ier_refresh_02` → `2026-02`) and paused DAG cleanly.
  - **Power BI Assets, Diagrams, Excels & Report**: Created 38-measure `dashboards/ier_measures.tmdl` (with inverse Red-on-Increase delta colors), `docs/powerbi/IER_POWERBI_SETUP_GUIDE.md`, `docs/powerbi/IER_DASHBOARD_KPI_ANALYSIS.md`, `demo/Milestone_3_IER_Demo_Video_Script.md`, 4 crisp diagrams in `docs/bi_prototype/ier_*.png`, `Milestone.3.IER.DWH.Excel.xlsx` (7 sheets), `Milestone.3.IER.BI.Excel.xlsx` (8 sheets + 25-prompt `BI.Dynamics` + 4 PNGs), and visually verified 5-page `Milestone.3.Report.pdf` (root & `reports/`).
- **Verified**:
  - **Live Refresh `#0 → #1 → #2` (`ops.ier_refresh_log`)**:
    - `#0` (`2025-12-31`, 36m): `561` mfg | `999` deliv | `112,184` wh | `$4,866,976.70` EOM inv | `$1,143,690.30` 90d risk | `541` SO | `3,803` OV | `96.43%` FEFO | `88.99%` OTIF | `97.13%` yield
    - `#1` (`2026-01-31`, 37m): `591` mfg | `1,059` deliv | `115,684` wh | `$4,605,670.70` EOM inv | `$1,617,459.50` 90d risk | `640` SO | `4,157` OV | `96.40%` FEFO | `89.14%` OTIF | `97.17%` yield
    - `#2` (`2026-02-28`, 38m): `621` mfg | `1,119` deliv | `119,184` wh | `$6,312,348.50` EOM inv | `$1,858,330.50` 90d risk | `718` SO | `4,494` OV | `96.39%` FEFO | `88.83%` OTIF | `97.19%` yield
  - `tests/test_ier_dwh.py`: **PASS** (`mfg=621, del=1119, wh=119184, pq=38, orphans=0`).
  - `tests/test_ier_bi_mart.py`: **PASS** (`10 mart_ier tables verified, $0.00 drift, 3 refresh snapshots`).
  - `Milestone.3.Report.pdf`: Visually verified **5 pages exact** via `read_file`.
- **Issues & Fixes**:
  - *Future `BatchExpiryDate` orphan FKs*: Extended `dim_date` through `2029-12-31` (`2,557` rows) & clipped synthetic `dte <= 1000`.
  - *0 overstocks under `>100%` bin cap*: Redefined `overstock_flag = 'Y'` at `>85%` of `AllocatedBinCapacityPacks`.
  - *Batch 236 schema drift*: `raw_loader.py` atomically rolled back extra `BinUtilizationPct` column in synthetic CSV; removed derived column from `generator.py` and re-ran cleanly.
  - *30× daily inventory double-counting*: Replaced naive daily sums with Kimball semi-additive EOM columns (`eom_inventory_value_usd`) in `mart_ier.*`.
- **Next Action**:
  1. Commit & push Milestone 3 deliverables to `origin/milestone/3-inventory` after user approval.
  2. Build/save `dashboards/Milestone.3.IER.BI.Dashboard.pbix` in Power BI Desktop using `ier_measures.tmdl` + `IER_POWERBI_SETUP_GUIDE.md` and record `Milestone.3.IER.DWH.BI.Video`.

---

### 2026-12-05 — [Governance & Handoff] Created Master `PROJECT_REFERENCE.md`, `LOGS.md` & Updated All 5 Milestone Handouts
- **Branch / Commit**: `milestone/3-inventory` (branched off `main` `504cad4`)
- **Completed**:
  - Created master handbook [`PROJECT_REFERENCE.md`](PROJECT_REFERENCE.md) covering team, roadmap, 7-file dataset catalog, Medallion → Power BI architecture, credentials, Windows/Docker/Power BI runbook, and test suite cheat sheet.
  - Created this centralized living log [`LOGS.md`](LOGS.md).
  - Updated all 4 existing milestone handouts ([`milestones/m1/handout.md`](milestones/m1/handout.md), [`milestones/phase1-m2-bi/handout.md`](milestones/phase1-m2-bi/handout.md), [`milestones/m2/handout.md`](milestones/m2/handout.md), [`milestones/m3/handout.md`](milestones/m3/handout.md)) and added [`milestones/phase4-constellation/handout.md`](milestones/phase4-constellation/handout.md).
- **Next Action**:
  1. Add `Milestone.2.SDI.BI.Video.txt` once Google Drive link is shared.
  2. Begin **Phase 2 / Milestone 3 (IER)** on `milestone/3-inventory`: profile & load original `02_manufacturing`, `03_manufacturer_delivery`, `04_warehouse` baselines into PostgreSQL `raw.*`.

---

### 2026-12-03 — [Phase 1 Milestone 2] Finalized Excel Alignment (`BI.Dynamics`) & Audited Phase 2 (IER) Readiness
- **Branch / Commit**: `main` & `milestone/1-sdi-bi` (`504cad4`)
- **Completed**:
  - Updated 17 cells in `Milestone.1.SDI.BI.Excel.xlsx` (`BI.Dynamics` tab — including Row 53 stakeholder action triggers, Row 41 closed KPIs, Row 69 7-visual mapping, Row 72 synced Monthly Date Slider, Row 78 Refresh `#5` verification, Row 84 clinical color logic) while preserving all 6 DWH tabs and 3 embedded diagrams.
  - Audited Phase 2 / Milestone 3 (IER) instructions against `Pharma_Cold_Chain_DWH_BI_Project_Plan.docx`: confirmed ~25–30% reusable foundation and identified that original `02`/`03`/`04` baseline files have not yet been loaded into `raw.*`.
- **Verified**:
  - Verified zero PowerShell UTF-8 mojibake (`▲`, `▼`, `—`, `↺`), zero `$` expansion, and `Shapes.Count = 3` in `Milestone.1.SDI.BI.Excel.xlsx`.
  - Pushed `504cad4` to `origin/main` and `origin/milestone/1-sdi-bi`.

---

### 2026-12-01 — [Phase 1 Milestone 2] Power BI Desktop Final Polish, Refresh `#0` → `#5` Live Verification, 5-Page PDF Report & `main` Merge
- **Branch / Commit**: `milestone/1-sdi-bi` → merged to `main` (`604ade2` → `3a6ab5e` → `8f68a22` → `cac06b6` → `b71e025` → `4bc011b`)
- **Completed**:
  - **Clean Reset to Refresh `#0`** (`original_baseline_2023_2025`, 36 months, `500,000` sales, `27,216` hospital rows, `$5.97M` NSV, `159` stockout days incl. `9` cold-chain); paused Airflow auto-scheduler to prevent runaway runs.
  - **Upgraded `src/generator.py`**: Started auto-allocation cleanly at `2026-01` and added dynamic `StockoutDays` (1–4d) on severe shortages so both Ambient & Cold-Chain (`Y`) stockouts move realistically in 2026 refreshes.
  - **Upgraded `src/proj_db.py` & `src/bi_publisher.py`**: Added `total_stockout_days` & `otif_pct` to `ops.bi_refresh_log`; added native PostgreSQL `DATE` `month_date` + `quarter_label` to `dim_year_month` and `year_month` to `coldchain_velocity` & `city_sku_action` so the synced Monthly Date Slider filters 100% of both Power BI pages.
  - **Upgraded `dashboards/sdi_measures.tmdl` (34 DAX Measures)**: Added `06 Refresh Deltas` folder (10 measures) computing exact previous-refresh `▲`/`▼` `%` changes with **inverse Red-on-increase / Green-on-decrease** coloring on `Hospital Stockout Days`.
  - **Finalized 2-Page Power BI Dashboard (`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`)**:
    - *Page 1 (`Executive SDI Dashboard`)*: Live `Refresh #5 | 41 Months` header badge, Page Navigator, synced Monthly Date Slider + 5 slicers + `↺ Reset All Filters`, 5 Gestalt KPI cards with delta arrows, Dual-Axis Area Chart, Regional × Channel Stacked Bar, Risk-Ramp Top 5 Hospital Pie, Clinical Top 3 Cold-Chain Donut.
    - *Page 2 (`Operations and Refresh Audit`)*: Synced filters + `↺ Reset All Filters`, 4-Quadrant Hospital Clinical Risk Scatter Matrix (`6.0%` WAPE × `150d` crosshairs + white-backed labels), Clinical Disease Portfolio Treemap (`Disease Short` zero-clip column), and Full-Width RAG City × Medicine SLA Action Report Table (`Number`-based Green/Amber/Blue/Red thresholds sorted `Stockout Days ▼`).
  - **Team Demo Script & Final Docs**: Authored 5-min team script ([`demo/Milestone_2_BI_Demo_Video_Script.md`](demo/Milestone_2_BI_Demo_Video_Script.md)) allocated across Karam, Hamza & Ramz; saved Refresh `#5` Power BI screenshots + 9-task Airflow graph view (`04_airflow_9task_graph_view.png`); rebuilt & visually verified 5-page `Milestone.1.SDI.BI.Report.pdf` (root & `reports/`); updated `README.md` & `docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`; aligned M2 team contributions across README & Report; merged & pushed to `origin/main`.
- **Verified Live Multi-Refresh Progression (`ops.bi_refresh_log`)**:
  - **Refresh `#0`** (`2025-12-31`, 36m): `500,000` sales | `27,216` hosp | `$5,971,058.76` NSV | `6,246,843` unconst | `159` stockouts (`9` CC) | `91.88%` OTIF
  - **Refresh `#1`** (`2026-01-31`, 37m): `510,000` sales | `27,972` hosp | `$6,092,662.97` (`▲ +2.0%`) | `6,451,517` | `713` (`31` CC) | `92.15%` OTIF
  - **Refresh `#2`** (`2026-02-28`, 38m): `520,000` sales | `28,728` hosp | `$6,210,700.77` (`▲ +1.9%`) | `6,656,788` | `1,269` (`48` CC) | `92.34%` OTIF
  - **Refresh `#3`** (`2026-03-31`, 39m): `530,000` sales | `29,484` hosp | `$6,329,319.90` (`▲ +1.9%`) | `6,861,107` | `1,839` (`65` CC) | `92.52%` OTIF
  - **Refresh `#5`** (`2026-05-31`, 41m): `550,000` sales | `30,996` hosp | `$6,567,853.75` (`▲ +1.8%`) | `7,269,962` | `2,967` stockouts | `92.80%` OTIF
- **Issues & Fixes**:
  - *Flat monthly bars in Power BI*: Deleted direct `dim_year → fact` shortcuts and activated `dim_year → dim_year_month → all 4 fact cubes`.
  - *Stale `/opt/airflow/airflow-webserver.pid` blocking `:8080`*: Removed stale PID file and restarted `airflow` container.
  - *Ambient SKUs leaking into Cold-Chain Donut*: Restored visual filter `cold_chain_flag = "Y"`.
  - *Power BI RAG `Percent` percentile trap*: Switched all SLA formatting rules strictly to `Number` decimal thresholds.

---

### 2026-11-28 to 2026-11-29 — [Phase 1 Milestone 2] Gold BI Serving Layer (`mart_sdi.*`), Airflow Task 9 & Power BI Prep
- **Branch / Commit**: `milestone/1-sdi-bi` (`ac52c4f`, `8f381a2`, `729b3b1`)
- **Completed**:
  - Created PostgreSQL Gold BI schema `mart_sdi` + `ops.bi_refresh_log` (`src/proj_db.py`) and atomic Gold publisher `src/bi_publisher.py` (6 conformed dimensions + 4 fact cubes closing all `BI.Dynamics` Row 41 KPI gaps).
  - Extended `dags/phase1_sdi_dag.py` to 9 sequential tasks ending in `publish_bi_mart`.
  - Built early Streamlit + Plotly prototype (`bi_app/app.py`, `:8501`), then transitioned primary BI delivery to Power BI Desktop with `dashboards/pharma_coldchain_theme.json`, `dashboards/sdi_measures.tmdl`, `docs/powerbi/POWERBI_SETUP_GUIDE.md`, and `docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`.
  - Assembled 7-tab `Milestone.1.SDI.BI.Excel.xlsx` and automated `tests/test_bi_mart.py` (5/5 PASS).

---

### 2026-11-18 to 2026-11-22 — [Phase 1 Milestone 1] SDI Data Warehouse & DE Observability Completed & Merged to `main`
- **Branch / Commit**: `milestone/1-sdi` → `main` (`4963a1e`, `6986e15`)
- **Completed**:
  - Profiled all 7 source files (`934,448` rows, `0` duplicate PKs) → `docs/source_profile.json` & `docs/source_data_dictionary.md`.
  - Built 4-container Docker Compose stack (PostgreSQL 15, FastAPI `:8000`, Airflow 2.9.3 `:8080`, Grafana 10.4.2 `:3000`).
  - Built zero-defect 7-domain oversampling generator (`src/generator.py`, `oversampled/DATA_DICTIONARY.md`, `reports/Data_Oversampling_Methodology_Report.pdf`).
  - Hardened batch & streaming ingestion (`src/file_watcher.py`, `src/ingestion_api.py`, `src/raw_loader.py`, `src/stream_ingest.py`) with HTTP 403/422 guards, atomic chunk loads, quarantine, and streaming schema guard (~2.88K ev/s).
  - Built DuckDB Kimball SDI Star Schema (`sql/02_duckdb_star_schema.sql`, `src/transform.py`): 7 dims, 5 role-playing views, 2 incremental facts, 12 validation gates, 14-digit `GTIN14` recovery, true SCD 0/1/2, exact `$0.00` reconciliation.
  - Built 3-tier Query Optimization (`src/query_layer.py`, `sql/03_analytical_queries.sql`): 4 summary tables, 12 OLAP indexes, 43 Hive Parquet partitions, up to **9.4×** verified query speedups (`Q1: 40.01ms → 4.24ms`, `Q3: 28.63ms → 4.08ms`).
  - Built 20-panel Grafana DE Observability dashboard (`dashboards/de_observability_dashboard.json`), simplified + detailed architecture diagrams, Airflow/Grafana guides with screenshots, 5-page `Milestone.1.SDI.DWH.Report.pdf`, `Milestone.1.SDI.DWH.Excel.xlsx`, and `Milestone.1.SDI.DWH.Video.txt`.
- **Verified**:
  - All 5 M1 test suites PASS (`audit_oversampling.py`, `test_ingestion_layer.py` 6/6, `test_storage_layer.py` 5/5, `test_dimensional_model.py` 5/5, `test_query_layer.py` 5/5); 6/6 consecutive all-green Airflow runs.
