# Phase 1 — Milestone 2 Handout: SDI Business BI & Live Refreshing

- **Status:** **99% COMPLETE & LIVE ON `main`** (`504cad4`) — *only `Milestone.2.SDI.BI.Video.txt` Drive link file pending*
- **Branch:** `milestone/1-sdi-bi` → `main`
- **Last Updated:** 5 December 2026 | **Master Log:** [`../../LOGS.md`](../../LOGS.md)

---

## Scope & Architecture
Deliver the **SDI Business Intelligence Layer** over our Milestone 1 Data Warehouse with automated end-to-end refreshing. After prototyping a containerized Streamlit + Plotly app (`bi_app/app.py`), we selected **Power BI Desktop** connected to an atomic **PostgreSQL Gold BI Serving Layer (`mart_sdi.*` + `ops.bi_refresh_log`)** published by **Airflow Task 9 (`publish_bi_mart`)**.

## Final Deliverable Checklist (`m2-instructions.txt`)
- [x] **5-Page BI Project Report PDF:** [`Milestone.1.SDI.BI.Report.pdf`](../../Milestone.1.SDI.BI.Report.pdf) *(synced in `reports/`)* — covers (a) 7 real implementation problems & solutions, (b) BI problem-solving approach, Refresh `#5 | 41 Months` Power BI screenshots, 9-task Airflow graph view, and Refresh `#0–#5` proof.
- [x] **Complete DWH + BI Excel Workbook:** [`Milestone.1.SDI.BI.Excel.xlsx`](../../Milestone.1.SDI.BI.Excel.xlsx) — all 6 DWH tabs + `ReadMe` + 25-prompt `BI.Dynamics` aligned 100% with the finalized 2-page Power BI app (`Refresh #5`) and 3 embedded diagrams.
- [x] **2-Page Power BI Desktop Application & Semantic Assets:**
  - [`dashboards/Milestone.1.SDI.BI.Dashboard.pbix`](../../dashboards/Milestone.1.SDI.BI.Dashboard.pbix) (*Page 1: `Executive SDI Dashboard`*, *Page 2: `Operations and Refresh Audit`*)
  - [`dashboards/sdi_measures.tmdl`](../../dashboards/sdi_measures.tmdl) (34 DAX measures across 6 folders incl. `06 Refresh Deltas` with inverse stockout coloring)
  - [`dashboards/pharma_coldchain_theme.json`](../../dashboards/pharma_coldchain_theme.json), [`docs/powerbi/POWERBI_SETUP_GUIDE.md`](../../docs/powerbi/POWERBI_SETUP_GUIDE.md), [`docs/powerbi/DASHBOARD_KPI_ANALYSIS.md`](../../docs/powerbi/DASHBOARD_KPI_ANALYSIS.md), & live Refresh `#5` screenshots.
- [x] **9-Task Airflow DAG, Gold BI Publisher & Verification:** `dags/phase1_sdi_dag.py` (`publish_bi_mart`), `src/bi_publisher.py` (6 conformed dims incl. `month_date` + 4 monthly fact cubes), `src/proj_db.py`, `src/generator.py` (dynamic Ambient + Cold-Chain stockouts), `tests/test_bi_mart.py` (**5/5 PASS**, `$0.00` commercial & `0`-pack hospital variance).
- [x] **5-Minute Team Demo Script & Recording:** [`demo/Milestone_2_BI_Demo_Video_Script.md`](../../demo/Milestone_2_BI_Demo_Video_Script.md) (recorded by Karam, Hamza & Ramz).
- [ ] **Add Video Link File:** Create `Milestone.2.SDI.BI.Video.txt` with Google Drive link, link in `README.md`, and push to `origin/main`.

## Verified Live Refresh Progression (`Refresh #0` → `#5`)
- **Refresh `#0`** (`2025-12-31`, 36m): `500k` sales | `$5.97M` NSV | `23.4%` GM | `6.25M` unconst | `159` stockouts (`9` CC) | `91.88%` OTIF
- **Refresh `#3`** (`2026-03-31`, 39m): `530k` sales | `$6.33M` NSV | `23.4%` GM | `6.86M` unconst | `1,839` stockouts (`65` CC) | `92.52%` OTIF
- **Refresh `#5`** (`2026-05-31`, 41m): `550k` sales | **`$6.57M`** NSV (`▲ +1.8%`) | **`23.4%`** GM | **`7.27M`** unconst (`▲ +2.9%`) | **`2,967`** stockouts (`▲ +24.7%` Red) | **`92.80%`** OTIF (`▲ +0.13%`)
