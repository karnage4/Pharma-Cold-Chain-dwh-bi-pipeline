# Pharma Cold Supply Chain — Oversampled Data & SDI DWH Data Dictionary

Generated directly from **`Milestone.1.SDI.DWH.Excel.xlsx`** (`Dim.Tables`, `Fact.Table`, `Star.Schema`), `sql/02_duckdb_star_schema.sql`, and the 7 oversampled refresh domains in `oversampled/`.

## Group Members & Ownership
| Group Member | Student ID | Primary Responsibilities |
|---|---|---|
| **Karam Hussain** | `27857` | Kimball SDI Star Schema Design (`Milestone.1.SDI.DWH.Excel.xlsx`), SCD Type 0/1/2 Policy & 7-Domain Data Oversampling (`src/generator.py`, `tests/audit_oversampling.py`) |
| **Muhammad Ramz** | `28423` | DuckDB Star Schema Transformation (`src/transform.py`), 12-Rule Validation Gates, GTIN14 Recovery, Analytical Query Optimization (`src/query_layer.py`, 4 Summary Tables, 12 Indexes, Parquet) |
| **Syed Hamza Ahsan** | `28903` | Apache Airflow 8-Task DAG Orchestration (`dags/phase1_sdi_dag.py`), Docker/FastAPI Ingestion & Streaming Stack, PostgreSQL `ops.*` Telemetry & 20-Panel Grafana DE Observability Dashboards |

## 1. Oversampled Data Folder Overview (`oversampled/`)

The original 7 baseline datasets in `Pharma.Supply.Chain.Dataset/` (`2023-01` to `2025-12`, `934,448` rows) remain mounted **read-only (`:ro`)** and completely unmodified. `src/generator.py` synthesizes coherent, non-overlapping future refresh batches across **all 7 domains** while strictly preserving:
- Synchronized `SalesDate`, `SalesTimestampUTC`, `PharmacyDeliveryDate` (≤ `SalesDate`), `BatchExpiryDate` (≥ 30 days post-sale), and exact `DaysToExpiryAtSale`.
- Exact financial identities (`GrossSales - Discount = NetSales`, `NetSales - COGS = GrossMargin`).
- Exact hospital monthly stock balance (`OpeningStockPacks + ReceivedQuantityPacks - DispensedQuantityPacks - WastageQuantityPacks == ClosingStockPacks`) across all 12 real hospitals (`756` rows/month).
- Zero duplicate natural keys (`SalesTransactionID`, `(HospitalID, MedicineID, DemandMonth)`).

### Enterprise ODS Routing Policy
| # | File Prefix | Domain | Rows / Refresh | Phase 1 SDI DWH? | Destination |
|---:|---|---|---:|---|---|
| 1 | `01_master_data_*` | Product Master | 3 new SKUs | **Yes (Active)** | `raw.raw_master` → `staging.stg_master` → `dim_medicine` |
| 2 | `02_manufacturing_data_*` | Manufacturing Batches | 30 | Parked (Phase 2) | `raw.raw_manufacturing` |
| 3 | `03_manufacturer_delivery_data_*` | Inbound Deliveries | 50 | Parked (Phase 2) | `raw.raw_manufacturer_delivery` |
| 4 | `04_warehouse_data_*` | Warehouse Snapshots | 2,000 | Parked (Phase 2) | `raw.raw_warehouse` |
| 5 | `05_pharmacy_sales_data_*` | Pharmacy POS Sales | 10,000 | **Yes (Active)** | `raw.raw_pharmacy_sales` → `staging.stg_pharmacy_sales` → `fact_pharmacy_sales` |
| 6 | `06_hospital_demand_data_*` | Hospital Demand | 756 | **Yes (Active)** | `raw.raw_hospital_demand` → `staging.stg_hospital_demand` → `fact_hospital_demand` |
| 7 | `07_iot_streaming_data_*` | Cold-Chain IoT Telemetry | 5,000 | Live Stream + Phase 3 | `raw.raw_iot_streaming` + `ops.stream_metrics` |

