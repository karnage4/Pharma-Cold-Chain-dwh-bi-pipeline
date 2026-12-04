# Phase 2 (Milestone 3): Power BI Desktop Setup Guide — IER Dashboard

This guide walks you through building and live-refreshing the **Inventory, Expiry & Replenishment (IER)** Power BI Desktop dashboard (`dashboards/Milestone.3.IER.BI.Dashboard.pbix`) on top of the automated Gold PostgreSQL serving layer (`mart_ier.*` + `ops.ier_refresh_log`).

---

## 1. Prerequisites
Ensure the Docker stack is running (`docker compose ps` shows `postgres`, `ingestion-api`, `airflow`, `grafana`, `bi-dashboard` all `Up`) and the `mart_ier` schema is populated (`Refresh #0` baseline + live Airflow refreshes).

---

## 2. Connect Power BI Desktop to PostgreSQL (`mart_ier`)
1. Open **Power BI Desktop** -> **Get Data** -> **PostgreSQL database**.
2. Enter:
   - **Server**: `localhost:5433`
   - **Database**: `pharma_dwh`
   - **Data Connectivity mode**: **Import**
3. Credentials (Database tab): Username `pharma`, Password `pharma` (disable encryption if prompted on localhost).
4. In the Navigator, select **all 11 tables**:
   - **6 Conformed Slicer Dimensions** (`mart_ier`):
     - `mart_ier.dim_year`
     - `mart_ier.dim_year_month`
     - `mart_ier.dim_warehouse`
     - `mart_ier.dim_region`
     - `mart_ier.dim_coldchain`
     - `mart_ier.dim_expiry_band`
   - **4 Pre-Aggregated Gold BI Fact Cubes** (`mart_ier`):
     - `mart_ier.warehouse_stock_cube`
     - `mart_ier.expiry_disease_cube`
     - `mart_ier.replenishment_cube`
     - `mart_ier.mfg_batch_cube`
   - **1 Live Refresh Audit Table** (`ops`):
     - `ops.ier_refresh_log`
5. Click **Load**.

---

## 3. Configure Star-Schema Model Relationships (Model View)
Delete any auto-detected ambiguous relationships, then wire clean **One-to-Many (`1:*`), Single cross-filter direction** joins:

| From (1-side Dimension) | To (`*`-side Table) | Column | Notes |
|---|---|---|---|
| `dim_year` | `dim_year_month` | `year` | Single calendar path (do **not** link `dim_year` directly to cubes) |
| `dim_year_month` | `warehouse_stock_cube` | `year_month` | Drives Monthly Date Slider + trend charts |
| `dim_year_month` | `expiry_disease_cube` | `year_month` | Drives 30/60/90d Expiry Matrix & Action Table |
| `dim_year_month` | `replenishment_cube` | `year_month` | Drives Carrier OTIF & Freight visuals |
| `dim_year_month` | `mfg_batch_cube` | `year_month` | Drives Plant Yield & Lead-Time visuals |
| `dim_region` | `dim_warehouse` | `region` | Clean 2-level geography hierarchy (`Region -> Warehouse`) |
| `dim_warehouse` | `warehouse_stock_cube` | `warehouse_id` | Filters stockouts, overstocks, FEFO, bin util |
| `dim_warehouse` | `expiry_disease_cube` | `warehouse_id` | Filters disease/SKU expiry exposure & Action Table |
| `dim_warehouse` | `replenishment_cube` | `warehouse_id` | Filters inbound manufacturer deliveries |
| `dim_coldchain` | `warehouse_stock_cube` | `cold_chain_flag` | Filters Cold-Chain (`2-8 C`) vs Ambient (`15-25 C`) |
| `dim_coldchain` | `expiry_disease_cube` | `cold_chain_flag` | Filters Expiry Risk by temperature regime |
| `dim_coldchain` | `replenishment_cube` | `cold_chain_flag` | Filters inbound cold-chain OTIF |
| `dim_coldchain` | `mfg_batch_cube` | `cold_chain_flag` | Filters cold-chain batch yield |
| `dim_expiry_band` | `warehouse_stock_cube` | `expiry_risk_band` | Slices stock health by expiry risk bucket |
| `dim_expiry_band` | `expiry_disease_cube` | `expiry_risk_band` | Slices disease/SKU exposure by expiry bucket |
| `ops.ier_refresh_log` | *(Disconnected)* | — | Intentionally unlinked; drives top Refresh Badge & live deltas |

