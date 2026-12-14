# Milestone 5 Bonus - 5-Minute Presentation & Live Demo Script (Chronological)
**Target File**: `Milestone.5.AI.DWH.BI.Video` (**Strictly <= 5:00 minutes** - planned runtime **4:45**, ~685 spoken words)  
**Companion Slides**: [`demo/Milestone.5.AI.DWH.BI.Demo.pptx`](Milestone.5.AI.DWH.BI.Demo.pptx) (9 slides, exact chronological order)  
**Team Members**: **Karam Hussain (`27857`)**, **Muhammad Ramz (`28423`)**, **Syed Hamza Ahsan (`28903`)**

---

## Fair 3-Way Feature & Time Split (~95 Seconds Each)

| Speaker | Total Time | Page 1 (`360`) Owned | Page 2 (`Supply`) Owned | Page 3 (`Cold`) Owned | Core Sections Owned |
|---|---:|---|---|---|---|
| **Karam Hussain (`27857`)** | **~1:35** *(95s)* | Left Filter Rail + Monthly Combo Trend | Bottom RAG *Enterprise 360 Action Table* | Hub x Disease Risk Heatmap + Demand Area | Intro, Enterprise Problem, 7 Datasets, 15x6 Constellation Schema |
| **Muhammad Ramz (`28423`)** | **~1:35** *(95s)* | Top 5 Bold KPI Cards + Regional Donut + Hub Bar | FEFO & Mfg Yield Speedometers + 2 KPIs | Cold Compliance & DE Health Speedometers + 2 KPIs | Master Airflow DAG, 5-Thread 24/7 Sim, Sensor/SLAs, 20.1x OLAP, Grafana, **Live Refresh #1** |
| **Syed Hamza Ahsan (`28903`)** | **~1:35** *(95s)* | Refresh Badge + Disease Treemap | 63-SKU Risk Scatter + Carrier OTIF Combo | Hub Thermal Exposure Columns + Risk Triage Funnel | **Live Refresh #2**, How Enterprise Constellation Solves the Problem & Wrap-Up |

---

## Pre-Recording 30-Second Setup (Before Pressing Record)
1. Confirm Docker is running (`postgres`, `airflow`, `grafana`, `ingestion-api` UP) and Airflow `phase4_efc_master_pipeline` toggle is **Paused (gray)** at `http://localhost:8080/dags/phase4_efc_master_pipeline/grid`.
2. Open Power BI Desktop on `dashboards/Milestone.5.AI.BI.Dashboard.pbip` and confirm all 3 pages (`360`, `Supply`, `Cold`) open cleanly.
3. Keep 4 windows open in exact order: **PowerPoint**, **Grafana (`localhost:3000`)**, **Airflow (`localhost:8080`)**, and **Power BI Desktop**.

---

## Chronological Script (`0:00` to `4:45` - Strictly Linear Flow)

### `0:00 - 0:50` | Slides 1, 2 & 3: Intro, Enterprise Problem & Fact Constellation - **Karam Hussain**

**[Show Slide 1 -> Slide 2: Enterprise Problem & 7 Domains]**
> "Hi everyone, I'm Karam Hussain. Today Ramz, Hamza, and I are presenting our Milestone 5 Bonus: the **All Integrated Enterprise Fact Constellation** and **3-Page 360 Control Tower** for our pharmaceutical cold supply chain.
>
> Here is the **business problem**. Even with three separate data marts for sales, warehouses, and IoT sensors, keeping them apart leaves a costly blindspot: one regional hub watches **$278,000** of medicine near expiry while hospitals elsewhere suffer **4,649 stockout days** on those same drugs. Meanwhile, static delivery files hide **344 IoT-breached shipments** and carrier on-time delivery drops to **85.5%**.
>
> To fix this, we unified all **seven datasets** - over **1.05 million fact rows** spanning pharmacy sales, hospital demand, factory lots, carrier shipments, daily warehouse stock, and live IoT telemetry."

**[Show Slide 3: 15x6 Enterprise Fact Constellation]**
> "Here is our **Enterprise Fact Constellation**. Down the middle sits our **shared conformed spine** of six dimensions: calendar dates from 2023 to 2029 with seven role-playing views, medicines, locations, warehouses, storage zones, and carriers. Connected around it are **six enterprise fact tables** and nine specialized entity and flag tables - fused cleanly with **34 out of 34 zero-orphan foreign key checks** and **$0.00 drift**. Now Ramz will show our master Airflow workflow and run our first live refresh."

---

### `0:50 - 1:35` | Slide 4 + Live Grafana + **Live Refresh #1** - **Muhammad Ramz**

