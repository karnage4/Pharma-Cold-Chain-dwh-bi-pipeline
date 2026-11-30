# Pharma Cold-Chain SDI — Power BI Dashboard & KPI Analysis

> **Scope**: Phase 1 — Milestone 2 (Sales & Demand Intelligence Business BI)  
> **Serving Layer**: PostgreSQL Gold BI Mart (`mart_sdi.*` + `ops.bi_refresh_log`, published automatically by Airflow Task 9 `publish_bi_mart` from DuckDB `warehouse/sdi.duckdb`)  
> **Verified Reconciliation**: `\$0.00` commercial variance and `0`-pack clinical variance vs. DuckDB facts (`tests/test_bi_mart.py` — 5/5 PASS)

---

## 1. Executive Summary & Live Dataset Progression

The **Pharma Cold-Chain SDI Executive Dashboard** unifies two traditionally siloed pharmaceutical streams—**Commercial Pharmacy Sales** (`fact_pharmacy_sales`) and **Hospital Clinical Demand** (`fact_hospital_demand`)—over a conformed Star Schema (`dim_year`, `dim_year_month`, `dim_region`, `dim_coldchain`, `dim_rx`, `dim_season`).

Because the Airflow DAG (`phase1_sdi_pipeline`, 9 tasks) automatically appends the next non-overlapping calendar month on every refresh without wiping history, the Power BI workbook tracks continuous multi-year growth (`2023-01` onward):

| Snapshot / Refresh | Run Label | Coverage (`max_date`) | Distinct Months | Sales Rows | Net Sales Value (USD) |
|---|---|---|---:|---:|---:|
| Baseline | `baseline_2026_03` | `2026-03-31` | 39 | 590,000 | \$7,050,000+ |
| Live Refresh #1 | `dag_20261127T120000` | `2026-05-31` | 40 | 600,000 | \$7,170,000+ |
| Live Refresh #2 | `refresh_06` | `2026-06-30` | 41 | 610,000 | \$7,290,000+ |
| Live Refresh #4 | `dag_20261128T180000` | `2026-07-31` | 42 | 620,000 | \$7,412,628.50 |
| Live Refresh #6 *(Power BI baseline)* | `pbi_star_schema_ready` | `2026-08-31` | 43 | 630,000 | \$7,532,525.33 |
| Live Refresh #7 *(Auto-scheduled)* | `dag_20261129T060000` | `2026-09-30` | 44 | 640,000 | \$7,650,172.80 |
| Live Refresh #8 *(Auto-scheduled)* | `dag_20261129T120000` | `2026-10-31` | 45 | 650,000 | \$7,769,107.57 |
| Live Refresh #9 *(Latest in Postgres)* | `dag_20261129T202404` | `2026-11-30` | 46 | 660,000 | \$7,889,206.99 |

*Clicking **Home → Refresh** in Power BI Desktop pulls the latest `mart_sdi.*` snapshot in ~2 seconds and automatically updates the header badge, all 5 KPI cards, and the monthly 2026 Vivid Blue bars.*

---

## 2. KPI-by-KPI Analytical Breakdown (Band 1 — 5 Gestalt Cards)

All verified baseline values below correspond to the **43-month (`2023-01` to `2026-08`) Power BI verified snapshot** (and advance monotonically on each subsequent refresh).

### Card 1 — Net Sales Value (`\$7.53M`) — *Commercial Top-Line Health*
- **Primary KPI**: `Net Sales Value = SUM('mart_sdi sales_cube'[net_sales])` → **\$7,532,525.33** (`\$7.53M`)
- **Reference KPIs**:
  - **ATV (Average Transaction Value)**: **\$11.96** per transaction (`Net Sales Value / distinct_txns`)
  - **Discount Leakage %** *(BI.Dynamics Row 41 closed gap)*: **1.11%** (`discount_amount / gross_sales`)
- **Analytical Meaning**:
  - Measures net commercial realization after promotional/institutional discounting across `630,000` pharmacy transactions (`749,524` retail packs).
  - **Discount Leakage at 1.11%** is tightly controlled (healthy threshold `< 3.0%`), proving that commercial revenue growth is volume- and mix-driven rather than bought through margin-eroding markdowns.
  - **Decision Trigger**: If `Discount Leakage %` rises above `3.0%` while `ATV` declines, audit channel-specific promotions in `Online E-Commerce` and `In-Store Retail`.

