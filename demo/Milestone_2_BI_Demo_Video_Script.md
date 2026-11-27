# Phase 1 Milestone 2 Demo Video Script — SDI Business BI & Live Refreshing

- **Deliverable Name**: `Milestone.2.SDI.BI.Video`
- **Target Duration**: **4 min 40 sec – 5 min 00 sec** (strictly ≤ 5:00 per `m2-instructions.txt`)
- **Required Live Proof**: Show **both the DuckDB Data Warehouse and the live SDI Business BI Dashboard (`http://localhost:8501`) updating across at least 2 refreshes** while retaining full `2023–2026` history.

---

## Pre-Recording Setup (2 Minutes Before Recording)

1. Confirm all 5 Docker containers are running (`docker compose ps`: `postgres`, `ingestion-api`, `airflow`, `grafana`, `bi-dashboard`).
2. Keep 3 clean browser tabs open (100% zoom, bookmarks hidden):
   - **Tab 1**: Live SDI Executive BI Dashboard — `http://localhost:8501`
   - **Tab 2**: Apache Airflow UI — `http://localhost:8080/dags/phase1_sdi_pipeline/grid` (all 9 tasks visible, including `publish_bi_mart`)
   - **Tab 3**: Grafana DE Observability — `http://localhost:3000` (optional 10-second cameo showing DE monitoring continues alongside Business BI)
3. Keep `Milestone.1.SDI.BI.Excel.xlsx` open on the `BI.Dynamics` tab (or ready to flash briefly for 15 seconds).

---

## Time-Boxed Sequence & Narration (`0:00 – 5:00`)

### Segment 1 — Milestone 2 Goal, Medallion Architecture & `BI.Dynamics` (`0:00 – 0:50`, 50 sec)
- **Visual**: Brief glance at `Milestone.1.SDI.BI.Excel.xlsx` (`BI.Dynamics` tab — KPI Tree & Wireframe) → switch to **Live SDI BI Dashboard (`http://localhost:8501`)**
- **Narration**:
  > "Hello everyone. This is our **Phase 1 Milestone 2** demo for the **Pharmaceutical Cold Supply Chain — Sales & Demand Intelligence (SDI) Business Intelligence Layer**.
  >
  > Building directly on our Milestone 1 Data Warehouse, we completed our full **Medallion Architecture**: Bronze (`raw.*` in PostgreSQL), Silver (typed `staging.*` views with 12 validation gates), and Gold (our DuckDB Star Schema + 43 Hive-partitioned Parquet files + a dedicated `mart_sdi.*` BI serving layer published automatically by Airflow).
  >
  > Following standard BI and UX design principles documented in our `BI.Dynamics` workbook, we built an interactive **Streamlit + Plotly Executive BI Dashboard** in Docker (`:8501`) structured in a strict **F / Z reading pattern**: 6 global slicers at the top, 5 Gestalt-grouped KPI cards, a 2×2 layer of core analytical charts, and an actionable cross-fact report table at the bottom."

---