### Manifest File (`oversampled/generation_log.csv`)
| Column | Type | Description |
|---|---|---|
| `generated_at_utc` | `TIMESTAMP (YYYYMMDDHHMMSS)` | UTC generation timestamp for lineage |
| `run_label` | `VARCHAR` | Batch identifier (`refresh_01`, `refresh_02`, or `sched_<ts>`) |
| `period_start` | `DATE` | First day of the synthesized refresh period |
| `period_end` | `DATE` | Last day of the synthesized refresh period |
| `file_name` | `VARCHAR` | Exact CSV filename written to `oversampled/` and `incoming/` |
| `row_count` | `INTEGER` | Verified row count written to the file |

## 2. SDI Data Warehouse — Dimension Tables (`Milestone.1.SDI.DWH.Excel.xlsx` → `Dim.Tables`)

### SCD Management Policy (Type 0 / Type 1 / Type 2)
| SCD Policy | Warehouse Implementation Rule |
|---|---|
| **Type 0 (Fixed)** | Natural/alternate keys and immutable physical attributes never change after initial load. |
| **Type 1 (Overwrite)** | Descriptive labels, naming corrections, and rolling baseline estimates overwrite existing values in place. |
| **Type 2 (Track History)** | Changes to structural, capacity, or regulatory attributes (PackSize, PrescriptionClass, ColdChainFlag, ShelfLifeMonths, DiseaseCategory, TherapeuticClass, PharmacyType, HospitalType, LicensedBeds, ICUBeds, TraumaLevel) insert a new dimension row with a new surrogate key (IDENTITY(1,1)), preserving prior rows so historical facts remain tied to the attribute state active at the time of the transaction/snapshot. (Conceptual lifecycle governed by EffectiveStartDate, EffectiveEndDate, and IsCurrentFlag; initial 2023–2025 static load populates active Version 1 rows.) |

### Dim Table 1: dimMedicine
- **Primary/Surrogate Key:** MedicineKey (INT, IDENTITY(1,1))
- **Natural Key:** MedicineID (VARCHAR(20)); alternate key: GTIN14

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `MedicineKey` | `INT` | Surrogate PK (N/A) | — | Warehouse-generated surrogate primary key |
| `MedicineID` | `VARCHAR(20)` | Type 0 (Fixed) | — | Natural business key from 01_master_data; joins sales and hospital data |
| `InternalSKU` | `VARCHAR(30)` | Type 0 (Fixed) | — | Internal SKU kept for source lineage/audit |
| `GTIN14` | `CHAR(14)` | Type 0 (Fixed) | — | GS1 global trade item barcode (alternate key) |
| `MedName` | `VARCHAR(150)` | Type 1 (Overwrite) | DiseaseCategory -> TherapeuticClass -> MedName | Standardized generic name (renamed from GenericName) |
| `FictionalBrandName` | `VARCHAR(100)` | Type 1 (Overwrite) | — | Brand label shown in reports; 'Generic / Unbranded' when NULL |
| `DiseaseCategory` | `VARCHAR(100)` | Type 2 (Track History) | DiseaseCategory -> TherapeuticClass -> MedName | Top level of clinical hierarchy; Type 2 preserves historical category sales if a drug is clinically reclassified. |
| `ICD10Category` | `VARCHAR(20)` | Type 1 (Overwrite) | — | WHO clinical diagnosis code; 'UNKNOWN' when missing |
| `TherapeuticClass` | `VARCHAR(100)` | Type 2 (Track History) | DiseaseCategory -> TherapeuticClass -> MedName | Pharmacological class for rollups; Type 2 tracks therapeutic reclassifications without rewriting past sales. |
| `DosageForm` | `VARCHAR(50)` | Type 0 (Fixed) | DosageForm -> Strength | Tablet, Injection, Vial, etc. |
| `Strength` | `VARCHAR(50)` | Type 0 (Fixed) | DosageForm -> Strength | Potency/concentration, e.g. '500 mg', '100 IU/mL' |
| `DosageStrengthLabel` | `VARCHAR(100)` | Type 1 (Overwrite) | — | Derived display label, e.g. 'TAB 500 mg' |
| `RouteOfAdministration` | `VARCHAR(50)` | Type 0 (Fixed) | — | Oral, Intravenous, Subcutaneous |
| `PackSize` | `INT` | Type 2 (Track History) | — | Units per pack; a change alters the product's sales volumes |
| `PrescriptionClass` | `VARCHAR(30)` | Type 2 (Track History) | — | Rx Only, OTC, Controlled; Type 2 tracks Rx-to-OTC regulatory switches from the effective date forward. |
| `ColdChainFlag` | `CHAR(1)` | Type 2 (Track History) | — | 'Y' = 2°C–8°C cold chain, 'N' = ambient; Type 2 tracks storage requirement changes for historical compliance audits. |
| `ShelfLifeMonths` | `INT` | Type 2 (Track History) | — | Approved shelf life in months (24 vs. 36); Type 2 tracks regulatory shelf-life extensions over time. |