### Card 2 — Gross Margin % (`23.4%`) — *Commercial Profitability & Quality*
- **Primary KPI**: `Gross Margin % = DIVIDE([Gross Margin $], [Net Sales Value], 0)` → **23.4%** (Target: `>= 22.0%`)
- **Reference KPIs**:
  - **Gross Margin \$**: **\$1.76M** (`\$1,761,624.13`)
  - **Return Rate %**: **1.01%** (`returned_packs / packs_sold`)
- **Analytical Meaning**:
  - Gross margin holds consistently above the **22% pharmaceutical commercial target** across both baseline (`2023–2025`) and automated `2026` refresh months, confirming stable unit economics even during Winter/Flu surges.
  - A **1.01% Return Rate** indicates low reverse-logistics friction and minimal damaged/rejected retail shipments (alert threshold `> 2.5%`, especially critical for cold-chain biologics that cannot be restocked once temperature excursions occur).

### Card 3 — Hospital Stockout Days (`237`) — *Clinical Patient-Care Risk (Amber Alert Card)*
- **Primary KPI**: `Hospital Stockout Days = SUM('mart_sdi hospital_cube'[stockout_days])` → **237 days**
- **Reference KPIs**:
  - **Forecast Error WAPE %**: **6.1%** (`SUM(abs_forecast_err) / Hospital Consumed`)
  - **Clinical Consumption Density** *(BI.Dynamics Row 41 closed gap)*: **0.016 packs / occupied bed-day**
- **Analytical Meaning**:
  - Highlighted intentionally in **soft amber (`#FFFBEB` / `#D97706`)** using pre-attentive Gestalt design so executives spot patient-safety risk immediately.
  - Although overall network **WAPE of 6.1%** appears healthy at aggregate level (`< 10%`), **237 cumulative hospital stockout days** prove that aggregate accuracy hides **localized facility- and SKU-level shocks** (e.g., high-acuity facilities like *Pacific University Hospital*, *Gulf Coast Medical Center*, and *University Medical Center* during Winter/Flu spikes).
  - **Clinical Consumption Density (`0.016 packs/bed-day`)** normalizes raw consumption by hospital bed capacity and occupancy rate, enabling fair demand-intensity comparisons between large university medical centers and smaller regional hospitals.

### Card 4 — Unconstrained Demand (`8.91M` / `9M` packs) — *True Cross-Fact Market Demand*
- **Primary KPI**: `Unconstrained Demand = Retail Packs + Hospital Consumed + Hospital Unfulfilled` → **8,906,747 packs** (`8.91M`)
- **Reference KPIs**:
  - **Hospital Forecast**: **~8.0M packs** (`SUM(forecast_packs)`)
  - **Hospital Unfulfilled**: **185,133 packs** (`185K`)
- **Analytical Meaning**:
  - Solves the core pharmaceutical planning blind spot: looking only at pharmacy sales (`749,524` packs) or fulfilled hospital consumption (`7,972,090` packs) **understates true demand by 185,133 unfulfilled clinical packs**.
  - Hospital clinical consumption represents the vast majority of physical pack volume (**~89.5%** of unconstrained pack demand), whereas commercial pharmacy channels drive high-visibility retail revenue and margin capture.
  - **Decision Trigger**: Supply planners must size manufacturing batches and cold-chain safety stock to **Unconstrained Demand (`8.91M`)**, not merely historical fulfilled sales.

### Card 5 — Store Delivery OTIF % (`93.5%`) — *Cold-Chain Fulfillment & Shelf-Life Execution*
- **Primary KPI**: `Store Delivery OTIF % = DIVIDE(otif_deliveries, total_deliveries, 0)` → **93.5%** (Target: `>= 95.0%`)
- **Reference KPIs**:
  - **Near-Expiry `<90d` %**: **2.14%** (`critical_expiry_packs / packs_sold`)
  - **Avg Shelf Dwell Days**: **150.2 days** (`sum_dwell_days / dwell_cnt`)
- **Analytical Meaning**:
  - On-Time In-Full delivery at **93.5%** sits **1.5 percentage points below the 95% gold-standard SLA**, signaling pockets of distributor dispatch lag that feed directly into pharmacy & hospital stockouts.
  - **2.14% Near-Expiry `<90d` share** paired with **150.2 days average shelf dwell** highlights slow-moving inventory pockets where **FEFO (First-Expired, First-Out)** stock rotation and inter-store transfers can prevent write-offs before medicines cross the 90-day critical threshold.

---

## 3. Page 1 Visual-by-Visual Story & Analytical Design (Finalized 2×2 Executive Grid)