**[Show Slide 4 -> Quick glance at Grafana `localhost:3000` -> Airflow `localhost:8080`]**
> "Thanks Karam, I'm Muhammad Ramz. We consolidated everything into one **Master Airflow DAG** (`phase4_efc_master_pipeline`) with **3-minute task SLAs**, automatic **exponential backoff retries**, and a **cross-mart readiness sensor** that checks all six domains before fusing DuckDB. At step two, our **5-thread 24/7 real-time simulator** generates and streams over **22,000 events simultaneously** across manufacturing, deliveries, warehouses, retail sales, hospital demand, and live FastAPI IoT. Four cross-mart summary tables speed up multi-fact queries up to **20 times** - dropping latency to **1 millisecond** - while 125 partitioned Parquet files shrink storage over **2 times**, all tracked live in **Grafana**.
>
> Let's run **Live Refresh #1**: I trigger our master DAG in Airflow *(cut/wait until all 8 tasks turn green)* and click **Refresh** in Power BI - watch the top-right **Refresh badge** and all three pages update automatically in two seconds! Karam will start Page 1."

---

### `1:35 - 2:25` | Live Power BI - **Page 1: `360`** (One Complete Pass)

#### `1:35 - 1:50` | Left Filter Rail & Monthly Trend - **Karam Hussain**
**[On Live Power BI Page 1 - point to Left Filter Rail + Top-Left Combo Chart]**
> "On Page 1, our **left filter rail** stays synced across all three pages with zero scrollbars and zero blanks: a 3-page navigator, blue **Reset Filters** button, **Time Slider**, and four clean tickbox filters for Region, Storage Regime, Calendar Year, and all six Warehouse Hubs. Next to it, our **Monthly Sales and Margin vs. Compliance chart** tracks 46 months of revenue against **99.60%** cold-chain compliance. Over to Ramz."

#### `1:50 - 2:10` | Top 5 KPIs, Regional Donut & Hub Bar - **Muhammad Ramz**
**[On Live Power BI Page 1 - point to Top 5 KPIs -> Regional Donut -> Hub Bar]**
> "Across the top sit our **five bold KPI cards** with live green and red refresh arrows: **$6.93 million Net Sales**, **$5.54 million Month-End Stock**, **$278,579 in 90-day risk** (using true semi-additive month-end math), **99.60% Compliance**, and **85.50% Carrier OTIF**. On the right, the **Regional Donut** shows **Northeast** leading at **43.8%**, while the **Hub Bar chart** shows **New England Cold Chain Hub** holding the largest stock balance at **$1.90 million**. Hamza will wrap Page 1."

#### `2:10 - 2:25` | Refresh Badge & Disease Treemap - **Syed Hamza Ahsan**
**[On Live Power BI Page 1 - point to Refresh Pill -> Disease Treemap -> click Supply tab]**
> "Thanks Ramz, I'm Syed Hamza Ahsan. Our top-right **Refresh badge** always verifies exact data freshness. In the **Clinical Portfolio Treemap**, **Diabetes ($1.9M)** and **Respiratory ($1.6M)** lead sales, and clicking any block cross-filters every metric. Now let's click **Supply** for Page 2 - starting with Ramz."

---

### `2:25 - 3:20` | Live Power BI - **Page 2: `Supply`** (One Complete Pass)

#### `2:25 - 2:40` | 2 Speedometer Gauges & 2 Bold KPIs - **Muhammad Ramz**
**[On Live Power BI Page 2 - point to Top Row: FEFO & Mfg Yield Speedometers + 2 KPIs]**
> "On Page 2, we added **speedometer SLA gauges** so leaders spot pass-or-fail status immediately: **FEFO Compliance** hits **96.31%** above our 96% target, and **Factory Batch Yield** hits **97.25%** above our 95% target. Beside them sit **4,649 Hospital Stockout Days** and **1,224 Total Excursions**. Over to Hamza for the charts."

#### `2:40 - 3:00` | 63-SKU Risk Scatter & Carrier OTIF Combo - **Syed Hamza Ahsan**
**[On Live Power BI Page 2 - point to Left Scatter -> Right Carrier Combo]**
> "Below the gauges, our **63-SKU Risk Scatter Matrix** plots Net Sales against Hospital Stockout Days across ambient and cold-chain drugs so high-value shortage medicines jump out immediately. On the right, our **Carrier Freight vs. OTIF chart** benchmarks all five carriers across **$3.75 million** in shipping spend - showing **MedExpress** leading while **BlueLine** and **Continental** miss our 90% target. Karam will cover the Action Table."