### Dim Table 2: dimPharmacy
- **Primary/Surrogate Key:** PharmacyKey (INT, IDENTITY(1,1))
- **Natural Key:** PharmacyID (VARCHAR(20)); alternate key: PharmacyGLN

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `PharmacyKey` | `INT` | Surrogate PK (N/A) | — | Warehouse-generated surrogate primary key |
| `PharmacyID` | `VARCHAR(20)` | Type 0 (Fixed) | PharmacyType -> PharmacyName | Natural key from 05_pharmacy_sales_data |
| `PharmacyGLN` | `CHAR(13)` | Type 0 (Fixed) | — | GS1 Global Location Number of the outlet |
| `PharmacyName` | `VARCHAR(150)` | Type 1 (Overwrite) | PharmacyType -> PharmacyName | Outlet name used in reports |
| `PharmacyType` | `VARCHAR(50)` | Type 2 (Track History) | PharmacyType -> PharmacyName | Retail Chain, Independent, Hospital Outpatient, E-Commerce; Type 2 tracks store ownership/format transitions (e.g., Independent acquired by a Retail Chain). |

### Dim Table 3: dimHospital
- **Primary/Surrogate Key:** HospitalKey (INT, IDENTITY(1,1))
- **Natural Key:** HospitalID (VARCHAR(20)); alternate key: HospitalGLN

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `HospitalKey` | `INT` | Surrogate PK (N/A) | — | Warehouse-generated surrogate primary key |
| `HospitalID` | `VARCHAR(20)` | Type 0 (Fixed) | HospitalType -> HospitalName | Natural key from 06_hospital_demand_data |
| `HospitalGLN` | `CHAR(13)` | Type 0 (Fixed) | — | GS1 GLN of the hospital; 'UNKNOWN' when missing |
| `HospitalName` | `VARCHAR(150)` | Type 1 (Overwrite) | HospitalType -> HospitalName | Official facility name used in reports |
| `HospitalType` | `VARCHAR(50)` | Type 2 (Track History) | HospitalType -> HospitalName | Academic Medical Center, Specialty Clinic, Community Hospital; Type 2 tracks institutional tier/accreditation changes. |
| `HospitalPharmacyID` | `VARCHAR(20)` | Type 1 (Overwrite) | — | Identifier of the hospital's own dispensary; 'NONE' if absent |
| `LicensedBeds` | `INT` | Type 2 (Track History) | — | Static bed capacity; history kept for expansions |
| `ICUBeds` | `INT` | Type 2 (Track History) | — | Critical-care beds (<= LicensedBeds); Type 2 tracks ICU capacity expansions over time. |
| `AverageOccupancyRatePct` | `DECIMAL(5,2)` | Type 1 (Overwrite) | — | Baseline occupancy on a 0.00–100.00 scale |
| `TraumaLevel` | `VARCHAR(30)` | Type 2 (Track History) | — | Level I, II, III or Non-Trauma; Type 2 tracks trauma certification upgrades affecting emergency drug demand. |
| `CatchmentPopulation` | `INT` | Type 1 (Overwrite) | — | Population served by the hospital |

