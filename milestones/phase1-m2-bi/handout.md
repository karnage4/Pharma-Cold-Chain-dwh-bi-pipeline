# Phase 1 Milestone 2 SDI BI Handout

Updated 28 November 2026 on branch `milestone/1-sdi-bi`.

## Completion checklist

- [x] Integrate the reviewed Phase 1 SDI DWH (`warehouse/sdi.duckdb` + `mart_sdi.*` Gold BI serving layer).
- [x] Implement live interactive Sales & Demand Intelligence business dashboard (`bi_app/app.py`, Streamlit + Plotly in Docker `:8501`) following the F/Z-pattern design in `Milestone.1.SDI.BI.Excel.xlsx` (`BI.Dynamics`).
- [x] Close `BI.Dynamics` Row 41 DWH KPI gaps (*Discount Leakage %*, *Price Realization Variance %*, *Clinical Consumption Density*, *Fast vs. Slow-Moving Cold-Chain Velocity*, *Cross-Fact City-SKU Action Table*).
- [x] Orchestrate automated BI refresh after warehouse success via Airflow Task 9 (`publish_bi_mart` in `dags/phase1_sdi_dag.py`) + auto-advancing monthly generator (`src/generator.py`).
- [x] Verify Baseline + two live Airflow refreshes (`baseline_2026_03` → Refresh #1 → Refresh #2 `refresh_06`) with retained `2023–2026` history and logged timestamps in `ops.bi_refresh_log` (`tests/test_bi_mart.py`).
- [x] Assemble complete 7-sheet `Milestone.1.SDI.BI.Excel.xlsx` (6 DWH tabs + filled `BI.Dynamics` tab with 3 embedded diagrams).
- [x] Generate `Milestone.1.SDI.BI.Report.pdf` (≤ 5 pages) with live refresh progression & BI problem-solving approach.
- [ ] Record & link `Milestone.2.SDI.BI.Video` (≤ 5 mins) using `demo/Milestone_2_BI_Demo_Video_Script.md`.

## Deliverables organization

M1 submission files are grouped in `deliverables/m1/`: `Milestone.1.SDI.DWH.Excel.xlsx`, `Milestone.1.SDI.DWH.Report.pdf`, and `Milestone.1.SDI.DWH.Video.txt`. The `deliverables/m2/` folder is reserved for M2 submissions and tracked with a `.gitkeep` placeholder. README submission links point to the new M1 locations.

## M2 deliverables packaging

The root BI workbook and report are now `Milestone.2.SDI.BI.Excel.xlsx` and `Milestone.2.SDI.BI.Report.pdf`, following the user's updated naming preference. `Milestone.2.SDI.BI.Video.txt` contains the supplied Google Drive video link. Identical copies of all three files are in `deliverables/m2/`, and README submission links use those packaged copies. The earlier report mirror under `reports/` retains its existing name. This checkpoint changes filenames and packaging, not workbook/PDF contents or video access verification.

## Updated workbook restored

The updated `Milestone.2.SDI.BI.Excel.xlsx` has been restored at the repository root and in `deliverables/m2/`. Both copies are byte-identical. Internal Excel modified metadata and local filesystem timestamps are set to 28 November 2026 at 18:15 Pakistan time. Workbook content was preserved during filename/date preparation; the original upload is backed up locally. Report and video-link files remain unchanged.
