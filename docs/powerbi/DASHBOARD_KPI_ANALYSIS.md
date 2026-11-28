# Pharma Cold-Chain SDI — Final Power BI Dashboard & KPI Analysis

> **Deliverable**: Phase 1 — Milestone 2 (Sales & Demand Intelligence Business BI)  
> **Workbook**: `dashboards/Milestone.1.SDI.BI.Dashboard.pbix` (2-Page Interactive Executive + Operational BI App)  
> **Serving Layer**: PostgreSQL Gold BI Mart (`mart_sdi.*` — 6 conformed slicer dimensions + 4 monthly-grain fact cubes + `ops.bi_refresh_log`), published automatically by Airflow Task 9 (`publish_bi_mart`) from DuckDB `warehouse/sdi.duckdb`  
> **Verified Reconciliation**: `\$0.00` commercial variance and `0`-pack clinical variance vs. DuckDB facts (`tests/test_bi_mart.py` — 5/5 PASS)

---

## 1. Live Multi-Refresh Progression (`Refresh #0` → `Refresh #3`)

After resetting to the pure original `2023–2025` source baseline (**Refresh `#0`**, 36 months) and upgrading `src/generator.py` so every automated 2026 refresh generates both **Ambient** and **Cold-Chain (2–8 °C)** clinical stockout dynamics, three live Airflow DAG runs (`2026-01`, `2026-02`, `2026-03`) were executed while retaining 100% of historical `2023–2025` data:

| Refresh | Run Label | Coverage (`max_date`) | Months | Sales Rows | Hospital Rows | Net Sales Value | Gross Margin % | Unconstrained Packs | Total Stockout Days *(Cold-Chain)* | Store OTIF % |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`#0`** | `original_baseline_2023_2025` | `2025-12-31` | 36 | 500,000 | 27,216 | \$5,971,058.76 | 23.39% | 6,246,843 | 159 *(9)* | 91.88% |
| **`#1`** | `dag_20261201T072913` | `2026-01-31` | 37 | 510,000 | 27,972 | \$6,092,662.97 *(▲ +2.0%)* | 23.39% *(— 0.00%)* | 6,451,517 *(▲ +3.3%)* | 713 *(31)* *(▲ +348.4%)* | 92.15% *(▲ +0.29%)* |
| **`#2`** | `dag_20261201T075439` | `2026-02-28` | 38 | 520,000 | 28,728 | \$6,210,700.77 *(▲ +1.9%)* | 23.39% *(— 0.00%)* | 6,656,788 *(▲ +3.2%)* | 1,269 *(48)* *(▲ +78.0%)* | 92.34% *(▲ +0.20%)* |
| **`#3`** | `dag_20261201T091409` | `2026-03-31` | 39 | 530,000 | 29,484 | \$6,329,319.90 *(▲ +1.9%)* | 23.39% *(— 0.00%)* | 6,861,107 *(▲ +3.1%)* | 1,839 *(65)* *(▲ +44.9%)* | 92.52% *(▲ +0.19%)* |
| **`#5`** | `demo_live_refresh_05` | `2026-05-31` | 41 | 550,000 | 30,996 | **\$6,567,853.75** *(▲ +1.8%)* | **23.40%** *(— 0.00%)* | **7,269,962** *(▲ +2.9%)* | **2,967** *(▲ +24.7%)* | **92.80%** *(▲ +0.13%)* |

**Key Refresh-Tracking UX Features Implemented**:
- **Live Header Badge (`Latest Refresh Banner`)**: Displays `Refresh #3 | 39 Months` dynamically on both pages from `ops.bi_refresh_log`.
- **Previous-Refresh Delta Triangles (`06 Refresh Deltas` in `_Measures`)**: All 5 KPI cards compute exact `%` change vs. the immediately preceding refresh with conditional Green/Red triangle indicators (`▲`/`▼`), using **inverse risk coloring** on `Hospital Stockout Days` (increases turn **Red `#DC2626`**, decreases turn **Green `#047857`**).
- **Synced Monthly Date Slider (`dim_year_month[month_date]`)**: Because all 4 Gold fact cubes share `year_month`, sliding between any start/end month (`Jan 2023` – `Mar 2026`) filters **100% of visuals across both Page 1 and Page 2** simultaneously, paired with **Page Navigator tabs** and a 1-click **`↺ Reset All Filters`** button.