Page 1 follows a strict **F / Z executive reading flow** built for rapid 5-second executive comprehension—pairing a smooth temporal trend and geographic channel breakdown on top with two focused part-to-whole concentration visuals underneath (clinical risk concentration on the left, cold-chain biologic volume balance on the right):

### Chart 1 (Top-Left) — Monthly Net Sales Value & Gross Margin % *(Dual-Axis Area Chart)*
- **Business Question**: *WHEN do revenue surges occur, does margin hold steady during peaks, and how do seasonal cycles behave across 2023–2026?*
- **Visual Encoding**:
  - Dark Navy Area = `Net Sales Value` across `dim_year_month[year_month]`.
  - Translucent Teal Area = `Gross Margin %` on secondary Y-axis.
- **Key Insights**:
  - Three unmistakable **annual Winter/Flu demand surges** (`2024-01` ~\$0.5M, `2025-01` ~\$0.95M, and `2026-03` ~\$0.70M) dominate the commercial calendar, proving strong recurring seasonality in pharmaceutical cold-chain & respiratory demand.
  - Across every peak and trough, **Gross Margin % remains tightly disciplined around `23.4%`** (above our `>= 22.0%` target), demonstrating that surges are captured without destructive discounting or COGS margin erosion.
  - Switching from crowded vertical bars to a **Dual-Axis Area Chart** eliminates horizontal scrolling and makes multi-year peak comparison effortless.

### Chart 2 (Top-Right) — Regional Net Sales by Commercial Channel *(Stacked Horizontal Bar)*
- **Business Question**: *WHERE is revenue concentrated geographically, and HOW is it split across commercial channels?*
- **Visual Encoding**:
  - Y-axis = `Region` (`Northeast`, `South`, `West`, `Midwest`), X-axis = `Net Sales Value`, Legend = `Sales Channel` (`In-Store Retail`, `Hospital Dispensary`, `Online E-Commerce`).
- **Key Insights**:
  - **Northeast** is the clear commercial anchor region, generating more than double the net sales of West or Midwest across every channel.
  - **In-Store Retail** (Teal) drives the majority of revenue in every region (~55–65%), followed by **Hospital Dispensary** (Navy) and **Online E-Commerce** (Vivid Blue).
  - Hovering reveals `Gross Margin %`, `Return Rate %`, and `Discount Leakage %` per Region × Channel slice to spot margin leakage by channel.

### Chart 3 (Bottom-Left) — Hospital Shortage Risk Concentration *(Pie Chart — Share of Stockout Days)*
- **Business Question**: *WHICH hospitals account for the bulk of clinical stockout exposure so logistics teams can triage emergency replenishment?*
- **Visual Encoding**:
  - Slices = Top shortage-affected facilities (`hospital_cube[hospital_name]`) sized by `Hospital Stockout Days`.
- **Key Insights (Pareto Risk Concentration)**:
  - **Classic 80/20 risk concentration**: Just **two facilities**—*University Medical Center* (`46` days / **36.8%**) and *Pacific University Hospital* (`41` days / **32.8%**) — account for **69.6% (87 of 125 stockout days)** in the active regional view, followed by *New England Teaching Hospital* (`16` days / `12.8%`), *Great Lakes Medical Center* (`15` days / `12.0%`), and *Mercy Regional Hospital* (`7` days / `5.6%`).
  - **Executive Takeaway**: Rather than spreading safety stock evenly across all 12 hospitals, targeted buffer expansion and priority cold-chain dispatch at the top 2–3 acute facilities immediately resolves ~70% of clinical stockout risk.

### Chart 4 (Bottom-Right) — Top 3 Fast-Moving Cold-Chain (2–8 °C) Medicines *(Donut Chart with Total Callout)*
- **Business Question**: *HOW is temperature-sensitive (2–8 °C) retail pack volume split across our core cold-chain biologics?*
- **Visual Encoding**:
  - Ring Slices = `coldchain_velocity[med_name]` filtered to `cold_chain_flag = "Y"` (`Insulin Glargine`, `Semaglutide`, `Insulin Aspart`), valued by `retail_packs_sold`, with **Total Packs (`13K`)** anchored in the center ring.
