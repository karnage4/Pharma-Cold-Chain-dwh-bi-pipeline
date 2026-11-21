# Pharma Cold Chain Data Warehouse and BI

Course project for an automated pharmaceutical supply chain data warehouse and BI pipeline. The implementation has three phases: Sales and Demand Intelligence, Inventory and Replenishment, and Traceability and Cold Chain, followed by an optional enterprise fact constellation. Within Phase 1, Milestone 1 ends at the query layer; Milestone 2 adds business BI and refreshes. See [the scope clarification](docs/milestone_scope.md) for the existing branch naming.

## Current status

The seven source CSVs have a technical profile and dictionary. Teammate commit `94864b8` adds Docker Compose, the registration API, watcher, raw loader, generator, Airflow DAG, and generated files. The [integration review](docs/m1_integration_review.md) identifies generator and load-retry fixes required before dimensional loading. Typed staging, SDI marts, and analytical queries remain open. A Grafana dashboard is reported in the work log; its export and runtime reproduction are pending. The user-selected implementation baseline is the original [DWH_Template_Filled_KHR.xlsx](DWH_Template_Filled_KHR.xlsx). Follow its table structure, mappings, and query intent. The revised copy remains an alternative for reference; its additional design changes are deferred. SQL implementation and source-to-mart validation remain open. Current Milestone 1 includes data engineering dashboards; the SDI business dashboard is deferred to Phase 1 Milestone 2.

See [the worklist](MILESTONE_WORKLIST.md) and [Milestone 1 handout](milestones/m1/handout.md) for the next tasks and verified checkpoints.

## Repository layout

| Path | Purpose |
|---|---|
| `src/` | Python ingestion, profiling, generation, and transformation code |
| `docs/` | Source dictionary, profile, contracts, architecture, and runbooks |
| `milestones/m1/` | Milestone 1 handout and dated work log; matching folders exist for Milestones 2 and 3 |
| `dags/` | Airflow DAGs when implemented |
| `sql/` | PostgreSQL DDL and dimensional transformations when implemented |
| `tests/` | Data quality and pipeline tests when implemented |
| `oversampled/` | Versioned generated batches and manifest for submission |
| `reports/` | Milestone reports and presentations |
| `dashboards/` | BI and operations dashboard definitions or exports |

The supplied `Pharma.Supply.Chain.Dataset/` directory is excluded from Git because it contains a large workbook and CSVs. The code expects it locally at the repository root. Do not commit credentials or runtime database files. Keep generated submission batches small enough for normal Git; use Git LFS or an approved external link if a required artifact exceeds GitHub's file limits.

## Reproduce the source profile

From the repository root, with Python 3 installed:

```powershell
python src/profile_sources.py
```

This writes `docs/source_profile.json` and `docs/source_data_dictionary.md`. It scans all supplied CSV rows and checks key uniqueness, blank values, and date coverage.

## Milestone 1 submission

The instructions require one GitHub profile link per group, with group member information visible on the GitHub page. Add the member names and identifiers below before publishing the submission link.

| Group member | Student identifier | Role |
|---|---|---|
| To be filled by group | To be filled by group | To be filled by group |

Required artifacts are the five-page maximum `Milestone.1.SDI.DWH.Report.pdf`, the Milestone 1 Excel file, a video of at most five minutes, all code, and an oversampled data folder with dictionary. The precise evidence checklist lives in the [handout](milestones/m1/handout.md).

## GitHub and branch workflow

The repository is at https://github.com/karnage4/Pharma-Cold-Chain-dwh-bi-pipeline. `main` is the reviewed integration branch. Active work belongs on a milestone branch, beginning with `milestone/1-sdi`. See [the branch workflow](docs/branch_workflow.md) for names and merge steps.

Each milestone has a `handout.md` for its current checkpoint and a `log.md` for dated progress. Update both while work proceeds. The GitHub profile link required by the instructor is in `github-profile-link.txt`. Replace the group-member placeholders above before submission.
