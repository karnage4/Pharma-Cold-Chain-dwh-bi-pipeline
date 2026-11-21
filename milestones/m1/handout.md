# Milestone 1 SDI Data Warehouse Handout

Updated 21 November 2026. This is the working handout for the Sales and Demand Intelligence data warehouse. It records the current checkpoint and should be updated as implementation, review, and demo evidence become available. Dated activity belongs in `log.md`.

## Scope and acceptance

Implement the SDI DWH described in the project plan, including automated ingestion and Airflow orchestration, staging, dimensional transformations, analytical queries, and data engineering observability. The plan's 25 November 2026 checkpoint adds BI and visible refreshes. The separate `m1-instructions.txt` specifies the submission artifacts below and does not give a date.

## Current status

| Item | Status | Evidence or next action |
|---|---|---|
| Project and milestone instructions | Reviewed | `Pharma_Cold_Chain_DWH_BI_Project_Plan.docx`, `m1-instructions.txt` |
| Seven supplied CSVs | Technical profile completed | `src/profile_sources.py`, `docs/source_profile.json`, `docs/source_data_dictionary.md` |
| Excel foundation | In progress with project owner | Review when the workbook is ready; do not assume its final mappings |
| Ingestion contract | Documented; implementation pending | `docs/ingestion_contract.md` |
| GitHub repository | `main` and three milestone branches published; active branch `milestone/1-sdi` | `https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline` |
| Ingestion, Airflow, PostgreSQL | Teammate implementation pulled at `94864b8`; runtime reproduction pending | See `docs/m1_integration_review.md`; generator and loader fixes required |
| SDI dimensions and facts | Not started in this workspace | Finalize mapping after workbook review |
| Generator and two refresh runs | Generator and 14 files committed; successful runs reported by teammate | Historical dates and dependent-key mappings need correction before mart use |
| Dashboards, report, video | Grafana dashboard reported by teammate; export/report/video not committed | Commit dashboard definition and capture reproducible evidence |

## Source facts already checked

- Master: 63 medicines; `MedicineID` is unique; 3 have `ColdChainFlag = Y`.
- Sales: 500,000 unique `SalesTransactionID` values. `SalesChannel` contains Physical Pharmacy and Ecommerce. Hospital sales are identified through `PharmacyType = Hospital Pharmacy` and populated `HospitalID`.
- Hospital demand: 27,216 unique demand records at hospital, medicine, month grain.
- Shipment lines: 999 rows and 897 shipment IDs; the unique key is (`ShipmentID`, `ShipmentLineNumber`).
- Warehouse: 112,184 snapshots. `WarehouseLotID` repeats across dates; use `InventorySnapshotID` as source row key.
- IoT: 293,425 unique readings. Warehouse-zone and shipment readings have different asset identifiers.
- The workbook has seven sheets; master and pharmacy sales sheet names have trailing spaces. The master CSV's `GTIN14` is displayed in scientific notation, so `MedicineID` is the reliable master join key until identifier precision is checked.

## Modeling decisions to confirm after Excel review

1. Exact source-to-staging fields and whether CSV or workbook sheets are used for routine loads.
2. SDI reporting channel rule for hospital pharmacy, other physical pharmacy, and e-commerce.
3. Treatment of partially returned sales in units, revenue, and gross margin.
4. Hospital forecast-versus-consumption and unfulfilled-demand definitions.
5. SCD handling for medicine attributes and refresh timing for BI.

## Submission evidence checklist

- [ ] GitHub profile link text file and visible group/member information.
- [ ] `Milestone.1.SDI.DWH.Report.pdf` (five pages maximum): Airflow pipeline design; problems and solutions; data engineering dashboard explanations; DWH problem-solving approach; oversampling strategy.
- [ ] `Milestone.1.SDI.DWH.Excel` workbook submission.
- [ ] `Milestone.1.SDI.DWH.Video` (five minutes maximum) explaining the work.
- [ ] All project code in GitHub, including modular Airflow DAGs.
- [ ] Oversampled data folder and data dictionary.
- [ ] Generation-methodology and statistics PDF requested by the main project plan (1â€“2 pages), pending confirmation whether it may be combined with the milestone report.
- [ ] Baseline plus two appended refresh runs with changed DWH and BI values and preserved historical data.

## Checkpoint log

| Date | Checkpoint | Verification | Remaining work |
|---|---|---|---|
| 18 Nov 2026 | Requirements and source review | Instructions read; source row counts and grains checked | Environment, ingestion, generator, mart, dashboards, report, demo |
| 19 Nov 2026 | Source dictionary and ingestion design | Full scan of 934,448 source rows; all seven source keys have zero duplicates; generated JSON and Markdown dictionary | Environment, API/watcher, staging, Airflow, generator, mart, dashboards |
| 19 Nov 2026 | GitHub repository created | Initial commit `fad6d12` pushed to `origin/main`; large supplied dataset ignored | Group member details, environment, pipeline, and submission artifacts |
| 19 Nov 2026 | Milestone branch workflow established | Three branches pushed from main commit `14168f0`; working copy on `milestone/1-sdi`; handout and log files exist for each milestone | Implement Milestone 1 environment and pipeline |
| 21 Nov 2026 | Teammate implementation integrated and reviewed | Fast-forwarded to `94864b8`; inspected code and generated files; findings in `docs/m1_integration_review.md` | Correct generator/loader, build typed staging and SDI mart, reproduce runtime |

## Next actions

Correct generator relationships and future-period sampling, then make raw loading retry-safe and propagate errors to Airflow. Next implement typed staging, SDI facts/dimensions, and analytical queries. Use `docs/m1_integration_review.md` for the ordered findings; the teammate infrastructure is now present. On receipt of the Excel workbook, record its exact path and review findings here before changing the SDI mapping. At each completed checkpoint, add a dated row with test output, screenshots, dashboard links, or commit references.
