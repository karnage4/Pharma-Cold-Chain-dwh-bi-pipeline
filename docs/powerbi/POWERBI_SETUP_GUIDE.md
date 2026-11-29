# Power BI Desktop Setup & Live Refresh Guide (Phase 1 — Milestone 2: SDI BI)

Connect **Power BI Desktop** directly to our automated **PostgreSQL Gold Serving Layer (`mart_sdi.*`)** published by Apache Airflow Task 9 (`publish_bi_mart`) — zero DuckDB ODBC driver issues, zero write-lock conflicts, and ~2-second live refreshes!

---

## Step 1 — Verify Docker Stack is Running

In PowerShell from the repository root:
```powershell
docker compose ps
```
Confirm `postgres` (`0.0.0.0:5433->5432`) and `airflow` (`0.0.0.0:8080->8080`) are **Up**.

---

## Step 2 — Connect Power BI Desktop to PostgreSQL (`localhost:5433`)

1. Open **Power BI Desktop**.
2. Click **Home → Get Data → Database → PostgreSQL database → Connect**.
3. Fill in:
   - **Server**: `localhost:5433`
   - **Database**: `pharma_dwh`
   - **Data Connectivity mode**: **Import** *(recommended for full DAX + 2-second live refresh)*
4. Click **OK** → choose **Database** authentication on the left:
   - **User name**: `pharma`
   - **Password**: `pharma_pass`
5. **SSL / Encryption Note**: Local Docker Postgres runs without SSL. If prompted *"Unable to connect using an encrypted connection"*, click **OK** to connect unencrypted *(or go to File → Options → Data source settings → Edit Permissions → uncheck **Encrypt connections**)*.
6. In the **Navigator**, check these **11 tables**:
   - **6 Conformed Slicer Dimensions**: `mart_sdi.dim_year`, `mart_sdi.dim_year_month`, `mart_sdi.dim_region`, `mart_sdi.dim_coldchain`, `mart_sdi.dim_rx`, `mart_sdi.dim_season`
   - **4 Gold Fact Cubes**: `mart_sdi.sales_cube`, `mart_sdi.hospital_cube`, `mart_sdi.coldchain_velocity`, `mart_sdi.city_sku_action`
   - **1 Live Refresh Audit Table**: `ops.bi_refresh_log`
7. Click **Load**.

---

## Step 3 — Apply Our Exact Pharma Cold-Chain Theme (1 Click)

1. Go to **View → Themes dropdown → Browse for themes**.
2. Select `dashboards/pharma_coldchain_theme.json`.
   - Instantly applies Deep Navy (`#0B1F3A`), Medical Teal (`#0D9488`), Vivid Blue (`#1D4ED8`), Amber (`#D97706`), Red (`#DC2626`), Segoe UI fonts, `#F1F5F9` canvas, and crisp rounded white cards!

---

## Step 4 — Wire the Star Schema Relationships (Model View)

Open **Model View** (left sidebar) and verify/create these clean **1-to-Many (`1:*`, Single direction)** relationships so all 6 global slicers filter every visual simultaneously:

| Dimension (1-Side) | Column | Connects To (`*`-Side Fact Cubes) |
|---|---|---|
| `mart_sdi dim_year` | `year` | `sales_cube[year]`, `hospital_cube[year]`, `coldchain_velocity[year]`, `city_sku_action[year]` |
| `mart_sdi dim_year_month` | `year_month` | `sales_cube[year_month]`, `hospital_cube[year_month]` *(deactivate `dim_year` -> `sales_cube`/`hospital_cube` if Power BI flags ambiguity, and instead connect `dim_year[year]` -> `dim_year_month[year]`!)* |
| `mart_sdi dim_region` | `region` | `sales_cube[region]`, `hospital_cube[region]`, `coldchain_velocity[region]`, `city_sku_action[region]` |
| `mart_sdi dim_coldchain` | `cold_chain_flag` | `sales_cube[cold_chain_flag]`, `hospital_cube[cold_chain_flag]`, `coldchain_velocity[cold_chain_flag]`, `city_sku_action[cold_chain_flag]` |
| `mart_sdi dim_rx` | `prescription_class` | `sales_cube[prescription_class]`, `hospital_cube[prescription_class]`, `coldchain_velocity[prescription_class]`, `city_sku_action[prescription_class]` |
| `mart_sdi dim_season` | `season` | `sales_cube[season]`, `hospital_cube[season]`, `coldchain_velocity[season]`, `city_sku_action[season]` |

- Leave `ops bi_refresh_log` **unconnected** (standalone audit table for Page 2).
- **Sort-By-Column Setup** (in Table View):
  - Select `dim_year_month[year_month]` → **Column tools → Sort by column → `month_sort`**.
  - Select `dim_season[season]` → **Column tools → Sort by column → `season_sort`**.

---

