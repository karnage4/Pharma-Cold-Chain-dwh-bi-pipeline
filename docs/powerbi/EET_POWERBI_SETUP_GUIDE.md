# Phase 3 (Milestone 4) — End-to-End Traceability & Cold-Chain Performance (EET) Power BI Setup Guide

## 1. Opening & Refreshing the Power BI Application
1. Ensure Docker containers are running (`postgres`, `airflow`, `grafana`, `ingestion-api` UP).
2. Double-click **`dashboards/Milestone.4.EET.BI.Dashboard.pbip`** in Power BI Desktop (this automatically loads the `.SemanticModel/` TMDL and `.Report/` PBIR `2.0.0` definitions).
3. If prompted for PostgreSQL credentials for `localhost:5433` / `pharma_dwh`, select **Database** credentials:
   - **User name**: `pharma`
   - **Password**: `pharma_pass`
4. Click **Home → Refresh** (~2 seconds). The top-right blue pill will display your live refresh number and coverage (`↺ Refresh #2 | 39 Months`), and all 5 Page 1 KPIs will populate with live green/red `UNICHAR` delta arrows!
5. Click **File → Save As** → save a packaged copy to **`dashboards/Milestone.4.EET.BI.Dashboard.pbix`** (if you also want a single-file `.pbix` snapshot alongside `.pbip`).

## 2. Blue Clinical Layout & Visual Inventory
- **Left Synced Filter Rail (Both Pages)**:
  - **2-Page Navigator**: `EET Overview` / `Compliance Queue`
  - **Reset All Filters Button**: 1-click bookmark reset
  - **Time Period Slider**: Horizontal `dim_year_month[month_date]` slicer
  - **4 Clean Tickbox Filters (No `Select all`)**: `Region`, `Storage Regime`, `Asset Type` (`Warehouse Zone` vs. `In-Transit Vehicle`), `Alert Severity` (`Critical`, `Warning`, `Normal`)
- **Page 1 — `EET Overview`**:
  - **5 Top KPI Cards** (with live green/red arrows vs. previous refresh): `Cold-Chain Compliance (%)`, `Total Excursions`, `Critical Breaches`, `Thermal Exposure (hrs)`, `Carrier OTIF (%)`
  - **4 Charts**:
    1. *Time Series (`lineStackedColumnComboChart`)*: Monthly Excursion Events (`Temp`, `Humidity`, `Shock`) vs. `Cold-Chain Compliance (%)`
    2. *Donut Chart (`donutChart`)*: Excursion Share by Root-Cause Breach Type
    3. *Bar Chart (`clusteredBarChart`)*: Excursion & Critical Breach Load by Regional Warehouse Hub
    4. *Thermal Heatmap Matrix (`pivotTable`)*: Hub × Time-of-Day Band (`00-05 Night` through `18-23 Evening`) with RAG Blue-Amber-Red cell shading
- **Page 2 — `Compliance Queue`**:
  - **4 Operational KPI Cards**: `Temp Breaches`, `Humidity Breaches`, `Shock Breaches`, `Total Freight Spend ($)`
  - **3 Charts Only**:
    1. *Top-Left (`lineClusteredColumnComboChart`)*: Carrier Freight Spend ($) vs. Delivery OTIF (%)
    2. *Top-Right (`clusteredBarChart`)*: Top Storage Zones & In-Transit Vehicles by Thermal Exposure (hrs)
    3. *Bottom Full-Width (`tableEx`)*: End-to-End Traceability & Regulatory QA Compliance Report Table with DAX RAG cell shading and blank Total action cell (`HASONEVALUE`)

## 3. Running Live 2× Refreshes During Demo
1. Open Airflow at `http://localhost:8080/dags/phase3_eet_pipeline/grid`.
2. Unpause `phase3_eet_pipeline` briefly (or click **Trigger DAG** twice, waiting ~42s for each 8-task run to turn dark green), then pause it again.
3. Click **Home → Refresh** in Power BI Desktop after each Airflow run to watch the Refresh pill, Time Slider, KPIs, and Green/Red delta arrows update live in ~2 seconds!
