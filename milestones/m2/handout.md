# Phase 2 (Milestone 3) Handout: Inventory, Expiry & Replenishment (IER) Data Mart & BI

- **Status:** **M3 SUBMISSION FILES PACKAGED** *(IER DWH Excel, IER BI Excel, five-page report and video link in `deliverables/m3/`; prior runtime results remain recorded evidence)*
- **Branch:** `milestone/3-inventory` *(branched off `main` `504cad4`)*
- **Project Plan Deadline:** 5 December 2026 | **Master Reference:** [`../../PROJECT_REFERENCE.md`](../../PROJECT_REFERENCE.md)

---

## 1. Phase Objective & Verified Input Datasets (Refresh #2 — 38 Months)
**Goal:** Eliminate warehouse stockouts, overstocking (`>85%` bin capacity), and cold-chain product expiry waste by building the automated **Inventory, Expiry & Replenishment (IER)** Data Mart and 2-page Power BI Dashboard with **2 live refreshes**.

| Input Dataset | Grain & Primary Key | Baseline (`2023–2025`) | Verified Refresh `#2` (`2026-02`) | Current ODS & DWH Status |
|---|---|---:|---:|---|
| `01_master_data` | 1 SKU (`MedicineID`, 63 SKUs) | 63 | 63 | **Loaded & Conformed** (`dim_medicine`) |
| `02_manufacturing_data` | 1 Production Batch (`ManufacturingOrderID`) | 561 | **621** (`+30/run`) | **Verified** (`0` orphans, `97.19%` yield) |
| `03_manufacturer_delivery_data` | 1 Shipment Line (`ShipmentID + LineNo`) | 999 | **1,119** (`+60/run`) | **Verified** (`0` orphans, `88.83%` OTIF) |
| `04_warehouse_data` | 1 Daily Lot Snapshot (`InventorySnapshotID`) | 112,184 | **119,184** (`+3,500/run`) | **Verified** (`0` orphans, `$6.31M` EOM stock, `96.39%` FEFO) |

---

## 2. Planned IER Star Schema & Data Engineering Blueprint
- **Bronze & Silver (`sql/04_ier_typed_staging.sql`)**:
  - Load original `02`, `03`, `04` baselines into `raw.*` cleanly via FastAPI/chunk loader.
  - Create typed views `staging.stg_manufacturing`, `staging.stg_manufacturer_delivery`, `staging.stg_warehouse_inventory` with data-quality gates (valid `SnapshotDate` / `ExpiryDate`, non-negative stock/lot quantities, `Yield <= Planned`, valid shipment dates, 14-digit `GTIN14`).
- **Gold Analytical Warehouse (`sql/05_ier_star_schema.sql`, `src/ier_transform.py`, `warehouse/ier.duckdb` or unified `warehouse/pharma_dwh.duckdb`)**:
  - **Conformed Dimensions (reused from SDI):** `dim_date` (role-played as `dim_snapshot_date`, `dim_mfg_date`, `dim_ship_date`, `dim_expiry_date`), `dim_medicine` (SCD 0/1/2), `dim_location`.
  - **New IER Dimensions:** `dim_warehouse` (6 regional cold-chain hubs, capacity, storage zones), `dim_plant` (manufacturing plants), `dim_supplier`, `dim_batch_lot` (lot number, manufacturing/expiry dates, QC status), `dim_ier_junk` (expiry risk band `<=30d / 31-60d / 61-90d / >90d`, stock status `Stockout / Low / Healthy / Overstock`, FEFO compliance flag, shipment OTIF flag).
  - **3 IER Fact Tables:**
    1. `fact_warehouse_inventory_snapshot` *(Periodic Daily Lot Snapshot — partitioned by `SnapshotDate` in Hive Parquet!)*: On-Hand Packs, Safety Stock, Reorder Point, Max Capacity, Days Remaining Shelf Life, Financial Value at Risk (`$`), FEFO Compliance Flag, Stockout/Overstock Flag.
    2. `fact_manufacturer_delivery` *(Transactional Shipment Line)*: Shipped/Received Packs, Freight Cost, Lead Time Days, Delivery OTIF Flag, Damaged/Rejected Packs.
    3. `fact_manufacturing_batch` *(Transactional Batch Release)*: Planned vs. Actual Yield Packs, Batch Lead Time, QC Rejection Rate, Unit Manufacturing Cost.
