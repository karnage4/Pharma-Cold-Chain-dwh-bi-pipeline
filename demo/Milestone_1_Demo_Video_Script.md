# Milestone 1 Demo Video Script — Sales & Demand Intelligence (SDI) Data Warehouse

- **Deliverable Name**: `Milestone.1.SDI.DWH.Video`
- **Target Duration**: **4 min 45 sec – 5 min 00 sec** (strictly ≤ 5:00 per `m1-instructions.txt`)
- **Companion Deck**: `demo/Milestone.1.SDI.DWH.Demo.pptx` (10 slides with embedded speaker notes matching each segment below)
- **Scope Boundary**: Demonstrates the automated **Data Engineering & DWH Pipeline + DE Observability (Grafana)** for Phase 1 Milestone 1. Business BI dashboards belong to Phase 1 Milestone 2.

---

## Pre-Recording Setup Checklist (2 Minutes Before Recording)

1. Confirm Docker stack is up (`docker compose ps` — all 4 services: `postgres`, `ingestion-api`, `airflow`, `grafana`).
2. Keep these 4 browser tabs open in order (100% zoom, bookmarks bar hidden):
   - **Tab 1**: `demo/Milestone.1.SDI.DWH.Demo.pptx` (in Slide Show / Presenter View)
   - **Tab 2**: Airflow UI — `http://localhost:8080/dags/phase1_sdi_pipeline/grid` (5/5 green runs visible)
   - **Tab 3**: Grafana UI — `http://localhost:3000` (4-row DE Observability Dashboard loaded)
   - **Tab 4**: Optional terminal / VS Code showing `warehouse/sdi.duckdb` & `dags/phase1_sdi_dag.py`
3. Record at **1920×1080 (1080p)** with clear microphone audio. Follow the exact timestamps below so you finish comfortably under 5:00.

---

## Time-Boxed Sequence & Narration Script

### Segment 1 — Purpose & End-to-End Architecture (`0:00 – 0:45`, 45 sec)
- **Visual**: **Slide 1** (Title, 10s) → **Slide 2** (Architecture Diagram, 35s)
- **Narration**:
  > "Hello everyone. This is our Milestone 1 demo for the **Pharmaceutical Cold Supply Chain — Sales and Demand Intelligence Data Warehouse**.
  >
  > Our goal in Milestone 1 is to automate the complete Data Engineering pipeline—from generating realistic refresh data and ingesting batch and streaming records, through building an optimized star-schema warehouse in DuckDB, all the way to monitoring pipeline health in Grafana. Just to clarify scope upfront: **business BI dashboards belong to Milestone 2**; the Grafana dashboards we show today strictly monitor **Data Engineering observability**.
  >
  > Looking at our end-to-end architecture, we follow an **Enterprise ODS pattern**: all seven pharmaceutical supply-chain domains are generated and landed into PostgreSQL raw tables so our ingestion, streaming, and storage telemetry remain enterprise-complete, while our original source folder stays strictly read-only. From PostgreSQL, our Phase 1 transformation layer filters strictly to the three domains specified in our Excel design sheet—**Master Data, Pharmacy Sales, and Hospital Demand**—to build our analytical warehouse in DuckDB."

---

### Segment 2 — Apache Airflow Orchestration (`0:45 – 1:25`, 40 sec)
- **Visual**: **Slide 3** (20s) → Switch briefly to **Live Airflow UI** (`http://localhost:8080`, 20s)
- **On-Screen Action**: Hover over the 8 task rows on the left of the Grid View and highlight the `0 */6 * * *` schedule and `Total success: 5` (all green).
- **Narration**:
  > "Everything is coordinated automatically by **Apache Airflow** in a single DAG called `phase1_sdi_pipeline`, scheduled every **six hours** (`0 */6 * * *`) with `catchup=False` and automatic retries.
  >
  > Here in the live Airflow UI, you can see our **eight sequential tasks**:
  > 1. `init_postgres_schemas` sets up our `raw`, `staging`, and `ops` schemas.
  > 2. `oversample_batch_data` synthesizes the next refresh period across all seven domains.
  > 3. `watch_and_register_api` detects new files and registers them via FastAPI.
  > 4. `chunk_load_to_postgres` loads each file atomically into PostgreSQL.
  > 5. `stream_iot_events` runs our real-time IoT micro-batch stream.
  > 6. `transform_star_schema` validates and loads the DuckDB star schema.
  > 7. `optimize_and_query` builds summary tables, indexes, Parquet partitions, and runs benchmarks.
  > 8. `collect_storage_metrics` captures live PostgreSQL, DuckDB, and Parquet footprints.
  >
  > As you can see, all **five consecutive runs** are completely green."

