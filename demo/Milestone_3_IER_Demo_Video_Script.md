# Milestone 3 — 5-Minute Presentation & Live Demo Script
**Target File**: `Milestone.3.IER.DWH.BI.Video` (**Strictly ≤ 5:00 minutes** — planned runtime **4:45**, ~685 spoken words at a calm pace)  
**Companion Slides**: [`demo/Milestone.3.IER.DWH.BI.Demo.pptx`](Milestone.3.IER.DWH.BI.Demo.pptx) (8 clean slides)  
**Team Members**: **Karam Hussain (`27857`)**, **Muhammad Ramz (`28423`)**, **Syed Hamza Ahsan (`28903`)**

---

## Fair 3-Way Split Across Both Dashboard Pages & Live 2× Refresh

| Speaker | Time | Slides & Live Screens | Page 1 Features Owned | Page 2 Features Owned | Core Topics Covered |
|---|---:|---|---|---|---|
| **1. Karam Hussain (`27857`)** | **0:00 – 1:35** *(95s)* | Slides 1–3 + Live Power BI (Page 1 & Page 2) | **Left Filter Rail** (Time Slider + 4 Tickbox Filters) & **Chart 1** (*Monthly Stockouts & Overstocks vs. FEFO %*) | **Bottom Table** (*Warehouse × Medicine Color-Coded Action Workbench*) | Problem statement, 4 data sources, IER Star Schema, filter & trend + action-table analysis |
| **2. Muhammad Ramz (`28423`)** | **1:35 – 3:10** *(95s)* | Slide 4 + Live Grafana + Airflow **Refresh #1** + Power BI **Refresh #1** | **Top 5 KPI Cards** (with live green/red arrows) + **Chart 2** (*30/60/90-Day Expiry*) & **Chart 3** (*Regional Hubs*) | **Top 4 Operational KPI Cards** (Overstocks, Bin Util, Dock-to-Stock, Mfg Yield) | Automated DWH, daily partitioning, speedups, Grafana health, **Live Refresh #1 (`38 → 39 mos`)** |
| **3. Syed Hamza Ahsan (`28903`)** | **3:10 – 4:45** *(95s)* | Airflow **Refresh #2** + Power BI **Refresh #2** + Slides 7–8 | **Top-Right Refresh Badge** + **Chart 4** (*Disease Category Treemap*) | **Chart 5** (*Carrier Freight vs. OTIF %*) & **Chart 6** (*Plant Yield %*) | **Live Refresh #2 (`39 → 40 mos`)**, upstream carrier/plant analysis, how the dashboard solves the problem |

---

## Pre-Recording 30-Second Setup (Before Pressing Record)
1. Confirm Docker is running (`postgres`, `airflow`, `grafana`, `ingestion-api` UP) and Airflow `phase2_ier_pipeline` toggle is **Paused (gray)** at `http://localhost:8080/dags/phase2_ier_pipeline/grid`.
2. Open Power BI Desktop on `dashboards/Milestone.3.IER.BI.Dashboard.pbix` (or `.pbip`) and click **Home → Refresh** once so the screen starts cleanly at **`↺ Refresh #2 | 38 Months`**.
3. Keep 4 windows ready to switch smoothly: **PowerPoint (`Milestone.3.IER.DWH.BI.Demo.pptx`)**, **Grafana (`http://localhost:3000`)**, **Airflow (`http://localhost:8080`)**, and **Power BI Desktop**.

---

## Spoken Script (Plain, Easy English — Minimal Jargon)

### Part 1 — Karam Hussain (`0:00 – 1:35` | ~225 words)

**[Show Slide 1 → Slide 2 — Problem Statement & Data Scope]**
> "Hi everyone, I'm Karam Hussain. Today my team — Ramz, Hamza, and I — are presenting Milestone 3: our **Inventory, Expiry, and Replenishment** data warehouse and Power BI dashboard for a pharmaceutical cold supply chain.
>
> Let's start with the **business problem**. When factories, delivery trucks, and regional warehouses keep their records separate, managers get hit by three problems at the same time: medicines run out of stock in one city, shelves get overcrowded in another, and expensive refrigerated drugs like insulin quietly expire on the shelf. In our data, cold-chain medicines are only **3% of warehouse records**, yet they cause over **21% of all near-expiry money at risk**.
>
> To solve this, we brought together **four datasets**: our 63-medicine master catalog, 561 factory batches, 999 carrier shipments, and over **112,000 daily warehouse snapshots**."

**[Show Slide 3 — IER Star Schema]**
> "Here is our **Star Schema**. In the middle we have **three fact tables**: daily warehouse inventory, manufacturer deliveries, and factory batches. Around them are **eight dimension tables** — including calendar dates extended to 2029 for future expiry dates, medicines, and locations shared directly with Phase 1, plus warehouses, plants, carriers, storage zones, and a status table that flags stockouts, overstocks above 85% bin space, and 30-, 60-, and 90-day expiry bands."

