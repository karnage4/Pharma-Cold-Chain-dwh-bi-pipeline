# Milestone Worklist

Updated 21 November 2026. Current work is Phase 1 Milestone 1 SDI DWH through the query layer. Business BI belongs to Phase 1 Milestone 2. Data engineering dashboards are required now. See `docs/milestone_scope.md` and `milestones/m1/handout.md`.

## Current implementation order

| Priority | Task | Current position and next action |
|---|---|---|
| 1 | Original Excel baseline selected | Use `DWH_Template_Filled_KHR.xlsx` as supplied; revisit design findings when implementation checks identify a problem |
| 2 | Correct generator and raw loading | Teammate implementation pulled; fix relationships, periods, natural-key duplication, atomic/retry behavior, and task failure propagation |
| 3 | Implement typed SDI staging and quality checks | Map original sources to validated types; reject bad rows with evidence |
| 4 | Build SDI dimensions and two facts | Follow the original workbook; verify row counts, source grain, keys, and historical behavior during implementation |
| 5 | Implement analytical SQL and query monitoring | Implement the original workbook's three query objectives and check results against source totals; capture performance and query count/errors |
| 6 | Capture data engineering dashboard definitions and evidence | Grafana reported by teammate; commit exports and show ingestion, storage, and query metrics; implement/document streaming simulation metrics required by general plan |
| 7 | Complete report, Excel submission, and five-minute demo | Preserve source-to-mart reconciliation and generated batch statistics; use required artifact labels |

The source technical profile and dictionary are complete. Docker, registration API, watcher, raw loader, generator, and Airflow DAG exist in teammate commit `94864b8`; the integration review identifies remaining fixes. The Excel foundation is a design workbook with no operational fact rows or formulas. The original workbook remains unchanged and is the active design baseline by user decision. The revised copy and earlier review are retained for reference, with proposed design changes deferred. Successful Excel opening and absence of cell errors do not by themselves verify database keys or query results; those checks belong to implementation.

## Later Phase 1 Milestone 2

Build the SDI business dashboard, automate refresh after the warehouse succeeds, and demonstrate two visible updates while retaining history. Track this in `milestones/phase1-m2-bi/`. The existing `milestone/2-inventory` branch represents Phase 2, not this BI checkpoint.

## Milestone 1 submission checklist

- [ ] GitHub profile link in a text file; group and member information visible on the GitHub page.
- [ ] `Milestone.1.SDI.DWH.Report.pdf`, at most five pages, covering Airflow design, implementation problems and solutions, data engineering dashboards, DWH problem-solving approach, and oversampling strategy.
- [ ] Final `Milestone.1.SDI.DWH.Excel.xlsx` submission: use the original `DWH_Template_Filled_KHR.xlsx` as the baseline; package a labeled copy after implementation checks.
- [ ] `Milestone.1.SDI.DWH.Video` submission, at most five minutes, explaining the work.
- [ ] All code, including Airflow, committed to GitHub.
- [ ] Oversampled data folder plus data dictionary committed or linked as allowed by the course and repository size.
- [ ] SDI DWH implemented, checked, and demonstrated.

The main project specification separately asks for a 1–2 page PDF on data-generation methodology and statistics. Prepare that as a distinct artifact unless the instructor confirms it may be included within the five-page milestone report. The supplied milestone instructions do not state a date; the earlier project plan lists 25 November 2026 for completion of Phase 1 BI and refreshes.

## Handout convention

Use `milestones/m1/handout.md` and `milestones/m1/log.md` for this milestone. Milestones 2 and 3 already have matching handout and log files. Create `milestones/bonus/` when bonus work begins. Update a handout whenever a checkpoint is reached: what is done, how it was verified, remaining work, decisions, and exact evidence links. Keep unchecked items unchecked until verified.
