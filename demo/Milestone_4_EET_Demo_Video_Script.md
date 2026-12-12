# Milestone 4 - 5-Minute Presentation & Live Demo Script (Chronological)
**Target File**: `Milestone.4.EET.DWH.BI.Video` (**Strictly <= 5:00 minutes** - planned runtime **4:45**, ~680 spoken words)  
**Companion Slides**: [`demo/Milestone.4.EET.DWH.BI.Demo.pptx`](Milestone.4.EET.DWH.BI.Demo.pptx) (8 slides, exact chronological order)  
**Team Members**: **Karam Hussain (`27857`)**, **Muhammad Ramz (`28423`)**, **Syed Hamza Ahsan (`28903`)**

---

## Fair 3-Way Feature & Time Split (~95 Seconds Each)

| Speaker | Total Time | Page 1 Features Owned | Page 2 Features Owned | Core Sections Owned |
|---|---:|---|---|---|
| **Karam Hussain (`27857`)** | **~1:35** *(95s)* | Left Filter Rail + Chart 1 (*Monthly Excursions vs. Compliance %*) | Bottom RAG *QA Compliance Report Table* | Intro, Business Problem, 4 Datasets, Star Schema, Page 1 Filters/Trend, Page 2 QA Action Table |
| **Muhammad Ramz (`28423`)** | **~1:35** *(95s)* | Top 5 Executive KPI Cards + Chart 2 (*Root-Cause Donut*) & Chart 3 (*Regional Hub Bar*) | Top 4 Operational KPI Cards | Airflow 8-Task DAG, Hourly Thermal Exposure & Parquet Optimization, Grafana Health, **Live Refresh #1** |
| **Syed Hamza Ahsan (`28903`)** | **~1:35** *(95s)* | Top-Right Refresh Badge + Chart 4 (*Thermal & Humidity Heatmap*) | Chart 5 (*Carrier OTIF vs. Freight*) & Chart 6 (*Top Exposed Zones/Vehicles*) | **Live Refresh #2**, Carrier & Cold-Room Deep-Dive, How It Solves the Problem & Wrap-Up |

---

## Pre-Recording 30-Second Setup (Before Pressing Record)
1. Confirm Docker is running (`postgres`, `airflow`, `grafana`, `ingestion-api` UP) and Airflow `phase3_eet_pipeline` toggle is **Paused (gray)** at `http://localhost:8080/dags/phase3_eet_pipeline/grid`.
2. Open Power BI Desktop on `dashboards/Milestone.4.EET.BI.Dashboard.pbip` and confirm it opens cleanly at the starting refresh state (for example **`Refresh #0 | 36 Months`** if reset, or **`Refresh #2 | 39 Months`** before running two fresh triggers).
3. Keep 4 windows open in exact order: **PowerPoint**, **Grafana (`localhost:3000`)**, **Airflow (`localhost:8080`)**, and **Power BI Desktop**.

---

## Chronological Script (`0:00` to `4:45` - Strictly Linear Flow)

### `0:00 - 0:55` | Slides 1, 2 & 3: Intro, Problem Statement & Star Schema - **Karam Hussain**

**[Show Slide 1 -> Slide 2: Problem Statement & 4 Datasets]**
> "Hi everyone, I'm Karam Hussain. Today my team - Ramz, Hamza, and I - are presenting Milestone 4: our **End-to-End Traceability and Cold-Chain Performance** data warehouse and Power BI dashboard.
>
> Here is the **business problem**. Static delivery files report **zero percent** temperature problems, making everything look safe on paper. In reality, when you link live IoT sensors from cold rooms and delivery trucks, we uncover **345 breached shipments**, **1,244 excursion events**, and **2,732 hours** of unsafe thermal exposure. On top of that, two carriers fall below our 90% on-time delivery target, and QA teams need exact 18-digit pallet codes ready for fast safety recalls.
>
> To solve this, we unified **four datasets**: over **308,000 IoT sensor readings** from 998 loggers and 21 vehicles, **1,239 inbound deliveries**, **126,000 warehouse zone snapshots**, and our 63-medicine master catalog."

