# Pharma Cold Chain Data Warehouse and BI Project Guide

This guide turns the supplied project specification and seven source datasets into an implementation sequence. Build one automated pipeline and extend it across three data marts. Keep the original source files immutable; generated records should enter as separate batches so historical data remains available.

## 1. Understand the scope and checkpoints

| Checkpoint | Scope to demonstrate |
|---|---|
| 11 Nov 2026 | Phase 1 Milestone 1 SDI DWH through ingestion, staging, dimensional modeling, queries, and DE monitoring |
| 25 Nov 2026 | Phase 1 Milestone 2 SDI business BI dashboard and at least two visible refreshes |
| 5 Dec 2026 | Phase 2 inventory, expiry, and replenishment mart with two refreshes |
| 14 Dec 2026 | Phase 3 traceability and cold chain mart with two refreshes |
| Bonus | Enterprise fact constellation and unified inventory and pipeline dashboards |

The specification calls this a three-phase project and separately lists a Phase 4 bonus. It also gives different bonus percentages in different places. Treat the constellation as the bonus and confirm grading details with the instructor. The three phase-specific Excel submissions are listed in the marking rubric, but their required contents are not defined; use the original `DWH_Template_Filled_KHR.xlsx` as the user-selected baseline for the current submission; defer the proposals in `docs/m1_excel_foundation_review.md` and revisit them if implementation checks reveal a problem; include source-to-mart reconciliation as implementation evidence.

Phase 1 Milestone 1 does not require the business BI dashboard. Its data engineering dashboards remain in scope. See `docs/milestone_scope.md` to distinguish Phase 1 Milestone 2 from the existing Phase 2 inventory branch.

## 2. Inventory and profile the sources

| File | Rows | Grain and key | Main use |
|---|---:|---|---|
| `01_master_data.csv` | 63 | Medicine SKU; `MedicineID` | Conformed medicine dimension, storage rules |
| `02_manufacturing_data.csv` | 561 | Production batch; `ManufacturingOrderID` or `ProductionBatchID` | Production and expiry lineage |
| `03_manufacturer_delivery_data.csv` | 999 | Shipment line; (`ShipmentID`, `ShipmentLineNumber`) | Delivery, carrier, OTIF |
| `04_warehouse_data.csv` | 112,184 | Lot-day snapshot; `InventorySnapshotID` | Inventory, expiry, FEFO |
| `05_pharmacy_sales_data.csv` | 500,000 | Transaction; `SalesTransactionID` | Channel sales and demand |
| `06_hospital_demand_data.csv` | 27,216 | Hospital-medicine-month; `HospitalDemandRecordID` | Forecast versus actual, unmet demand |
| `07_iot_streaming_data.csv` | 293,425 | Device event; `SensorReadingID` | Temperature and humidity monitoring |

The consolidated workbook contains the same seven domains on separate sheets, including trailing spaces in two sheet names. Prefer CSV for the repeatable bulk load, but support the workbook as an input if your evaluator expects Excel ingestion. Keep GTIN/GLN/SSCC fields as text: identifiers can have leading zeros, and the master CSV displays `GTIN14` in scientific notation. Do not silently equate that representation to a precise 14-digit ID; use `MedicineID` for joins until the master identifier is repaired and validated.

Create a profiling notebook or script that records row counts, data types, null keys, duplicate keys, dates, numeric ranges, and referential-integrity failures. Source sales, warehouse snapshots, and IoT events cover 2023–2025; manufacturing and shipment dates can extend into January 2026. Preserve this distinction in date-coverage checks.

## 3. Set up the repository and local stack

Use GitHub for code, SQL, DAGs, configuration examples, dashboard exports, the report, phase workbooks, and a demo link. Keep raw source files outside Git if repository size or course rules make them impractical; document where they come from and provide a small sample. A useful layout is `src/ingestion`, `src/generator`, `dags`, `sql/staging`, `sql/marts`, `tests`, `dashboards`, `docs`, and `reports`.

Use Docker Compose for PostgreSQL, Airflow, and one BI tool. PostgreSQL can hold both ODS/staging and dimensional marts in separate schemas (`raw`, `staging`, `mart`, `ops`). This keeps BI connectivity and automated refresh simple. DuckDB is optional for local OLAP experiments; it is not required by the specification. Put connection strings and credentials in environment variables or Airflow Connections.

## 4. Define ingestion and observability before building a mart

