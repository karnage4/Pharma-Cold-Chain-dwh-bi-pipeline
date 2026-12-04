# Pharma Cold Supply Chain DWH + BI Pipeline — Master Project Reference

> **Single Source of Truth** for team onboarding, milestone handoffs, architecture decisions, operational runbooks, and future AI/engineering sessions.  
> **Last Updated:** 5 December 2026 | **Active `main` HEAD:** `504cad4`

---

## 1. Project Identity & Team

- **Course:** Intelligent Data Architectures (Fall 2026) — Weightage `30%` + Bonus `3–4%`
- **Repository:** https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline
- **GitHub Profile File:** [`github-profile-link.txt`](github-profile-link.txt) (`https://github.com/karnage4`)
- **Project Goal:** Build an automated, end-to-end **360-degree Pharmaceutical Cold Supply Chain Data Warehouse + Business Intelligence Platform** orchestrated by Apache Airflow, combining three domain Data Marts into a final **Enterprise Fact Constellation** to solve pharmaceutical inventory, cold-chain expiry, and stockout management.

| Member | Student ID | Core Engineering Domain | M1 & M2 Delivered Ownership |
|---|---|---|---|
| **Karam Hussain** | `27857` | Schema Design, Oversampling & BI Blueprint | Kimball Star Schema Excel (`M1`), 7-domain zero-defect generator (`src/generator.py`), `BI.Dynamics` (`M2`), Page 1/2 intros + Page 1 Hospital Risk Pie + Page 2 RAG SLA Action Table |
| **Muhammad Ramz** | `28423` | DuckDB Warehouse, Query Optimization & BI Marts | DuckDB Star Schema (`src/transform.py`, 12 gates, SCD 0/1/2), Query Optimization (`src/query_layer.py`, up to 9.4×), Gold BI Publisher (`src/bi_publisher.py`), Page 1 Filters/5 KPIs + Cold-Chain Donut + Page 2 Disease Treemap |
| **Syed Hamza Ahsan** | `28903` | Docker, FastAPI, Airflow, Grafana & Power BI App | Docker Compose stack, FastAPI batch/stream APIs, 9-task Airflow DAG (`dags/phase1_sdi_dag.py`), 20-panel Grafana DE Observability, Power BI `.pbix` + 34-measure TMDL + Theme, Live Refresh Pipeline, Page 1 Area/Regional Charts + Page 2 Hospital Risk Scatter Matrix |

---

## 2. Master Milestone & Branch Roadmap

| Phase / Submission | Branch | Domains | Target Deadline | Status | Handout File |
|---|---|---|---|---|---|
| **Phase 1 — Milestone 1**<br>*(SDI DWH + DE Observability)* | `milestone/1-sdi` → `main` | `01`, `05`, `06` *(all 7 in ODS)* | 11 Nov 2026 | **100% DONE** (`6986e15`) | [`milestones/m1/handout.md`](milestones/m1/handout.md) |
| **Phase 1 — Milestone 2**<br>*(SDI Business BI & Live Refresh)* | `milestone/1-sdi-bi` → `main` | `mart_sdi.*` + `ops.bi_refresh_log` | 25 Nov 2026 | **99% DONE** (`504cad4`; add `Milestone.2.SDI.BI.Video.txt`) | [`milestones/phase1-m2-bi/handout.md`](milestones/phase1-m2-bi/handout.md) |
| **Phase 2 — Milestone 3**<br>*(Inventory, Expiry & Replenishment — IER DWH + BI)* | `milestone/3-inventory` | `02`, `03`, `04` + conformed `01` | 5 Dec 2026 | **~25–30% DONE** *(shared DE infra ready; 0% IER mart/BI built)* | [`milestones/m2/handout.md`](milestones/m2/handout.md) |
| **Phase 3 — Milestone 4**<br>*(End-to-End Traceability & Cold-Chain IoT Mart + BI)* | `milestone/3-traceability` | `03`, `04`, `07` + conformed `01` | 14 Dec 2026 | **~20% DONE** *(stream API + Grafana Row 2 ready; 0% TCC mart/BI built)* | [`milestones/m3/handout.md`](milestones/m3/handout.md) |
| **Phase 4 — Bonus (4%)**<br>*(Enterprise Fact Constellation & 24/7 Simulation)* | `phase4-constellation` *(planned)* | All 7 domains unified (`01`–`07`) | Final Submission | **PLANNED** | [`milestones/phase4-constellation/handout.md`](milestones/phase4-constellation/handout.md) |