---

## 2. Executive KPI Analysis (Page 1 — Band 1: 5 Gestalt KPI Cards at Refresh `#3`)

### Card 1 — Net Sales Value (`\$6.33M` | `▲ +1.9% vs Prev`)
- **Verified Totals**: **\$6,329,319.90** across `530,000` pharmacy transactions (`630,517` retail packs).
- **Reference KPIs**: **ATV = \$11.94** per transaction | **Discount Leakage % = 1.12%** *(BI.Dynamics Row 41 closed gap)*.
- **Analysis**: Revenue grows steadily at ~`+1.9%` per monthly refresh (`+\$118K–\$121K/month`). Discount leakage remains tightly bounded at **1.12%** (well below the `3.0%` warning threshold), proving commercial expansion is demand-driven rather than bought via margin-destroying price cuts.

### Card 2 — Gross Margin % (`23.4%` | `— 0.00% vs Prev`)
- **Verified Totals**: **23.39%** (**\$1,480,167.30** Gross Margin \$) vs. `>= 22.0%` commercial SLA target.
- **Reference KPIs**: **Return Rate % = 1.00%**.
- **Analysis**: Unit economics remain rock-solid at `+1.4 pp` above target across all 39 months—even through extreme Winter/Flu volume spikes—while returns stay at a healthy `1.00%` (critical for cold-chain biologics where returned units cannot be safely restocked).

### Card 3 — Hospital Stockout Days (`1,839` | `▲ +44.9% vs Prev` — *Amber Risk Card, Inverse Red Delta*)
- **Verified Totals**: **1,839** cumulative stockout days across 12 hospitals (including **65 Cold-Chain 2–8 °C stockout days**).
- **Reference KPIs**: **Forecast Error WAPE % = 5.94%** | **Clinical Consumption Density = 0.016 packs/occupied bed-day** *(BI.Dynamics Row 41 closed gap)*.
- **Analysis**: Intentionally styled in **soft amber (`#FFFBEB` / `#D97706`)** with **inverse Red delta logic**. Although aggregate network WAPE sits just inside the `6.0%` benchmark (`5.94%`), rising stockout days across Q1 2026 prove that network-average forecast accuracy masks severe facility-level cold-chain & replenishment shortages.

### Card 4 — Unconstrained Demand (`6.86M` packs | `▲ +3.1% vs Prev`)
- **Verified Totals**: **6,861,107 packs** = `630,517` Retail Packs + `6,185,837` Hospital Consumed + `44,753` Hospital Unfulfilled (`Hospital Forecast = 6,115,544`).
- **Analysis**: Unites commercial pharmacy sales and hospital clinical demand to expose **44,753 unfulfilled clinical packs** that would be invisible in a sales-only report. Hospital consumption accounts for **90.2%** of physical pack throughput, making hospital clinical demand the primary driver of upstream manufacturing and cold-chain warehouse sizing.

### Card 5 — Store Delivery OTIF % (`92.5%` | `▲ +0.19% vs Prev`)
- **Verified Totals**: **92.52%** On-Time In-Full vs. `>= 95.0%` gold-standard SLA.
- **Reference KPIs**: **Near-Expiry `<90d` % = 2.13%** | **Avg Shelf Dwell Days = 165.6 days**.
- **Analysis**: Delivery reliability improved monotonically from `91.88%` (Refresh `#0`) → `92.52%` (Refresh `#3`), closing part of the gap toward the `95%` SLA, while `2.13%` near-expiry exposure and `165.6`-day average shelf dwell pinpoint slow-moving lots where FEFO redistribution prevents write-offs.

---

## 3. Page 1 Chart-by-Chart Analysis — `Executive SDI Dashboard`

