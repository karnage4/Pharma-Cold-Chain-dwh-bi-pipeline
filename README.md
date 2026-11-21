# Pharma Cold Chain Data Warehouse and BI

Course project for an automated pharmaceutical supply chain data warehouse and BI pipeline. The implementation has three phases: Sales and Demand Intelligence, Inventory and Replenishment, and Traceability and Cold Chain, followed by an optional enterprise fact constellation. Within Phase 1, Milestone 1 ends at the query layer; Milestone 2 adds business BI and refreshes. See [the scope clarification](docs/milestone_scope.md) for the existing branch naming.

## Current status

**Milestone 1 (Phase 1 — Sales & Demand Intelligence Data Mart)** engineering pipeline and Data Engineering observability dashboards are implemented and verified on branch `milestone/1-sdi`:
- **4-container Docker Compose stack**: PostgreSQL 15 (`raw`/`ops` staging & audit), FastAPI Ingestion API (`:8000`), Apache Airflow 2.9.3 (`:8080`), and Grafana 10.4.2 (`:3000`).
- **7-task modular Airflow DAG** (`dags/phase1_sdi_dag.py`): schema init → 7-domain data oversampling (`src/generator.py`, fixing hospital grain via whole-hospital Annex cloning and realistic date/amount synthesis) → file watcher & SHA-256 idempotent API registration (`src/file_watcher.py`, `src/ingestion_api.py`) → chunked Postgres raw load (`src/raw_loader.py`) → IoT streaming ingestion (`src/stream_ingest.py`) → DuckDB star schema & SCD Type 2 transform (`src/transform.py`) → pre-aggregated summary tables, partitioned Parquet & timed query benchmarks (`src/query_layer.py`).
- **Grafana DE Observability Dashboard** (`dashboards/de_observability_dashboard.json`): live monitoring for Batch Ingestion, Streaming Ingestion, Storage & Staging, and Analytical Query Optimization.
- **Excel Baseline**: `DWH_Template_Filled_KHR.xlsx` is tracked as the user-selected baseline (with `outputs/m1-excel-corrected/Milestone.1.SDI.DWH.Excel.xlsx` retained for reference).
- Remaining before final M1 submission: cross-check `src/transform.py` against `DWH_Template_Filled_KHR.xlsx`, finalize PDF reports, fill in group member details below, and record the 5-minute demo video. Business BI is deferred to Phase 1 Milestone 2 (`milestones/phase1-m2-bi/`).

See [the worklist](MILESTONE_WORKLIST.md) and [Milestone 1 handout](milestones/m1/handout.md) for verified checkpoints and remaining submission items.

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