## Step 5 — Create the `_Measures` Table & Paste DAX Measures

Click **Home → Enter Data**, name the table `_Measures`, click **Load**. Then right-click `_Measures` → **New measure** for each measure below (replace table prefixes if Power BI named them `mart_sdi sales_cube` — e.g., `'mart_sdi sales_cube'[net_sales]`):

```dax
// === GROUP A: COMMERCIAL KPIs ===
Net Sales Value = SUM('mart_sdi sales_cube'[net_sales])
Gross Margin $ = SUM('mart_sdi sales_cube'[gross_margin])
Gross Margin % = DIVIDE([Gross Margin $], [Net Sales Value], 0)
ATV = DIVIDE([Net Sales Value], SUM('mart_sdi sales_cube'[distinct_txns]), 0)
Discount Leakage % = DIVIDE(SUM('mart_sdi sales_cube'[discount_amount]), SUM('mart_sdi sales_cube'[gross_sales]), 0)
Return Rate % = DIVIDE(SUM('mart_sdi sales_cube'[returned_packs]), SUM('mart_sdi sales_cube'[packs_sold]), 0)
Store Delivery OTIF % = DIVIDE(SUM('mart_sdi sales_cube'[otif_deliveries]), SUM('mart_sdi sales_cube'[total_deliveries]), 0)
Near-Expiry <90d % = DIVIDE(SUM('mart_sdi sales_cube'[critical_expiry_packs]), SUM('mart_sdi sales_cube'[packs_sold]), 0)
Avg Shelf Dwell Days = DIVIDE(SUM('mart_sdi sales_cube'[sum_dwell_days]), SUM('mart_sdi sales_cube'[dwell_cnt]), 0)

// === GROUP B: CLINICAL & CROSS-FACT KPIs ===
Hospital Forecast = SUM('mart_sdi hospital_cube'[forecast_packs])
Hospital Consumed = SUM('mart_sdi hospital_cube'[consumed_packs])
Hospital Unfulfilled = SUM('mart_sdi hospital_cube'[unfulfilled_packs])
Hospital Stockout Days = SUM('mart_sdi hospital_cube'[stockout_days])
Forecast Error WAPE % = DIVIDE(SUM('mart_sdi hospital_cube'[abs_forecast_err]), [Hospital Consumed], 0)
Clinical Consumption Density = DIVIDE([Hospital Consumed], SUM('mart_sdi hospital_cube'[occupied_bed_days]), 0)
Unconstrained Demand = SUM('mart_sdi sales_cube'[packs_sold]) + [Hospital Consumed] + [Hospital Unfulfilled]
Price Var vs MRP % = DIVIDE(SUM('mart_sdi coldchain_velocity'[net_sales]) - SUM('mart_sdi coldchain_velocity'[mrp_benchmark_value]), SUM('mart_sdi coldchain_velocity'[mrp_benchmark_value]), 0)

// === CONDITIONAL COLOR FOR 2026 AUTOMATED REFRESH BARS ===
Monthly Bar Color = IF(MAX('mart_sdi dim_year_month'[year]) >= 2026, "#1D4ED8", "#0D9488")

// === ACTION REPORT TABLE MEASURES ===
Action Near Expiry % = DIVIDE(SUM('mart_sdi city_sku_action'[critical_expiry_packs]), SUM('mart_sdi city_sku_action'[retail_packs_sold]), 0)
Action WAPE % = DIVIDE(SUM('mart_sdi city_sku_action'[abs_forecast_err]), SUM('mart_sdi city_sku_action'[hosp_consumed_packs]), 0)
Action OTIF % = DIVIDE(SUM('mart_sdi city_sku_action'[otif_deliveries]), SUM('mart_sdi city_sku_action'[total_deliveries]), 0)
Action Margin % = DIVIDE(SUM('mart_sdi city_sku_action'[retail_margin_usd]), SUM('mart_sdi city_sku_action'[retail_nsv_usd]), 0)

Recommended Action =
VAR so = SUM('mart_sdi city_sku_action'[hosp_stockout_days])
VAR ne = [Action Near Expiry %]
VAR w  = [Action WAPE %]
VAR ot = [Action OTIF %]
RETURN
SWITCH(
    TRUE(),
    so >= 15, "URGENT: Emergency Replenish",
    ne >= 0.06, "ROUTE FEFO: Cut Expiry Risk",
    w >= 0.15 && SUM('mart_sdi city_sku_action'[hosp_consumed_packs]) > 0, "ADJUST FORECAST (High WAPE)",
    so >= 8 || ot < 0.90, "MONITOR: Replenishment Watch",
    "HEALTHY: Standard Replenish"
)

// === LIVE REFRESH BANNER (ops.bi_refresh_log) ===
Latest Refresh Banner =
VAR lastId = MAX('ops bi_refresh_log'[id])
VAR lastTs = CALCULATE(MAX('ops bi_refresh_log'[refreshed_at_utc]), 'ops bi_refresh_log'[id] = lastId)
VAR months = CALCULATE(MAX('ops bi_refresh_log'[distinct_months]), 'ops bi_refresh_log'[id] = lastId)
RETURN "Refresh #" & lastId & " | " & FORMAT(lastTs, "yyyy-mm-dd hh:nn") & " UTC | " & months & " Months"
```

