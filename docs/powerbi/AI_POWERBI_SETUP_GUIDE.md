# Milestone 5 (Phase 4 Bonus) — 3-Page Blue Power BI Enterprise 360 Setup & Demo Guide

## 1. Opening the 3-Page Enterprise 360 Dashboard
1. Ensure Docker is running (`postgres`, `airflow`, `grafana`, `ingestion-api` UP).
2. Double-click **`dashboards/Milestone.5.AI.BI.Dashboard.pbip`** in **Power BI Desktop**.
3. If prompted for PostgreSQL credentials on `localhost:5433` (`pharma_dwh`), choose **Database** authentication (`pharma` / `pharma_pass`) and click **Load / Refresh**.

## 2. Semantic Model (`mart_efc.*` + `ops.efc_refresh_log` — 48 DAX Measures)
- **6 Conformed Slicer Dimensions** (zero ambiguous paths):
  - `dim_year` -> `dim_year_month` -> 3 time-series cubes
  - `dim_region` -> `dim_warehouse` -> 4 cubes
  - `dim_coldchain` (`Cold-Chain (2-8 C)` vs. `Ambient (15-25 C)`)
  - `dim_disease` (powers Page 1 Treemap & Page 3 Heatmap)
- **5 Cross-Domain 360 Cubes**: `monthly_360_cube`, `sku_360_risk_cube`, `carrier_supply_360_cube`, `coldchain_funnel_cube`, `de_pipeline_health_cube` + `ops.efc_refresh_log`.

## 3. Three Distinct Analytical Pages (11 Unique Visual Types)
- **Page 1 (`360 View`)**: Left synced rail (3-Page Nav, `Reset Filters`, Time Slider, 4 non-scrolling tickboxes with `Select all` removed) + 5 bold KPI cards with live Green/Red arrows (`Net Sales`, `Ending Stock EOM`, `90d Risk`, `Compliance %`, `Carrier OTIF %`) + 4 charts (Combo Time Series, Regional Donut, Hub Stock vs Risk Bar, Disease Treemap).
- **Page 2 (`Supply`)**: 2 **Speedometer Gauges** (`FEFO Compliance %` vs 96% target, `Mfg Batch Yield %` vs 95% target) + 2 bold KPIs (`Hospital Stockouts`, `Total Excursions`) + **3 charts only** (`4-Fact SKU Risk Scatter`, `Carrier Freight vs OTIF Combo`, and full-width RAG `Enterprise 360 Prescriptive Action Report`).
- **Page 3 (`Cold Ops`)**: 2 **Speedometer Gauges** (`Cold-Chain Compliance %` vs 99.5% target, live `DE Batch Health %` vs 98% SLA) + 2 bold KPIs (`Critical Breaches`, `Gross Margin %`) + 4 unique charts (`Hub x Disease Risk Heatmap`, `Monthly Downstream Demand Area`, `Hub Thermal Exposure Column`, and `Cold-Chain Risk Triage Funnel`).

## 4. Demonstrating 2x Live End-to-End Refreshes
1. Open Airflow at `http://localhost:8080/dags/phase4_efc_master_pipeline/grid`.
2. Trigger `phase4_efc_master_pipeline` (runs the 5-thread 24/7 simulator -> Bronze -> Cross-Mart Sensor -> Constellation Fusion -> Multi-Fact OLAP/Parquet -> `mart_efc.*`).
3. Click **Home -> Refresh** in Power BI Desktop: watch the top-right **`Refresh #X | XX Months`** pill, Net Sales, EOM Stock, Excursions, Speedometer Gauges, and Green/Red delta arrows update automatically in ~2 seconds. Repeat once more for the 2nd live refresh.