### Dim Table 4: dimDate (Conformed Calendar & Epidemiological Season)
- **Primary/Surrogate Key:** DateKey (INT, smart key YYYYMMDD)
- **Natural Key:** FullDate (DATE)
- **Dim Table Type:** Conformed / Role-Playing (`dim_sales_date`, `dim_delivery_date`, `dim_demand_month_date`)

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `DateKey` | `INT` | Type 0 (Fixed) | Year -> Quarter -> MonthName -> FullDate | Smart PK; role-played as SalesDate, DeliveryDate and DemandMonth keys |
| `FullDate` | `DATE` | Type 0 (Fixed) | Year -> Quarter -> MonthName -> FullDate | Continuous calendar 2023-01-01 to 2026-12-31 (1,461 days) |
| `DayOfWeek` | `VARCHAR(15)` | Type 0 (Fixed) | — | Weekday name; weekday vs. weekend demand |
| `WeekOfYear` | `INT` | Type 0 (Fixed) | Year -> WeekOfYear -> FullDate | Week number for short-term forecasting |
| `MonthNumber` | `INT` | Type 0 (Fixed) | — | 1–12; sorts month labels chronologically |
| `MonthName` | `VARCHAR(15)` | Type 0 (Fixed) | Year -> Quarter -> MonthName -> FullDate | January–December; monthly demand snapshots |
| `Quarter` | `CHAR(2)` | Type 0 (Fixed) | Year -> Quarter -> MonthName -> FullDate | Q1–Q4 |
| `Year` | `INT` | Type 0 (Fixed) | Year -> Quarter -> MonthName -> FullDate | Top of time hierarchy; YoY analysis |
| `Season` | `VARCHAR(30)` | Type 0 (Fixed) | Season -> MonthName | Winter/Flu, Spring, Summer, Autumn |

### Dim Table 5: dimLocation (Conformed Geography)
- **Primary/Surrogate Key:** LocationKey (INT, IDENTITY(1,1))
- **Natural Key:** Composite (City, State, Country)
- **Dim Table Type:** Conformed / Role-Playing (`dim_pharmacy_location`, `dim_hospital_location`)

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `LocationKey` | `INT` | Surrogate PK (N/A) | — | Surrogate key per unique City-State-Country combination |
| `City` | `VARCHAR(100)` | Type 0 (Fixed) | Country -> Region -> State -> City | Lowest level; unioned from pharmacy and hospital sources |
| `State` | `VARCHAR(100)` | Type 0 (Fixed) | Country -> Region -> State -> City | Standardized state names |
| `Region` | `VARCHAR(50)` | Type 1 (Overwrite) | Country -> Region -> State -> City | Northeast, Midwest, South, West; derived via State lookup |
| `Country` | `VARCHAR(100)` | Type 0 (Fixed) | Country -> Region -> State -> City | Top level, e.g. United States |

### Dim Table 6: dimSalesJunk (Sales Transaction Flag Combination)
- **Primary/Surrogate Key:** SalesJunkKey (INT, IDENTITY(1,1))
- **Natural Key:** Composite of the 11 flag attributes below
- **Dim Table Type:** Junk Dimension (11 low-cardinality transaction/channel/return flags)

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `SalesJunkKey` | `INT` | Surrogate PK (N/A) | — | One key per unique flag combination |
| `CustomerSegment` | `VARCHAR(50)` | Type 0 (Fixed) | — | Customer segment; NULL = 'General Retail' |
| `PayerType` | `VARCHAR(50)` | Type 0 (Fixed) | — | Private Insurance, Government, Self-Pay, Institutional |
| `PaymentMethod` | `VARCHAR(50)` | Type 0 (Fixed) | — | Card, Cash, Insurance, Digital Wallet |
| `PromoAppliedFlag` | `CHAR(1)` | Type 0 (Fixed) | — | 'Y' if a PromotionCode was used, else 'N' |
| `PrescriptionRequiredFlag` | `CHAR(1)` | Type 0 (Fixed) | — | 'Y' = Rx, 'N' = OTC |
| `SaleStatus` | `VARCHAR(30)` | Type 0 (Fixed) | — | Completed, Partially Returned, Returned |
| `ExpiryBandAtSale` | `VARCHAR(30)` | Type 0 (Fixed) | — | <90 Days (Critical), 90–180 Days, >180 Days (Safe) |
| `EcommerceDeliveryStatus` | `VARCHAR(30)` | Type 0 (Fixed) | — | Online delivery outcome; 'N/A - In-Store' for store sales |
| `DeliveryOTIF_Flag` | `CHAR(1)` | Type 0 (Fixed) | — | 'Y'/'N' customer On-Time In-Full |
| `ReturnFlag` | `CHAR(1)` | Type 0 (Fixed) | — | 'Y' if the sale was returned |
| `SalesChannel` | `VARCHAR(50)` | Type 0 (Fixed) | — | In-Store Retail, Hospital Dispensary, Online E-Commerce (moved here from dimPharmacy) |

### Dim Table 7: dimDemandJunk (Hospital Demand Status Flags)
- **Primary/Surrogate Key:** DemandJunkKey (INT, IDENTITY(1,1))
- **Natural Key:** Composite of the 3 flag attributes below
- **Dim Table Type:** Junk Dimension (3 hospital demand & stockout flags)