Page 1 uses **four distinct, non-redundant visual idioms** in a cohesive **Deep Navy (`#0B1F3A`) / Royal Blue (`#1D4ED8`) / Medical Teal (`#0D9488`) / Risk Amber-Red** palette:

### Chart 1 (Top-Left) — Monthly Net Sales Value & Gross Margin % *(Dual-Axis Area Chart)*
- **Purpose**: Tracks **WHEN** commercial demand peaks and verifies margin protection across seasonal surges (`2023-01` → `2026-03`).
- **Key Findings**:
  - Distinct **Winter/Flu demand surges** (`2023-12`/`2024-01` and `2025-01` reaching ~`\$1.0M+`) drive recurring seasonal peaks, followed by steady spring/summer baselines.
  - Translucent teal **Gross Margin %** remains tightly anchored around **`23.4%`** through both peaks and troughs, proving disciplined pricing and stable COGS contracts.
  - Replacing 39 narrow bars with a smooth dual-axis Area Chart eliminated horizontal scrolling and made multi-year peak comparisons effortless.

### Chart 2 (Top-Right) — Regional Net Sales by Commercial Channel *(Stacked Horizontal Bar)*
- **Purpose**: Answers **WHERE** revenue concentrates geographically and **HOW** it splits by commercial channel.
- **Verified Regional & Channel Breakdown (Refresh `#3` = `\$6,329,319.90`)**:
  - **Northeast**: **\$2.77M (`43.8%`)** — clear commercial anchor (`In-Store Retail \$1.61M`, `Hospital Dispensary \$0.71M`, `Online E-Commerce \$0.45M`).
  - **South**: **\$1.29M (`20.4%`)** (`In-Store \$0.88M`, `Online \$0.25M`, `Dispensary \$0.17M`).
  - **West**: **\$1.24M (`19.6%`)** (`In-Store \$0.80M`, `Online \$0.23M`, `Dispensary \$0.22M`).
  - **Midwest**: **\$1.03M (`16.2%`)** (`In-Store \$0.53M`, `Dispensary \$0.36M`, `Online \$0.14M`).
  - **Channel Mix Overall**: **In-Store Retail (`\$3.81M` / `60.2%`)** leads every region, followed by **Hospital Dispensary (`\$1.45M` / `22.9%`)** and **Online E-Commerce (`\$1.07M` / `16.9%`)**.

### Chart 3 (Bottom-Left) — Hospital Shortage Risk Days *(Risk-Ramp Pie Chart — Top 5 Facilities)*
- **Purpose**: Spotlights **WHICH** facilities concentrate the highest share of clinical stockout days using a descending **Risk-Intensity Ramp** (`Red → Amber → Blue → Navy → Slate`).
- **Key Findings**:
  - Top 5 facilities account for **928 of 1,839 network stockout days (`50.5%`)**: **University Medical Center (`210d`)**, **Pacific University Hospital (`201d`)**, **Southeast Regional Medical Center (`191d`)**, **Mercy Regional Hospital (`170d`)**, and **Texas Central Hospital (`156d`)**.
  - Concentrating emergency safety-stock buffers on the top 3 acute hospitals immediately mitigates a third of all clinical shortage days nationwide.

### Chart 4 (Bottom-Right) — Top 3 Fast-Moving Cold-Chain (2–8 °C) Medicines *(Clinical Donut Chart)*
- **Purpose**: Reveals **HOW** temperature-sensitive (2–8 °C) retail pack volume splits across our core biologics (`cold_chain_flag = "Y"`), styled in pure ice-clinical **Navy / Royal Blue / Teal**.
- **Verified Cold-Chain Split (Refresh `#3` — `13,859` total packs, `\$985,968.63` NSV)**:
  - **Insulin Glargine**: **`5,270` packs (`38.0%`)** | `\$261,254.33` NSV
  - **Semaglutide**: **`4,313` packs (`31.1%`)** | **`\$518,098.67` NSV (`52.5%` of cold-chain dollars!)**
  - **Insulin Aspart**: **`4,276` packs (`30.9%`)** | `\$206,615.63` NSV
