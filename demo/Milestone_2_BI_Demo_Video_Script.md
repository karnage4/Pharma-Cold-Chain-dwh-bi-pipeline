# Phase 1 — Milestone 2: 5-Minute Live Demo Video Script (Power BI + Airflow)

- **Deliverable**: `Milestone.2.SDI.BI.Video`
- **Target Duration**: **4 min 45 sec – 4 min 55 sec** *(strictly ≤ 5:00)*
- **Speakers**: **Karam**, **Hamza**, **Ramz**
- **Screen Share Setup (Before Clicking Record)**:
  1. Open **Power BI Desktop** (`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`) on **Page 1 (`Executive SDI Dashboard`)** with all filters reset (`↺ Reset All Filters`).
  2. Open **Apache Airflow UI** (`http://localhost:8080/dags/phase1_sdi_pipeline/grid`) in Chrome right behind Power BI so switching takes 1 second (`Alt+Tab`).
  3. *(Editing Tip)* Each live Airflow run takes ~1–2 minutes to finish all 9 steps — record the click to trigger Airflow, fast-forward/cut to the green completion screen, then switch straight back to Power BI and click **Home → Refresh** so the entire 2-refresh demo stays tight at **~1 min 15 sec**!

---

## Quick Run-of-Show & Timing Summary

| Time | Duration | Section | Speaker(s) |
|---|---:|---|---|
| `0:00 – 0:20` | 20s | Project Intro & Goal | **Karam** |
| `0:20 – 1:35` | 75s | **Live 2× Airflow → Power BI Refresh Demo** | **Hamza & Karam** |
| `1:35 – 1:50` | 15s | Page 1 Intro (*Executive SDI Dashboard*) | **Karam** |
| `1:50 – 2:30` | 40s | Page 1 Filters & 5 KPI Cards | **Ramz** |
| `2:30 – 3:00` | 30s | Page 1 Top-Left & Top-Right Charts | **Hamza** |
| `3:00 – 3:18` | 18s | Page 1 Bottom-Left Chart (*Hospital Shortage Pie*) | **Karam** |
| `3:18 – 3:38` | 20s | Page 1 Bottom-Right Chart (*Cold-Chain Donut*) | **Ramz** |
| `3:38 – 3:55` | 17s | Page 2 Intro & Synced Filters (*Operations & Refresh Audit*) | **Karam** |
| `3:55 – 4:18` | 23s | Page 2 Top-Left Chart (*Hospital Risk Matrix*) | **Hamza** |
| `4:18 – 4:36` | 18s | Page 2 Top-Right Chart (*Disease Portfolio Treemap*) | **Ramz** |
| `4:36 – 4:55` | 19s | Page 2 Bottom Table (*SLA Action Report*) & Closing | **Karam** |

---

## Full Spoken Script (~670 Words — Natural Pace)

---

### SEGMENT 1 — Intro & Live 2× Automated Refresh Demo (`0:00 – 1:35`)

#### `0:00 – 0:20` | **KARAM** *(Project Intro)*
> **[ON SCREEN]**: Power BI Desktop — Page 1 (`Executive SDI Dashboard`), pointing at the top banner (`Refresh #3 | 39 Months`).

**Karam:**
"Hello everyone. I'm Karam, joined by Hamza and Ramz, and this is our Phase 1 Milestone 2 demo for our **Pharma Cold-Chain Sales and Demand Intelligence** BI dashboard. Right now, our Power BI dashboard is connected to our automated data warehouse covering 39 months of pharmacy sales and hospital demand. Before we walk through the charts, Hamza will show two live automated refreshes so you can see new monthly data flow straight from our pipeline into Power BI."

---

#### `0:20 – 1:35` | **HAMZA & KARAM** *(Live 2× Refresh Discussion)*
> **[ON SCREEN]**: Hamza switches (`Alt+Tab`) to **Airflow UI (`http://localhost:8080`)** on `phase1_sdi_pipeline`, clicks **▶ Trigger DAG** for **Refresh #1** *(speed up / cut to all 9 green tasks)*, then switches to **Power BI** and clicks **Home → Refresh**.

**Hamza:**
"Thanks Karam. Here in Apache Airflow, our 9-step pipeline runs automatically from end to end. It generates the next month of pharmacy sales and hospital demand, checks data quality, updates our DuckDB data warehouse, and publishes clean summary tables into PostgreSQL for Power BI—all without ever deleting our old 2023-to-2025 history. I'll trigger our first live refresh now."

> **[ON SCREEN]**: All 9 Airflow tasks turn green → Hamza switches back to **Power BI Desktop** and clicks **Home → Refresh** (~2 seconds). Point at the top-right badge changing to **+1 Month** and the KPI numbers + Green/Red arrows updating.