### Required Sort-By-Column Settings (Table View)
1. Select `mart_ier dim_year_month[year_month]` -> **Column tools** -> **Sort by column** -> `month_sort`.
2. Select `mart_ier dim_expiry_band[expiry_risk_band]` -> **Column tools** -> **Sort by column** -> `band_sort`.

---

## 4. Import All 38 DAX Measures (1-Paste TMDL)
1. In Power BI Desktop left sidebar, open **TMDL View** (enable under *Options -> Preview features -> TMDL view* if not visible).
2. Open [`dashboards/ier_measures.tmdl`](../../dashboards/ier_measures.tmdl), copy the entire file, paste into TMDL View, and click **Apply**.
3. All **38 DAX measures** are created cleanly inside 6 folders under `mart_ier warehouse_stock_cube`:
   - `01 Inventory & Stock Health` (Kimball semi-additive `Ending Inventory Value ($)`, `Avg Daily Inventory Value ($)`, `Stockout Events`, `Overstock Events`, `Avg Bin Utilization (%)`)
   - `02 Expiry Financial Risk` (`At-Risk 30d/60d/90d Value ($)`, `Expired Write-Off Value ($)`, `Cold-Chain 90d At-Risk ($)`)
   - `03 FEFO & Warehouse Ops` (`FEFO Compliance (%)`, `Avg Dock-to-Stock (hrs)`, `Order Picking Accuracy (%)`)
   - `04 Replenishment & Mfg` (`Delivery OTIF (%)`, `Total Freight Cost ($)`, `Freight per Pack ($)`, `Mfg Yield (%)`)
   - `05 Action Table` (`IER Recommended Action` deterministic SLA tag)
   - `06 Refresh Deltas` (`IER Refresh Badge` + live Green/Red triangle arrows with **inverse red-on-increase** logic for Expiry Risk and Stockouts)

---

## 5. Apply Corporate Theme
1. **View** -> **Themes** -> **Browse for themes** -> select [`dashboards/pharma_coldchain_theme.json`](../../dashboards/pharma_coldchain_theme.json).
2. Canvas size: **16:9 (1280 x 720)**, subtle light gray background `#F4F7FA`, white rounded visual cards (`border-radius: 10px`).

---

## 6. Build the 2-Page F/Z Executive Dashboard

### Global Synced Slicer Bar (Top Header on Both Pages)
Add 4 compact slicers (enable **Sync slicers** across Page 1 and Page 2):
- **Date Range Slider** (`dim_year_month[month_date]`, *Between* slider)
- **Region** (`dim_region[region]`, dropdown)
- **Warehouse** (`dim_warehouse[warehouse_name]`, dropdown)
- **Storage Regime** (`dim_coldchain[storage_label]`, tile/pill)
- **Live Refresh Badge** (Card visual bound to `[IER Refresh Badge]` top-right in navy pill `#0B2545`)

---

### Page 1: `IER Executive Control Tower — Stock Health & Expiry Risk`
**Row 1 — 5 Executive KPI Cards (New Card Visual with Reference Labels for Live Refresh Deltas):**
1. **Ending Inventory Value ($)** -> Callout `[Ending Inventory Value ($)]` | Reference label `[Ending Inv Delta vs Prev Refresh]` (font color conditional formatting -> Field value -> `[Ending Inv Delta Color]`)
2. **Near-Expiry 90d Risk ($)** -> Callout `[At-Risk 90d Value ($)]` | Reference label `[At-Risk 90d Delta vs Prev Refresh]` (color `[At-Risk 90d Delta Color]` — **red if risk grows!**)
3. **Stockout Events** -> Callout `[Stockout Events]` | Reference label `[Stockout Delta vs Prev Refresh]` (color `[Stockout Delta Color]` — **red if stockouts rise!**)
4. **FEFO Compliance (%)** -> Callout `[FEFO Compliance (%)]` | Reference label `[FEFO Delta vs Prev Refresh]` (color `[FEFO Delta Color]`)
5. **Delivery OTIF (%)** -> Callout `[Delivery OTIF (%)]` | Reference label `[OTIF Delta vs Prev Refresh]` (color `[OTIF Delta Color]`)

**Row 2 — Middle Trend & Risk Split (2-Column 60% / 40%):**
- **Left (Line and Stacked Column Chart)**: *Monthly Stockout vs Overstock Trend & FEFO Compliance %*
  - X-axis: `dim_year_month[year_month]`
  - Column Y-axis: `[Stockout Events]` (Crimson `#D92D20`) + `[Overstock Events]` (Amber `#F59E0B`)
  - Line Y-axis: `[FEFO Compliance (%)]` (Teal `#0E7C7B`, target reference line at `95%`)