**[Show Slide 3: EET Star Schema]**
> "Here is our **Star Schema**. We built **three fact tables**: IoT sensor telemetry, delivery traceability, and warehouse zones. Around them sit **nine dimension tables** - five shared directly with Phases 1 and 2 like calendar dates extended to 2029, medicines, locations, warehouses, and carriers, plus four new traceability dimensions for storage zones, IoT devices, fleet vehicles, and alert status flags. Our rules check every sensor dynamically against exact **2 to 8 degree** cold-chain limits, **15 to 25 degree** ambient limits, humidity above 65%, and transit shocks of **2g or more**, while preserving every 18-digit **SSCC18** pallet code as exact text. Now Ramz will show our automated pipeline and run our first live refresh."

---

### `0:55 - 1:40` | Slide 4 + Live Grafana + **Live Refresh #1** - **Muhammad Ramz**

**[Show Slide 4 -> Quick glance at Grafana `localhost:3000` -> Airflow `localhost:8080`]**
> "Thanks Karam, I'm Muhammad Ramz. Our **8-step Apache Airflow pipeline** (`phase3_eet_pipeline`) runs end-to-end automatically: streaming over 1,700 live IoT events through FastAPI, generating the next batch month of 6,000 sensor rows, deduplicating into PostgreSQL, checking dynamic temperature and shock rules, rebuilding DuckDB, and writing a pre-aggregated **Hourly Thermal Exposure** table that speeds up queries **7.9 times** - dropping latency from 15 milliseconds down to **1.9 milliseconds**. Partitioned Parquet files shrink storage **3.5 times**, and automated checks verify 15 out of 15 foreign keys with zero drift. In **Grafana**, we monitor live batch loads, 2,680 events-per-second streaming throughput, storage size, and query speeds.
>
> Let's run **Live Refresh #1** now: I click **Trigger DAG** in Airflow *(cut/wait until all 8 tasks turn green)*, then click **Refresh** in Power BI Desktop - watch the top-right **Refresh badge**, IoT counts, and excursion deltas update automatically in two seconds! Karam will start our walkthrough of Page 1."

---

### `1:40 - 2:55` | Live Power BI - **Page 1: `EET Overview`** (One Complete Pass)

#### `1:40 - 2:00` | Left Filter Sidebar & Chart 1 - **Karam Hussain**
**[On Live Power BI Page 1 - point to Left Filter Rail + Top-Left Combo Chart]**
> "On Page 1, our **left filter rail** stays synced across both pages: a two-page navigator, a blue **Reset Filters** button, a **Time Period Slider**, and four clean **tickbox filters** for Region, Storage Regime, Asset Type, and Alert Severity. Beside it, the **Monthly Excursion vs. Compliance chart** stacks temperature, humidity, and shock events across 39 months against our overall **99.60% compliance line**. Over to Ramz for our KPIs, Donut, and Hub charts."

#### `2:00 - 2:30` | Top 5 KPI Cards, Chart 2 (Donut) & Chart 3 (Regional Hubs) - **Muhammad Ramz**
**[On Live Power BI Page 1 - point to Top 5 KPIs -> Top-Right Donut -> Bottom-Left Hub Bar]**
> "Across the top sit our **five executive KPI cards**: **99.60% compliance**, **1,244 total excursions**, **475 critical breaches**, **2,732 thermal exposure hours**, and **87.33% carrier OTIF**. Live **red and green arrows** underneath compare this refresh to the previous one, turning red right away whenever excursions or exposure hours increase.
>
> On the right, our **Root-Cause Donut** shows **Temperature Excursions (57.6%)** and **Transit Shock (29.8%)** drive almost 90% of failures, with **Temp plus Humidity** at **12.6%**. Below, the **Regional Hub chart** flags **Midwest (219)** and **New England Cold Chain Hub (216)** as our highest-risk hubs. Hamza will finish Page 1."

#### `2:30 - 2:55` | Refresh Badge & Chart 4 (Thermal & Humidity Heatmap) - **Syed Hamza Ahsan**
**[On Live Power BI Page 1 - point to Top-Right Refresh Badge -> Bottom-Right Heatmap -> click Cold-Chain (2-8 C)]**
> "Thanks Ramz, I'm Syed Hamza Ahsan. Notice our top-right **Refresh badge** confirms exact data freshness at a glance. In the bottom-right **Thermal and Humidity Heatmap**, we cross every warehouse hub against four daily time windows - showing **06 to 11 Morning** is our peak breach period at **330 events**, with **Northeast Hub** hitting **64 morning breaches** during dock loading. Clicking **Cold-Chain (2-8 C)** filters every chart instantly. Now let's click **Compliance** to walk through Page 2 - starting with Ramz."

