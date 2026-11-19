# Pharma Cold Chain Data Warehouse and BI

Course project for an automated pharmaceutical supply chain data warehouse and BI pipeline. The implementation is organized around Sales and Demand Intelligence (Milestone 1), Inventory and Replenishment (Milestone 2), Traceability and Cold Chain (Milestone 3), and an optional enterprise fact constellation.

## Current status

The supplied seven CSVs have been profiled and a technical data dictionary has been generated. The Milestone 1 ingestion contract is documented. The Airflow pipeline, PostgreSQL staging, marts, dashboards, generator, and demo have not yet been implemented. The project owner's Excel foundation is in progress and will be reviewed before SDI mapping is finalized.

See [the worklist](MILESTONE_WORKLIST.md) and [Milestone 1 handout](milestones/m1/handout.md) for the next tasks and verified checkpoints.

## Repository layout

| Path | Purpose |
|---|---|
| `src/` | Python ingestion, profiling, generation, and transformation code |
| `docs/` | Source dictionary, profile, contracts, architecture, and runbooks |
| `milestones/m1/handout.md` | Milestone 1 progress and submission evidence |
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

## Publish to GitHub when ready

After creating an empty GitHub repository under the intended account or organization, add its URL and push the local branch:

```powershell
git remote add origin https://github.com/ACCOUNT/REPOSITORY.git
git push -u origin main
```

Put the profile URL in the text file required by the instructor. Verify that the GitHub page displays the real group members, report, Excel submission, demo link, code, and oversampled folder before submitting.