- **Right (Clustered Bar Chart)**: *30 / 60 / 90-Day Financial Expiry Exposure by Risk Band*
  - Y-axis: `dim_expiry_band[expiry_risk_band]` (sorted by `band_sort`)
  - X-axis: `SUM(expiry_disease_cube[eom_inventory_value_usd])` or `[At-Risk 30d/60d/90d Value ($)]` split by `dim_coldchain[storage_label]`

**Row 3 — Bottom Portfolio Diagnostics (2-Column 50% / 50%):**
- **Left (Clustered Column Chart)**: *Warehouse Stockout & Overstock Burden by Hub*
  - X-axis: `dim_warehouse[warehouse_name]`
  - Y-axis: `[Stockout Events]`, `[Overstock Events]`
- **Right (Treemap)**: *Near-Expiry 90d Financial Risk ($) by Disease Category*
  - Category: `expiry_disease_cube[disease_category]`
  - Values: `[At-Risk 90d Value ($)]` (click any tile to cross-filter the entire page!)

---

### Page 2: `FEFO Operations, Replenishment OTIF & Action Workbench`
**Row 1 — 4 Operational KPI Cards:**
1. **Overstock Events** (`[Overstock Events]` + `[Overstock Rate (%)]`)
2. **Avg Bin Utilization (%)** (`[Avg Bin Utilization (%)]`)
3. **Avg Dock-to-Stock (hrs)** (`[Avg Dock-to-Stock (hrs)]`)
4. **Mfg Batch Yield (%)** (`[Mfg Yield (%)]` + `[Avg Mfg Lead Time (days)]`)

**Row 2 — Upstream Replenishment & Warehouse Efficiency (2-Column 50% / 50%):**
- **Left (Combo Chart)**: *Carrier OTIF (%) vs Total Freight Cost ($)*
  - X-axis: `replenishment_cube[carrier_name]`
  - Column Y-axis: `[Total Freight Cost ($)]`
  - Line Y-axis: `[Delivery OTIF (%)]` (target line `90%`)
- **Right (Clustered Bar Chart)**: *Manufacturing Plant Yield (%) & Lead Time (days)*
  - Y-axis: `mfg_batch_cube[plant_name]`
  - X-axis: `[Mfg Yield (%)]` (tooltip: `[Avg Mfg Lead Time (days)]`, `SUM(batch_count)`)

**Row 3 — Full-Width Prescriptive Action Workbench (Table Visual):**
*Warehouse x Medicine Priority Intervention Queue*
- Columns: `dim_warehouse[warehouse_name]`, `expiry_disease_cube[med_name]`, `expiry_disease_cube[disease_category]`, `dim_coldchain[storage_label]`, `[At-Risk 30d Value ($)]`, `[At-Risk 90d Value ($)]`, `[SKU Stockout Events]`, `[SKU Overstock Events]`, `[SKU FEFO Compliance (%)]`, **`[IER Recommended Action]`**
- Sort descending by `[At-Risk 90d Value ($)]`.
- **Conditional Formatting (CRITICAL: Always use `Number`, NEVER `Percent` in Power BI Rules!)**:
  - `[SKU FEFO Compliance (%)]` background: Red `< 0.94`, Amber `0.94..0.96`, Green `>= 0.96`.
  - `[SKU Stockout Events]` background: Red `>= 10`, Amber `3..9`, Light Green `< 3`.
  - `[At-Risk 30d Value ($)]` data bars in Crimson `#D92D20`.

---

## 7. Live 2x Refresh Demo Procedure (Airflow -> Power BI)
1. Open Airflow UI (`http://localhost:8080/dags/phase2_ier_pipeline/grid`).
2. Trigger **`phase2_ier_pipeline`** (generates next future month `2026-0X` across `02` Mfg, `03` Delivery, `04` Warehouse -> loads Postgres -> rebuilds `warehouse/ier.duckdb` -> updates Hive Parquet & `mart_ier.*` -> appends `ops.ier_refresh_log`).
3. Wait ~40 seconds for all 8 Airflow nodes to turn green.
4. In Power BI Desktop, click **Home -> Refresh**.
5. Observe live updates in ~2 seconds:
   - Top-right **Refresh Badge** increments (`Refresh #0 -> #1 -> #2`, `36 -> 37 -> 38 Months`)
   - **Ending Inventory Value**, **Near-Expiry 90d Risk**, **Stockout Events**, **FEFO %**, and **OTIF %** delta triangles update live with green/red directional indicators
   - Monthly timeline extends by +1 full month automatically.
