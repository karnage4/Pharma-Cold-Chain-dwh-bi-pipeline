# Milestone 1 SDI Data Warehouse Handout

Updated 21 November 2026. This is the working handout for the Sales and Demand Intelligence data warehouse. It records the current checkpoint and should be updated as implementation, review, and demo evidence become available. Dated activity belongs in `log.md`.

## Scope and acceptance

Current submission is Phase 1 Milestone 1 SDI DWH through the query layer: ingestion, raw/ODS storage, typed staging/validation, dimensional modeling, analytical SQL, and data engineering observability. Business BI and dashboard refresh belong to Phase 1 Milestone 2, listed as 25 November 2026 in the plan. Data engineering dashboards remain required now. See `docs/milestone_scope.md` for wording and the distinction from the Phase 2 inventory branch.

## Current status

| Item | Status | Evidence or next action |
|---|---|---|
| Project and milestone instructions | Reviewed | `Pharma_Cold_Chain_DWH_BI_Project_Plan.docx`, `m1-instructions.txt` |
| Seven supplied CSVs | Technical profile completed | `src/profile_sources.py`, `docs/source_profile.json`, `docs/source_data_dictionary.md` |
| Excel foundation | Reviewed draft; original preserved | `DWH_Template_Filled_KHR.xlsx`; corrections listed in `docs/m1_excel_foundation_review.md` |
| Ingestion contract | Documented; partial implementation delivered | `docs/ingestion_contract.md`, integration review |
| GitHub repository | `main` and three milestone branches published; active branch `milestone/1-sdi` | `https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline` |
| Ingestion, Airflow, PostgreSQL | Teammate implementation pulled at `94864b8`; runtime reproduction pending | See `docs/m1_integration_review.md`; generator and loader fixes required |
| SDI dimensions and facts | Designed in Excel; SQL implementation remains open | Correct channel grain, SCD validity, source field mappings, and query semantics before building |
| Generator and two refresh runs | Generator and 14 files committed; successful runs reported by teammate | Historical dates and dependent-key mappings need correction before mart use |
| DE dashboards, report, video | Grafana reported; export/report/video not committed | Commit operations dashboard definition and report/demo evidence |
| SDI business BI | Deferred to Phase 1 Milestone 2 | Not a current DWH submission requirement |

## Source facts already checked

- Master: 63 medicines; `MedicineID` is unique; 3 have `ColdChainFlag = Y`.
- Sales: 500,000 unique `SalesTransactionID` values. `SalesChannel` contains Physical Pharmacy and Ecommerce. Hospital sales are identified through `PharmacyType = Hospital Pharmacy` and populated `HospitalID`.
- Hospital demand: 27,216 unique demand records at hospital, medicine, month grain.
- Shipment lines: 999 rows and 897 shipment IDs; the unique key is (`ShipmentID`, `ShipmentLineNumber`).
- Warehouse: 112,184 snapshots. `WarehouseLotID` repeats across dates; use `InventorySnapshotID` as source row key.
- IoT: 293,425 unique readings. Warehouse-zone and shipment readings have different asset identifiers.
- The original consolidated source workbook has seven sheets; master and pharmacy sales sheet names have trailing spaces. The master CSV's `GTIN14` is displayed in scientific notation, so `MedicineID` is the reliable master join key until identifier precision is checked.

## Modeling decisions after Excel review

1. Move SalesChannel to transaction-level mapping: 48 of 60 pharmacies appear in both source channels.
2. Add validity metadata and event-time lookup rules to Type 2 dimensions.
3. Recover exact GTIN strings from the original source workbook by MedicineID; the CSV collapses all 63 to one value.
4. Correct source-column names and PostgreSQL syntax; extend dates/partitions for generated periods.
5. Define source-transaction metrics, returns policy, delivery-weighted OTIF, and honest demand/lead-time/occupancy measures. See the detailed review.
6. Use the filled template as design documentation. It does not replace the supplied operational datasets as ingestion input.

## Submission evidence checklist

- [ ] GitHub profile link text file and visible group/member information.
- [ ] `Milestone.1.SDI.DWH.Report.pdf` (five pages maximum): Airflow pipeline design; problems and solutions; data engineering dashboard explanations; DWH problem-solving approach; oversampling strategy.
- [ ] `Milestone.1.SDI.DWH.Excel` workbook submission.
- [ ] `Milestone.1.SDI.DWH.Video` (five minutes maximum) explaining the work.
- [ ] All project code in GitHub, including modular Airflow DAGs.
- [ ] Oversampled data folder and data dictionary.
- [ ] Generation-methodology and statistics PDF requested by the main project plan (1-2 pages), pending confirmation whether it may be combined with the milestone report.
- [ ] Historical baseline, coherent generated append runs, warehouse reconciliation, and preserved history; business dashboard refresh evidence is deferred to Phase 1 Milestone 2.

## Checkpoint log

| Date | Checkpoint | Verification | Remaining work |
|---|---|---|---|
| 18 Nov 2026 | Requirements and source review | Instructions read; source row counts and grains checked | Environment, ingestion, generator, mart, dashboards, report, demo |
| 19 Nov 2026 | Source dictionary and ingestion design | Full scan of 934,448 source rows; all seven source keys have zero duplicates; generated JSON and Markdown dictionary | Environment, API/watcher, staging, Airflow, generator, mart, dashboards |
| 19 Nov 2026 | GitHub repository created | Initial commit `fad6d12` pushed to `origin/main`; large supplied dataset ignored | Group member details, environment, pipeline, and submission artifacts |
| 19 Nov 2026 | Milestone branch workflow established | Three branches pushed from main commit `14168f0`; working copy on `milestone/1-sdi`; handout and log files exist for each milestone | Implement Milestone 1 environment and pipeline |
| 21 Nov 2026 | Teammate implementation integrated and reviewed | Fast-forwarded to `94864b8`; inspected code and generated files; findings in `docs/m1_integration_review.md` | Correct generator/loader, build typed staging and SDI mart, reproduce runtime |
| 21 Nov 2026 | Excel foundation and scope reviewed | Read all seven design sheets and schema image; compared channel, GTIN, occupancy, delivery and transaction fields with sources | Apply design corrections; implement DWH through SQL; defer business BI to Phase 1 Milestone 2 |

## Next actions

Apply the design decisions in `docs/m1_excel_foundation_review.md`; correct the generator and loader; implement typed staging, dimensions, facts, and the three corrected SQL queries. Capture data engineering monitoring and reconciliation evidence for the current report and demo. Update this handout and `log.md` at each checkpoint. Business BI is tracked separately in `milestones/phase1-m2-bi/`.