### Segment 2 — Walking Through the Live SDI Executive BI Dashboard (`0:50 – 2:30`, 100 sec)
- **Visual**: **Live `http://localhost:8501`** (Tab 1: *Executive SDI Dashboard*)
- **On-Screen Actions**:
  1. Point to the **6 Global Filters** (`Year`, `Region`, `Sales Channel`, `Cold-Chain 2–8°C`, `Rx/OTC`, `Season`). Toggle `Cold-Chain Only (Y)` for 5 seconds so charts/KPIs re-compute live, then switch back to `All Medicines`.
  2. Walk across the **5 Top KPI Cards** left-to-right:
     - **Commercial Group**: Net Sales Value (with ATV & newly added **Discount Leakage %** from `BI.Dynamics` Row 41) + Gross Profit Margin % (`23.4%` vs `≥ 22%` target & Return Rate %).
     - **Clinical & Supply Group**: Total Unconstrained Demand (Retail + Hospital Consumed + Unfulfilled), Hospital Stockouts & WAPE % (with newly added **Clinical Consumption Density**), and Store Delivery OTIF % with Near-Expiry `<90d` share & Shelf Dwell Days.
  3. Walk through all **4 Interactive Charts** (covering every view in `m2-instructions.txt`):
     - **Chart 1**: *Monthly Net Sales Value & Gross Margin % Trend (`2023–2026`)* — point out **Teal = 2023–2025 baseline** vs. **Vivid Blue = 2026 automated refreshes**.
     - **Chart 2**: *Channel Revenue Split & Gross Margin by Region* — In-Store Retail vs. Hospital Dispensary vs. Online E-Commerce across Northeast, South, West, Midwest.
     - **Chart 3**: *Hospital Forecast vs. Actual Consumption & Unfulfilled Demand* — click the radio button to toggle between `Therapeutic Class` and `Hospital`.
     - **Chart 4**: *Top 10 Fast-Moving vs. Slow-Moving Cold-Chain Medicines* — click the radio button to toggle `Fast-Moving (Top 10)` vs. `Slow-Moving (Bottom 10)` and hover to show **Price Realization Variance vs. MRP**.
  4. Scroll down to **Layer 3 — Cross-Fact Operational Action Report Table**: show City × Medicine rows tagged `URGENT: Emergency Replenish`, `ROUTE FEFO`, or `HEALTHY`, filter by typing `New York`, and highlight the **Export CSV** button.

---

### Segment 3 — Airflow 9-Task Orchestration & Live 2× Refresh Demonstration (`2:30 – 4:30`, 120 sec)
- **Visual**: Switch to **Airflow UI (`http://localhost:8080`)** → trigger a live run (or show the 2 completed refreshes + trigger live) → switch back to **BI Dashboard (`http://localhost:8501`) Tab 2 (`Live DWH & BI Refresh Audit Trail`)** and click **`🔄 Refresh Live Data`**.
- **Narration**:
  > "Now let's prove end-to-end automation and **two live refreshes** without ever wiping historical data.
  >
  > Here in Apache Airflow, our `phase1_sdi_pipeline` DAG now orchestrates **9 sequential tasks**, ending with our new **`publish_bi_mart`** task. We also upgraded `src/generator.py` so every refresh automatically advances to the **next non-overlapping future calendar month**—meaning every Airflow run appends 10,000 new pharmacy sales and 756 new hospital demand rows into DuckDB and atomically refreshes PostgreSQL `mart_sdi.*` while logging an immutable snapshot in `ops.bi_refresh_log`.
  >
  > Switching to the **Live DWH & BI Refresh Audit Trail** tab on our BI dashboard—and clicking **Refresh Live Data**—you can see the exact progression across our **Baseline plus two live Airflow refreshes**:
  > - **Baseline (`2023-01` to `2026-03`)**: 39 months, 590,000 sales rows, $7.05M NSV.
  > - **After Live Refresh #1 (`May 2026`)**: 40 months, 600,000 sales rows (+10,000), 34,776 hospital rows (+756), $7.17M NSV (+$119K).
  > - **After Live Refresh #2 (`June 2026`)**: 41 months, 610,000 sales rows (+10,000), 35,532 hospital rows (+756), and a brand-new June 2026 blue bar appearing on our Monthly NSV chart—proving full historical retention and live dashboard updates."
  *(Tip: You can trigger one live DAG run via Airflow's Play button right at `2:35`—if it takes ~3 mins, either speed up that clip 6× in editing or narrate Tab 2's live audit progression and click **Refresh Live Data** once `publish_bi_mart` turns green!)*

---

### Segment 4 — Verification, Story & Conclusion (`4:30 – 5:00`, 30 sec)
- **Visual**: Return to **Executive SDI Dashboard (`http://localhost:8501`)** top view showing updated KPIs & latest refresh badge.
- **Narration**:
  > "Finally, our automated verification suite (`tests/test_bi_mart.py`) confirms **$0.00 variance** between DuckDB facts and PostgreSQL `mart_sdi.*`, exact pack reconciliation, and monotonic history growth across every refresh.
  >
  > Together, our SDI DWH and Business BI layer remove the silo between retail sales and hospital demand—helping commercial teams protect a 23.4% margin while alerting supply-chain leaders to cold-chain stockouts and near-expiry FEFO opportunities in real time. Thank you for watching!"