| Attribute | Data Type | SCD Strategy | Hierarchy | Description / Business Meaning |
|---|---|---|---|---|
| `DemandJunkKey` | `INT` | Surrogate PK (N/A) | — | One key per unique flag combination |
| `MedicationRequestStatus` | `VARCHAR(30)` | Type 0 (Fixed) | — | Completed, Partially Filled, Backordered |
| `FormularyStatus` | `VARCHAR(30)` | Type 0 (Fixed) | — | On Formulary, Non-Formulary |
| `StockoutOccurredFlag` | `CHAR(1)` | Type 0 (Fixed) | — | 'Y' when StockoutDays > 0; instant filter for stockout hospital-months |

### Conformed Role-Playing Dimension Views (`sql/02_duckdb_star_schema.sql`)
| View Name | Base Dimension | Role in Star Schema |
|---|---|---|
| `dim_sales_date` | `dim_date` | Transaction sale calendar date (`fact_pharmacy_sales.sales_date_key`) |
| `dim_delivery_date` | `dim_date` | Store replenishment delivery date (`fact_pharmacy_sales.delivery_date_key`) |
| `dim_demand_month_date` | `dim_date` | Monthly hospital demand snapshot date (`fact_hospital_demand.demand_month_date_key`) |
| `dim_pharmacy_location` | `dim_location` | Geographic hierarchy of dispensing pharmacy (`fact_pharmacy_sales.location_key`) |
| `dim_hospital_location` | `dim_location` | Geographic hierarchy of hospital facility (`fact_hospital_demand.location_key`) |

## 3. SDI Data Warehouse — Fact Tables (`Milestone.1.SDI.DWH.Excel.xlsx` → `Fact.Table`)

### FactPharmacySales  (Fact Table 1 — Transactional Fact Table)
- **Grain:** One row per medicine SKU line item sold on a pharmacy sales transaction (500,000 transaction lines across retail stores and e-commerce orders, 2023–2025).
- **Type:** Transactional
- **Primary/Surrogate Key:** PharmacySalesKey (BIGINT, IDENTITY(1,1)) — Alternate Natural Grain Key: (SalesTransactionID, MedicineKey)
- **Partitioning:** Range partitioned by Month/Quarter on SalesDateKey (YYYYMMDD integer boundaries, 20230101–20251231) for time-series query pruning and incremental daily/monthly loads.
- **Indexing:** Clustered index on SalesDateKey; non-clustered B-Tree/Bitmap indexes on Foreign Keys (MedicineKey, PharmacyKey, LocationKey, DeliveryDateKey, SalesJunkKey) and Degenerate Dimension (SalesTransactionID).

