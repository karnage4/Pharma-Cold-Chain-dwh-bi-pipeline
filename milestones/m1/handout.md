# Phase 1 — Milestone 1 Handout: SDI Data Warehouse & DE Observability

- **Status:** **100% COMPLETE, VERIFIED & MERGED TO `main`** (`6986e15`)
- **Branch:** `milestone/1-sdi` → `main`
- **Last Updated:** 5 December 2026 | **Master Log:** [`../../LOGS.md`](../../LOGS.md)

---

## Scope & Domains
Build the automated **Sales & Demand Intelligence (SDI)** Data Warehouse up to the Analytical Query & Optimization layer plus all 4 Data Engineering observability dashboards, ingesting all 7 domains into PostgreSQL `raw.*` (Enterprise ODS) and promoting strictly `01_master_data`, `05_pharmacy_sales_data`, and `06_hospital_demand_data` into DuckDB `warehouse/sdi.duckdb`.

## Final Deliverable Checklist (`m1-instructions.txt`)
- [x] **GitHub Profile & Group Info:** [`github-profile-link.txt`](../../github-profile-link.txt) + [`README.md`](../../README.md) (`Karam Hussain 27857`, `Muhammad Ramz 28423`, `Syed Hamza Ahsan 28903`).
- [x] **5-Page Project Report PDF:** [`Milestone.1.SDI.DWH.Report.pdf`](../../Milestone.1.SDI.DWH.Report.pdf) *(also in `reports/`)*.
- [x] **1–2 Page Oversampling Report PDF:** [`reports/Data_Oversampling_Methodology_Report.pdf`](../../reports/Data_Oversampling_Methodology_Report.pdf).
- [x] **Finalized DWH Design Workbook:** [`Milestone.1.SDI.DWH.Excel.xlsx`](../../Milestone.1.SDI.DWH.Excel.xlsx).
- [x] **Demo Video (≤ 5 mins):** [`Milestone.1.SDI.DWH.Video.txt`](../../Milestone.1.SDI.DWH.Video.txt) (Google Drive link verified).
- [x] **Oversampled Data + Data Dictionary:** [`oversampled/`](../../oversampled/) + [`oversampled/DATA_DICTIONARY.md`](../../oversampled/DATA_DICTIONARY.md).
- [x] **All Pipeline Code & 4 DE Dashboards:** Docker Compose, FastAPI (`:8000`), Airflow (`dags/phase1_sdi_dag.py`), DuckDB Star Schema (`sql/`, `src/`), 20-panel Grafana DE Observability (`dashboards/de_observability_dashboard.json`), architecture diagrams & Airflow/Grafana guides (`docs/`).

## Verified Technical Metrics
- **Automated Test Suites (5/5 PASS):** `audit_oversampling.py` (`0` defects), `test_ingestion_layer.py` (`6/6`), `test_storage_layer.py` (`5/5`), `test_dimensional_model.py` (`5/5`, `$0.00` variance, `0` orphan FKs, true SCD 0/1/2), `test_query_layer.py` (`5/5`, exact raw == optimized parity).
- **Query Optimization Speedups (`src/query_layer.py`):** Q1 **9.4×** (`40.01ms → 4.24ms`), Q2 **1.7×**, Q3 cross-fact **7.0×** (`28.63ms → 4.08ms`), Q4 **1.6×**, Q5 **2.3×** via 4 summary tables, 12 OLAP indexes, and 43 Hive Parquet partitions.
- **Grafana DE Observability (`:3000`):** 100% batch load success, ~2.88K events/sec streaming throughput (`280ms` avg latency), multi-layer storage footprint, and 0% query error rate.
