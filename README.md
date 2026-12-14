# Pharma Cold Supply Chain — Automated Data Warehouse & BI Pipeline

**Course:** Intelligent Data Architectures (Fall 2026)  
**Repository:** https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline  
**GitHub Profile Link File:** [`github-profile-link.txt`](github-profile-link.txt) (`https://github.com/karnage4`)

An end-to-end, containerized **Pharmaceutical Cold Supply Chain Automated Data Warehouse, DE Observability & Executive Business Intelligence Pipeline** built across **PostgreSQL 15, FastAPI, DuckDB, Apache Airflow 2.9.3, Grafana 10.4.2, and Power BI Desktop**.

### Project Scope & Roadmap
- **Phase 1 — Milestone 1 (Completed & Verified on `main` / `milestone/1-sdi`)**: **Sales & Demand Intelligence (SDI) Data Warehouse** — automated 7-domain oversampling, hardened batch & streaming ingestion, PostgreSQL Enterprise ODS & typed staging, DuckDB Kimball Star Schema (7 dimensions, 5 role-playing views, 2 incremental facts, true SCD Type 0/1/2, 12 validation gates), analytical query optimization (4 summary tables, 12 OLAP indexes, 43 Hive Parquet partitions, up to **9.4×** speedups), scheduled Apache Airflow DAG, and 20-panel Grafana Data Engineering observability.
- **Phase 1 — Milestone 2 (Completed & Verified on `milestone/1-sdi-bi`)**: **SDI Business Intelligence & Live Refreshing** — full Medallion **PostgreSQL Gold BI Serving Layer** (`mart_sdi.*` — 6 conformed slicer dimensions + 4 monthly-grain fact cubes + `ops.bi_refresh_log`), Airflow Task 9 (`publish_bi_mart`), dynamic Ambient & Cold-Chain stockout synthesis (`src/generator.py`), and a **2-Page Executive & Operational Power BI Desktop Application** (`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`, 34 version-controlled DAX measures in TMDL, live previous-refresh Green/Red delta triangles with inverse stockout logic, synced Monthly Date Slider, 4-quadrant Hospital Risk Matrix, Clinical Disease Treemap, and RAG SLA Action Report). Verified across **Refresh `#0` → `#5`** (`36 → 41 months`, `500k → 550k` sales, `$5.97M → $6.57M` NSV, **`$0.00`** DuckDB-to-BI reconciliation variance).
- **Phase 2 — Milestone 3 (Completed & Verified on `milestone/3-inventory`)**: **Inventory, Expiry & Replenishment (IER) Data Mart & BI Dashboard** — upstream manufacturing (`02`), inbound carrier delivery (`03`), and daily warehouse lot inventory (`04`) conformed with `dim_medicine`, `dim_date` (`2023–2029`), and `dim_location` inside isolated `warehouse/ier.duckdb` (8 dims × 3 facts, 5 role-playing views, `0` orphan FKs), 4 OLAP summary tables (**2.29×–7.38×** speedups), Hive-partitioned Parquet (**4.92×** compression), dedicated **8-task Airflow DAG (`phase2_ier_pipeline`, 5/5 green runs)**, semi-additive PostgreSQL Gold BI mart (`mart_ier.*` + `ops.ier_refresh_log`), and a **2-Page Power BI Desktop PBIP/PBIR Control Tower** (`dashboards/Milestone.3.IER.BI.Dashboard.pbip`, 41 DAX measures, left synced checkbox filter rail + Time Slider, RAG Action Workbench). Verified live through **Refresh `#0` → `#4` (`36 → 40 months`, `112,184 → 126,184` warehouse rows, `$5.44M` EOM stock, `$2.25M` 90d risk, `$0.00` drift)**.
- **Phase 3 — Milestone 4 (Completed & Verified on `milestone/4-traceability`)**: **End-to-End Traceability & Cold-Chain Performance (EET) Data Mart & BI Dashboard** — unifies `07_iot_streaming_data.csv` (`293,425 → 308,884` sensor readings across `891+` IoT loggers), `03_manufacturer_delivery_data.csv` (`1,239` lines), `04_warehouse_data.csv` (`126,184` lots), and conformed `01_master_data.xlsx` inside isolated `warehouse/eet.duckdb` (`9 dims × 3 facts`, 5 role-playing views, `0` orphan FKs across 15 checks), dynamic temperature/humidity/shock validation uncovering **345 IoT-breached shipments missed by static ERP**, Hourly Thermal Exposure summary table (up to **7.90×** faster), Hive Parquet (**3.50×** smaller), high-frequency 8-task Airflow DAG (`phase3_eet_pipeline`, 2/2 green live runs), Gold BI mart (`mart_eet.*` + `ops.eet_refresh_log`, **`$0.00` freight & `0` excursion drift**), and a **2-Page Blue-Themed Power BI Desktop PBIP App** (`dashboards/Milestone.4.EET.BI.Dashboard.pbip`, 38 DAX measures, Reset Filters bookmark, Thermal Heatmap & RAG QA Compliance Queue).
- **Phase 4 — Milestone 5 Bonus (Completed & Verified on `milestone/5-EFC-bonus`)**: **All Integrated (AI) Enterprise Fact Constellation** — unifies all 3 specialized marts (`sdi.duckdb` + `ier.duckdb` + `eet.duckdb`) into one canonical Kimball Enterprise Fact Constellation (`warehouse/efc.duckdb`: **15 dimensions × 6 fact tables = 1,057,521 rows**, **7 role-playing date views**, **34/34 zero-orphan FKs**, **`$0.00` cross-mart financial drift**), **4 multi-fact OLAP summaries** (up to **20.06×** faster), **125 Hive Snappy Parquet partitions** (**2.21×** smaller), a **5-thread 24/7 concurrent operations simulator** (`src/efc_realtime_simulator.py`, `22,046` events/run), a consolidated **Master Airflow DAG** (`dags/phase4_efc_master_dag.py` with cross-mart `PythonSensor`, 3-minute SLAs & exponential backoff retries, `2/2` green live runs), PostgreSQL Gold 360 mart (`mart_efc.*` + `ops.efc_refresh_log`), and a **3-Page Blue Power BI Desktop Control Tower** (`dashboards/Milestone.5.AI.BI.Dashboard.pbip`, 48 DAX measures, **4 Speedometer SLA Gauges**, 11 non-repeated visual types, `0` overlaps).

---