> **Chronological Work & Decision Log:** See [`LOGS.md`](LOGS.md) at the repository root (updated at every checkpoint).

---

## 3. Source Dataset Reference (`Pharma.Supply.Chain.Dataset/`, Mounted `:ro`)

All 7 supplied baseline files (`2023-01` to `2025-12`, `934,448` rows, `0` duplicate PKs) are **strictly read-only** and excluded from Git via `.gitignore`:

| File | Grain & Primary Key | Baseline Rows | Consumed By Phase |
|---|---|---:|---|
| `01_master_data` | 1 SKU (`MedicineID`, 63 medicines, 7 disease categories) | 63 | **Conformed across ALL Phases** |
| `02_manufacturing_data` | 1 Production Batch (`ManufacturingOrderID`) | 561 | **Phase 2 (IER)** + Phase 4 |
| `03_manufacturer_delivery_data` | 1 Shipment Line (`ShipmentID + LineNo`, 897 shipments) | 999 | **Phase 2 (IER)** + **Phase 3 (TCC)** + Phase 4 |
| `04_warehouse_data` | 1 Daily Lot Snapshot (`InventorySnapshotID`, 6 warehouses) | 112,184 | **Phase 2 (IER)** + **Phase 3 (TCC)** + Phase 4 |
| `05_pharmacy_sales_data` | 1 Retail/Hospital/Online Sale (`SalesTransactionID`) | 500,000 | **Phase 1 (SDI)** + Phase 4 |
| `06_hospital_demand_data` | 1 Hospital-Medicine-Month (`HospitalDemandRecordID`, 12 hospitals) | 27,216 | **Phase 1 (SDI)** + Phase 4 |
| `07_iot_streaming_data` | 1 IoT Sensor Reading (`SensorReadingID`, temp/humidity/GPS/shock) | 293,425 | **Phase 3 (TCC)** + M1 Streaming Demo + Phase 4 |

---

## 4. Technical Architecture & Medallion Layers

```
[Read-Only Originals 01..07] + [src/generator.py 2026 Monthly Batches]
        │
        ▼ (File Watcher + FastAPI POST /ingestion/batches & /stream)
[BRONZE — PostgreSQL raw.*]  (Enterprise ODS: all 7 domains landed atomically)
        │
        ▼ (Typed SQL Views + 12 Data Quality Gates + GTIN14 Recovery)
[SILVER — PostgreSQL staging.*]
        │
        ▼ (Incremental Star Schemas, True SCD Type 0/1/2, Hive Parquet, Summary Tables)
[GOLD ANALYTICAL — DuckDB warehouse/*.duckdb + warehouse/parquet/]
        │
        ▼ (Airflow Publish Task — read_only=True DuckDB -> Atomic Postgres Replace)
[GOLD BI SERVING — PostgreSQL mart_sdi.* | mart_ier.* | mart_tcc.* + ops.*_refresh_log]
        │
        ├──► Power BI Desktop (.pbix, Import Mode via localhost:5433, TMDL DAX, ~2s refresh)
        └──► Grafana DE Observability (:3000, live SQL panels over ops.*)
```