**[Switch to Live Power BI — Page 1 Left Sidebar + Chart 1, then glance at Page 2 Bottom Table]**
> "In our Power BI dashboard, notice the **left filter sidebar** synced across both pages: a **Time Slider** plus four clean **tickbox filters** for Region, Storage Type, Expiry Band, and Warehouse Hub. On Page 1, the **top-left combo chart** tracks monthly stockouts and overstocks against our **FEFO** — First-Expired, First-Out — score, showing compliance holding steady above **96%**. And at the bottom of Page 2, our **color-coded Action Table** automatically tags every risky Warehouse and Medicine row — highlighting urgent stockouts in red and near-expiry lots in amber so warehouse teams know exactly what to ship or transfer first.
>
> Now Ramz will walk through our automated pipeline, Grafana health dashboard, KPIs, and our **first live refresh**."

---

### Part 2 — Muhammad Ramz (`1:35 – 3:10` | ~230 words)

**[Show Slide 4 → Quick view of Grafana `localhost:3000` → Airflow `localhost:8080`]**
> "Thanks Karam, I'm Muhammad Ramz. Under the hood, our **8-step Apache Airflow pipeline** automates everything: generating the next month of factory, delivery, and 3,500 daily warehouse records, checking duplicates through our API, loading PostgreSQL, rebuilding our DuckDB warehouse, partitioning snapshots by date into Parquet files — cutting storage almost **5 times smaller** — and running summary tables that make queries up to **7.4 times faster**. In **Grafana**, we monitor batch success, streaming speed, storage size, and sub-3-millisecond query times in real time.
>
> Let's run our **first live refresh** right now: I click **Trigger DAG** in Airflow for month 39 *(wait/cut to all 8 boxes turning dark green in ~45 seconds)*. Now in Power BI Desktop, I click **Refresh** — watch the top-right badge jump from **Refresh #2 (38 Months)** to **Refresh #3 (39 Months)** in two seconds!"

**[Stay on Live Power BI — Page 1 Top 5 KPIs + Charts 2 & 3, then Page 2 Top 4 KPIs]**
> "Look at the **five top KPI cards** on Page 1. Because you can't just add daily stock balances across days, our first card shows the true **month-end inventory value**, alongside **90-day expiry risk**, **stockout events**, **FEFO compliance**, and **carrier on-time-in-full delivery**. Under each number, live **green and red arrows** immediately compare this refresh against the last one — turning red whenever risk or stockouts go up.
>
> Next, the **top-right Expiry Chart** breaks near-expiry value into 30-, 60-, and 90-day buckets, proving cold-chain stock holds a huge share of urgent risk. Below it, the **Warehouse Hub chart** shows **New England Cold Chain Hub** carries the heaviest expiry exposure in the network. On Page 2, our **four operational KPI cards** track total overstocks, bin fullness at ~47.5%, fast dock-to-stock time, and strong **97.2% factory yield**.
>
> Over to Hamza for our **second live refresh**, the remaining charts, and how this solves our business problem."

---

### Part 3 — Syed Hamza Ahsan (`3:10 – 4:45` | ~225 words)

**[Switch to Airflow `localhost:8080` → Trigger DAG #2 → Switch back to Live Power BI]**
> "Thanks Ramz, I'm Syed Hamza Ahsan. Let's prove our **second live end-to-end refresh**: I trigger our Airflow pipeline one more time for month 40 *(wait/cut to green)*, and click **Refresh** in Power BI a second time. Instantly the top-right badge updates to **Refresh #4 | 40 Months**, the Time Slider extends to April 2026, ending inventory updates to **$5.44 million**, 90-day risk updates to **$2.25 million**, and stockouts update to **906** — with zero manual work and zero reconciliation errors.
>
> Looking at the **bottom-right Disease Treemap** on Page 1, two categories jump right out: **Diabetes** and **Respiratory** medicines drive about **70%** of all expiry risk, led by refrigerated insulin pens. Clicking Diabetes cross-filters every chart on the page in one click.
>
> Switching to **Page 2**, our **Carrier Freight vs. OTIF chart** on the left exposes a major delivery bottleneck: **BlueLine Healthcare Freight** falls below **85% on-time-in-full** — missing our 90% target — while **NorthStar Logistics** hits over **90%** at nearly the same shipping cost. On the right, our zoomed **Factory Yield chart** shows **Clarity Pharma South Plant** leading production reliability at **97.85%**."

**[Show Slide 7 → Slide 8 — How This Solves the Problem & Closing]**
> "So how does this dashboard **actually solve the problem**? Within ten seconds, managers see **which hub** is exposed (`New England Cold Hub`), **which medicines** need immediate FEFO transfers (`Insulin` and `Sitagliptin`), **which SKUs** need emergency restocking (`Empagliflozin` and `Bisoprolol`), and **which carrier** to replace (`BlueLine`). Instead of waiting weeks for spreadsheets and writing off expired medicine, teams act on live, verified data in seconds. Thank you!"

---

## Word-Count & Timing Check
- **Karam**: ~225 words (~1:35 at 142 wpm)
- **Ramz**: ~230 words (~1:35 at 145 wpm)
- **Hamza**: ~225 words (~1:35 at 142 wpm)
- **Total**: **~680 spoken words = 4:45** (cleanly under the **5:00** hard limit, with 15s breathing room for clicking screens!).