Format currency measures as `$#,0.00`, percentage measures as `0.0%`, and pack/day counts as `#,0`.

---

## Step 6 — Build the 2-Page F/Z-Pattern Dashboard Layout

### Page 1 — `Executive SDI Dashboard`
1. **Top Header**: Dark Navy (`#0B1F3A`) rectangle with title + Card showing `[Latest Refresh Banner]`.
2. **Global Slicer Strip**: 6 Dropdown Slicers (`dim_year[year]`, `dim_region[region]`, `sales_cube[sales_channel]`, `dim_coldchain[storage_label]`, `dim_rx[prescription_class]`, `dim_season[season]`) + **Insert → Buttons → Clear all slicers**.
3. **Band 1 — 5 Gestalt KPI Cards** (Left → Right):
   - `[Net Sales Value]` (+ reference labels `[ATV]`, `[Discount Leakage %]`)
   - `[Gross Margin %]` (+ `[Gross Margin $]`, `[Return Rate %]`)
   - `[Unconstrained Demand]`
   - `[Hospital Stockout Days]` *(Amber `#FFFBEB` card fill)* (+ `[Forecast Error WAPE %]`, `[Clinical Consumption Density]`)
   - `[Store Delivery OTIF %]` (+ `[Near-Expiry <90d %]`, `[Avg Shelf Dwell Days]`)
4. **Band 2 — 4 Core Analytical Charts (2×2 Grid)**:
   - **Chart 1 (Top-Left)**: *Line and Clustered Column Chart* — X: `dim_year_month[year_month]`, Column Y: `[Net Sales Value]` (Data Colors → `fx` → Field value → `[Monthly Bar Color]`), Line Y: `[Gross Margin %]`.
   - **Chart 2 (Top-Right)**: *Stacked Bar Chart* — Y: `dim_region[region]`, X: `[Net Sales Value]`, Legend: `sales_cube[sales_channel]`, Tooltips: `[Gross Margin %]`, `[Return Rate %]`.
   - **Chart 3 (Bottom-Left)**: *Clustered Column Chart* — X: `hospital_cube[therapeutic_class]` + drill-down to `hospital_cube[hospital_name]`, Y: `[Hospital Forecast]`, `[Hospital Consumed]`, `[Hospital Unfulfilled]`.
   - **Chart 4 (Bottom-Right)**: *Clustered Bar Chart* — Visual filter `cold_chain_flag = "Y"`, Y: `coldchain_velocity[med_name]`, X: `SUM(retail_packs_sold)`, Legend: `therapeutic_class`, Top N = Top 10 *(duplicate via Bookmark button for Bottom 10 Slow-Moving!)*.
5. **Band 3 — Bottom Actionable Report Table**:
   - *Table Visual* on `city_sku_action`: `city`, `region`, `med_name`, `cold_chain_flag`, `SUM(unconstrained_demand_packs)`, `SUM(retail_nsv_usd)`, `[Action Margin %]`, `SUM(hosp_stockout_days)`, `[Action Near Expiry %]`, `[Action OTIF %]`, `[Recommended Action]`.

### Page 2 — `Live Refresh Audit Trail`
- *Clustered Column Chart*: X = `bi_refresh_log[run_label]`, Y = `bi_refresh_log[total_nsv_usd]`, Data Labels = `distinct_months`.
- *Line Chart*: X = `bi_refresh_log[run_label]`, Y = `bi_refresh_log[sales_rows]`.
- *Table Visual*: All columns of `ops bi_refresh_log` sorted by `id` descending.

Save workbook as **`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`**.

---

## Step 7 — Live 2× Refresh Demonstration in Power BI

1. Open your saved `.pbix` in Power BI Desktop (shows current `41 Months`, `610,000` sales, `$7.29M` NSV).
2. In Airflow (`http://localhost:8080`), trigger `phase1_sdi_pipeline` with config `{"run_label": "refresh_07"}` (July 2026) and wait for Task 9 (`publish_bi_mart`) to turn green.
3. Click **Home → Refresh** in Power BI Desktop (~2 seconds) → **`2026-07` Vivid Blue bar appears**, KPIs jump to `42 Months` / `620,000` sales, and a new row appears on Page 2!
4. Trigger once more with `{"run_label": "refresh_08"}` (August 2026) → click **Home → Refresh** → **`2026-08` appears live** (`43 Months` / `630,000` sales)!