### Why PostgreSQL Gold Serving Layer (`mart_*`) Instead of Direct DuckDB → Power BI?
1. **Zero DuckDB Lock Contention:** DuckDB enforces single-writer locks during Airflow transform tasks; reading DuckDB in `read_only=True` mode and publishing into PostgreSQL decouples ETL from BI reads completely.
2. **Native Windows Power BI Connector:** Power BI Desktop connects natively to PostgreSQL (`localhost:5433`) in Import mode (~2s full refresh, full DAX & TMDL support) with zero third-party ODBC driver headaches.

---

## 5. Live Environment, Services & Credentials

| Service | Host URL / Port | Credentials / Connection | Notes |
|---|---|---|---|
| **PostgreSQL 15** | `localhost:5433` *(internal `postgres:5432`)* | DB: `pharma_dwh` \| User: `pharma` \| Pass: `pharma_pass` | Local non-TLS (uncheck *Encrypt connections* in Power BI) |
| **Apache Airflow 2.9.3** | http://localhost:8080 | User: `admin` \| Pass: `ky2bW2xdD73vQ6Sn` *(verify via `cat /opt/airflow/standalone_admin_password.txt`)* | `phase1_sdi_pipeline` (9 tasks; paused after M2 demo) |
| **Grafana 10.4.2** | http://localhost:3000 | Persistent `grafanadata` Docker volume | 4-row / 20-panel DE Observability (`dashboards/de_observability_dashboard.json`) |
| **FastAPI Ingestion API** | http://localhost:8000/docs | `POST /ingestion/batches`, `POST /ingestion/stream`, `GET /health` | Enforces HTTP 403 path guard, HTTP 422 SHA-256 check, `ON CONFLICT` dedupe |
| **Streamlit Prototype** | http://localhost:8501 | `bi_app/app.py` | Retained as early M2 prototype; Power BI Desktop is primary BI tool |

### Operational Runbook & Known Gotchas (Save Hours!)
- **Docker Desktop Path (Windows):** `C:\Users\Hamza Ahsan\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe`
- **NEVER run `docker compose down`** — always use `docker compose stop` / `docker compose start` to preserve Airflow SQLite metadata, Postgres data, and Grafana dashboards.
- **Python Execution:** Python is not installed on the Windows host; run Python scripts inside the Airflow container:
  `docker compose exec -T airflow python /opt/airflow/src/<script>.py` (or pipe host-only test files via `Get-Content -Raw tests/<test>.py | docker compose exec -T airflow python -`).
- **Stale Airflow Webserver PID Lock:** If `:8080` hangs after laptop sleep/Docker restart, run:
  `docker compose exec -T airflow rm -f /opt/airflow/airflow-webserver.pid; docker compose restart airflow`
- **Power BI Star-Schema Date Rule:** Never connect `dim_year` directly to fact tables when `dim_year_month` exists — always wire `dim_year[year] → dim_year_month[year_month] → all fact cubes` (and delete any `dim_season ↔ dim_year_month` loop) to prevent flat/unfiltered charts.
- **Power BI RAG Conditional Formatting Gotcha:** Always set rule unit dropdowns to **`Number`** (using decimals like `0.22`, `0.95`, `0.06`, `0.03`), NEVER `Percent` (which computes column percentile rank in Power BI!).
- **PowerShell UTF-8 Safety:** Always save `.ps1` scripts containing Unicode symbols (`▲`, `▼`, `—`, `↺`) with UTF-8 BOM before running in Windows PowerShell 5.1, and use single-quoted here-strings `@'...'@` so `$` currency values don't expand.
- **PDF Rendering:** Use Edge Headless with `--no-pdf-header-footer` (not deprecated `--print-to-pdf-no-header`) and verify exact page count `<= 5`.
- **Git Discipline:** Never commit `Pharma.Supply.Chain.Dataset/`, runtime `oversampled/*_sched_*.csv` batches, or local-only `demo/Milestone.1.SDI.DWH.Demo.pptx` edits unless explicitly requested; always ask before pushing to GitHub or merging to `main`.

---

## 6. Automated Verification Suite Cheat Sheet (`tests/`)