| # | Column Name | Data Type | FK | Measure Type / Additivity | Degenerate | OLTP Source | Business Definition |
|---:|---|---|---|---|---|---|---|
| 1 | `PharmacySalesKey` | `BIGINT` | N | N/A (Surrogate PK) | N | `Generated (DWH ETL)` | Warehouse-generated surrogate primary key (IDENTITY(1,1)) |
| 2 | `MedicineKey` | `INT` | Y | N/A (Foreign Key) | N | `01_master_data` | Surrogate FK referencing dimMedicine(MedicineKey) |
| 3 | `PharmacyKey` | `INT` | Y | N/A (Foreign Key) | N | `05_pharmacy_sales_data` | Surrogate FK referencing dimPharmacy(PharmacyKey) |
| 4 | `LocationKey` | `INT` | Y | N/A (Foreign Key) | N | `05_pharmacy_sales_data` | Surrogate FK referencing conformed dimLocation(LocationKey) |
| 5 | `SalesDateKey` | `INT` | Y | N/A (Foreign Key) | N | `05_pharmacy_sales_data` | Role-playing FK referencing dimDate(DateKey) for transaction date |
| 6 | `DeliveryDateKey` | `INT` | Y | N/A (Foreign Key) | N | `05_pharmacy_sales_data` | Role-playing FK referencing dimDate(DateKey) for store replenishment delivery date |
| 7 | `SalesJunkKey` | `INT` | Y | N/A (Foreign Key) | N | `05_pharmacy_sales_data` | Surrogate FK referencing dimSalesJunk(SalesJunkKey) |
| 8 | `SalesTransactionID` | `VARCHAR(30)` | N | N/A (Degenerate Dim) | Y | `05_pharmacy_sales_data` | Receipt/order ID kept on fact table for COUNT(DISTINCT) in ATV & ABS |
| 9 | `QuantitySoldPacks` | `INT` | N | Fully Additive | N | `05_pharmacy_sales_data` | Additive unit volume sold; numerator for Average Basket Size (ABS) |
| 10 | `GrossSalesAmountUSD` | `DECIMAL(12,2)` | N | Fully Additive | N | `05_pharmacy_sales_data (Derived)` | Pre-discount sales value (NetSalesAmountUSD + DiscountAmountUSD); powers GSV |
| 11 | `DiscountAmountUSD` | `DECIMAL(12,2)` | N | Fully Additive | N | `05_pharmacy_sales_data` | Promotional/payer discount given on sale; measures discount leakage |
| 12 | `NetSalesAmountUSD` | `DECIMAL(12,2)` | N | Fully Additive | N | `05_pharmacy_sales_data` | Realized post-discount revenue; powers NSV and Average Transaction Value (ATV) |
| 13 | `CostofGoodsSoldUSD` | `DECIMAL(12,2)` | N | Fully Additive | N | `05_pharmacy_sales_data` | Direct cost of sold medicine packs |
| 14 | `GrossMarginUSD` | `DECIMAL(12,2)` | N | Fully Additive | N | `05_pharmacy_sales_data (Derived)` | Realized gross profit margin (NetSalesAmountUSD - CostofGoodsSoldUSD) |
| 15 | `ReturnedQuantityPacks` | `INT` | N | Fully Additive | N | `05_pharmacy_sales_data` | Returned pack volume for Return Rate (%) by product and channel |
| 16 | `WholesalePriceUSD` | `DECIMAL(10,2)` | N | Non-Additive | N | `01_master_data` | Point-in-time unit list wholesale price (must be averaged, never summed) |
| 17 | `RecommendedSalesPriceUSD` | `DECIMAL(10,2)` | N | Non-Additive | N | `01_master_data` | Point-in-time unit retail MRP benchmark for price realization variance |

### FactHospitalDemand  (Fact Table 2 — Periodic Snapshot Fact Table)
- **Grain:** One row per hospital facility, medicine SKU, and calendar month (27,216 monthly periodic snapshot records across 2023–2025).
- **Type:** Periodic Snapshot
- **Primary/Surrogate Key:** Composite Primary Key: (HospitalKey, MedicineKey, DemandMonthDateKey)
- **Partitioning:** Range partitioned by Year/Quarter on DemandMonthDateKey (YYYYMM01 integer boundaries, 20230101–20251201) for monthly snapshot pruning and YoY comparisons.
- **Indexing:** Clustered Composite Primary Key index on (DemandMonthDateKey, HospitalKey, MedicineKey); non-clustered indexes on MedicineKey, LocationKey, and DemandJunkKey.