## Phase 4 — Milestone 5 Bonus Deliverables (All Integrated Enterprise Fact Constellation)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **1** | **Project Report PDF (≤ 5 pages)** | [`Milestone.5.Report.pdf`](Milestone.5.Report.pdf) *(also in [`reports/`](reports/Milestone.5.Report.pdf))* | Complete (5 pages exact — Unified DE/Grafana/Airflow analysis, 7 AI DWH & BI problems/solutions, Constellation ERD & 3-Page 360 BI architecture) |
| **2** | **AI DWH & BI Excel Workbooks** | [`Milestone.5.AI.DWH.Excel.xlsx`](Milestone.5.AI.DWH.Excel.xlsx) · [`Milestone.5.AI.BI.Excel.xlsx`](Milestone.5.AI.BI.Excel.xlsx) | Complete (7 DWH sheets + 25 M2-style `BI.Dynamics` + 4 Constellation/360 visuals, `0` em-dashes) |
| **3** | **3-Page Blue Power BI 360 App** | [`dashboards/Milestone.5.AI.BI.Dashboard.pbip`](dashboards/Milestone.5.AI.BI.Dashboard.pbip) *(+ `.Report/`, `.SemanticModel/`, [`ai_measures.tmdl`](dashboards/ai_measures.tmdl))* | Complete & Validated (48 DAX measures, 4 Speedometer Gauges, 11 distinct visual types, 62 JSON / `0` errors / `0` overlaps) |
| **4** | **Master DAG, 24/7 Simulator & DWH Code** | [`dags/phase4_efc_master_dag.py`](dags/phase4_efc_master_dag.py) · [`src/efc_*.py`](src/) · [`sql/10..11_efc_*.sql`](sql/) · [`tests/test_efc_*.py`](tests/) | Complete (`2/2` live Master runs green, `34/34` FK checks `0` orphans, `$0.00` drift, `20.06×` OLAP speedup) |
| **5** | **Demo PPT, Script & Setup Guide** | [`demo/Milestone.5.AI.DWH.BI.Demo.pptx`](demo/Milestone.5.AI.DWH.BI.Demo.pptx) · [`demo/Milestone_5_AI_Demo_Video_Script.md`](demo/Milestone_5_AI_Demo_Video_Script.md) · [`docs/powerbi/AI_POWERBI_SETUP_GUIDE.md`](docs/powerbi/AI_POWERBI_SETUP_GUIDE.md) | Complete (9-slide deck + chronological 3-speaker 5-min demo script) |
| **6** | **Demo Video (max 5 mins)** | [`Milestone.5.AI.DWH.BI.Video.txt`](Milestone.5.AI.DWH.BI.Video.txt) ([Watch on Google Drive](https://drive.google.com/file/d/1ipHrQVEZ5CmppXPtfpMeReTTFNk347ul/view)) | Video link provided |

**Packaged submissions:** [`deliverables/m1/`](deliverables/m1/), [`deliverables/m2/`](deliverables/m2/), [`deliverables/m3/`](deliverables/m3/), [`deliverables/m4/`](deliverables/m4/), and [`deliverables/m5/`](deliverables/m5/). M5 includes both updated Excel workbooks, the five-page report, and the video link file.

### Power BI Desktop — Phase 4 Enterprise 360 Control Tower (Live `Refresh #2 | 46 Months`)

#### Page 1 — `360` (Enterprise Supply-to-Demand Control Tower: 5 Bold KPIs + 4 Charts)
![Power BI Page 1 Enterprise 360](docs/powerbi/screenshots/efc/01_efc_powerbi_page1_360.jpg)

#### Page 2 (`Supply` — Speedometer Gauges, 63-SKU Scatter & RAG Action Table) & Page 3 (`Cold` — Compliance/DE Speedometers, Heatmap & Triage Funnel)

| Page 2 — `Supply` (2 Speedometers + 3 Charts) | Page 3 — `Cold` (2 Speedometers + 4 Unique Charts) |
|---|---|
| ![Power BI Page 2 Supply](docs/powerbi/screenshots/efc/02_efc_powerbi_page2_supply.jpg) | ![Power BI Page 3 Cold Ops](docs/powerbi/screenshots/efc/03_efc_powerbi_page3_cold.jpg) |

### Unified Enterprise Fact Constellation (15 Dimensions × 6 Facts — 1,057,521 Rows)
![Enterprise Fact Constellation](docs/bi_prototype/efc_star_schema.png)

### Master Apache Airflow DAG — `phase4_efc_master_pipeline` (8 Tasks, PythonSensor, SLAs & 2/2 Green Runs)

| 8-Task Master Graph (`7` PythonOperators + `1` PythonSensor, `*/5 * * * *`) | Grid & Run Details (`2/2` Success, Cross-Mart Readiness Gate) |
|---|---|
| ![Airflow Master EFC 8-Task Graph](docs/powerbi/screenshots/efc/04_efc_airflow_graph.png) | ![Airflow Master EFC Grid & Details](docs/powerbi/screenshots/efc/05_efc_airflow_details.png) |

### Grafana DE Observability — Live Unified Batch & IoT Streaming Telemetry (`localhost:3000`)
![Grafana DE Observability Unified](docs/powerbi/screenshots/efc/06_efc_grafana_observability.jpg)

### Verified Live Enterprise 360 Multi-Refresh Progression (`ops.efc_refresh_log` — 5-Thread 24/7 Simulator)

| Refresh | Master Run Label | Mos | Sales | Hospital | Wh Lots | Deliv | Mfg | IoT Reads | Net Sales ($) | EOM Stock ($) | 90d Risk ($) | Compliance % | OTIF % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`#0`** | `efc_baseline_360` | 42 | 560,000 | 31,752 | 126,184 | 1,239 | 681 | 293,425 | `$6,687,556.15` | `$4,610,912.00` | `$382,799.00` | 99.63% | 87.33% |
| **`#1`** | `efc_dag_20261201T000000` | 44 | 570,000 | 32,508 | 129,684 | 1,299 | 711 | 301,252 | `$6,807,645.67` | `$4,110,839.00` | `$514,964.20` | 99.61% | 86.14% |
| **`#2`** | `efc_dag_20261202T000000` | **46** | **580,000** | **33,264** | **133,184** | **1,359** | **741** | **309,073** | **`$6,927,929.77`** | **`$5,544,278.90`** | **`$278,578.60`** | **99.60%** | **85.50%** |

---

## Phase 3 — Milestone 4 Submission Deliverables (EET Traceability & Cold-Chain Performance)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **1** | **Project Report PDF (≤ 5 pages)** | [`Milestone.4.Report.pdf`](deliverables/m4/Milestone.4.Report.pdf) *(also in [`reports/`](reports/Milestone.4.Report.pdf))* | Complete (5 pages exact — live Grafana DE, 5-min Airflow DAG code & screenshots, 7 EET problems/solutions, ERD Star Schema & live Power BI screenshots) |
| **2** | **EET DWH & BI Excel Workbooks** | [`Milestone.4.EET.DWH.Excel.xlsx`](deliverables/m4/Milestone.4.EET.DWH.Excel.xlsx) · [`Milestone.4.EET.BI.Excel.xlsx`](deliverables/m4/Milestone.4.EET.BI.Excel.xlsx) | Complete (7 DWH sheets + 25 M2-style `BI.Dynamics` + 4 EET architecture/BI visuals, `0` em-dashes, `0` leaks) |
| **3** | **2-Page Blue Power BI EET App** | [`dashboards/Milestone.4.EET.BI.Dashboard.pbip`](dashboards/Milestone.4.EET.BI.Dashboard.pbip) *(+ `.Report/`, `.SemanticModel/`, [`eet_measures.tmdl`](dashboards/eet_measures.tmdl))* | Complete & Live Verified (`Refresh #2 \| 39 Months`, 38 DAX measures, 20 `1:*` links, left synced filter rail + Reset button, 4 charts P1 + 3 charts P2, `0` overlaps) |
| **4** | **All EET DWH, Airflow & Test Code** | [`dags/phase3_eet_dag.py`](dags/phase3_eet_dag.py) · [`sql/07..09_eet_*.sql`](sql/) · [`src/eet_*.py`](src/) · [`tests/test_eet_*.py`](tests/) | Complete (**5-min auto-refresh `*/5 * * * *`**, `2/2` live Airflow runs green, `15/15` FK checks `0` orphans, `$0.00` drift, `3.50×` Parquet compression) |
| **5** | **Demo PPT, Script & Setup Guide** | [`demo/Milestone.4.EET.DWH.BI.Demo.pptx`](demo/Milestone.4.EET.DWH.BI.Demo.pptx) · [`demo/Milestone_4_EET_Demo_Video_Script.md`](demo/Milestone_4_EET_Demo_Video_Script.md) · [`docs/powerbi/EET_POWERBI_SETUP_GUIDE.md`](docs/powerbi/EET_POWERBI_SETUP_GUIDE.md) | Complete (8-slide deck + chronological 3-speaker 5-min demo script) |
| **6** | **Demo Video (max 5 mins)** | [`Milestone.4.EET.DWH.BI.Video.txt`](deliverables/m4/Milestone.4.EET.DWH.BI.Video.txt) ([Watch on Google Drive](https://drive.google.com/file/d/1hfNYj1Wv-oD_gI-MdrwkCF4zKRUKc_xs/view?usp=sharing)) | Video link provided |

### Power BI Desktop — Phase 3 EET Control Tower (Live `Refresh #2 | 39 Months`)

#### Page 1 — `EET Overview` (Cold-Chain Compliance, Excursions & Thermal Heatmap)
![Power BI Page 1 EET Overview](docs/powerbi/screenshots/eet/01_eet_powerbi_page1_overview.jpg)

- **Left Synced Filter Rail**: Page Navigator (`EET Overview` / `Compliance`), 1-click **`↺ Reset Filters`** button, horizontal **Time Period Slider**, and 4 clean tickbox filters (`Region`, `Storage Regime`, `Asset Type`, `Alert Severity` — no `Select all`).
- **5 Centered Executive KPI Cards + Live Deltas**: **Compliance (`99.60%`)**, **Total Excursions (`1,244`)**, **Critical Breaches (`475`)**, **Thermal Exposure (`2,732.0 hrs`)**, and **Carrier OTIF (`87.33%`)** with live red/green arrows vs. previous refresh + top-right **`↺ Refresh #2 | 39 Months`** badge.
- **4 Interactive Visuals**: (1) *Monthly Excursion Events (Temp, Humidity, Shock) vs. Compliance %*, (2) *Root-Cause Donut* (`Temp Excursion 57.56%`, `Transit Shock / Impact 29.82%`, `Temp + Humidity 12.62%`), (3) *Regional Hub Load Bar* (`Midwest 219`, `New England 216`), and (4) *Hub × Time-Band Thermal Heatmap* (`06-11 Morning` peak `330`).

#### Page 2 — `Compliance` (Carrier OTIF Efficiency & QA Compliance Workbench)
![Power BI Page 2 Compliance](docs/powerbi/screenshots/eet/02_eet_powerbi_page2_compliance.jpg)

- **4 Centered Operational KPI Cards**: **Temp Breaches (`873`, `70.2%`)**, **Humidity Breaches (`157`, Peak `30.3 °C`)**, **Shock Breaches (`440`, `345` IoT-breached shipments)**, and **Total Freight Spend (`$3,437,159`, `56.8 hrs` avg transit)**.
- **3 Operational Visuals**: *Carrier Freight Spend vs. Delivery OTIF %* (flagging `Continental 84.7%` and `BlueLine 84.8%` below 90% SLA), *Top Storage Zones & Vehicles by Thermal Exposure* (`WH001-COLD-01 159h`, `WH002-COLD-01 153h`), and the full-width RAG-shaded **End-to-End Traceability & Regulatory QA Compliance Report Table**.

### Phase 3 EET Multi-Fact Star Schema (9 Dimensions × 3 Facts)
![Phase 3 EET Multi-Fact Star Schema](docs/bi_prototype/eet_star_schema.png)

### Apache Airflow — `phase3_eet_pipeline` (Automated 5-Minute Refresh, 8 Tasks, 2/2 Green Runs)

To satisfy the high-frequency cold-chain telemetry requirement, [`dags/phase3_eet_dag.py`](dags/phase3_eet_dag.py#L55-L73) implements an **automated 5-minute refresh schedule (`schedule="*/5 * * * *"`)** with `catchup=False` and `is_paused_upon_creation=True` (paused safely by default until toggled active in the Airflow UI):

```python
with DAG(
    dag_id="phase3_eet_pipeline",
    start_date=datetime(2026, 11, 1),
    schedule="*/5 * * * *",        # Automated 5-minute micro-batch + live IoT refresh
    is_paused_upon_creation=True,  # Unpause toggle in Airflow UI to run automatically every 5 mins
    catchup=False,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=15)},
    tags=["milestone4", "phase3", "eet", "traceability", "iot", "dwh", "bi"],
) as dag:
    t_init >> t_gen >> t_stream >> t_reg >> t_load >> t_trf >> t_qry >> t_bi
```

| 8-Node Modular Graph View (`Schedule: */5 * * * *`) | Grid & Run Details (`2/2` Green Runs, 8 PythonOperators) |
|---|---|
| ![Airflow EET 8-Task Graph](docs/powerbi/screenshots/eet/04_eet_airflow_8task_graph.png) | ![Airflow EET Grid & Details](docs/powerbi/screenshots/eet/03_eet_airflow_grid_details.png) |

### Grafana DE Observability — Live Cross-Phase Pipeline Health (`localhost:3000`)

| Batch Ingestion (211 Batches, 98.6%, 1.18s) & IoT Stream (2.62K ops/s, 300 ms) | Storage (1.48M Rows, 607 MB) & DuckDB Query Optimization (912 Queries, 3.93 ms) |
|---|---|
| ![Grafana Batch & IoT Streaming](docs/powerbi/screenshots/eet/05_eet_grafana_batch_stream.jpg) | ![Grafana Storage & Query Speedups](docs/powerbi/screenshots/eet/06_eet_grafana_storage_query.jpg) |

### Verified Live EET Multi-Refresh Progression (`ops.eet_refresh_log` — 36 → 39 Months)

| Refresh | Airflow Run Label | Coverage | Mos | IoT Reads | Excursions | Critical | Exposure (hrs) | Compliance % | Carrier OTIF % | Freight Spend |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`#0`** | `eet_baseline_2023_2025` | `2023-01 → 2025-12` | 36 | 293,425 | 1,100 | 371 | 2,500.0 | 99.63% | 87.33% | `$3,437,158.85` |
| **`#1`** | `eet_dag_20261201T000000` | `2023-01 → 2026-12` | 38 | 301,132 | 1,169 | 425 | 2,616.0 | 99.61% | 87.33% | `$3,437,158.85` |
| **`#2`** | `eet_dag_20261202T000000` | `2023-01 → 2027-01` | **39** | **308,884** | **1,244** | **475** | **2,732.0** | **99.60%** | **87.33%** | **`$3,437,158.85`** |

---

## Group Members & Contributions

| Group Member | Student ID | Assigned Role & Detailed Technical Contributions (M1 + M2 Aligned to Demo) |
|---|---|---|
| **Karam Hussain** | `27857` | **M1:** Kimball SDI Star Schema, bus matrix, SCD 0/1/2 policy ([`Milestone.1.SDI.DWH.Excel.xlsx`](deliverables/m1/Milestone.1.SDI.DWH.Excel.xlsx)), 7-domain oversampling ([`src/generator.py`](src/generator.py), [`oversampled/DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md)).<br>**M2:** Completed the 25-prompt `BI.Dynamics` workbook ([`Milestone.2.SDI.BI.Excel.xlsx`](deliverables/m2/Milestone.2.SDI.BI.Excel.xlsx)), dynamic 2026 stockout synthesis, and both **Page 1 & Page 2 introductions** + **Page 2 synced filters**; designed **Page 1 Bottom-Left** (*Hospital Shortage Risk Days* Pie) and **Page 2 Bottom** (*City × Medicine RAG SLA Action Report* table), and co-validated the live 2× Airflow-to-Power BI refresh workflow.<br>**M3 (Phase 2 IER):** Designed 8-dim × 3-fact IER Star Schema ([`sql/05_ier_star_schema.sql`](sql/05_ier_star_schema.sql)), coherent `02`/`03`/`04` synthetic generators, `>85%` overstock & 5-tier SLA rules, and both [`Milestone.3.IER.DWH.Excel.xlsx`](deliverables/m3/Milestone.3.IER.DWH.Excel.xlsx) & [`Milestone.3.IER.BI.Excel.xlsx`](deliverables/m3/Milestone.3.IER.BI.Excel.xlsx) workbooks.<br>**M4 (Phase 3 EET):** Designed 9-dim × 3-fact EET Constellation Star Schema ([`sql/08_eet_star_schema.sql`](sql/08_eet_star_schema.sql)), dynamic temperature/humidity/shock SLA rules, and both [`Milestone.4.EET.DWH.Excel.xlsx`](deliverables/m4/Milestone.4.EET.DWH.Excel.xlsx) & [`Milestone.4.EET.BI.Excel.xlsx`](deliverables/m4/Milestone.4.EET.BI.Excel.xlsx) workbooks. |
| **Muhammad Ramz** | `28423` | **M1:** DuckDB analytical Star Schema ([`sql/02_duckdb_star_schema.sql`](sql/02_duckdb_star_schema.sql), [`src/transform.py`](src/transform.py), 12 validation gates, `$0.00` reconciliation) and 3-tier query optimization ([`src/query_layer.py`](src/query_layer.py), up to **9.4×** speedups).<br>**M2:** Engineered the PostgreSQL Gold BI Publisher ([`src/bi_publisher.py`](src/bi_publisher.py) — 6 conformed dimensions + 4 monthly fact cubes) and BI verification suite ([`tests/test_bi_mart.py`](tests/test_bi_mart.py)); owned **Page 1 Global Filters & 5 Gestalt KPI Cards** (Monthly Date Slider, live Green/Red & inverse Stockout delta arrows, Row 41 closed KPIs), **Page 1 Bottom-Right** (*Top 3 Cold-Chain 2–8 °C Medicines* Donut), and **Page 2 Top-Right** (*Disease Portfolio Treemap* with `Disease Short` cross-filtering).<br>**M3 (Phase 2 IER):** Built Silver typed staging ([`sql/04_ier_typed_staging.sql`](sql/04_ier_typed_staging.sql)), DuckDB IER ETL ([`src/ier_transform.py`](src/ier_transform.py)), 4 OLAP summary tables + Hive Parquet ([`src/ier_query_layer.py`](src/ier_query_layer.py), **2.29×–7.38×** speedups), Kimball semi-additive BI publisher ([`src/ier_bi_publisher.py`](src/ier_bi_publisher.py)), and IER automated test suites ([`tests/test_ier_dwh.py`](tests/test_ier_dwh.py), [`tests/test_ier_bi_mart.py`](tests/test_ier_bi_mart.py)).<br>**M4 (Phase 3 EET):** Built Silver dynamic range validation ([`sql/07_eet_typed_staging.sql`](sql/07_eet_typed_staging.sql)), DuckDB EET ETL ([`src/eet_transform.py`](src/eet_transform.py)), Hourly Thermal Exposure OLAP & Hive Parquet ([`src/eet_query_layer.py`](src/eet_query_layer.py), **7.90×** speedup / **3.50×** smaller), Gold BI publisher ([`src/eet_bi_publisher.py`](src/eet_bi_publisher.py)), and EET test suites ([`tests/test_eet_dwh.py`](tests/test_eet_dwh.py), [`tests/test_eet_bi_mart.py`](tests/test_eet_bi_mart.py)). |
| **Syed Hamza Ahsan** | `28903` | **M1:** Containerized stack ([`docker-compose.yml`](docker-compose.yml)), FastAPI batch/streaming ingestion, Apache Airflow DAG, PostgreSQL `ops.*` telemetry, and 20-panel Grafana DE Observability ([`dashboards/de_observability_dashboard.json`](dashboards/de_observability_dashboard.json)).<br>**M2:** Extended Airflow to **9 tasks** (`publish_bi_mart` in [`dags/phase1_sdi_dag.py`](dags/phase1_sdi_dag.py)), upgraded `ops.bi_refresh_log` ([`src/proj_db.py`](src/proj_db.py)), executed the **live 2× Airflow → Power BI refresh pipeline**, built the Power BI semantic model + 34-measure TMDL ([`dashboards/sdi_measures.tmdl`](dashboards/sdi_measures.tmdl)) & theme JSON, and owned **Page 1 Top-Left & Top-Right** (*Monthly NSV & Margin Area Chart* + *Regional × Channel Stacked Bar*) and **Page 2 Top-Left** (*Hospital Clinical Risk Matrix* 4-quadrant Scatter Chart).<br>**M3 (Phase 2 IER):** Orchestrated the 8-task [`dags/phase2_ier_dag.py`](dags/phase2_ier_dag.py) Airflow DAG (`5/5` green runs, `36 → 40 months`), integrated IER telemetry into Grafana DE Observability, and built/polished the 2-page Power BI PBIP/PBIR IER Control Tower ([`dashboards/Milestone.3.IER.BI.Dashboard.pbip`](dashboards/Milestone.3.IER.BI.Dashboard.pbip), 41 DAX measures, synced left checkbox rail + Time Slider, RAG Action Workbench).<br>**M4 (Phase 3 EET):** Engineered the 8-task **5-minute auto-refresh** [`dags/phase3_eet_dag.py`](dags/phase3_eet_dag.py) (`*/5 * * * *`) + [`src/eet_generator.py`](src/eet_generator.py), verified Grafana DE Observability for Phase 3, and built/polished the 2-page Blue-Themed Power BI EET Control Tower ([`dashboards/Milestone.4.EET.BI.Dashboard.pbip`](dashboards/Milestone.4.EET.BI.Dashboard.pbip), 38 DAX measures, Reset Filters button, Thermal Heatmap & QA Compliance Table). |

---

## Phase 2 — Milestone 3 Submission Deliverables (IER DWH & BI)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **1** | **Project Report PDF (≤ 5 pages)** | [`Milestone.3.Report.pdf`](deliverables/m3/Milestone.3.Report.pdf) *(also in [`reports/`](reports/Milestone.3.Report.pdf))* | Complete (5 pages exact — Grafana DE analysis, 7 IER DWH & BI problems/solutions, live Airflow & Refresh `#4` Power BI screenshots) |
| **2** | **IER DWH & BI Excel Workbooks** | [`Milestone.3.IER.DWH.Excel.xlsx`](deliverables/m3/Milestone.3.IER.DWH.Excel.xlsx) · [`Milestone.3.IER.BI.Excel.xlsx`](deliverables/m3/Milestone.3.IER.BI.Excel.xlsx) | Complete (7 DWH sheets + 25-prompt `BI.Dynamics` + 4 embedded IER architecture/BI diagrams) |
| **3** | **2-Page Power BI IER Dashboard** | [`dashboards/Milestone.3.IER.BI.Dashboard.pbix`](dashboards/Milestone.3.IER.BI.Dashboard.pbix) · [`Milestone.3.IER.BI.Dashboard.pbip`](dashboards/Milestone.3.IER.BI.Dashboard.pbip) *(+ `.Report/`, `.SemanticModel/`, [`ier_measures.tmdl`](dashboards/ier_measures.tmdl))* | Complete & Live Verified (`Refresh #4 \| 40 Months`, 41 DAX measures, 15 `1:*` relationships, left checkbox rail + Time Slider, RAG Action Workbench) |
| **4** | **All IER DWH, Airflow & Test Code** | [`dags/phase2_ier_dag.py`](dags/phase2_ier_dag.py) · [`sql/04..06_ier_*.sql`](sql/) · [`src/ier_*.py`](src/) · [`tests/test_ier_*.py`](tests/) | Complete (`5/5` green Airflow runs, `0` orphan FKs, `$0.00` DuckDB ↔ `mart_ier.*` drift, `4.92×` Parquet compression) |
| **5** | **Demo Video (`Milestone.3.IER.DWH.BI.Video`, ≤ 5 mins)** | [`Milestone.3.IER.DWH.BI.Video.txt`](deliverables/m3/Milestone.3.IER.DWH.BI.Video.txt) ([Watch on Google Drive](https://drive.google.com/file/d/11j287Nyw8xEf5l3h8ZroxWFp0tMk1xq5/view?usp=drive_link)) | Video link provided |

### Power BI Desktop — Phase 2 IER Control Tower (Before vs. After Live 2× Refresh)

#### Page 1 — `IER Overview` (Pre-Refresh `Refresh #2 | 38 Months` → Post-2×-Refresh `Refresh #4 | 40 Months`)

| Pre-Refresh (`Refresh #2 \| 38 Months` — thru `2026-02`) | Post 2× Live Refresh (`Refresh #4 \| 40 Months` — thru `2026-04`) |
|---|---|
| ![Power BI Page 1 Pre-Refresh #2](docs/powerbi/screenshots/ier/00_ier_powerbi_page1_prerefresh_r2.jpg) | ![Power BI Page 1 Post-Refresh #4](docs/powerbi/screenshots/ier/01_ier_powerbi_page1_overview.jpg) |

- **Left Synced Filter Rail**: Page Navigator (`IER Overview` / `Action Queue`), horizontal **Time Period Slider** (`1/01/2023 – 1/04/2026`), and 4 tickbox filters (`Region`, `Storage Regime`, `Expiry Risk Band`, `Warehouse Hub`).
- **5 Executive KPI Cards with Live Refresh Deltas**: **Ending Inventory Value (`$5.44M` Kimball semi-additive EOM)**, **At-Risk 90d Value (`$2.25M`)**, **Stockout Events (`906`)**, **FEFO Compliance (`96.34%`)**, and **Delivery OTIF (`87.49%`)**, paired with the top-right **`↺ Refresh #4 | 40 Months`** badge.
- **4 Interactive Executive Visuals**: (1) *Monthly Stockout & Overstock Events vs. FEFO Compliance %*, (2) *30 / 60 / 90-Day Near-Expiry Risk ($) by Storage Regime*, (3) *Regional Warehouse Hub 90d & 30d Expiry Exposure*, and (4) *Near-Expiry 90d Risk ($) by Disease Category* Treemap.

#### Page 2 — `Action Queue` (Replenishment OTIF, Mfg Yield & RAG Action Workbench)
![Power BI Page 2 Action Queue](docs/powerbi/screenshots/ier/02_ier_powerbi_page2_action_queue.jpg)

- **4 Operational KPI Cards**: **Overstock Events (`5,258`, `4.17%`)**, **Avg Bin Utilization (`47.5%`, `693.2d` avg DTE)**, **Avg Dock-to-Stock (`0.07 hrs`, `97.03%` pick accuracy)**, and **Mfg Batch Yield (`97.22%`, `24.7d` avg lead time)**.
- **Upstream Reliability & Prescriptive Dispatch**: *Inbound Carrier Freight Spend vs. Delivery OTIF %* (flagging `BlueLine Healthcare Freight` below 85% vs. 90% SLA), zoomed `94%–100%` *Manufacturing Plant Batch Yield* (`South Plant` leading at `97.85%`), and the **RAG Color-Coded Warehouse × Medicine Prescriptive Action Workbench** (`$468.6K` 30d Risk / `$2.25M` 90d Risk).

### Phase 2 IER Multi-Fact Star Schema (8 Dimensions × 3 Facts)
![Phase 2 IER Multi-Fact Star Schema](docs/bi_prototype/ier_star_schema.png)

- **Conformed Center Spine (Shared with Phase 1 SDI)**: `dim_medicine` (63 SKUs, `GTIN14` preserved as text), `dim_location` (6 hubs across 4 regions), and role-playing `dim_date` (`2023–2029`, 5 date views).
- **3 Operational Fact Tables**: `fact_warehouse_inventory_snapshot` (semi-additive periodic daily snapshots, `126,184` rows), `fact_manufacturer_delivery` (`1,239` inbound shipment lines), and `fact_manufacturing_batch` (`681` factory batches) joined to `dim_warehouse`, `dim_storage_zone`, `dim_ier_junk`, `dim_plant`, and `dim_carrier`.

### Apache Airflow — `phase2_ier_pipeline` (8 Sequential Tasks, 5/5 Green Runs)

| Grid & Run Details (5/5 Success, Mean 54s) | 8-Node Modular Graph View |
|---|---|
| ![Airflow IER Grid & Details](docs/powerbi/screenshots/ier/03_ier_airflow_grid_details.png) | ![Airflow IER 8-Task Graph](docs/powerbi/screenshots/ier/04_ier_airflow_8task_graph.png) |

### Verified Live IER Multi-Refresh Progression (`ops.ier_refresh_log` — 36 → 40 Months)

| Refresh | Airflow Run Label | Coverage | Months | Mfg | Delivery | Warehouse | Ending Inv (EOM) | 90d At-Risk ($) | Stockouts | Overstocks | FEFO % | OTIF % | Yield % |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`#0`** | `ier_baseline_2023_2025` | `2023-01 → 2025-12` | 36 | 561 | 999 | 112,184 | `$4,866,976.70` | `$1,143,690.30` | 541 | 3,803 | 96.43% | 88.99% | 97.13% |
| **`#1`** | `ier_refresh_01` | `2023-01 → 2026-01` | 37 | 591 | 1,059 | 115,684 | `$4,605,670.70` | `$1,617,459.50` | 640 | 4,157 | 96.40% | 89.14% | 97.17% |
| **`#2`** | `ier_refresh_02` | `2023-01 → 2026-02` | 38 | 621 | 1,119 | 119,184 | `$6,312,348.50` | `$1,858,330.50` | 718 | 4,494 | 96.39% | 88.83% | 97.19% |
| **`#3`** | `ier_dag_20261208T000000` | `2023-01 → 2026-04` | 40 | 681 | 1,239 | 126,184 | `$5,442,655.10` | `$2,245,478.00` | 906 | 5,258 | 96.34% | 87.49% | 97.22% |
| **`#4`** | `ier_dag_20261208T095733` | `2023-01 → 2026-04` | **40** | **681** | **1,239** | **126,184** | **`$5,442,655.10`** | **`$2,245,478.00`** | **906** | **5,258** | **96.34%** | **87.49%** | **97.22%** |

*Full Phase 2 guides: [`docs/powerbi/IER_POWERBI_SETUP_GUIDE.md`](docs/powerbi/IER_POWERBI_SETUP_GUIDE.md) · [`docs/powerbi/IER_DASHBOARD_KPI_ANALYSIS.md`](docs/powerbi/IER_DASHBOARD_KPI_ANALYSIS.md)*

---

## Phase 1 — Milestone 2 Submission Deliverables (`m2-instructions.txt`)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **1** | **BI Project Report PDF (≤ 5 pages)** | [`Milestone.2.SDI.BI.Report.pdf`](deliverables/m2/Milestone.2.SDI.BI.Report.pdf) *(also in [`reports/`](reports/Milestone.1.SDI.BI.Report.pdf))* | Complete (5 pages exact — real Refresh `#5` Power BI screenshots, 7 problems & solutions, BI approach, Refresh `#0–#5` proof) |
| **2** | **Complete DWH + BI Excel Workbook** | [`Milestone.2.SDI.BI.Excel.xlsx`](deliverables/m2/Milestone.2.SDI.BI.Excel.xlsx) | Complete (all 6 DWH tabs + `ReadMe` + full 25-prompt `BI.Dynamics` tab with 3 embedded visuals & Row 41 closed KPIs) |
| **3** | **2-Page Power BI SDI Dashboard & Semantic Assets** | [`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`](dashboards/Milestone.1.SDI.BI.Dashboard.pbix) · [`sdi_measures.tmdl`](dashboards/sdi_measures.tmdl) · [`pharma_coldchain_theme.json`](dashboards/pharma_coldchain_theme.json) | Complete (34 DAX measures, live previous-refresh delta arrows, synced Monthly Date Slider, 7 unique visuals + RAG SLA Table) |
| **4** | **BI Setup Guide, KPI Analysis & All Code** | [`docs/powerbi/POWERBI_SETUP_GUIDE.md`](docs/powerbi/POWERBI_SETUP_GUIDE.md) · [`docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`](docs/powerbi/DASHBOARD_KPI_ANALYSIS.md) · [`src/bi_publisher.py`](src/bi_publisher.py) · [`dags/phase1_sdi_dag.py`](dags/phase1_sdi_dag.py) · [`tests/test_bi_mart.py`](tests/test_bi_mart.py) | Complete (5/5 BI Mart checks PASS; `$0.00` financial & 0-pack hospital variance) |
| **5** | **BI Demo Video (`Milestone.2.SDI.BI.Video`, ≤ 5 mins)** | [`Milestone.2.SDI.BI.Video.txt`](deliverables/m2/Milestone.2.SDI.BI.Video.txt) ([Watch on Google Drive](https://drive.google.com/file/d/1cDmzVPyT1yVpJgWFh8RoJKkHpHB3a7Nm/view)) | Video link provided |

---

## Milestone 1 Submission Deliverables (`m1-instructions.txt`)

| # | Required Deliverable | Direct Repository Path | Status |
|---|---|---|---|
| **0** | **GitHub Profile Link + Group Info** | [`github-profile-link.txt`](github-profile-link.txt) & this [`README.md`](README.md) | Complete |
| **1** | **Project Report PDF (≤ 5 pages)** | [`Milestone.1.SDI.DWH.Report.pdf`](deliverables/m1/Milestone.1.SDI.DWH.Report.pdf) *(also in [`reports/`](reports/Milestone.1.SDI.DWH.Report.pdf))* | Complete (5 pages exact) |
| **1b** | **Oversampling Methodology Report (1–2 pages)** | [`reports/Data_Oversampling_Methodology_Report.pdf`](reports/Data_Oversampling_Methodology_Report.pdf) | Complete (2 pages) |
| **2** | **Finalized DWH Design Excel Workbook** | [`Milestone.1.SDI.DWH.Excel.xlsx`](deliverables/m1/Milestone.1.SDI.DWH.Excel.xlsx) | Complete (100% aligned with DuckDB) |
| **3** | **Demo Video (≤ 5 mins)** | [`Milestone.1.SDI.DWH.Video.txt`](deliverables/m1/Milestone.1.SDI.DWH.Video.txt) ([Watch on Google Drive](https://drive.google.com/drive/folders/1tuaZ3KUv2LiOoC1XIsqdgFE9X_YoUxGa?usp=drive_link)) | Complete |
| **4** | **All Code (Airflow, FastAPI, ETL, SQL, Tests, Grafana)** | [`dags/`](dags/), [`src/`](src/), [`sql/`](sql/), [`tests/`](tests/), [`dashboards/`](dashboards/), [`docker-compose.yml`](docker-compose.yml) | Complete (6/6 test suites passing) |
| **5** | **Oversampled Data Folder + Data Dictionary** | [`oversampled/`](oversampled/) & [`oversampled/DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) | Complete (all 7 domains + `generation_log.csv` + full dictionary) |
| **6** | **Architecture Diagrams, Airflow & Grafana Guides** | [`docs/architecture/`](docs/architecture/), [`docs/airflow/`](docs/airflow/), [`docs/grafana/`](docs/grafana/) | Complete with live UI screenshots |

---

## Power BI Desktop SDI Business Intelligence Application (Milestone 2)

- **Power BI Workbook (`.pbix`)**: [`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`](dashboards/Milestone.1.SDI.BI.Dashboard.pbix) *(open in Power BI Desktop & click **Home → Refresh** against `localhost:5433/pharma_dwh`)*
- **Semantic Model Assets**: [`dashboards/sdi_measures.tmdl`](dashboards/sdi_measures.tmdl) *(34 DAX measures across 6 folders)* · [`dashboards/pharma_coldchain_theme.json`](dashboards/pharma_coldchain_theme.json) *(Executive Clinical Theme)* · [`docs/powerbi/POWERBI_SETUP_GUIDE.md`](docs/powerbi/POWERBI_SETUP_GUIDE.md) · [`docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`](docs/powerbi/DASHBOARD_KPI_ANALYSIS.md)

| BI Page | Tab Name in `.pbix` | Visuals Included | Screenshot File |
|---|---|---|---|
| **Page 1** | `Executive SDI Dashboard` | Live Refresh Banner, Page Navigator, Synced Monthly Date Slider + 5 Slicers + `↺ Reset All Filters`, 5 Gestalt KPI Cards *(with Green/Red & inverse Stockout delta arrows)*, Monthly NSV/Margin Area Chart, Regional × Channel Stacked Bar, Top 5 Hospital Risk Pie, Top 3 Cold-Chain Biologics Donut | [`01_powerbi_page1_executive.jpg`](docs/powerbi/screenshots/01_powerbi_page1_executive.jpg) |
| **Page 2** | `Operations and Refresh Audit` | Live Refresh Banner, Page Navigator + `↺ Reset All Filters` + Synced Region / Storage / Monthly Date Slicers, 4-Quadrant Hospital Risk Scatter Matrix (`WAPE % × Stockouts`), Clinical Disease Portfolio Treemap (`Disease Short`), Full-Width City × Medicine RAG SLA Action Report Table | [`02_powerbi_page2_operations.png`](docs/powerbi/screenshots/02_powerbi_page2_operations.png) |

> **Why Power BI Desktop?** Early in Milestone 2 we prototyped a containerized Streamlit + Plotly web app ([`bi_app/app.py`](bi_app/app.py)), then selected **Power BI Desktop** as our primary enterprise BI platform for its native Star-Schema semantic engine, version-controlled DAX via TMDL (34 measures including live previous-refresh deltas & inverse risk coloring), synced multi-page cross-filtering, and executive Red/Amber/Green conditional formatting with ~2-second local refreshes from PostgreSQL `mart_sdi.*`.

### Page 1 — `Executive SDI Dashboard`
![Power BI Page 1 Executive SDI Dashboard](docs/powerbi/screenshots/01_powerbi_page1_executive.jpg)

- **Top Navigation & Global Filters**: Live **`Refresh #5 | 41 Months`** badge from `ops.bi_refresh_log`, clickable **Page Navigator** tabs, synced **Monthly Date Slider** (`dim_year_month[month_date]`: `2023-01` – `2026-05`), 5 conformed slicers (`Region`, `Season`, `Storage Mode`, `Prescription Class`, `Sales Channel`), and **`↺ Reset All Filters`**.
- **5 Gestalt KPI Cards with Live Previous-Refresh Delta Triangles (`06 Refresh Deltas` — Verified Refresh `#5`)**:
  - **Net Sales Value** (`$6.57M`, `▲ +1.8%`, ATV `$11.94`, **Discount Leakage `1.12%`**)
  - **Gross Margin %** (`23.4%` vs `≥ 22%` SLA, `— 0.00%`, GM `$1.54M`, Return Rate `1.00%`)
  - **Unconstrained Demand** (`7.27M` packs = Retail + Consumed + Unfulfilled, `▲ +2.9%`, Forecast `6M`, Unfulfilled `73K`)
  - **Store Delivery OTIF %** (`92.8%` vs `≥ 95%` SLA, `▲ +0.13%`)
  - **Hospital Stockout Days** (`2,967`, **inverse Red `▲ +24.7%`** on soft amber card, WAPE `6.0%`, **Clinical Consumption Density `0.016`**)
- **4 Non-Redundant Executive Charts**:
  1. *Top-Left (Dual-Axis Area Chart)*: Monthly Net Sales Value & Gross Margin % — highlights recurring **Winter/Flu surges** (`Dec–Jan`) with disciplined `23.4%` margin.
  2. *Top-Right (Stacked Horizontal Bar)*: Regional Net Sales by Commercial Channel — **Northeast** anchors **~44%**, **In-Store Retail** leads **~60%** across every region.
  3. *Bottom-Left (Risk-Ramp Pie)*: Top 5 shortage hospitals (*University Medical 332d*, *Southeast Regional 308d*, *Pacific University 299d*, *Gulf Coast 233d*, *New England Teaching 172d*) concentrate `1,344` stockout days.
  4. *Bottom-Right (Clinical Donut)*: Cold-Chain (2–8 °C) retail packs (`14K`) split evenly across *Insulin Glargine* (`38.14%`), *Semaglutide* (`31.12%`), and *Insulin Aspart* (`30.74%`) — yet **Semaglutide drives >52% of cold-chain retail dollars**.

### Page 2 — `Operations and Refresh Audit`
![Power BI Page 2 Operations and SLA Action Report](docs/powerbi/screenshots/02_powerbi_page2_operations.png)

- **Top-Left — 4-Variable Hospital Clinical Risk Matrix (Scatter Quadrant)**: Plots all 12 hospitals by `Forecast Error WAPE %` (dashed `6.0%` SLA line) × `Hospital Stockout Days` (dashed `150d` alert line), sized by `Unfulfilled Packs` and colored by `Region`:
  - **Top-Right (*Critical Intervention*)**: *University Medical Center* (`332d`) & *Mercy Regional* need both forecast recalibration and safety stock.
  - **Top-Left (*Pure Supply Bottleneck*)**: *Southeast Regional* (`308d`), *Pacific University* (`299d`), and *Gulf Coast* (`233d`, **~5.7% WAPE — #1 forecast accuracy!**) prove shortages stem from **distribution/OTIF lag**, not forecasting error.
- **Top-Right — Clinical Disease Portfolio Treemap (`$6.57M` NSV)**: Clean zero-clipping `Disease Short` labels — Top 3 (**Diabetes `$1.79M` + Respiratory `$1.53M` + Gastrointestinal `$1.08M` = `67.0%` of NSV**); clicking any tile dynamically filters the Action Report below.
- **Bottom — Full-Width City × Medicine Operational SLA & Action Report (RAG Table)**: Automated Green / Amber / Blue / Red threshold rules on `Margin %`, `Stockout Days`, `Near-Expiry %`, `OTIF %`, and `Recommended Action` sorted **`Stockout Days ▼`** — immediately flagging top `URGENT` stockouts (*Philadelphia — Ciprofloxacin `27d`*, *Los Angeles — Celecoxib `25d` + `14.9%` near-expiry*) and hospital-only clinical demand (*Dallas — Acyclovir `6,179` packs / `$0` retail*).

### Verified Live Multi-Refresh Progression (`ops.bi_refresh_log` — Refresh `#0` → `#5`)

| Refresh | Airflow Run Label | Coverage (`max_date`) | Months | Sales Rows | Hospital Rows | Net Sales Value | NSV Δ | Unconstrained Packs | Total Stockouts | Store OTIF % |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`#0`** | `original_baseline_2023_2025` | `2025-12-31` | 36 | 500,000 | 27,216 | `$5,971,058.76` | Baseline | 6,246,843 | 159 | 91.88% |
| **`#1`** | `dag_20261201T072913` | `2026-01-31` | 37 | 510,000 | 27,972 | `$6,092,662.97` | ▲ +2.0% | 6,451,517 | 713 | 92.15% |
| **`#2`** | `dag_20261201T075439` | `2026-02-28` | 38 | 520,000 | 28,728 | `$6,210,700.77` | ▲ +1.9% | 6,656,788 | 1,269 | 92.34% |
| **`#3`** | `dag_20261201T091409` | `2026-03-31` | 39 | 530,000 | 29,484 | `$6,329,319.90` | ▲ +1.9% | 6,861,107 | 1,839 | 92.52% |
| **`#5`** | `demo_live_refresh_05` | `2026-05-31` | 41 | 550,000 | 30,996 | **`$6,567,853.75`** | ▲ +1.8% | **7,269,962** | **2,967** | **92.80%** |

*Full Power BI setup instructions & DAX documentation: [`docs/powerbi/POWERBI_SETUP_GUIDE.md`](docs/powerbi/POWERBI_SETUP_GUIDE.md) · [`docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`](docs/powerbi/DASHBOARD_KPI_ANALYSIS.md)*

---

## Pipeline Architecture & Enterprise ODS Data Flow

### Simplified Architecture Overview
![Simplified SDI Pipeline Overview](docs/architecture/phase1_sdi_pipeline_simple.png)

### Detailed End-to-End Technical Architecture
![Detailed Phase 1 SDI Pipeline Architecture](docs/architecture/phase1_sdi_pipeline_architecture.png)

Our pipeline implements an **Enterprise Operational Data Store (ODS) / Medallion pattern**:

1. **Read-Only Source Isolation (`Pharma.Supply.Chain.Dataset/`, mounted `:ro`)**: All 7 supplied baseline datasets (`2023-01` to `2025-12`, `934,448` rows) remain strictly read-only and unmodified.
2. **Data Oversampling Layer (`src/generator.py`)**: Synthesizes coherent, non-overlapping future monthly refresh batches (`2026-01` through `2026-12`; `17,839` rows/refresh) across **all 7 source domains** with realistic Ambient & Cold-Chain stockout dynamics, saving versioned CSVs to [`oversampled/`](oversampled/) and dropping ingestion copies into `incoming/`.
3. **Batch & Streaming Ingestion (`src/file_watcher.py`, `src/ingestion_api.py`, `src/raw_loader.py`, `src/stream_ingest.py`)**:
   - **Batch**: File watcher verifies file stability, computes SHA-256 & byte size, and registers via FastAPI `POST /ingestion/batches` (enforcing HTTP 403 path-traversal protection, HTTP 422 checksum/size validation, and atomic `ON CONFLICT (source_name, sha256) DO NOTHING`). The chunked loader writes 25k-row chunks in **one atomic transaction per file** into PostgreSQL `raw.*`, archiving succeeded files to `data/processed/<domain>/` and quarantining errors to `data/failed/<domain>/`.
   - **Streaming**: Live IoT telemetry streams through FastAPI `POST /ingestion/stream` at **~2.88K events/sec** (`280 ms` avg latency), catching malformed events cleanly into `ops.rejected_rows`.
4. **Phase 1 SDI Filter (`01_master_data`, `05_pharmacy_sales_data`, `06_hospital_demand_data` ONLY)**:
   - Strictly these 3 SDI domains advance from `raw.*` into typed PostgreSQL staging (`sql/01_typed_staging.sql` → `staging.*`), the DuckDB Star Schema (`warehouse/sdi.duckdb` via `src/transform.py`), and Analytical Query Optimization (`src/query_layer.py`). The remaining 4 domains (`02`, `03`, `04`, `07`) stay pre-landed in `raw.*` for Phases 2 & 3.
5. **Gold BI Serving Layer (`src/bi_publisher.py` → `mart_sdi.*` → Power BI Desktop)**:
   - Reads `warehouse/sdi.duckdb` (`read_only=True`) and atomically publishes **6 conformed slicer dimensions** (`dim_year`, `dim_year_month` with native `DATE` `month_date`, `dim_region`, `dim_coldchain`, `dim_rx`, `dim_season`) + **4 monthly-grain fact cubes** (`sales_cube`, `hospital_cube`, `coldchain_velocity`, `city_sku_action`) into PostgreSQL `mart_sdi.*`, while logging every refresh snapshot into `ops.bi_refresh_log`.
6. **DE Observability (`ops.*` → Grafana `:3000`)**: Structured operational telemetry (`ops.batch_run`, `ops.batch_state_history`, `ops.stream_metrics`, `ops.rejected_rows`, `ops.validation_log`, `ops.storage_log`, `ops.query_log`, `ops.bi_refresh_log`) drives all 4 Grafana dashboard rows.

---

## Apache Airflow Orchestration (`dags/phase1_sdi_dag.py` — 9 Sequential Tasks)

`phase1_sdi_pipeline` orchestrates **9 sequential `PythonOperator` tasks** (`schedule="0 */6 * * *"`, `catchup=False`, `retries=1`, `retry_delay=20s`, **0 DAG import errors**) honoring DuckDB's single-writer concurrency model:

| # | Task ID | Python Module | Responsibility |
|---:|---|---|---|
| 1 | `init_postgres_schemas` | `src/proj_db.py` | Ensures `raw`, `staging`, `ops`, `mart_sdi` schemas & all 8 operational audit tables exist. |
| 2 | `oversample_batch_data` | `src/generator.py` | Auto-advances to next non-overlapping 2026 month and synthesizes coherent 7-domain refresh CSVs. |
| 3 | `watch_and_register_api` | `src/file_watcher.py` | Verifies file stability, computes SHA-256, calls FastAPI `POST /ingestion/batches`. |
| 4 | `chunk_load_to_postgres` | `src/raw_loader.py` | Atomically loads chunks into Postgres `raw.*`, logs `ops.batch_run`, archives/quarantines files. |
| 5 | `stream_iot_events` | `src/stream_ingest.py` | Streams live IoT micro-batches via FastAPI `POST /ingestion/stream` with schema/range guard. |
| 6 | `transform_star_schema` | `src/transform.py` | Filters strictly to `01`/`05`/`06`, runs 12 validation gates, recovers `GTIN14`, SCD 0/1/2 → `warehouse/sdi.duckdb`. |
| 7 | `optimize_and_query` | `src/query_layer.py` | Builds 4 summary tables, 12 OLAP indexes, 43 Hive Parquet files & benchmarks 5 SQL queries. |
| 8 | `collect_storage_metrics` | `src/storage_metrics.py` | Applies `staging.*` views & logs Postgres/DuckDB/Parquet sizes (`os.path.getsize`) to `ops.storage_log`. |
| 9 | `publish_bi_mart` | `src/bi_publisher.py` | Publishes all 10 Gold `mart_sdi.*` tables from DuckDB (`read_only=True`) and appends `ops.bi_refresh_log`. |

![Airflow 9-Task Graph View with publish_bi_mart](docs/airflow/screenshots/04_airflow_9task_graph_view.png)  
*Detailed guide & screenshots: [`docs/airflow/AIRFLOW_WORKFLOW_AND_ARCHITECTURE.md`](docs/airflow/AIRFLOW_WORKFLOW_AND_ARCHITECTURE.md)*

---

## Dimensional Model, Query Optimization & Grafana DE Observability

- **DuckDB Star Schema (`warehouse/sdi.duckdb`)**: 2 incremental fact tables (`fact_pharmacy_sales`, `fact_hospital_demand`), 7 dimensions, 5 role-playing views, true SCD Type 0/1/2, and **12 automated validation gates** (`0` rejections on valid loads, **`$0.00`** Postgres-to-DuckDB-to-BI variance, `0` orphan FKs).
- **Query Optimization (`src/query_layer.py`)**: 4 summary tables + 12 OLAP indexes + 43 Hive-partitioned Parquet files delivering up to **9.4×** verified query speedups (`40.01 ms → 4.24 ms` on Q1, `28.63 ms → 4.08 ms` on Q3) with 100% exact row parity.
- **Grafana DE Observability (`dashboards/de_observability_dashboard.json`)**: 20 live SQL panels across 4 rows (Batch Ingestion, Streaming IoT Telemetry, Storage & Staging, Analytical Query Layer) backed by PostgreSQL `ops.*` with persistent `grafanadata` volume.

| Row 1: Batch Ingestion | Row 2: Streaming IoT |
|---|---|
| ![Grafana Row 1](docs/grafana/screenshots/01_grafana_row1_batch_ingestion.png) | ![Grafana Row 2](docs/grafana/screenshots/02_grafana_row2_streaming_iot.png) |
| **Row 3: Storage & Staging** | **Row 4: Query Optimization** |
| ![Grafana Row 3](docs/grafana/screenshots/03_grafana_row3_storage_staging.png) | ![Grafana Row 4](docs/grafana/screenshots/04_grafana_row4_query_optimization.png) |

*Detailed Grafana guide: [`docs/grafana/GRAFANA_DASHBOARDS_AND_ARCHITECTURE.md`](docs/grafana/GRAFANA_DASHBOARDS_AND_ARCHITECTURE.md)*

---

## Automated Verification Suites (`tests/` — 6/6 Passing)

All **6 automated test suites** in [`tests/`](tests/) pass cleanly:
1. `audit_oversampling.py` — 0 date, expiry, or hospital stock-balance defects
2. `test_ingestion_layer.py` — 6/6 PASS (HTTP 403 path traversal, HTTP 422 checksum, idempotency, quarantine, stream guard)
3. `test_storage_layer.py` — 5/5 PASS (typed staging views & storage telemetry)
4. `test_dimensional_model.py` — 5/5 PASS (`$0.00` variance, 0 orphan FKs, live SCD Type 0/1/2)
5. `test_query_layer.py` — 5/5 PASS (exact Raw == Optimized parity across all 5 analytical queries)
6. `test_bi_mart.py` — 5/5 PASS (all 10 `mart_sdi.*` tables, `$0.00` commercial & 0-pack clinical reconciliation, Row 41 KPIs, monotonic `ops.bi_refresh_log`)

---

## Repository Layout

| Path | Purpose |
|---|---|
| `Milestone.1.SDI.BI.Report.pdf` | **Milestone 2 Project Report (5 pages exact)** — real Power BI screenshots, problems/solutions & BI approach (also in `reports/`) |
| `Milestone.1.SDI.BI.Excel.xlsx` | **Complete 7-Tab DWH + BI.Dynamics Workbook** (all 6 DWH tabs + filled `BI.Dynamics` with 3 embedded diagrams) |
| `Milestone.1.SDI.DWH.Report.pdf` | **Milestone 1 DWH Project Report (5 pages exact)** (also in `reports/`) |
| `Milestone.1.SDI.DWH.Excel.xlsx` | **Milestone 1 DWH Design Workbook** |
| `Milestone.1.SDI.DWH.Video.txt` | **Milestone 1 Demo Video Link (≤ 5 mins)** |
| `dashboards/Milestone.1.SDI.BI.Dashboard.pbix` | **Final 2-Page Power BI Desktop SDI Dashboard** (connected to `localhost:5433/pharma_dwh`) |
| `dashboards/sdi_measures.tmdl` | **Version-controlled TMDL Script** — all 34 formatted DAX measures across 6 folders (incl. `06 Refresh Deltas`) |
| `dashboards/pharma_coldchain_theme.json` | **1-Click Power BI Theme JSON** (Deep Navy / Medical Teal / Royal Blue / Clinical Slate) |
| `dashboards/de_observability_dashboard.json` | **20-Panel Grafana DE Observability Dashboard JSON** |
| `docs/powerbi/` | [`POWERBI_SETUP_GUIDE.md`](docs/powerbi/POWERBI_SETUP_GUIDE.md), [`DASHBOARD_KPI_ANALYSIS.md`](docs/powerbi/DASHBOARD_KPI_ANALYSIS.md), & live `screenshots/` |
| `dags/phase1_sdi_dag.py` | **9-Task Apache Airflow DAG** (`phase1_sdi_pipeline`, ending with `publish_bi_mart`) |
| `src/` | Pipeline modules (`generator.py`, `file_watcher.py`, `ingestion_api.py`, `raw_loader.py`, `stream_ingest.py`, `transform.py`, `query_layer.py`, `storage_metrics.py`, `bi_publisher.py`, `proj_db.py`, `proj_config.py`) |
| `sql/` | Typed staging views (`01_typed_staging.sql`), DuckDB star schema (`02_duckdb_star_schema.sql`), analytical queries (`03_analytical_queries.sql`) |
| `tests/` | 6 automated end-to-end verification suites |
| `bi_app/` | Early Streamlit + Plotly BI prototype (`app.py`, `requirements.txt`) retained for reference |
| `oversampled/` | Versioned 7-domain refresh CSVs, `generation_log.csv`, and [`DATA_DICTIONARY.md`](oversampled/DATA_DICTIONARY.md) |
| `docs/` | Architecture diagrams (`docs/architecture/`), Airflow & Grafana guides/screenshots, BI design mockups (`docs/bi_prototype/`) |
| `demo/` | 5-minute Milestone 2 Power BI + Airflow team video script (`Milestone_2_BI_Demo_Video_Script.md`) |

---

## Quick Start (Reproduce Locally & Refresh Power BI)

```powershell
# 1. Start PostgreSQL (:5433), FastAPI (:8000), Apache Airflow (:8080), and Grafana (:3000)
docker compose up -d

# 2. Access web UIs
#    Airflow UI (9-task DAG) : http://localhost:8080  (admin / cat /opt/airflow/standalone_admin_password.txt)
#    Grafana DE Monitor      : http://localhost:3000  (import dashboards/de_observability_dashboard.json)
#    FastAPI Ingestion API   : http://localhost:8000/health

# 3. Open Power BI Desktop & Live Refresh
#    Open dashboards/Milestone.1.SDI.BI.Dashboard.pbix
#    Connection: PostgreSQL -> Server: localhost:5433 | Database: pharma_dwh | User: pharma | Pass: pharma_pass (Import, unencrypted)
#    Trigger phase1_sdi_pipeline in Airflow -> wait for Task 9 (publish_bi_mart) green -> click Home -> Refresh in Power BI (~2s)

# 4. Run all 6 automated verification suites inside the Airflow container
docker compose exec airflow python /opt/airflow/tests/audit_oversampling.py
docker compose exec airflow python /opt/airflow/tests/test_ingestion_layer.py
docker compose exec airflow python /opt/airflow/tests/test_storage_layer.py
docker compose exec airflow python /opt/airflow/tests/test_dimensional_model.py
docker compose exec airflow python /opt/airflow/tests/test_query_layer.py
Get-Content -Raw tests/test_bi_mart.py | docker compose exec -T airflow python -
```

> **Local Dataset Note**: Place the 7 supplied baseline files in `Pharma.Supply.Chain.Dataset/` at the repository root (excluded from Git via `.gitignore`; mounted read-only `:ro` into Docker). Use `docker compose stop` / `docker compose start` instead of `down` to preserve Airflow run history and Grafana settings.