---

### Segment 3 — Data Generation, Batch Ingestion & Streaming (`1:25 – 2:20`, 55 sec)
- **Visual**: **Slide 4** (Generation & Batch Ingestion, 30s) → **Slide 5** (IoT Streaming Simulation, 25s)
- **Narration**:
  > "Let's walk through how data enters the platform across Steps 1 to 4.
  >
  > First, our Python generator (`src/generator.py`) creates coherent, defect-free refresh batches across all seven domains for non-overlapping future months—January, February, and March 2026—while keeping the original `Pharma.Supply.Chain.Dataset` folder mounted **read-only**. It synchronizes sales dates, UTC timestamps, delivery dates, expiry margins, financial math, and the exact hospital stock-balance equation (`Opening + Received - Dispensed - Wastage = Closing`).
  >
  > Second, our file watcher inspects `incoming/`, computes **SHA-256 checksums**, and registers each file through our **FastAPI** ingestion service (`POST /ingestion/batches`). The API enforces path-traversal protection (HTTP 403), server-side checksum validation (HTTP 422), and atomic `ON CONFLICT DO NOTHING` deduplication—so replaying a file can never create duplicate rows.
  >
  > Third, our raw loader appends records into PostgreSQL in 25,000-row chunks inside **one atomic transaction per file**, tagging every record with `batch_id` lineage, archiving succeeded files to `data/processed/`, and quarantining failed files to `data/failed/`. Across **31 batches**, we achieved a **100% load success rate** totaling nearly **600,000 raw rows**.
  >
  > Fourth, to simulate real-time telemetry, `stream_ingest.py` streams IoT cold-chain micro-batches through `POST /ingestion/stream`. A `try/except` schema and range guard catches malformed events—like out-of-range temperatures or missing IDs—and routes them to `ops.rejected_rows`, while valid events land in `raw.raw_iot_streaming` at roughly **2,389 events per second** with sub-second latency (**0.29s**)."

---

### Segment 4 — Dimensional Design & Validation (`2:20 – 3:05`, 45 sec)
- **Visual**: **Slide 6** (DuckDB Star Schema & Validation Gates)
- **Narration**:
  > "Next, Step 5 builds our **Sales and Demand Intelligence Warehouse** inside **DuckDB** (`warehouse/sdi.duckdb`), aligned 100% to our Excel template (`DWH_Template_KHR.xlsx`).
  >
  > Here we filter strictly to **Master Data, Pharmacy Sales, and Hospital Demand**. Before any row enters DuckDB, it passes **12 automated validation gates**—checking positive prices and quantities, valid 2023–2026 date bounds, non-null SKU IDs, exact 14-digit `GTIN14` barcode recovery, stockout day limits, and hospital occupancy bounds—all logged to `ops.validation_log` with **zero rejected rows** across valid loads.
  >
  > The warehouse contains **seven dimensions** (`dim_date` with epidemiological seasons, `dim_medicine`, `dim_pharmacy`, `dim_hospital`, `dim_location`, `dim_sales_junk`, and `dim_demand_junk`), **five role-playing views** (such as `dim_sales_date`, `dim_delivery_date`, and `dim_pharmacy_location`), and **two incremental fact tables**: `fact_pharmacy_sales` and `fact_hospital_demand`. Dimension updates enforce true **SCD Type 0** for immutable barcodes, **SCD Type 1** for contact/attribute overwrites, and **SCD Type 2** version history for price and regulatory changes."

---