- **Key Insights (Balanced Cold-Chain Portfolio)**:
  - Because the cold-chain retail portfolio centers on **3 high-value diabetes/metabolic biologics**, a Donut chart with a center callout is an ideal part-to-whole idiom (3 clean slices, zero clutter).
  - Volume is remarkably **well-balanced across all three SKUs**: **Insulin Glargine** leads at **`5K` packs (`38.28%`)**, followed closely by **Semaglutide** (`4K` packs / **`31.38%`**) and **Insulin Aspart** (`4K` packs / **`30.34%`**), totaling **`13K` packs**.
  - **Executive Takeaway**: Cold-chain warehouse & refrigerated truck capacity cannot be optimized around a single hero SKU—thermal protection, FEFO rotation, and safety-stock allocation must cover all three biologics nearly equally.

---

## 3B. Page 1 Design Critique & Applied Polish Checklist

| Dimension | Score | Notes & Polish |
|---|---:|---|
| **Visual Clarity & Hierarchy** | **9.5 / 10** | Cohesive Navy / Teal / Blue / Amber palette, zero scrollbars, crisp rounded cards, strong F/Z flow. |
| **Analytical Fit to SDI Goals** | **9.0 / 10** | Covers temporal seasonality, regional/channel mix, clinical stockout concentration, and cold-chain SKU split cleanly. |
| **Quick Polish Applied / Recommended** | — | (1) Fix Top-Left secondary Y-axis range to `20%–26%` so tiny `0.5%` margin wiggles aren't visually exaggerated; (2) Add subtitle `Share of Hospital Stockout Days` to Bottom-Left Pie and turn off duplicate right-side legend on Bottom-Right Donut; (3) Clear active slicers before capturing full-network (`45`-month) screenshots. |

*Note on Page 1 vs. Page 2 balance*: Keeping Page 1 visually clean and accessible for executives (Area + Stacked Bar + Risk Pie + Cold-Chain Donut) works especially well because **Page 2** provides the deep diagnostic follow-through (4-variable WAPE × Stockout Scatter Quadrant, City × SKU Action Table, and Live Airflow Refresh Audit).

---

## 4. Operational Action Framework (Closed-Loop Decision Rules)

To bridge executive monitoring (Page 1) with frontline execution (Page 2), `mart_sdi.city_sku_action` evaluates every **City × Medicine** combination against deterministic SLA rules via `[Recommended Action]`:

| Action Tag | Trigger Condition | Operational Owner & Next Step |
|---|---|---|
| **`URGENT: Emergency Replenish`** | `hosp_stockout_days >= 15` | Cold-Chain Logistics — Trigger priority transfer from nearest regional depot |
| **`ROUTE FEFO: Cut Expiry Risk`** | `Action Near Expiry % >= 6.0%` | Pharmacy Inventory Ops — Reallocate `<90d` lots to high-velocity stores/hospitals |
| **`ADJUST FORECAST (High WAPE)`** | `Action WAPE % >= 15.0%` & active consumption | Demand Planning — Re-fit seasonal / Winter-Flu weights for affected SKU |
| **`MONITOR: Replenishment Watch`** | `hosp_stockout_days >= 8` OR `Action OTIF % < 90%` | Regional Supply Lead — Review carrier lead times and safety stock |
| **`HEALTHY: Standard Replenish`** | All metrics within SLA | Automated standard reorder cycle |

---

## 5. Page 2 Visual-by-Visual Analysis — `Operations, Diagnostics & SLA Action Report`

Page 2 extends Page 1's executive overview with **three zero-overlap, cross-filtering operational visuals** (Scatter Quadrant + Disease Portfolio Treemap + Full-Width RAG SLA Report Table):

### Artifact 1 (Top-Left) — Hospital Clinical Risk Matrix *(4-Variable Scatter Quadrant)*
- **Visual Encoding**: 12 hospital bubbles plotted by `Forecast Error WAPE %` (X-axis, dashed `6.0%` benchmark line) × `Hospital Stockout Days` (Y-axis, dashed `15`-day alert line), sized by `Hospital Unfulfilled` packs and colored by `Region`.
- **Verified Live Findings (4-Quadrant Diagnosis)**:
  1. **Top-Right (*Critical Intervention Zone* — WAPE `> 6.0%` & Stockouts `> 15d`)**:
     - **University Medical Center** *(Northeast, ~67 stockout days, ~6.15% WAPE)*, **New England Teaching Hospital** *(Northeast, ~25d, ~6.21% WAPE)*, and **Great Lakes Medical Center** *(Midwest, ~18d, ~6.07% WAPE)* require **both** seasonal forecast recalibration and elevated safety stock.
  2. **Top-Left (*Pure Supply Bottleneck* — WAPE `< 6.0%` yet Stockouts `> 15d`)**:
     - **Pacific University Hospital** *(West, ~57 stockout days at `5.97%` WAPE)* and **Gulf Coast Medical Center** *(South, ~45 stockout days at `5.86%` WAPE)* achieve the **best forecast accuracy in the network (`< 6%`)**, yet still suffer severe clinical stockouts — proving their root cause is **replenishment / cold-chain distribution lag**, not forecasting error.
  3. **Bottom-Right (*Over-Forecast / Wastage Watch* — WAPE `6.4%–6.8%` & `0–10` stockouts)**:
     - **Desert Valley Hospital** (`6.76%` WAPE, `0` stockout days) and **Lakeside Community Hospital** (`6.60%` WAPE, `0` stockout days) exhibit higher forecast variance without shortages, signaling potential over-ordering and expiry exposure.
  4. **Bottom-Left (*Healthy Benchmark Facilities*)**: Remaining facilities operate within both WAPE and stockout SLAs.