1. Create a file watcher that detects a completed CSV/XLSX drop. Wait for file size to stabilize before loading.
2. Have the watcher call an ingestion API with file path, source domain, checksum, and batch ID. The API registers the batch and starts or signals an Airflow DAG. Keep the watcher thin; Airflow owns the processing sequence.
3. In Airflow, validate the file schema, load rows into PostgreSQL `raw`/`staging`, log rejected rows, run transformations, run quality checks, refresh serving views, and record a successful completion watermark.
4. Make each load idempotent with a source key and batch ID. Replaying a file must not double counts. Use chunked loading or PostgreSQL `COPY` for the large sales and IoT files.
5. Create `ops.batch_run`, `ops.stream_window`, `ops.table_profile`, and `ops.query_run` tables. Record run start/end, input/accepted/rejected rows, error message, source watermark, and mart refresh timestamp.

For the ingestion dashboard, show batch duration, rows accepted per source, success rate, stream events per second, event-to-commit latency, and malformed/dropped events. For storage, use PostgreSQL `pg_total_relation_size` per table or schema rather than the size of one PostgreSQL file. For query monitoring, log execution time, query count, and errors around selected dashboard queries. A small Grafana or Superset operations dashboard is sufficient if Power BI refresh automation is difficult.

## 5. Implement a controlled data generator

Write a generator for all seven domains that outputs **new files per run**, for example `generated/run_001/05_pharmacy_sales_data.csv`. Keep IDs unique, dates forward-moving, foreign keys valid, and quantity balances plausible. Generate related records in dependency order: medicine only if adding a new SKU, manufacturing batch, shipment line, warehouse snapshot/lot, pharmacy sale, hospital demand month, and IoT event. Most runs can reuse the 63 medicines rather than invent new products.

Plan two small, distinct demo batches per mart. For example, generate 1–2 new hospital demand months and a few hundred sales for Phase 1; several new inventory snapshot dates and related movements for Phase 2; and a few thousand timestamped sensor readings for Phase 3. Choose final batch sizes after timing a trial load. Include at least one deliberately traceable business event in each run, such as a demand spike, near-expiry lot, or temperature excursion. Never overwrite or reload the base files as if they were new. Keep a generation manifest with row counts, date ranges, and seeded scenario descriptions. Submit the required 1–2 page PDF explaining generator logic and statistics.

## 6. Build shared dimensions and quality rules

Create `dim_medicine`, `dim_date`, `dim_warehouse`, `dim_hospital`, `dim_pharmacy`, `dim_batch`, and, when needed, `dim_carrier`, `dim_device`, and `dim_storage_zone`. Use surrogate keys in facts while retaining source business keys. Give `dim_medicine` a practical Type 2 slowly changing history for price/storage-rule changes; stamp each fact with the dimension version valid on its event date. Use role-playing dates where a fact has sale, dispatch, delivery, expiry, and snapshot dates. A small junk dimension may group low-cardinality flags such as sale status and return flag; add it only if it simplifies the model.

Run automated assertions for unique source keys, non-null `MedicineID`, valid dates, positive quantities/prices where applicable, valid foreign keys, and reasoned inventory balances. Separate rejected rows into a quarantine table. Validate calculations against source totals and do not let failing critical checks advance the mart watermark.

## 7. Phase 1: Sales and Demand Intelligence

**Inputs:** master, pharmacy sales, hospital demand. Build `fact_sale` at transaction grain and `fact_hospital_demand` at hospital-medicine-month grain. Join each to conformed `dim_medicine` and date; do not join the two facts row by row. Aggregate each to a common month, medicine, and hospital or channel grain before comparing.

**Useful measures:** net revenue = sum `NetSalesAmountUSD`; gross margin % = sum `GrossMarginUSD` / sum `NetSalesAmountUSD`; forecast/actual consumption ratio = sum `ConsumedQuantityPacks` / sum `ForecastDemandPacks`; unfulfilled demand = sum `UnfulfilledDemandPacks`; units sold = sum `QuantitySoldPacks` adjusted for returns according to a documented policy. `SalesChannel` has Physical Pharmacy and Ecommerce values; hospital activity appears through `PharmacyType = Hospital Pharmacy` and `HospitalID`, so define a mutually exclusive reporting channel rule rather than assuming a literal Hospital value exists in `SalesChannel`.

**Dashboard:** monthly revenue and margin by reporting channel, hospital forecast versus consumption, unfulfilled demand by hospital and therapeutic class, and top/slow medicines by units. Add date, medicine, class, and region filters. Create indexed or materialized monthly aggregates for repeated dashboard queries. For the 11 Nov checkpoint, prioritize a working load, two facts, quality checks, and saved SQL queries. For 25 Nov, connect BI and show baseline, refresh 1, and refresh 2 with run IDs and changed KPI values.

## 8. Phase 2: Inventory, Expiry, and Replenishment