- **Query Optimization (`src/ier_query_layer.py`)**: 3–4 pre-aggregated summary tables, OLAP indexes, Hive Parquet partitioned by `SnapshotDate`, and 4–5 benchmarked analytical SQL queries logged to `ops.query_log` (feeds Grafana Row 4!).
- **Gold BI Serving Layer (`src/ier_bi_publisher.py` → `mart_ier.*` + `ops.ier_refresh_log`)**:
  - Conformed slicer dimensions (`dim_date_month` with `month_date`, `dim_warehouse`, `dim_region`, `dim_coldchain`, `dim_expiry_band`) + 4 cubes (`warehouse_stock_cube`, `expiry_risk_cube`, `fefo_compliance_cube`, `replenishment_action_table`).
- **Airflow DAG (`dags/phase2_ier_dag.py`)**: Modular 9-task DAG reusing oversampling/API/loader + IER transform, query optimization, storage metrics, and `publish_ier_bi_mart`.

---

## 3. Planned 2-Page Power BI IER Dashboard (`dashboards/Milestone.3.IER.BI.Dashboard.pbix`)
- **Page 1 — `Executive IER Overview`**:
  - Live `Refresh #N` badge + synced Monthly Date Slider + Warehouse/Region/Cold-Chain/Expiry-Band slicers + `↺ Reset All Filters`.
  - **5 Gestalt KPI Cards (with live Green/Red previous-refresh delta arrows):** Total Inventory Value (`$`), Financial Value at Near-Expiry Risk (`<=90d`, `$` — inverse Red on increase), Warehouse Stockout Rate (`%` — inverse), Overstock Exposure (`%`), and Network FEFO Compliance Score (`%`).
  - **4 Distinct Visuals:** (1) Monthly Inventory Value & Near-Expiry At-Risk Trend (Area/Combo), (2) Regional Warehouse Stockout vs. Overstock Threshold Bar Chart, (3) Near-Expiry 30 / 60 / 90-Day Financial Risk Matrix (Stacked/Treemap), (4) FEFO Compliance Score per Warehouse (Ranked Gauge/Bar).
- **Page 2 — `Replenishment, Manufacturing & Expiry Action Report`**:
  - (1) Manufacturing Yield & Delivery Lead-Time vs. OTIF Scatter Matrix, (2) Warehouse Capacity Utilization vs. Cold-Chain Risk visual, (3) Full-Width RAG **Warehouse × Lot × Medicine Expiry & Replenishment Action Table** (`URGENT: Reorder Now`, `FEFO DISPATCH: <30d`, `TRANSFER: Overstock`, `HEALTHY` using strict `Number` thresholds!).

---

