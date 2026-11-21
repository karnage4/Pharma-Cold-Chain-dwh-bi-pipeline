# Milestone 1 Integration Review

Reviewed 21 November 2026 against teammate commit `94864b8` on `milestone/1-sdi`. Local branch was fast-forwarded from `4d1b569`; teammate changes are retained.

## Work delivered

The commit contains Docker Compose, a FastAPI registration API, PostgreSQL operational table setup, a file watcher, chunked raw loading, a seven-domain generator, a four-task Airflow DAG, and 14 generated CSVs. The teammate log reports baseline loading, two successful DAG runs, and a Grafana dashboard. These runtime results were not independently reproduced during this review: the local Docker daemon is unavailable, and no Grafana dashboard JSON or provisioning files are committed.

## Findings and implementation order

| Priority | Finding and evidence | Required next change |
|---|---|---|
| 1 | `src/generator.py` rewrites one ID column per file without remapping dependent keys. New master MedicineIDs do not flow into dependent records; manufacturing order IDs and shipment IDs diverge from retained downstream references. Both committed samples retain historical dates. | Generate coherent related records and explicit new periods; reuse existing medicines for ordinary transactions, or propagate new SKU mappings. Add seed, manifest, and two distinct run labels. |
| 1 | Each generated hospital file has 500 records and four repeated hospital-medicine-month tuples internally; the historical tuples also overlap the baseline. | Enforce one record per hospital-medicine-month for appended new months; define correction/upsert semantics for revisions. |
| 1 | `src/raw_loader.py` catches batch exceptions and prints them without raising an overall task error. Chunk writes commit separately and files are deleted after load. | Make a batch load atomic or safely resumable, propagate failures to Airflow, and retain or archive registered input for repeatability. |
| 2 | `raw_loader.py` reads Excel's first sheet regardless of registered `sheet_name`; the consolidated source workbook spans seven domains and its filename is not resolved by the watcher. | Implement explicit per-sheet registration and loading if Excel is the official input, confirmed after the project owner's workbook review. |
| 2 | The DAG only initializes, generates, registers, and loads raw data. No committed staging SQL, dimensional facts, quality gates, or query layer exists. | Add typed SDI staging, validations/reject logging, dimensions, sales and hospital-month facts, and analytical queries. Automate the historical baseline load as a separate mode. |
| 2 | API registration deduplicates source/checksum, but does not verify actual file checksum/size; a select-then-insert can race. | Verify file metadata and use an atomic conflict-safe registration. Treat registration deduplication separately from source-row deduplication. |
| 3 | Grafana is declared in Compose, but its dashboard/export and datasource provisioning are absent. `.env.example` uses port 5432 while Compose publishes host port 5433. | Commit dashboard definitions, document startup and connections, and align host/container settings. |

## Next checkpoint

First correct generator and loader behavior, then implement the SDI staging and mart. The original `DWH_Template_Filled_KHR.xlsx` is the user-selected design baseline. The proposals in `docs/m1_excel_foundation_review.md` are deferred; revisit them if source-to-mart or query checks reveal a concrete problem. The next demonstrated result should show historical seed data plus two coherent generated periods, source-to-mart reconciliation, and task failure on invalid data. Capture data engineering dashboard evidence and preserve warehouse history for the report and five-minute video. Business dashboard refresh belongs to Phase 1 Milestone 2, as clarified in `docs/milestone_scope.md`.

## Review evidence

Read all seven new Python modules and Compose configuration. Inspected row counts, date ranges, and natural hospital keys across the 14 committed generated files using Python CSV readers. No services were started and no database rows were changed. The source technical dictionary already in `docs/` describes original sources; add a generated-data manifest and dictionary supplement when generation rules are corrected.
