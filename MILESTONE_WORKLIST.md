# Milestone Worklist

Updated 19 November 2026. This list is for work that can move forward while the Milestone 1 Excel foundation is being prepared. The Milestone 1 handout is at `milestones/m1/handout.md`. At each later milestone or checkpoint, update that milestone's `handout.md` with scope, decisions, evidence, status, and next actions, and record dated work in its `log.md`.

## Work we can do now without the Excel file

| Priority | Task | Concrete output | Completion check |
|---|---|---|---|
| 1 | Set repository structure and reproducible local environment | `dags/`, `src/`, `sql/`, `tests/`, `docs/`, Compose configuration, `.env.example` | Airflow and PostgreSQL start from documented commands |
| 2 | Profile the seven source files and publish the data dictionary | Source field, type, grain, key, nullability, meanings, row counts, date coverage, and known caveats | Counts and keys reconcile to supplied CSV files |
| 3 | Define ingestion contract | File watcher, ingestion API request/response, batch registry, checksums, reject log | Replaying a registered file is idempotent |
| 4 | Build PostgreSQL raw/staging tables and bulk loaders | DDL and chunked/COPY loaders for CSV and workbook sheets | Base files load with accepted/rejected counts |
| 5 | Build modular Airflow DAG skeleton | Discover/register, validate, stage, quality check, mart refresh, metrics tasks | Tasks have clear dependencies, retries, and run IDs |
| 6 | Define oversampling rules and build the generator | Separate generated batches, manifest, deterministic seed, unique keys, valid relationships | Two distinguishable runs append new records and preserve history |
| 7 | Define operations metrics and dashboard queries | Batch duration, rows, success rate, storage, stream throughput/latency, query timing/errors | Each metric is derived from logged runs rather than manually entered values |
| 8 | Prepare report and demo evidence as work proceeds | Architecture diagram, issue log, screenshots, before/after KPI table | Material is ready for the five-page report and five-minute video |

Task 2 is complete as a technical profile and dictionary (`src/profile_sources.py`, `docs/source_profile.json`, `docs/source_data_dictionary.md`); business definitions still require review. Task 3 has a written contract (`docs/ingestion_contract.md`), while the watcher and API remain to be implemented. Next, build task 1's reproducible environment and task 3's implementation, then tasks 4–7. The data generator should cover all seven supplied source domains because the project specification requires it, even though the Phase 1 mart primarily uses master, sales, and hospital demand data.

## Work that needs the Excel foundation or its design decisions

- Check the workbook's sheet names, field types, formulas, relationships, and row totals against the CSV sources and the dataset guide. Do not replace or edit the user's workbook during this review without a specific request.
- Confirm which workbook sheets are the official ingestion source and how newly generated rows will be appended or represented.
- Finalize `dim_medicine`, `dim_date`, `dim_hospital`, `dim_pharmacy`, `fact_sale`, and `fact_hospital_demand` mappings against the workbook.
- Finalize channel and return handling, hospital demand measures, and the analytical queries used by the SDI dashboard.
- Reconcile staging and mart totals to the workbook and CSV sources, then capture baseline and two refresh runs.

## Milestone 1 submission checklist

- [ ] GitHub profile link in a text file; group and member information visible on the GitHub page.
- [ ] `Milestone.1.SDI.DWH.Report.pdf`, at most five pages, covering Airflow design, implementation problems and solutions, data engineering dashboards, DWH problem-solving approach, and oversampling strategy.
- [ ] `Milestone.1.SDI.DWH.Excel` submission, with the actual Excel extension and instructor-required contents.
- [ ] `Milestone.1.SDI.DWH.Video` submission, at most five minutes, explaining the work.
- [ ] All code, including Airflow, committed to GitHub.
- [ ] Oversampled data folder plus data dictionary committed or linked as allowed by the course and repository size.
- [ ] SDI DWH implemented, checked, and demonstrated.

The main project specification separately asks for a 1–2 page PDF on data-generation methodology and statistics. Prepare that as a distinct artifact unless the instructor confirms it may be included within the five-page milestone report. The supplied milestone instructions do not state a date; the earlier project plan lists 25 November 2026 for completion of Phase 1 BI and refreshes.

## Handout convention

Use `milestones/m1/handout.md` and `milestones/m1/log.md` for this milestone. Milestones 2 and 3 already have matching handout and log files. Create `milestones/bonus/` when bonus work begins. Update a handout whenever a checkpoint is reached: what is done, how it was verified, remaining work, decisions, and exact evidence links. Keep unchecked items unchecked until verified.