---

### `2:55 - 4:05` | Live Power BI - **Page 2: `Compliance`** (One Complete Pass)

#### `2:55 - 3:15` | Top 4 Operational KPI Cards - **Muhammad Ramz**
**[On Live Power BI Page 2 - point to Top 4 Centered KPI Cards]**
> "At the top of Page 2, our **four operational KPI cards** break down exact failure counts: **873 temperature breaches** (70.2% of all incidents), **157 humidity breaches** with a **30.3 degree** peak spike, **440 transit shock breaches** affecting **345 IoT-breached shipments**, and **$3.44 million** in total freight spend averaging **56.8 hours** per transit. Hamza will cover our carrier and cold-room charts."

#### `3:15 - 3:45` | Chart 5 (Carrier OTIF) & Chart 6 (Top Exposed Zones/Vehicles) - **Syed Hamza Ahsan**
**[On Live Power BI Page 2 - point to Left Carrier Combo -> Right Exposure Bar Chart]**
> "Below the KPIs, our **Carrier Freight vs. OTIF chart** on the left exposes clear SLA breaches: **Continental Pharma (84.7%)** and **BlueLine Healthcare (84.8%, with 78 breached shipments)** fall well below our **90% target**, while **MedExpress Air Cargo (89.6%)** and **SecureCold (88.7%)** lead reliability. On the right, the **Thermal Exposure bar chart** pinpoints the exact failing assets - led by cold rooms **WH001-COLD-01 (159 hours)** and **WH002-COLD-01 (153 hours)**. Karam will show how QA teams act on the report below."

#### `3:45 - 4:05` | Bottom RAG QA Compliance Report Table - **Karam Hussain**
**[On Live Power BI Page 2 - point to Full-Width QA Compliance Report Table]**
> "At the bottom of Page 2, our full-width **QA Compliance Report** ranks every cold room and vehicle by breach severity. Red and amber shading immediately highlights **WH001-COLD-01**, **WH002-COLD-01**, and **WH006-COLD-02** with **URGENT: QA Quarantine & HVAC Audit** tags so quality officers can export affected lots and dispatch technicians in seconds. Back to Hamza for our second live refresh and wrap-up."

---

### `4:05 - 4:45` | **Live Refresh #2** + Slides 7 & 8 Wrap-Up - **Syed Hamza Ahsan**

**[Switch to Airflow `localhost:8080` -> Trigger DAG #2 -> Switch to Power BI -> Click Refresh #2]**
> "Let's prove our **second live end-to-end refresh**: I trigger Airflow a second time *(cut/wait until all 8 tasks turn green)* and click **Refresh** in Power BI again. Within two seconds, the Refresh badge increments, the Time Slider extends another month, IoT readings climb past **308,884**, and every excursion count, exposure hour, and red delta arrow updates live - with zero manual steps and zero reconciliation drift."

**[Show Slide 7 -> Slide 8: How This Solves the Business Problem]**
> "So how does this **solve the business problem**? In ten seconds, QA and logistics teams replace blind zero-percent reports with live truth: seeing **345 hidden breached shipments**, isolating failing cold rooms like **WH001-COLD-01** and peak **morning loading windows**, holding **BlueLine** and **Continental** accountable to our 90% OTIF contract, and exporting audit-ready quarantine lists with exact **SSCC18** tracking. Thank you!"

---

## Word-Count & Timing Verification
- **Karam Hussain**: `0:00-0:55` (55s) + `1:40-2:00` (20s) + `3:45-4:05` (20s) = **1:35** (~225 words)
- **Muhammad Ramz**: `0:55-1:40` (45s) + `2:00-2:30` (30s) + `2:55-3:15` (20s) = **1:35** (~225 words)
- **Syed Hamza Ahsan**: `2:30-2:55` (25s) + `3:15-3:45` (30s) + `4:05-4:45` (40s) = **1:35** (~230 words)
- **Total**: **~680 spoken words = 4:45** (comfortably inside the **5:00** hard limit, strictly chronological, zero jargon).
