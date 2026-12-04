# Phase 3 (Milestone 4) Handout: End-to-End Traceability & Cold-Chain IoT Mart + BI

- **Status:** **PLANNED (~20% Foundation Ready — FastAPI `/ingestion/stream` + Grafana Row 2 already built)**
- **Branch:** `milestone/3-traceability` *(branch off `main` after Phase 2 IER merges)*
- **Project Plan Deadline:** 14 December 2026 | **Master Reference:** [`../../PROJECT_REFERENCE.md`](../../PROJECT_REFERENCE.md)

---

## 1. Phase Objective & Input Datasets
**Goal:** Ensure strict regulatory compliance, end-to-end batch cold-chain integrity, thermal excursion alerting, and carrier performance monitoring by building the **Traceability & Cold-Chain IoT Telemetry (TCC)** Data Mart and Power BI Dashboard with **2 live refreshes**.

| Input Dataset | Grain & Primary Key | Baseline Rows | Role |
|---|---|---:|---|
| `07_iot_streaming_data` | 1 Sensor Reading (`SensorReadingID`, temp/humidity/GPS/shock/breach) | 293,425 | Core streaming & historical telemetry fact |
| `03_manufacturer_delivery_data` | 1 Shipment Line (`ShipmentID + LineNo`) | 999 | In-transit carrier OTIF, freight cost & lineage |
| `04_warehouse_data` | 1 Daily Lot Snapshot (`InventorySnapshotID`) | 112,184 | Warehouse storage zone & lot traceability |
| `01_master_data` | 1 SKU (`MedicineID`, min/max allowed temp & humidity limits) | 63 | Conformed `dim_medicine` thermal compliance thresholds |

---

## 2. Planned Architecture & Data Engineering Tasks
- **High-Frequency Micro-Batch Airflow DAG (`dags/phase3_tcc_dag.py`)**: Orchestrates streaming ingestion (`POST /ingestion/stream`), dynamic range validation comparing sensor temperature/humidity against each medicine's `StorageMinTempC` / `StorageMaxTempC` / `MaxHumidityPct`, and hourly thermal exposure rollups.
- **TCC Kimball Star Schema**:
  - **Conformed Dimensions:** `dim_date`, `dim_medicine`, `dim_location`, `dim_warehouse`, `dim_batch_lot`.
  - **New TCC Dimensions:** `dim_device` (IoT sensor IDs, firmware, calibration), `dim_vehicle` (refrigerated trucks/carriers), `dim_warehouse_zone` (cold room 2–8 °C vs. ambient bays), `dim_carrier`.
  - **TCC Fact Tables:** `fact_iot_hourly_thermal_exposure` (hourly min/max/avg temp, humidity, shock events, breach minutes, excursion severity) and `fact_shipment_traceability` (carrier OTIF, freight cost per pack, in-transit excursion flag, end-to-end lot genealogy).
- **Gold BI Serving Layer (`mart_tcc.*` + `ops.tcc_refresh_log`)** → **Power BI Desktop TCC Dashboard**:
  1. **Live Temperature & Humidity Excursion Heatmaps** (Warehouse Zones × Hour & In-Transit Vehicles)
  2. **Carrier On-Time In-Full (OTIF) Delivery Performance & Freight Cost Efficiency**
  3. **Regulatory Batch Genealogy & Excursion Alert Action Table** (`QUARANTINE LOT`, `INSPECT CARRIER`, `COMPLIANT`).

---

## 3. Planned Submission Checklist
- [ ] Load original `07_iot_streaming_data` baseline + configure micro-batch streaming validation gates.
- [ ] Author Phase 3 DWH & BI Excel workbooks (`BI.Dynamics` + Star Schema).
- [ ] Implement `sql/`, `src/tcc_transform.py`, `src/tcc_bi_publisher.py`, `dags/phase3_tcc_dag.py`, and automated verification tests.
- [ ] Build 2-page Power BI Traceability & Cold-Chain Dashboard (`.pbix` + TMDL) verified across 2 live refreshes.
- [ ] Produce ≤ 5-page Report PDF, ≤ 5-min Demo Video, update `README.md` + `LOGS.md`, and merge to `main`.