| # | Column Name | Data Type | FK | Measure Type / Additivity | Degenerate | OLTP Source | Business Definition |
|---:|---|---|---|---|---|---|---|
| 1 | `HospitalKey` | `INT` | Y | N/A (Composite PK / FK) | N | `06_hospital_demand_data` | Part of composite PK; surrogate FK referencing dimHospital(HospitalKey) |
| 2 | `MedicineKey` | `INT` | Y | N/A (Composite PK / FK) | N | `01_master_data` | Part of composite PK; surrogate FK referencing conformed dimMedicine(MedicineKey) |
| 3 | `DemandMonthDateKey` | `INT` | Y | N/A (Composite PK / FK) | N | `06_hospital_demand_data` | Part of composite PK; conformed FK referencing dimDate(DateKey) (1st of month) |
| 4 | `LocationKey` | `INT` | Y | N/A (Foreign Key) | N | `06_hospital_demand_data` | Surrogate FK referencing conformed dimLocation(LocationKey) |
| 5 | `DemandJunkKey` | `INT` | Y | N/A (Foreign Key) | N | `06_hospital_demand_data` | Surrogate FK referencing dimDemandJunk(DemandJunkKey) |
| 6 | `ForecastDemandPacks` | `INT` | N | Fully Additive | N | `06_hospital_demand_data` | Predicted monthly demand volume; baseline for Forecast Error (WAPE) |
| 7 | `RequestedQuantityPacks` | `INT` | N | Fully Additive | N | `06_hospital_demand_data` | Formal monthly medication packs requisitioned by hospital pharmacy |
| 8 | `ConsumedQuantityPacks` | `INT` | N | Fully Additive | N | `06_hospital_demand_data` | Actual packs administered to patients; numerator for Clinical Consumption Density |
| 9 | `UnfulfilledDemandPacks` | `INT` | N | Fully Additive | N | `06_hospital_demand_data` | Unmet demand volume; added to ConsumedQuantityPacks for Unconstrained Demand |
| 10 | `ClosingStockPacks` | `INT` | N | Semi-Additive | N | `06_hospital_demand_data` | Month-end inventory balance; additive across hospitals/SKUs, averaged across time |
| 11 | `StockoutDays` | `INT` | N | Fully Additive | N | `06_hospital_demand_data` | Number of zero-inventory days in the month (measures shortage duration) |
| 12 | `WastageQuantityPacks` | `INT` | N | Fully Additive | N | `06_hospital_demand_data` | Expired or temperature-excursion spoiled packs; powers Cold-Chain Shrinkage Loss |
| 13 | `OccupancyRatePct` | `DECIMAL(5,2)` | N | Semi-Additive | N | `06_hospital_demand_data` | Monthly inpatient bed occupancy (%) for Clinical Consumption Density (averaged across time) |

## 4. Pre-Aggregated Summary Tables & Operational Telemetry (`ops.*`)

### DuckDB Pre-Aggregated Analytical Summary Tables (`src/query_layer.py`)
| Table Name | Grain | Purpose |
|---|---|---|
| `agg_sales_region_channel_rx` | `(year, quarter, month_number, region, sales_channel, prescription_class)` | Accelerates Q1 & Q5 regional/channel NSV, Margin, ATV & Return Rate queries (up to 9.4× speedup) |
| `agg_medicine_month` | `(medicine_key, year, month_number)` | Accelerates Q4 Top-10 Medicine revenue & volume rankings |
| `agg_coldchain_hospital_season` | `(year, season, trauma_level, hospital_name, therapeutic_class)` | Accelerates Q2 cold-chain stockouts, WAPE forecast error & wastage analysis |
| `agg_city_month_unconstrained_demand` | `(city, year, month_number, med_name)` | Accelerates Q3 cross-fact retail + hospital unconstrained demand, OTIF & shelf dwell time (7.0× speedup) |

### PostgreSQL Operational Observability Tables (`ops.*` → Grafana `:3000`)
| Table | Populated By | Key Columns |
|---|---|---|
| `ops.batch_run` | `src/ingestion_api.py`, `src/raw_loader.py` | `batch_id`, `source_name`, `sha256`, `size_bytes`, `status`, `input_rows`, `accepted_rows`, `started_at_utc`, `ended_at_utc` |
| `ops.batch_state_history` | `src/raw_loader.py` | `batch_id`, `state`, `changed_at_utc`, `details` |
| `ops.stream_metrics` | `src/ingestion_api.py` | `run_label`, `window_seq`, `events_ingested`, `dropped_records`, `throughput_eps`, `avg_latency_sec`, `p95_latency_sec` |
| `ops.rejected_rows` | `src/ingestion_api.py`, `src/transform.py` | `source_name`, `reason`, `raw_payload`, `rejected_at_utc` |
| `ops.validation_log` | `src/transform.py` | `table_name` (`master`/`sales`/`hospital`), `total_rows`, `valid_rows`, `rejected_rows` |
| `ops.storage_log` | `src/storage_metrics.py` | `storage_layer`, `table_name`, `row_count`, `size_mb`, `min_date`, `max_date`, `distinct_months` |
| `ops.query_log` | `src/query_layer.py` | `query_name`, `variant` (`raw`/`optimized`), `exec_ms`, `row_count`, `status` |

### Reference: Full 7-Domain Raw Source Column Schemas
Every oversampled CSV in `oversampled/` strictly preserves the exact column order and header names of its corresponding baseline source file documented in [`docs/source_data_dictionary.md`](../docs/source_data_dictionary.md) (all 34 Master, 39 Manufacturing, 42 Delivery, 41 Warehouse, 45 Pharmacy Sales, 41 Hospital Demand, and 30 IoT Streaming columns).
