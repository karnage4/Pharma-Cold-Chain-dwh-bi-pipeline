# Phase 4 (Bonus — 4%) Handout: Enterprise Fact Constellation & 360° Inventory Intelligence

- **Status:** Implementation artifacts present; submission package updated. Runtime verification was not repeated at this checkpoint.
- **Branch:** `milestone/5-EFC-bonus`
- **Master Reference:** [`../../PROJECT_REFERENCE.md`](../../PROJECT_REFERENCE.md)

---

## 1. Objective
Unify all three specialized Data Marts (**Phase 1 SDI** + **Phase 2 IER** + **Phase 3 Traceability & IoT**) into a single **Enterprise Fact Constellation (Galaxy Schema)** over shared conformed dimensions (`dim_date`, `dim_medicine`, `dim_location`, `dim_warehouse`, `dim_batch_lot`) to deliver end-to-end **360-Degree Pharmaceutical Cold-Chain Inventory Intelligence**.

---

## 2. Planned Technical Scope
1. **Unified Enterprise Fact Constellation (`warehouse/pharma_constellation.duckdb` + `mart_enterprise.*`)**:
   - Cross-mart bus matrix uniting Manufacturing → Shipment → Warehouse Snapshot → IoT Thermal Exposure → Retail Sales → Hospital Demand along a single lot-to-patient lineage (`MedicineID` × `Batch/Lot` × `Location` × `Date`).
   - Multi-fact optimized analytical queries & cross-mart KPIs (e.g., *Excursion-Adjusted Expiry Risk*, *End-to-End Order-to-Patient Cycle Time*, *Root-Cause Stockout Attribution across Plant → Carrier → Warehouse → Pharmacy/Hospital*).
2. **Master Orchestrated Airflow Pipeline (`dags/master_constellation_dag.py`)**:
   - Consolidates SDI, IER, and TCC DAGs with cross-mart dependency sensors (`ExternalTaskSensor` / TaskGroups), SLA alerts, automated retries, and atomic Gold mart publishing.
3. **24/7 Real-Time Multi-Threaded Simulation**:
   - Concurrent producer simulating manufacturing batch releases, carrier shipments, warehouse snapshots, pharmacy sales, hospital demand, and live IoT sensor streams continuously.
4. **Unified Dashboards**:
   - **Enterprise 360° Power BI Dashboard**: Combined Supply × Inventory/Expiry × Cold-Chain Thermal Risk × Commercial/Clinical Demand executive command center.
   - **Unified Grafana DE Observability Dashboard**: Complete real-time pipeline health across all 7 domains, 3 marts, streaming throughput, storage, and query latency.

---

## 3. Planned Checklist
- [ ] Consolidate conformed dimensions & cross-mart facts into Enterprise Fact Constellation.
- [ ] Build master orchestrated Airflow DAG with cross-mart sensors & SLA policies.
- [ ] Implement & verify 24/7 multi-threaded live simulation.
- [ ] Deploy Unified 360° Enterprise Power BI Dashboard + Unified Grafana DE Dashboard.
- [ ] Record final live demonstration & update `PROJECT_REFERENCE.md`, `LOGS.md`, and `README.md`.

## Submission packaging checkpoint - 15 December 2026

- Updated DWH and BI workbooks are at the repository root and in `../../deliverables/m5/`. Worksheet contents are preserved. On 15 December, both filesystem and internal workbook modified dates were set to 13 December 2026, preserving each original time of day in Pakistan time.
- The five-page report is synchronized at the root, in `../../reports/`, and in `../../deliverables/m5/`. Its final checklist now links to the submitted video.
- Video: [Watch on Google Drive](https://drive.google.com/file/d/1ipHrQVEZ5CmppXPtfpMeReTTFNk347ul/view). Link reference verified; playback, duration and sharing permissions were not tested.
- README references include all packaged submissions and the M5 video. Earlier planning sections above are retained as historical scope, rather than a fresh implementation audit.
- Publication authorized by the user; use a normal commit and push without rewriting prior dates.