### Segment 5 — Data Engineering Observability in Grafana (`3:05 – 3:45`, 40 sec)
- **Visual**: **Slide 7** (15s) → Switch to **Live Grafana UI** (`http://localhost:3000`, 25s)
- **On-Screen Action**: Scroll smoothly down all 4 dashboard rows in Grafana: (1) Batch Ingestion, (2) Streaming Ingestion, (3) Storage & Staging, (4) Analytical Query Performance.
- **Narration**:
  > "All PostgreSQL operational logs—`ops.batch_run`, `ops.stream_metrics`, `ops.storage_log`, and `ops.query_log`—feed our **20-panel Grafana Data Engineering Observability dashboard**.
  >
  > Scrolling through the live dashboard:
  > - **Row 1 (Batch Ingestion)** shows our 100% batch success rate, throughput, processing duration, and volume split across all seven domains.
  > - **Row 2 (Streaming Ingestion)** tracks live IoT throughput, end-to-end latency, valid versus dropped event counts, and the rejected-events audit table.
  > - **Row 3 (Storage & Staging)** monitors real disk footprints across PostgreSQL, DuckDB, and Parquet via `os.path.getsize()`, plus our multi-year date coverage span.
  > - **Row 4 (Analytical Queries)** tracks total queries logged, 0% error rate, and raw versus optimized latency."

---

### Segment 6 — Refresh Evidence & Data Integrity (`3:45 – 4:20`, 35 sec)
- **Visual**: **Slide 8** (Refresh Progression Table & Reconciliation Proof)
- **Narration**:
  > "Here is concrete evidence that our automated refreshes work end-to-end without corrupting historical data.
  >
  > Starting from the 2023–2025 baseline of **510,000 pharmacy sales** and **27,216 hospital demand rows**, automated execution of Refresh 1 (January 2026), Refresh 2 (February 2026), and our live scheduled Airflow run (March 2026) cleanly expanded the warehouse to **540,000 sales** and **30,240 hospital rows** spanning **39 consecutive months** (`2023-01` to `2026-03`), totaling **$6.45 million** in Net Sales Value and **$1.51 million** in Gross Margin.
  >
  > Across all five automated verification test suites, PostgreSQL-to-DuckDB financial reconciliation shows **$0.00 variance**, **zero orphan foreign keys** across all 11 fact-dimension joins, and confirmed idempotency on repeated runs."

---

### Segment 7 — Query Optimization & Conclusion (`4:20 – 5:00`, 40 sec)
- **Visual**: **Slide 9** (Query Optimization Benchmarks, 25s) → **Slide 10** (Summary & Milestone 2 Readiness, 15s)
- **Narration**:
  > "Finally, Step 6 accelerates analytical access using **four pre-aggregated summary tables**, **twelve OLAP indexes**, and **43 Hive-partitioned Parquet files** occupying just **11.7 MB** on disk.
  >
  > Benchmarking our five Excel-aligned business queries—with verified row-for-row result equality between raw and optimized variants—we achieved up to a **9.4× speedup** on Regional Net Sales (`40.0 ms` down to `4.2 ms`) and a **7.0× speedup** on our cross-fact Cold-Chain Demand Gap query (`28.6 ms` down to `4.1 ms`), with a **0% query error rate**.
  >
  > To wrap up: our Milestone 1 SDI Data Warehouse is fully automated, audited, observable, and running on a 6-hour Airflow schedule—leaving our star schema, summary tables, and Parquet lake ready for **Milestone 2 Business BI dashboards**. Thank you for watching!"

---

## Timing Summary

| Segment | Slides | Live UI Switch | Duration | Cumulative |
|---|---|---|---|---|
| 1. Purpose & Architecture | Slides 1–2 | — | 0:45 | 0:45 |
| 2. Airflow Orchestration | Slide 3 | Airflow `:8080` | 0:40 | 1:25 |
| 3. Generation, Batch & Streaming | Slides 4–5 | — | 0:55 | 2:20 |
| 4. Dimensional Design & Validation | Slide 6 | — | 0:45 | 3:05 |
| 5. Grafana DE Observability | Slide 7 | Grafana `:3000` | 0:40 | 3:45 |
| 6. Refresh Evidence & Integrity | Slide 8 | — | 0:35 | 4:20 |
| 7. Query Improvements & Conclusion | Slides 9–10 | — | 0:40 | **5:00** |