### Artifact 2 (Top-Right) — Portfolio Net Sales Mix by Disease Category *(Treemap)*
- **Visual Encoding**: 7 `disease_category` tiles sized by `net_sales` (totaling **\$7.53M**), with `Price Var vs MRP %`, `retail_packs_sold`, `hosp_consumed_packs`, and `stockout_days` in tooltips.
- **Verified Revenue Concentration**:
  - **Diabetes Mellitus (`\$2.05M`, 27.2%)** — #1 commercial anchor (and core home of the 3 cold-chain biologics: *Insulin Glargine*, *Semaglutide*, *Insulin Aspart*).
  - **Respiratory Disease (`\$1.76M`, 23.4%)** — #2 driver behind the recurring Winter/Flu demand surges seen on Page 1.
  - **Gastrointestinal Disease (`\$1.24M`, 16.5%)** — #3 core therapeutic line.
  - **Top 3 Disease Categories combined = `\$5.05M` (67.1% of total NSV)**, followed by *Neurological* (`\$0.80M`), *Infectious Disease* (`\$0.74M`), *Cardiovascular Disease* (`\$0.47M`), and *Pain & Inflammatory* (`\$0.46M`).
  - Clicking any disease tile cross-filters both the Scatter Risk Matrix and the Operational Action Report Table below.

### Artifact 3 (Bottom, Full Width) — City × Medicine Operational SLA & Action Report *(RAG Table)*
- **Visual Encoding**: 11-column operational table over `mart_sdi.city_sku_action` sorted by `Stockout Days` descending, with automated **Red / Amber / Blue / Green** threshold formatting across `Margin %`, `Stockout Days`, `Near-Expiry %`, `OTIF %`, and `Recommended Action`.
- **Verified Bottom-Line Reconciliation**: `8,906,747` Unconstrained Packs | `\$7,532,525.33` Retail NSV | `23.4%` Margin % | `237` Stockout Days | `2.1%` Near-Expiry % | `92.0%` OTIF %.
- **Immediate Actionable Exceptions Flagged**:
  - **4 `URGENT: Emergency Replenish` Alerts (`>= 15d` stockouts)**: *Philadelphia — Doxycycline* (`30d` stockout, `5.2%` near-expiry), *Houston — Fluticasone Propionate* (`20d`), *Detroit — Clopidogrel* (`18d`), and *Los Angeles — Diclofenac Sodium* (`17d`).
  - **1 `ROUTE FEFO: Cut Expiry Risk` Alert**: *Los Angeles — Celecoxib* (`14.2%` Near-Expiry `<90d` with `13` stockout days — prime candidate for immediate FEFO lot reallocation).
  - **Cross-Fact Cold-Chain Visibility Proof**: *Philadelphia — Insulin Glargine* (`Cold-Chain = Y`) shows `16,677` unconstrained clinical packs and `5` stockout days despite `\$0.00` retail pharmacy sales — proving why integrating hospital clinical demand with retail sales prevents blind spots in cold-chain supply planning.

---

## 6. Live Refresh Demo Readiness (Power BI ↔ Airflow)

- Save workbook as **`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`**.
- **Current PostgreSQL Status**: Airflow has already ingested up to **Refresh `#9` (`2026-11-30`, `46 Months`, `660,000` sales rows, `\$7,889,206.99` NSV)**, with **`2026-12`** ready for an on-camera manual Airflow trigger.
- Clicking **Home → Refresh** in Power BI Desktop pulls the latest `mart_sdi.*` Gold tables in ~2 seconds, live-updating the Navy Header Refresh Banner, all 5 Page 1 KPIs, Page 1 charts, and Page 2's diagnostic matrix and RAG action table while preserving full `2023–2026` history.