**Karam:**
"And look at what happens in Power BI when Hamza clicks Refresh—in about two seconds, the badge at the top jumps up by one full month, Net Sales and Unconstrained Demand move up automatically, and notice those small Green and Red triangle arrows under every KPI card—they automatically compare this new refresh against the previous one."

> **[ON SCREEN]**: Hamza switches back to **Airflow UI**, clicks **▶ Trigger DAG** a second time for **Refresh #2** *(speed up / cut to all 9 green tasks)*, switches back to **Power BI**, and clicks **Home → Refresh**.

**Hamza:**
"Let's run a second live refresh right away to prove it's completely repeatable. Every run automatically advances to the next calendar month so nothing overlaps or gets overwritten. Once Airflow finishes all nine green steps, one click on Refresh in Power BI pulls in that second month too—our full multi-year history stays intact, and both pages update live."

**Karam:**
"Perfect—so with live refreshing verified, let's walk through what the dashboard actually tells the business."

---

### SEGMENT 2 — Page 1: `Executive SDI Dashboard` (`1:35 – 3:38`)

#### `1:35 – 1:50` | **KARAM** *(Page 1 Introduction)*
> **[ON SCREEN]**: Full view of **Page 1 (`Executive SDI Dashboard`)**.

**Karam:**
"Page 1 is our **Executive SDI Dashboard**, designed to be read cleanly from top to bottom. Normally, retail pharmacy sales and hospital demand sit in two separate systems. Here, we bring both together—filters at the top, five headline KPI cards underneath, and four focused charts below—so leadership can spot commercial and patient-care risks in seconds. Over to Ramz for the filters and KPIs."

---

#### `1:50 – 2:30` | **RAMZ** *(Page 1 Filters & 5 KPI Cards)*
> **[ON SCREEN]**: Cursor sweeps across the **Monthly Date Slider**, **5 Slicers** (`Region`, `Season`, `Storage Mode`, `Prescription Class`, `Sales Channel`), then hovers over each of the **5 KPI Cards** left-to-right.

**Ramz:**
"Thanks Karam. At the top, leaders can slice the entire dashboard by any exact month range using our **Date Slider**, or filter by **Region, Season, Cold-Chain vs. Ambient storage, Prescription Class, and Sales Channel**—with a one-click reset button.

Below that are our **five headline KPI cards**, each showing a live percentage change against the last refresh:
1. **Net Sales Value** shows total commercial revenue alongside average order value and **Discount Leakage**, which stays very low at around 1.1%, meaning we aren't giving away margin through heavy discounts.
2. **Gross Margin** holds steady at **23.4%**, safely above our 22% target, with only a 1% return rate.
3. **Hospital Stockout Days** is highlighted in amber because it's a patient-safety alert—notice its triangle arrow is **inverted**, so an increase turns **red** because more stockouts are bad. Even though forecast error looks reasonable at around 6%, stockouts are climbing.
4. **Unconstrained Demand** combines pharmacy sales, hospital consumption, and unfulfilled hospital packs so planners see true market demand—not just what we managed to ship.
5. Finally, **Store Delivery OTIF**—meaning deliveries arriving on time and in full—sits around **92.5%**, just shy of our 95% target, alongside near-expiry risk and shelf dwell time."

---

#### `2:30 – 3:00` | **HAMZA** *(Page 1 Top-Left & Top-Right Charts)*
> **[ON SCREEN]**: Hover over **Top-Left Area Chart** (pointing at the `Dec–Jan` spikes and steady teal margin line), then **Top-Right Stacked Bar Chart** (`Northeast`, `South`, `West`, `Midwest`).

**Hamza:**
"Looking at our first two charts: on the **top left**, our monthly trend chart tracks Net Sales in navy against Gross Margin in teal. You can immediately see big **Winter and Flu season spikes** every December and January—yet the teal margin line stays rock steady around 23.4%, proving we protect our profitability even during heavy surges.

On the **top right**, we break down regional sales by channel. The **Northeast** is clearly our biggest market at nearly **44% of total revenue**, and across every single region, **In-Store Retail** drives about 60% of sales, followed by Hospital Dispensaries and Online E-Commerce."

---

#### `3:00 – 3:18` | **KARAM** *(Page 1 Bottom-Left Chart — Hospital Shortage Risk Pie)*
> **[ON SCREEN]**: Hover over **Bottom-Left Pie Chart** (`Hospital Shortage Risk Days`).

**Karam:**
"Moving to the **bottom left**, this pie chart highlights the **top five hospitals** suffering the most stockout days, color-coded from red for the highest risk down to slate. Just five facilities—led by **University Medical Center** and **Pacific University Hospital**—account for **over half of all shortage days**. That tells logistics teams exactly where to send extra buffer stock first."