- **Key Executive Insight**: While physical pack volume is evenly split (~`38 / 31 / 31`), **Semaglutide generates more retail revenue than both insulins combined** — meaning thermal excursion protection and anti-stockout controls on Semaglutide carry disproportionate financial impact.

---

## 4. Page 2 Chart-by-Chart Analysis — `Operations and Refresh Audit`

Page 2 extends Page 1 with **three zero-overlap, cross-filtering operational visuals** (plus synced **Region** & **Storage Mode** tile slicers, **Monthly Date Slider**, **Page Navigator**, and **`↺ Reset All Filters`**):

### Artifact 1 (Top-Left) — Hospital Clinical Risk Matrix *(4-Variable Scatter Quadrant)*
- **Purpose**: Diagnoses **WHY** hospitals stock out by plotting all 12 hospitals across `Forecast Error WAPE %` (X-axis, dashed **`6.0%`** SLA line) × `Hospital Stockout Days` (Y-axis, dashed **`150d`** alert line), sized by `Hospital Unfulfilled` packs and colored by `Region`.
- **Verified 4-Quadrant Diagnosis (Refresh `#3`)**:
  1. **Top-Right (*Critical Intervention* — WAPE `>= 6.0%` & Stockouts `>= 150d`)**:
     - **University Medical Center** (`210d`, `6.03%` WAPE, `5,165` unfulfilled), **Mercy Regional Hospital** (`170d`, `6.05%`, `2,991` unfulfilled), and **Texas Central Hospital** (`156d`, `6.00%`, `4,063` unfulfilled) — require **both** seasonal forecast recalibration and safety-stock expansion.
  2. **Top-Left (*Pure Supply Bottleneck* — WAPE `< 6.0%` yet Stockouts `>= 150d`)**:
     - **Pacific University Hospital** (`201d`, `5.98%` WAPE, **`6,679`** unfulfilled — highest unmet patient packs in the network!), **Southeast Regional Medical Center** (`191d`, `5.83%`, `4,411` unfulfilled), and **Gulf Coast Medical Center** (`152d`, **`5.69%`** WAPE — #1 best forecast accuracy in the network!) prove their stockouts stem from **distribution/replenishment lag**, NOT forecasting error.
  3. **Bottom-Right (*Over-Forecast / Watch* — WAPE `>= 6.0%` & Stockouts `< 150d`)**:
     - **Desert Valley Hospital** (`127d`, `6.28%` WAPE) and **Lakeside Community Hospital** (`136d`, `6.14%` WAPE) — higher forecast error without severe stockouts suggests potential over-ordering and expiry risk.
  4. **Bottom-Left (*Healthy Benchmark Facilities*)**:
     - **Great Lakes Medical Center** (`101d`, `5.83%`), **New England Teaching Hospital** (`109d`, `5.95%`), **Coastal Care Hospital** (`142d`, `5.92%`), and **Metro Specialty Institute** (`144d`, `5.86%`).

### Artifact 2 (Top-Right) — Portfolio Net Sales Mix by Disease Category *(Clinical Treemap)*
- **Purpose**: Visualizes **WHAT** disease portfolios drive revenue and clinical stockouts using clean short labels (`Disease Short`) and our harmonious clinical palette (clicking any tile cross-filters the Action Report below).
- **Verified Disease Portfolio Breakdown (Refresh `#3` = `\$6,329,319.90`)**:

| Disease Category | Retail NSV (USD) | Revenue Share | Retail Packs | Hospital Stockout Days | Strategic Role |
|---|---:|---:|---:|---:|---|
| **Diabetes Mellitus** | \$1,724,399.35 | **27.2%** | 81,173 | 240 | #1 Revenue anchor & home of all 3 cold-chain biologics |
| **Respiratory Disease** | \$1,478,468.89 | **23.4%** | 85,511 | 174 | #2 Revenue driver; fuels recurring Winter/Flu surges |
| **Gastrointestinal Disease** | \$1,043,695.37 | **16.5%** | 107,470 | 164 | #3 High-volume retail pack leader |
| **Neurological & Mental Health** | \$673,983.23 | **10.6%** | 93,189 | 312 | High clinical stockout exposure relative to revenue |
| **Infectious Disease** | \$625,599.14 | **9.9%** | 95,652 | 256 | Seasonal acute demand; amber spotlight tile |
| **Cardiovascular Disease** | \$398,109.41 | **6.3%** | 85,070 | 292 | Chronic adherence line; high stockout sensitivity |
| **Pain & Inflammatory** | \$385,064.51 | **6.1%** | 82,452 | **314** | Highest stockout count despite smallest dollar share |

*Top 3 disease categories (**Diabetes + Respiratory + Gastrointestinal = \$4.25M**) generate **67.1%** of total commercial revenue, whereas **Pain & Inflammatory (`314d`)** and **Neurological (`312d`)** carry the highest stockout burden.*

### Artifact 3 (Bottom, Full Width) — City × Medicine Operational SLA & Action Report *(RAG Table)*
- **Purpose**: Fulfills F/Z Layer 3 operational reporting with automated **Green / Amber / Blue / Red** threshold formatting across `Margin %`, `Stockout Days`, `Near-Expiry %`, `OTIF %`, and `Recommended Action`, sorted **`Stockout Days ▼`** so urgent fires sit at Row 1.
- **Deterministic SLA Rules**:
  - **Green (Healthy)**: `Margin >= 22%` | `Stockout Days = 0` | `Near-Expiry < 3%` | `OTIF >= 95%` | `HEALTHY: Standard Replenish`
  - **Amber / Blue (Watch / FEFO)**: `Margin 18–22%` | `Stockout Days 1–14` | `Near-Expiry 3–6%` | `OTIF 90–95%` | `ROUTE FEFO` / `MONITOR` / `ADJUST FORECAST`
  - **Red (Urgent Breach)**: `Margin < 18%` | `Stockout Days >= 15` | `Near-Expiry >= 6%` | `OTIF < 90%` | `URGENT: Emergency Replenish`
- **Top Verified Exceptions Flagged Immediately (Refresh `#3`)**:
  - **4 `URGENT: Emergency Replenish` Fires (`>= 15d` stockouts)**: *Philadelphia — Ciprofloxacin* (`21d` stockout, `\$10.6K` NSV), *Los Angeles — Celecoxib* (**`19d` stockout + `14.7%` Near-Expiry `<90d`** — dual shortage & expiry emergency!), *Los Angeles — Diclofenac Sodium* (`17d`), and *Houston — Ibuprofen* (`17d`).
  - **Hospital-Only Zero-Retail Blind Spot Caught**: *Los Angeles — Risperidone* (`11,263` unconstrained clinical packs, `14` stockout days, `\$0.00` retail NSV) proves the direct operational value of integrating hospital clinical demand with retail sales inside our SDI DWH.

---

## 5. Executive Recommendations Summary

1. **Triage Top-Left Supply Bottlenecks First**: *Pacific University Hospital* (`6,679` unfulfilled packs, `5.98%` WAPE) and *Gulf Coast Medical Center* (`5.69%` WAPE) forecast accurately—fix distributor OTIF (`92.5%` → `>= 95%`) and regional cold-chain dispatch cadence rather than altering their forecasting models.
2. **Recalibrate Forecasts for Top-Right Critical Hospitals**: Update seasonal Winter/Flu weights for *University Medical Center* (`210d`, `6.03%` WAPE) and *Mercy Regional Hospital* (`170d`, `6.05%` WAPE).
3. **Protect High-Value Semaglutide Cold-Chain Stock**: Semaglutide delivers **52.5% (`\$518K`)** of all cold-chain retail revenue on just `31.1%` of cold-chain packs—prioritize thermal compliance and zero-stockout safety buffers.
4. **Trigger FEFO Transfers on High Near-Expiry City-SKU Lots**: Immediately reallocate `<90d` lots flagged in the Page 2 RAG report (e.g., *Los Angeles — Celecoxib* at `14.7%` near-expiry) to high-velocity regional facilities before write-offs occur.
