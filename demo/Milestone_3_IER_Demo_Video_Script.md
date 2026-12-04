# Milestone 3 — IER Data Warehouse & BI Dashboard Demo Video Script
**Target Filename**: `Milestone.3.IER.DWH.BI.Video` (Max Duration: **5:00 minutes**)
**Team**: Karam Hussain (`27857`), Muhammad Ramz (`28423`), Syed Hamza Ahsan (`28903`)
**Core Requirement**: Explain complete Phase 2 IER DWH + IER BI work AND demonstrate live **2x refresh** of DWH + Power BI Dashboard.

---

## Timeline & Speaker Allocation (4:45 Target — 15s Buffer)

| Segment | Time | Speaker | Visual on Screen |
|---|---|---|---|
| **1. Intro, Business Scope & IER Star Schema** | `0:00 – 1:15` (75s) | **Karam Hussain (`27857`)** | `Milestone.3.IER.BI.Excel.xlsx` (`Star.Schema` + `BI.Dynamics` KPI Tree) & `02`/`03`/`04` schemas |
| **2. IER DuckDB Warehouse, Optimization & Live Refresh #1** | `1:15 – 2:50` (95s) | **Muhammad Ramz (`28423`)** | Airflow UI (`phase2_ier_pipeline` 8-node DAG), terminal `test_ier_dwh.py` + `test_ier_bi_mart.py`, Grafana DE dashboard |
| **3. 2-Page IER Power BI Walkthrough & Live Refresh #2** | `2:50 – 4:45` (115s) | **Syed Hamza Ahsan (`28903`)** | Power BI Desktop (`Milestone.3.IER.BI.Dashboard.pbix`) — Refresh `#1` click -> Page 1 & Page 2 cross-filtering -> Trigger Refresh `#2` -> Refresh `#2` click |

---

## Speaker Scripts (Plain, Natural Spoken English)

### Segment 1 — Karam Hussain (`0:00 – 1:15`)
> *[Screen: Show `Milestone.3.IER.BI.Excel.xlsx` on `Star.Schema` tab, then `BI.Dynamics` KPI Tree]*
>
> "Hi everyone, I'm Karam Hussain. In Milestone 3, we built the Phase 2 **Inventory, Expiry, and Replenishment — or IER — Data Mart and BI Dashboard** for our Pharmaceutical Cold Supply Chain platform.
>
> While Phase 1 analyzed downstream pharmacy sales and hospital demand, Phase 2 moves upstream across three new operational datasets: **561 manufacturing batches**, **999 manufacturer-to-warehouse delivery lines**, and **112,184 daily warehouse lot snapshots**, all conformed with our 63-SKU master catalog.
>
> In our IER Star Schema, we modeled **three fact tables** — a periodic daily warehouse inventory snapshot fact, a delivery transaction fact, and a manufacturing batch fact — surrounded by **eight dimensions**, including three conformed dimensions shared directly with Phase 1 (`dim_date` extended to 2029 for future expiry dates, `dim_medicine`, and `dim_location`), five role-playing date views, and a 38-combination `dim_ier_junk` dimension tracking stockouts, overstocks above 85% bin capacity, 30/60/90-day expiry bands, and FEFO compliance.
>
> Now I'll hand over to Ramz to walk through our automated DuckDB warehouse, optimization benchmarks, Grafana DE observability, and our first live refresh."

---