| Test Suite | Scope | Verified Status |
|---|---|---|
| `tests/audit_oversampling.py` | 7-domain date, expiry, & hospital stock-balance integrity (`0` defects) | **PASS** |
| `tests/test_ingestion_layer.py` | HTTP 403/422 guards, SHA-256 idempotency, quarantine, stream guard (6/6) | **PASS** |
| `tests/test_storage_layer.py` | Typed `staging.*` views & multi-layer `ops.storage_log` telemetry (5/5) | **PASS** |
| `tests/test_dimensional_model.py` | DuckDB Star Schema, `$0.00` reconciliation, `0` orphan FKs, SCD 0/1/2 (5/5) | **PASS** |
| `tests/test_query_layer.py` | Raw == Optimized parity & up to 9.4× speedups across 5 queries (5/5) | **PASS** |
| `tests/test_bi_mart.py` | All 10 `mart_sdi.*` tables, `$0.00` commercial & 0-pack clinical parity, Row 41 KPIs, monotonic `ops.bi_refresh_log` (5/5) | **PASS** |
| `tests/test_ier_dwh.py` *(Phase 2)* | IER Star Schema grains, `02`/`03`/`04` reconciliation, FEFO/expiry calculations | *Planned (M3)* |
| `tests/test_ier_bi_mart.py` *(Phase 2)* | `mart_ier.*` reconciliation & 2× live refresh monotonicity | *Planned (M3)* |
| `tests/test_tcc_mart.py` *(Phase 3)* | Traceability & IoT excursion/latency reconciliation & 2× live refresh | *Planned (M4)* |

---

## 7. Key Repository Artifacts Directory

- **Phase 1 — Milestone 1 (SDI DWH):** `Milestone.1.SDI.DWH.Report.pdf`, `Milestone.1.SDI.DWH.Excel.xlsx`, `Milestone.1.SDI.DWH.Video.txt`, `reports/Data_Oversampling_Methodology_Report.pdf`, `oversampled/DATA_DICTIONARY.md`, `dashboards/de_observability_dashboard.json`, `docs/architecture/`, `docs/airflow/`, `docs/grafana/`
- **Phase 1 — Milestone 2 (SDI BI):** `Milestone.1.SDI.BI.Report.pdf`, `Milestone.1.SDI.BI.Excel.xlsx`, `dashboards/Milestone.1.SDI.BI.Dashboard.pbix`, `dashboards/sdi_measures.tmdl`, `dashboards/pharma_coldchain_theme.json`, `docs/powerbi/POWERBI_SETUP_GUIDE.md`, `docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`, `docs/powerbi/screenshots/`, `demo/Milestone_2_BI_Demo_Video_Script.md` *(Pending: `Milestone.2.SDI.BI.Video.txt`)*
- **Phase 2 — Milestone 3 (IER DWH + BI — Upcoming):** `Milestone.3.Report.pdf`, `Milestone.3.IER.DWH.Excel.xlsx`, `Milestone.3.IER.BI.Excel.xlsx`, `Milestone.3.IER.DWH.BI.Video.txt`, `dashboards/Milestone.3.IER.BI.Dashboard.pbix`, `dashboards/ier_measures.tmdl`, `dags/phase2_ier_dag.py`, `src/ier_transform.py`, `src/ier_query_layer.py`, `src/ier_bi_publisher.py`
- **Phase 3 — Milestone 4 (Traceability & IoT — Upcoming):** `dags/phase3_tcc_dag.py`, `src/tcc_transform.py`, `src/tcc_bi_publisher.py`, `dashboards/Milestone.4.TCC.BI.Dashboard.pbix`, report/excel/video deliverables
- **Phase 4 — Bonus (Enterprise Fact Constellation — Upcoming):** Master orchestrated DAG, 24/7 multi-threaded simulator, unified 360° Power BI Enterprise Dashboard & unified Grafana DE Observability