#### `3:00 - 3:20` | Bottom Full-Width RAG Action Report Table - **Karam Hussain**
**[On Live Power BI Page 2 - point to Bottom Action Table -> click Cold tab]**
> "At the bottom of Page 2, our full-width **Enterprise 360 Action Report** combines sales, 90-day risk, hospital stockouts, FEFO %, and IoT excursions into one color-coded dispatch list - flagging **Levetiracetam ($80.8K)**, **Celecoxib ($41.3K)**, and **Amoxicillin** for immediate FEFO transfer or QA cold-room inspection. Now let's click **Cold** for Page 3 - starting with Ramz."

---

### `3:20 - 4:05` | Live Power BI - **Page 3: `Cold`** (One Complete Pass)

#### `3:20 - 3:35` | Cold Compliance & DE Batch Health Speedometers - **Muhammad Ramz**
**[On Live Power BI Page 3 - point to Top Row Speedometers & 2 KPIs]**
> "Page 3 connects cold-chain diagnostics with live pipeline health: our **Cold Compliance speedometer** sits at **99.60%** above our 99.5% target, and our **DE Batch Health speedometer** pulls live from PostgreSQL at **98.7%** above our 98% SLA - alongside **460 Critical Breaches (344 breached shipments)** and **23.4% Gross Margin**. Over to Karam."

#### `3:35 - 3:50` | Hub x Disease Risk Heatmap & Downstream Demand Area - **Karam Hussain**
**[On Live Power BI Page 3 - point to Top-Left Heatmap -> Top-Right Area Chart]**
> "On the left, our **Hub by Disease Heatmap** isolates **Neurology ($158.9K)** at Western and Southern hubs and **Infectious ($78.4K)** as our top expiry hotspots. On the right, the **Downstream Demand Area Chart** tracks retail pharmacy sales against hospital requests every month so supply planners spot spikes early. Hamza will close Page 3 and run our second refresh."

#### `3:50 - 4:05` | Hub Thermal Exposure Columns & Risk Triage Funnel - **Syed Hamza Ahsan**
**[On Live Power BI Page 3 - point to Bottom-Left Column Chart -> Bottom-Right Funnel]**
> "At the bottom left, our **Hub Exposure Column Chart** ranks all six hubs by thermal heat load - led by **Northeast (466.5 hours)** and **Western (464 hours)** - guiding HVAC repairs. On the right, our **Cold-Chain Risk Triage Funnel** narrows all **1,224 sensor excursions** down to **460 critical alerts** and **344 breached inbound shipments**."

---

### `4:05 - 4:45` | **Live Refresh #2** + Slides 8 & 9 Wrap-Up - **Syed Hamza Ahsan**

**[Switch to Airflow `localhost:8080` -> Trigger Master DAG #2 -> Switch to Power BI -> Click Refresh #2]**
> "Let's prove our **second live end-to-end refresh**: I trigger `phase4_efc_master_pipeline` one more time *(cut/wait until all 8 tasks turn green)* and click **Refresh** in Power BI. In two seconds, the Refresh badge increments, total enterprise rows cross **1.05 million**, Net Sales updates to **$6.93 million**, Month-End Stock updates to **$5.54 million**, and every speedometer, funnel, and red/green delta arrow updates automatically with **$0.00 drift**."

**[Show Slide 8 -> Slide 9: How This Solves the Business Problem]**
> "So how does our Enterprise Fact Constellation **solve the inventory problem**? In ten seconds across three focused pages, executives link **warehouse expiry** directly to **hospital stockouts**, catch **344 hidden cold-chain breaches**, verify **four live SLA speedometers**, and export audit-ready dispatch actions - all powered by one 24/7 automated Airflow and Grafana platform. Thank you!"

---

## Word-Count & Timing Verification
- **Karam Hussain**: `0:00-0:50` (50s) + `1:35-1:50` (15s) + `3:00-3:20` (20s) + `3:35-3:50` (15s) = **1:40** (~230 words)
- **Muhammad Ramz**: `0:50-1:35` (45s) + `1:50-2:10` (20s) + `2:25-2:40` (15s) + `3:20-3:35` (15s) = **1:35** (~225 words)
- **Syed Hamza Ahsan**: `2:10-2:25` (15s) + `2:40-3:00` (20s) + `3:50-4:05` (15s) + `4:05-4:45` (40s) = **1:30** (~230 words)
- **Total**: **~685 spoken words = 4:45** (cleanly under the **5:00** limit, strictly chronological across all 3 pages and 2 live refreshes!).