**Inputs:** manufacturing, shipment lines, warehouse snapshots, medicine dimension. Build `fact_inventory_snapshot` at warehouse-lot-date grain and `fact_shipment_line` at shipment-line grain. `WarehouseLotID` repeats across dates; it is not a fact key. Join warehouse inbound lineage to a shipment line on both shipment ID and line number, then to production batch. Never sum `ClosingQuantityPacks` over multiple snapshot dates as if it were movement. Use the latest snapshot per lot for current stock, or a single selected date for historical stock.

**Measures:** stockout lot count, available packs, days to expiry, 30/60/90-day at-risk quantity and value, and FEFO compliance among eligible picks. Define at-risk value as eligible unsold packs times documented unit cost, and exclude or separately show quarantine. Calculate average daily demand from recent sales by medicine and source warehouse; days of cover = available packs / average daily demand. A reorder point can use expected demand during manufacturing plus delivery lead time, review cycle, and a safety-stock buffer. Document how zero demand and missing lead times are handled.

**Dashboard:** latest-stock view by warehouse and medicine, stockout/overstock indicators, expiry risk, FEFO score, and suggested replenishment quantity. Demonstrate two new snapshot dates and show that current values change while prior dates remain queryable.

## 9. Phase 3: Traceability and Cold Chain

**Inputs:** shipments, warehouse snapshots, IoT readings, medicine rules. Build `fact_iot_reading` at sensor-reading grain and optionally `fact_thermal_exposure_hour` at asset-hour grain. Build conformed device and asset dimensions. Model warehouse-zone events and shipment events as distinct asset types. A warehouse-zone reading does not directly identify a medicine; only attribute it to stocked medicines through an explicit warehouse/zone/time interval mapping. A shipment reading can be related to shipment lines, but aggregate by shipment before counting excursions to avoid multiplying one sensor event across lines.

**Measures:** temperature/humidity breaches, valid-reading rate, late-arrival rate, event-to-ingestion latency, excursion duration by asset, shipment-level OTIF, and freight cost per received pack. Preserve both event time and ingestion time. Use medicine-specific storage thresholds where the asset-to-product mapping is valid; otherwise report the sensor's recorded threshold and label the scope.

**Dashboard:** temperature timeline, excursion heatmap by warehouse zone/carrier, late or suspect readings, batch-to-shipment-to-lot-to-sale trace, and OTIF. Run Airflow micro-batches every 1–5 minutes for a streaming simulation; describe this as micro-batch ingestion rather than a continuous streaming engine. Demonstrate two refresh windows.

## 10. Bonus: Enterprise inventory decision view

Unify the marts through conformed medicine, date, warehouse, batch, and shipment dimensions. Keep facts at their own grains and combine **aggregated measures**, not raw fact-to-fact joins. Build a decision table at medicine-warehouse-day grain with latest available stock, 30-day demand rate, days of cover, incoming shipment quantity/ETA, near-expiry quantity, and cold-chain risk. Rank replenishment actions using stockout risk, service demand, expiry exposure, and quarantine/excursion status. Show the reason for each recommendation, not only a score.

Use a master Airflow DAG or explicit dataset dependencies to run generation, ingestion, quality checks, marts, aggregate refresh, and BI refresh in order. Add retries, alerting, and an SLA. The unified operations view should display the latest source batch, accepted/rejected rows, mart freshness, query time, and dashboard refresh time.

## 11. Test and prepare the live demo

1. Run the base load and reconcile row counts, distinct keys, fact totals, and date coverage with the source files.
2. Replay one source file and prove idempotency: counts and totals should remain unchanged.
3. Insert a malformed row and prove it is quarantined with a logged reason while valid rows proceed.
4. Trigger generator run 1; capture Airflow success, ODS/mart counts, and changed dashboard KPIs.
5. Trigger generator run 2 with different dates and events; capture the next KPI change and prove historical periods are retained.
6. Trace a selected medicine and batch from manufacturing through shipment and warehouse lot to sale; show related IoT evidence where the asset mapping is valid.
7. Save screenshots or a short recording of each checkpoint, along with query plans/timings for at least one optimized query.

## 12. Submit and explain

Deliver the GitHub repository, modular Airflow DAGs, ingestion API and watcher, generator, database DDL and transforms, quality checks, operations and business dashboards, three phase Excel files, the 1–2 page generation PDF, project report, presentation, and demo link. In the report, list assumptions and KPI definitions, describe what each dashboard shows, explain the inventory decisions, and include limitations such as simulated IoT data and warehouse-zone-to-medicine attribution. Keep a runbook with setup, seed load, two-refresh demo commands, and expected results so the evaluator can reproduce the pipeline.