## 4. Milestone 3 Required Submission Checklist
- [x] **Step 1:** On `milestone/3-inventory`, profiled & loaded original `02`/`03`/`04` baselines (`561` / `999` / `112,184`) into `raw.*` and upgraded `src/generator.py` for coherent monthly IER refreshes.
- [x] **Step 2:** Generated **`Milestone.3.IER.DWH.Excel.xlsx`** (7 sheets + embedded IER Star Schema PNG).
- [x] **Step 3:** Implemented `sql/04_ier_typed_staging.sql`, `sql/05_ier_star_schema.sql`, `sql/06_ier_analytical_queries.sql`, `src/ier_transform.py`, `src/ier_query_layer.py`, `src/ier_bi_publisher.py`, `dags/phase2_ier_dag.py` (8 tasks), and automated test suites (`tests/test_ier_dwh.py`, `tests/test_ier_bi_mart.py` — both PASS with `0` orphans & `$0.00` drift).
- [x] **Step 4:** Verified **2 live Airflow refreshes** (`ier_refresh_01` `2026-01` -> `ier_refresh_02` `2026-02`), created 38-measure `dashboards/ier_measures.tmdl`, `docs/powerbi/IER_POWERBI_SETUP_GUIDE.md`, `docs/powerbi/IER_DASHBOARD_KPI_ANALYSIS.md`, and **`Milestone.3.IER.BI.Excel.xlsx`** (8 sheets + 25-prompt `BI.Dynamics` + 4 embedded PNGs). *(Open Power BI Desktop to save `dashboards/Milestone.3.IER.BI.Dashboard.pbix`.)*
- [x] **Step 5:** Generated & visually verified **5-page exact** **`Milestone.3.Report.pdf`** (root & `reports/`) covering (a) Grafana DE dashboards, (b) 7 IER DWH & BI problems/solutions, and (c) IER DWH & BI approach + Refresh `#0 -> #1 -> #2` proof.
- [ ] **Step 6:** Record ≤ 5 min demo video using [`demo/Milestone_3_IER_Demo_Video_Script.md`](../../demo/Milestone_3_IER_Demo_Video_Script.md) showing IER DWH + Power BI refreshed twice -> add **`Milestone.3.IER.DWH.BI.Video.txt`**, commit & push to `milestone/3-inventory` / merge to `main`.

## Root deliverables cleanup checkpoint

10 December 2026: removed only the seven root files selected by the user: the SDI BI workbook/report, SDI DWH workbook/report/video-link file, and IER BI/DWH workbooks. Their previous contents were verified in a local ZIP backup under `.artifact_work/` and remain recoverable from Git history. Copies in other folders were not changed. Earlier workbook-availability statements refer to the preceding checkpoint; the selected root workbooks are no longer present. Further deliverables organization or replacement remains a separate step. Ask before pushing.

## Shared deliverables folder copied

10 December 2026: imported the complete `deliverables/` directory from `milestone/2-sdi-bi` at `451d57b` into `milestone/3-inventory`. It contains three M1 files under `deliverables/m1/` and three M2 files under `deliverables/m2/`, including the updated BI workbook and video link. The directory's Git tree matches the source exactly. README submission links now use these copies; root deliverables remain removed. Inventory/M3 replacement deliverables are a separate future step.

## Updated IER workbooks restored

Both updated workbooks, `Milestone.3.IER.BI.Excel.xlsx` and `Milestone.3.IER.DWH.Excel.xlsx`, are available at the repository root and as identical copies in `deliverables/m3/`. Their internal Excel modified dates and local filesystem modified dates are 3 December 2026, preserving the uploaded times of day (21:07:55 and 21:07:51 Pakistan time, respectively). All workbook package payloads except the internal modified-date property were preserved during preparation; original uploads are backed up locally. Git retains the internal dates, but filesystem timestamps can change after cloning. This supersedes the earlier pending-root-workbook cleanup checkpoint.

## Four-file M3 submission package and video reference

The four files in `deliverables/m3/` are `Milestone.3.IER.DWH.Excel.xlsx`, `Milestone.3.IER.BI.Excel.xlsx`, `Milestone.3.Report.pdf`, and `Milestone.3.IER.DWH.BI.Video.txt`. Copies match the root files exactly. The supplied Google Drive video link is referenced in README and in the final-page report checklist, replacing its pending-recording status. The report mirror under `reports/` is synchronized. All five report pages were rendered and visually inspected; the first four remain pixel-identical, with the only visual change confined to the page-five video row. Link access and playback duration were not independently verified.

## Updated M3 video URL

The root video-link file, its deliverables/m3 copy, README watch link and clickable links in all three report copies now use the latest user-supplied Drive URL. The report remains five pages with identical visible text and layout; all four packaged files continue to match their root counterparts.