---

#### `3:18 – 3:38` | **RAMZ** *(Page 1 Bottom-Right Chart — Top 3 Cold-Chain Donut)*
> **[ON SCREEN]**: Hover over **Bottom-Right Donut Chart** (`Top 3 Fast-Moving Cold-Chain (2–8 °C) Medicines`).

**Ramz:**
"On the **bottom right**, we zoom into temperature-sensitive **2-to-8 degree Cold-Chain medicines**. Pack volume is split almost evenly across three core diabetes biologics—**Insulin Glargine, Semaglutide, and Insulin Aspart**. What's really interesting is that even though **Semaglutide** is about a third of the packs, it generates **more than half of all cold-chain revenue**, making temperature protection and availability for it our highest financial priority."

---

### SEGMENT 3 — Page 2: `Operations and Refresh Audit` (`3:38 – 4:55`)

#### `3:38 – 3:55` | **KARAM** *(Page 2 Intro & Synced Filters)*
> **[ON SCREEN]**: Hold **`Ctrl + Click`** on **`Operations and Refresh Audit`** in the Page Navigator → show the synced **Region**, **Storage Mode**, **Monthly Date Slider**, and **`↺ Reset All Filters`** button.

**Karam:**
"Now I'll use our Page Navigator to jump to **Page 2: Operations and Refresh Audit**. While Page 1 tells us *what* is happening, Page 2 helps teams figure out *why* it's happening and *which exact medicines* need action today. Our **Region, Storage Mode, and Monthly Date Slider** stay synced across pages, and **`Reset All Filters`** clears everything in one click. Hamza will explain the hospital risk matrix."

---

#### `3:55 – 4:18` | **HAMZA** *(Page 2 Top-Left Chart — Hospital Risk Scatter Quadrant)*
> **[ON SCREEN]**: Point to the **4 quadrants** formed by the `6.0%` vertical line and `150`-day horizontal amber line on the **Top-Left Scatter Chart**; hover over `University Medical Center` (top-right) and `Pacific University` / `Gulf Coast` (top-left).

**Hamza:**
"This **Hospital Risk Matrix** plots every hospital by two things: **forecast error** along the bottom and **stockout days** going up, with bubble size showing unfulfilled patient packs. The dashed lines split it into four clear zones:
- **Top right**—like *University Medical* and *Mercy Regional*—have both high forecast error and high stockouts, so they need better forecasting *and* more stock.
- **Top left**—like *Pacific University* and *Gulf Coast*—is the real eye-opener: their forecasts are actually the **most accurate in the network**, yet they still run out of stock! That proves their issue is a **delivery delay**, not a forecasting mistake."

---

#### `4:18 – 4:36` | **RAMZ** *(Page 2 Top-Right Chart — Disease Portfolio Treemap)*
> **[ON SCREEN]**: Hover over **Diabetes**, **Respiratory**, and **Gastrointestinal** tiles on the **Top-Right Treemap**, then click **`Diabetes`** for 3 seconds to show the bottom table filtering live, then click again to clear.

**Ramz:**
"On the **top right**, this treemap shows which disease areas drive our sales. Just three categories—**Diabetes, Respiratory, and Gastrointestinal**—bring in **two-thirds of total revenue**. Meanwhile, smaller revenue areas like **Pain and Neurological** actually suffer some of the highest stockout counts. Best of all, clicking any disease tile instantly filters the action report table right below."

---

#### `4:36 – 4:55` | **KARAM** *(Page 2 Bottom Table — Operational SLA Action Report & Closing)*
> **[ON SCREEN]**: Scroll smoothly over the **Bottom RAG Action Table** (`City × Medicine Operational SLA & Action Report`), pointing at the Red `URGENT` rows (`Philadelphia - Ciprofloxacin`, `Los Angeles - Celecoxib`) and `MONITOR` / `HEALTHY` pills.

**Karam:**
"Finally, at the bottom is our **City-by-Medicine Action Report**, sorted by worst stockouts first. Every number is automatically color-coded **green, amber, or red** against our targets for margin, stockouts, near-expiry risk, and on-time delivery, with a clear **Recommended Action** on the right—like **Urgent Emergency Replenish** for *Philadelphia Ciprofloxacin*, or **Los Angeles Celecoxib**, which has both heavy stockouts and nearly 15% near-expiry stock that needs immediate first-expired-first-out rotation.

Together, our automated pipeline and two-page Power BI app turn raw pharmacy and hospital records into live, actionable supply-chain decisions. Thank you for watching!"
