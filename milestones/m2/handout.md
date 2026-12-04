# Phase 2 (Milestone 3) Handout: Inventory, Expiry & Replenishment (IER) Data Mart & BI

- **Status:** **~25–30% READY** *(Shared DE/Airflow/Grafana/FastAPI infrastructure complete; **0%** of IER-specific DWH, BI, Excel, Report, or Video built yet)*
- **Branch:** `milestone/3-inventory` *(branched off `main` `504cad4`)*
- **Project Plan Deadline:** 5 December 2026 | **Master Reference:** [`../../PROJECT_REFERENCE.md`](../../PROJECT_REFERENCE.md)

---

## 1. Phase Objective & Input Datasets
**Goal:** Eliminate warehouse stockouts, overstocking, and cold-chain product expiry waste by building the automated **Inventory, Expiry & Replenishment (IER)** Data Mart and 2-page Power BI Dashboard with **2 live refreshes**.

| Input Dataset | Grain & Primary Key | Baseline Rows (`2023–2025`) | Current ODS Status |
|---|---|---:|---|
| `01_master_data` | 1 SKU (`MedicineID`, 63 SKUs) | 63 | **Loaded** (`raw_master`) — conformed `dim_medicine` |
| `02_manufacturing_data` | 1 Production Batch (`ManufacturingOrderID`) | 561 | **Needs original baseline load** *(only synthetic CSVs currently in `raw_manufacturing`)* |
| `03_manufacturer_delivery_data` | 1 Shipment Line (`ShipmentID + LineNo`, 897 shipments) | 999 | **Needs original baseline load** |
| `04_warehouse_data` | 1 Daily Lot Snapshot (`InventorySnapshotID`, 6 warehouses) | 112,184 | **Needs original baseline load** |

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
- [ ] **Step 1:** On `milestone/3-inventory`, profile & load original `02`/`03`/`04` baselines into `raw.*`; tighten `src/generator.py` for realistic 2026 IER expiry/FEFO/stockout dynamics.
- [ ] **Step 2:** Author **`Milestone.3.IER.DWH.Excel.xlsx`** (Business X-Ray, OLTP X-Ray, Bus Matrix, Dim/Fact specs, Star Schema for `02`/`03`/`04`).
- [ ] **Step 3:** Implement `sql/04_ier_typed_staging.sql`, `sql/05_ier_star_schema.sql`, `src/ier_transform.py`, `src/ier_query_layer.py`, `src/ier_bi_publisher.py`, `dags/phase2_ier_dag.py`, and tests (`tests/test_ier_dwh.py`, `tests/test_ier_bi_mart.py`).
- [ ] **Step 4:** Build **`dashboards/Milestone.3.IER.BI.Dashboard.pbix`** + `dashboards/ier_measures.tmdl` + **`Milestone.3.IER.BI.Excel.xlsx`** (DWH tabs + `BI.Dynamics` for IER) and verify **2 live Airflow → Power BI refreshes**.
- [ ] **Step 5:** Generate **`Milestone.3.Report.pdf`** (≤ 5 pages — (a) Grafana DE dashboards analysis, (b) IER DWH + BI implementation problems & solutions, (c) IER DWH + BI problem-solving approach + 2× refresh proof).
- [ ] **Step 6:** Record ≤ 5 min demo video showing IER DWH + BI refreshed twice → add **`Milestone.3.IER.DWH.BI.Video.txt`**, update `README.md` + `LOGS.md`, and merge to `main`.
