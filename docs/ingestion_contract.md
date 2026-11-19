# Milestone 1 Ingestion Contract

This contract defines how a source file becomes a repeatable Airflow load. It can be implemented against the CSVs now and adjusted after review of the project owner's Excel foundation.

## File arrival and registration

1. A Python watcher observes an `incoming/` directory and waits until a file's size and modification time stop changing. The watcher never loads database rows itself.
2. The watcher calculates SHA-256 and calls `POST /ingestion/batches` with `source_name`, `file_path`, `sha256`, `size_bytes`, `detected_at_utc`, and optional `sheet_name`.
3. The API validates the source against the seven approved domains, assigns a `batch_id`, and records `registered` status in PostgreSQL `ops.batch_run`.
4. The same source name and checksum must return the existing `batch_id`; it must not create a second load. A changed file has a new checksum and batch ID.
5. Airflow receives the `batch_id` through a trigger or a scheduled registry poll. The DAG owns validation, staging, mart refresh, and completion status.

## Batch states and API response

Allowed states: `registered`, `validating`, `loading`, `loaded`, `transforming`, `quality_failed`, `completed`, `failed`. Record timestamps for each transition and a concise error or rejection reason. The API response includes `batch_id`, `status`, `source_name`, and whether the request was a duplicate registration. The API must reject paths outside the configured incoming root and must not accept arbitrary SQL or table names from a request.

## Staging and quality

- Preserve source values in `raw` tables, adding `batch_id`, `source_file`, and `loaded_at_utc`. Typed `staging` tables perform explicit conversions and record rejected rows separately with row number and reason.
- Use the source business key for an idempotent upsert or deduplication rule. Keep original rows immutable and retain all successful batch metadata for audit.
- Check required columns, blank and duplicate source keys, parseable dates, and domain relationships before marking the batch complete. Critical errors block mart refresh.
- Process the large 500,000-row sales file and 293,425-row IoT file in chunks or with PostgreSQL `COPY`. Avoid reading the entire consolidated workbook repeatedly for routine refreshes.
- Keep UTC event and ingestion timestamps distinct. A late IoT event is loaded once by `SensorReadingID` and can update an affected historical aggregate window.

## Metrics recorded per run

`ops.batch_run` should contain start/end UTC time, file size, input/accepted/rejected row counts, status, error, source watermark, and mart refresh time. A separate stream-window record can hold events, window start/end, latency distribution, and malformed count. Query timing should be logged around selected dashboard SQL. These tables feed the data engineering dashboard and the Milestone 1 report.

## Two-refresh demonstration

Load the historical source once, then ingest generated `run_001` and `run_002` as separate registered batches. Show their IDs, time ranges, accepted counts, changed SDI measures, and retained historical totals. Re-registering either generated file must leave row counts unchanged.
