# Milestone 1 Work Log

Record each meaningful change with date, branch or commit, result, verification, and next action. The handout summarizes the current checkpoint; this log preserves the sequence of work.

| Date | Work | Result and verification | Next action |
|---|---|---|---|
| 18 Nov 2026 | Reviewed project and milestone instructions | Milestone 1 deliverables listed in `handout.md` | Profile sources and define ingestion |
| 19 Nov 2026 | Profiled seven CSV files | 934,448 rows and 272 fields; zero duplicate source keys; generated dictionary and JSON profile | Build environment and pipeline |
| 19 Nov 2026 | Initialized and published GitHub repository | `main` pushed to `origin/main`; checkpoint commit `dfd3a4a` | Add milestone tracking |
| 19 Nov 2026 | Set up milestone branches and tracking | `main` commit `14168f0` includes handouts/logs; three milestone branches pushed; active branch `milestone/1-sdi` | Build environment, API/watcher, and staging |

### 2026-11-20 — Infrastructure, Ingestion, Oversampling & Monitoring Complete
- Deployed 4-container Docker Compose stack (`postgres:15`, `ingestion-api` FastAPI, `airflow:2.9.3`, `grafana:10.4.2`).
- Implemented SHA-256 idempotent batch registration (`POST /ingestion/batches`) with path-traversal validation and `ops.batch_run` / `ops.batch_state_history` audit logging.
- Loaded baseline Phase 1 datasets (`63` master rows, `500,000` pharmacy sales rows, `27,216` hospital demand rows) into PostgreSQL `raw` schema.
- Executed two end-to-end Airflow DAG runs (`phase1_sdi_pipeline`, `run_001` & `run_002`), generating 14 oversampled batch files in `oversampled/` and ingesting all 17 total batches at a 100% success rate (`520,000` total sales rows / `291.14 MB`)[cite: 9, 10, 12].
- Built Grafana Data Engineering Dashboard monitoring batch ingestion row counts/durations, 100% batch success rate, and PostgreSQL storage footprint.
### 21 November 2026 Teammate integration review

- Fast-forwarded the clean local branch to teammate commit `94864b8`; retained all incoming code and generated files.
- Reviewed Compose, API, watcher, loader, generator, and Airflow DAG. Recorded findings and next implementation order in `docs/m1_integration_review.md`.
- Inspected generated date coverage and natural hospital keys: retained historical periods and four duplicate hospital-medicine-month tuples within each generated hospital file require correction before dimensional loading.
- The local Docker daemon is unavailable. Earlier deployment and Grafana claims above are teammate-reported; dashboard export and reproducible runtime evidence remain to be captured. References such as `[cite: 9, 10, 12]` above do not identify repository evidence.
- Next checkpoint: coherent generator batches, retry-safe loading with failure propagation, typed SDI staging and dimensional mart, then SQL and BI refresh demonstrations.

### 21 November 2026 Excel foundation and milestone scope review

- Reviewed `DWH_Template_Filled_KHR.xlsx` without modifying it: seven design sheets, no formulas, and an embedded two-fact schema image.
- Compared design assumptions against source data: 48 of 60 pharmacies use both channels; all 63 master CSV GTINs are rounded to one string, while the original source workbook retains 63 distinct precise GTINs. Hospital occupancy is constant per hospital in this dataset.
- Recorded required design, mapping, KPI, and query corrections in `docs/m1_excel_foundation_review.md`.
- Rechecked `m1-instructions.txt` and project plan. Current Phase 1 Milestone 1 ends at queries and requires DE monitoring. Business BI and dashboard refreshing belong to Phase 1 Milestone 2. Corrected worklist, handout, guide, README, and branch terminology.
- Added separate handout/log tracking for the later Phase 1 BI checkpoint. Next: agree/apply mapping corrections, generator/loader fixes, typed staging, dimensions/facts, and SQL.

### 21 November 2026 Corrected Excel design copy

- Created `outputs/m1-excel-corrected/Milestone.1.SDI.DWH.Excel.xlsx`; preserved `DWH_Template_Filled_KHR.xlsx` unchanged (original SHA-256 verified).
- Kept seven sheet names and the template's visual conventions. Defined eight dimensions and two facts, including dimChannel, full SCD validity, source/batch lineage, and explicit load-time price and occupancy snapshots.
- Corrected exact source mappings, PostgreSQL expressions, future date coverage, aggregation and natural-key rules, the three dimensional queries, and the embedded schema diagram. Removed unsupported competitor statistics and labeled illustrative business scenarios.
- Saved-file checks: 116 mapping pairs match all specified fields; one schema image; no unexpected Excel formulas or error cells. Rendered and inspected every sheet's changed views and the exported diagram layout.
- Excel design checkpoint is complete; warehouse SQL and runtime verification remain open.

### 21 November 2026 Original workbook selected for implementation

- User selected `DWH_Template_Filled_KHR.xlsx` as the active baseline and deferred the revised design for later consideration if implementation reveals problems.
- Updated README, worklist, guide, integration review, and milestone handouts to reflect the original baseline. Preserved the revised copy and earlier review as reference history.
- Verified the original workbook SHA-256 is unchanged: `6FB66B7855418C6229FA91051726A3BD838A0AE54EADF6C0A3111DF3A1EA375A`.
- Recorded the user's requirement to ask once before every GitHub push. Changes were first prepared locally; the user subsequently approved publishing this checkpoint with "push it".
- Next: generator and raw-loader reliability, then typed staging and the original workbook's dimensional model and query objectives, with source reconciliation as implementation proceeds.
