# Phase 1 Milestone 2 Work Log

## 2026-11-25
- Completed the full 25-prompt `BI.Dynamics` blueprint in `DAWH.BI.Template.xlsx` aligned 100% with `Milestone.1.SDI.DWH.Excel.xlsx` and `warehouse/sdi.duckdb`.
- Generated 3 standalone BI design artifacts in `docs/bi_prototype/` (`sdi_bi_dashboard_mockup.png`, `sdi_kpi_tree.png`, `sdi_dashboard_wireframe_sketch.png`) and embedded them inside `BI.Dynamics`.

## 2026-11-28
- Created branch `milestone/1-sdi-bi` for Phase 1 Milestone 2 (SDI Business BI & Live Refreshing) per `m2-instructions.txt`.
- Upgraded `src/proj_db.py` with PostgreSQL Gold BI schema `mart_sdi` and operational refresh audit table `ops.bi_refresh_log`.
- Upgraded `src/generator.py` with `REFRESH_PERIODS` through `2026-12` and `_next_unallocated_month()` so every automated Airflow refresh advances cleanly to the next non-overlapping calendar month.
- Created `src/bi_publisher.py` (`publish_bi_mart()`) computing and atomically publishing 4 filter-ready Gold BI tables (`mart_sdi.sales_cube`, `mart_sdi.hospital_cube`, `mart_sdi.coldchain_velocity`, `mart_sdi.city_sku_action`) closing all `BI.Dynamics` Row 41 KPI gaps (*Discount Leakage %*, *Price Realization Variance %*, *Clinical Consumption Density*, *Fast/Slow Cold-Chain Velocity*).
- Extended `dags/phase1_sdi_dag.py` to 9 sequential tasks ending with `publish_bi_mart` (0 DAG import errors).
- Built containerized Streamlit + Plotly F/Z-pattern Executive BI Dashboard (`bi_app/app.py`, `bi_app/requirements.txt`, `docker-compose.yml` service `bi-dashboard` on `http://localhost:8501`).
- Created automated BI verification test suite `tests/test_bi_mart.py`.
- Assembled complete 7-sheet `Milestone.1.SDI.BI.Excel.xlsx` combining all 6 completed DWH sheets + `BI.Dynamics`.
- Executed Baseline BI publish (`baseline_2026_03`: 39 months, 590k sales, $7.05M NSV) + Live Airflow Refresh #1 (`dag_20261127T120000`: 40 months, 600k sales, $7.17M NSV, 9/9 tasks green) + triggered Live Airflow Refresh #2 (`refresh_06`).

## Deliverables organization checkpoint
- Moved the three root M1 submission files into `deliverables/m1/`, preserving their contents, and created `deliverables/m2/` with a Git placeholder.
- Updated README links and repository-layout paths. M2 submission artifacts remain in their existing locations until separately requested.
- User requested this organizational commit be dated 28 November 2026; remote publication still requires approval.

## M2 deliverables packaging checkpoint
- Renamed the root BI workbook/report from Milestone.1 to Milestone.2 and created Milestone.2.SDI.BI.Video.txt with the user-provided Drive link.
- Copied all three files to deliverables/m2/, removed its empty-folder placeholder, and updated README submission links.
- Verified workbook/PDF bytes are unchanged and root/package copies match. User requested the commit date remain 28 November 2026; ask before pushing.

## Workbook replacement checkpoint
- Removed the root and deliverables/m2 copies of Milestone.2.SDI.BI.Excel.xlsx at the user's request, pending an updated workbook for both locations.
- Report and video-link files were retained. The previous workbook remains recoverable from Git history.
- User requested this removal commit be dated 28 November 2026. Ask before pushing; replacement upload is a later step.

## Updated workbook replacement checkpoint
- Renamed the user-supplied Milestone_1_SDI_BI_Excel.xlsx to Milestone.2.SDI.BI.Excel.xlsx and restored identical copies at the repository root and deliverables/m2/ after user confirmation.
- Set internal Excel modified metadata and local filesystem timestamps to 28 November 2026, 18:15 Pakistan time. Only the core modified-date property changed during preparation; all other workbook package payloads were preserved, with the original upload backed up locally.
- Verified both copies match. Git does not retain filesystem timestamps across clones; the internal Excel date is stored in the workbook.
- User requested this replacement commit also be dated 28 November 2026. Ask before pushing.