### Segment 2 — Muhammad Ramz (`1:15 – 2:50`)
> *[Screen: Airflow UI at `http://localhost:8080/dags/phase2_ier_pipeline/grid` -> Click **Trigger DAG** for Refresh #1 -> Show Grafana at `http://localhost:3000` -> Show terminal running `test_ier_dwh.py` & `test_ier_bi_mart.py`]*
>
> "Thanks Karam, I'm Muhammad Ramz. Here in Apache Airflow you can see our dedicated 8-task **`phase2_ier_pipeline`** DAG. Let me trigger our **first live refresh** right now — this generates a full new month of coherent manufacturing, delivery, and 3,500 daily warehouse snapshots, registers them through our FastAPI ingestion gateway with SHA-256 deduplication, atomically loads them into PostgreSQL, rebuilds our isolated `warehouse/ier.duckdb` Star Schema, refreshes 4 pre-aggregated summary tables and Hive-partitioned Parquet files, and publishes 10 Gold BI cubes into PostgreSQL `mart_ier`.
>
> While those 8 nodes turn green, let's look at **Grafana** (`localhost:3000`), which monitors our data engineering health in real time across four rows: batch throughput (`194` loaded batches, `967K+` accepted rows), IoT streaming latency (`~0.30s` P95), storage compression (our IER DuckDB file is `25.3 MB`, while Hive-partitioned Parquet compresses it **4.9x down to `5.1 MB`**), and query latency.
>
> Our pre-aggregated summary tables and 10 OLAP indexes accelerate all four analytical IER queries by **2.3x to 7.4x** — dropping our monthly warehouse stockout/overstock query from `17.7 ms` down to `2.4 ms` with exact row parity.
>
> And you can see all 8 Airflow tasks just turned green! Running our automated test suites confirms **zero orphan foreign keys**, **zero rejected rows**, and **`$0.00` financial reconciliation drift** between DuckDB and PostgreSQL `mart_ier`. Over to Hamza for our Power BI dashboard and second live refresh."

---

### Segment 3 — Syed Hamza Ahsan (`2:50 – 4:45`)
> *[Screen: Power BI Desktop open on Page 1 -> Click **Home -> Refresh** (Refresh #1 updates live!) -> Click `WH006` & `Diabetes` to show cross-filtering -> Switch to Page 2 -> Trigger Airflow Refresh #2 -> Click **Home -> Refresh** in Power BI (Refresh #2 updates live!)]*
>
> "Thanks Ramz, I'm Syed Hamza Ahsan. Here is our **2-page IER Executive & Operational Power BI Desktop Dashboard** connected directly to PostgreSQL `mart_ier` with **38 TMDL DAX measures**.
>
> First, let's click **Refresh** in Power BI to pull in the live Refresh #1 data Ramz just ran. Notice in two seconds the top-right **Refresh Badge** updates (`36 -> 37 Months`), and our live delta arrows under each KPI card immediately recalculate — using **inverse red-on-increase coloring** for 90-day Expiry Risk and Stockout Events so rising risk stands out instantly.
>
> Notice a crucial Kimball modeling detail we solved: warehouse inventory is **semi-additive across time**, so instead of blindly summing daily snapshots, our top-left KPI displays exact **Month-End Ending Inventory Value** (`$4.61M -> $6.31M`).
>
> On **Page 1**, executives spot the core issue within ten seconds: **New England Cold Chain Hub (`WH006`)** holds **27% of all 90-day expiry risk (`$503K`)**, and clicking **Diabetes Mellitus (`$732K`)** cross-filters every chart — proving that Cold-Chain biologics represent only 3.1% of lot snapshots yet drive **21.4% of financial expiry risk**.
>
> Switching to **Page 2**, operations teams diagnose carrier reliability — seeing **BlueLine Freight (`CAR02`) lagging at 84.5% OTIF** against our 90% SLA — and immediately export the bottom **Warehouse x SKU Action Workbench**, where **Insulin Aspart** and **Insulin Glargine** at `WH006` are automatically flagged `CRITICAL: 30d FEFO Markdown/Transfer`.
>
> Finally, let's prove our **second end-to-end refresh** live: I trigger `phase2_ier_pipeline` in Airflow for `2026-02` *(fast-forward / wait ~40s to green)*, click **Refresh** in Power BI a second time, and watch the badge advance to **Refresh #2 | 38 Months**, Ending Inventory jump to **`$6.31M`**, 90-day risk update to **`$1.86M`**, and our monthly trend chart extend automatically with zero manual intervention. Thank you!"

---

## Pre-Recording Checklist
- [ ] Docker running (`docker compose ps` all 5 containers `Up`), `phase1_sdi_pipeline` and `phase2_ier_pipeline` paused before recording
- [ ] Airflow open on `http://localhost:8080/dags/phase2_ier_pipeline/grid`
- [ ] Grafana open on `http://localhost:3000`
- [ ] Power BI Desktop open with `dashboards/Milestone.3.IER.BI.Dashboard.pbix`
- [ ] Save recorded video & share Google Drive link in `Milestone.3.IER.DWH.BI.Video.txt`
