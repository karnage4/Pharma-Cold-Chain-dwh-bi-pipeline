# Source Data Dictionary

Generated from the seven supplied CSVs with `python src/profile_sources.py`. Types are technical inferences; confirm business meanings and target SQL types during modeling. Blank counts cover all rows. Examples are source values, not validated identifiers.

| Source | Rows | Grain | Primary key | Duplicate keys | Blank keys |
|---|---:|---|---|---:|---:|
| `01_master_data.csv` | 63 | One sellable medicine SKU | MedicineID | 0 | 0 |
| `02_manufacturing_data.csv` | 561 | One manufacturing order / production batch | ManufacturingOrderID | 0 | 0 |
| `03_manufacturer_delivery_data.csv` | 999 | One shipment line | ShipmentID, ShipmentLineNumber | 0 | 0 |
| `04_warehouse_data.csv` | 112,184 | One warehouse lot on one snapshot date | InventorySnapshotID | 0 | 0 |
| `05_pharmacy_sales_data.csv` | 500,000 | One sale transaction | SalesTransactionID | 0 | 0 |
| `06_hospital_demand_data.csv` | 27,216 | One hospital, medicine, and month | HospitalDemandRecordID | 0 | 0 |
| `07_iot_streaming_data.csv` | 293,425 | One sensor reading | SensorReadingID | 0 | 0 |

## Modeling cautions

- Keep GTIN, GLN, SSCC, and other identifiers as text. The master CSV contains scientific notation in `GTIN14`; do not assume those displayed digits preserve an exact identifier.
- Shipment rows require (`ShipmentID`, `ShipmentLineNumber`); `ShipmentID` alone repeats.
- `WarehouseLotID` repeats across dates. Inventory balances are snapshots, so aggregate only for one selected snapshot date or the latest record per lot.
- Hospital pharmacy sales use `PharmacyType` and `HospitalID`; `SalesChannel` alone is insufficient to identify the hospital channel.
- Warehouse-zone IoT readings have no direct medicine key. Relate them to medicines only through a valid zone and time mapping.

## 01_master_data.csv

Grain: One sellable medicine SKU. Primary key: MedicineID.

Date coverage:

- `EffectiveFromDate`: 2023-01-01 to 2023-01-01; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `MedicineID` | text identifier/code | 0 | MED001 |
| `InternalSKU` | text identifier/code | 0 | SKU-01-0001 |
| `GTIN14` | text | 0 | 9.506E+12 |
| `GenericName` | text | 0 | Metformin |
| `FictionalBrandName` | text | 0 | ClariMetform01 |
| `DiseaseCategory` | text | 0 | Diabetes Mellitus |
| `ICD10Category` | text identifier/code | 0 | E11 |
| `ATCCode` | text identifier/code | 0 | A10BA02 |
| `TherapeuticClass` | text | 0 | Biguanide |
| `DosageForm` | text | 0 | Tablet |
| `Strength` | text | 0 | 500 mg |
| `RouteOfAdministration` | text | 0 | Oral |
| `PackSize` | integer | 0 | 30 |
| `BaseUnitOfMeasure` | text | 0 | pack |
| `PrescriptionClass` | text | 0 | Prescription |
| `ControlledMedicineFlag` | text | 0 | N |
| `ColdChainFlag` | text | 0 | N |
| `StorageMinTempC` | integer | 0 | 15 |
| `StorageMaxTempC` | integer | 0 | 25 |
| `MaxHumidityPct` | integer | 0 | 65 |
| `ShelfLifeMonths` | integer | 0 | 24 |
| `MinimumRemainingShelfLifeDays` | integer | 0 | 270 |
| `PrimarySupplierID` | text identifier/code | 0 | SUP001 |
| `PrimaryPlantID` | text identifier/code | 0 | PLT02 |
| `ManufacturingLeadTimeDays` | integer | 0 | 21 |
| `StandardBatchSizePacks` | integer | 0 | 15000 |
| `SafetyStockDays` | integer | 0 | 35 |
| `ReorderReviewCycleDays` | integer | 0 | 7 |
| `UnitManufacturingCostUSD` | decimal | 0 | 0.55 |
| `WholesalePriceUSD` | decimal | 0 | 2.2 |
| `RecommendedRetailPriceUSD` | decimal | 0 | 2.9 |
| `ProductStatus` | text | 0 | Active |
| `EffectiveFromDate` | date | 0 | 1/1/2023 |
| `SourceSystem` | text | 0 | ERP_PRODUCT_MASTER |

## 02_manufacturing_data.csv

Grain: One manufacturing order / production batch. Primary key: ManufacturingOrderID.

Date coverage:

- `OrderDate`: 2023-01-01 to 2025-12-20; 0 nonblank values could not be parsed.
- `BatchReleaseDate`: 2023-01-21 to 2026-01-21; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `ManufacturingOrderID` | text identifier/code | 0 | MO-2023-00001 |
| `ProductionBatchID` | text identifier/code | 0 | B23-PLT02-000001 |
| `MedicineID` | text identifier/code | 0 | MED001 |
| `GTIN14` | integer | 0 | 09506000000015 |
| `PlantID` | text identifier/code | 0 | PLT02 |
| `OrderDate` | date | 0 | 2023-01-15 |
| `DemandSignalSource` | text | 0 | Safety stock replenishment |
| `PlanningRunType` | text | 0 | Weekly MRP run |
| `ManufacturingPriority` | text | 0 | High |
| `PlannedStartDate` | date | 0 | 2023-01-20 |
| `PlannedCompletionDate` | date | 0 | 2023-02-01 |
| `ActualStartDate` | date | 0 | 2023-01-20 |
| `ActualCompletionDate` | date | 0 | 2023-02-01 |
| `PlannedQuantityPacks` | integer | 0 | 15000 |
| `ActualQuantityPacks` | integer | 0 | 14819 |
| `RejectedQuantityPacks` | integer | 0 | 346 |
| `ReleasedQuantityPacks` | integer | 0 | 14473 |
| `YieldPct` | decimal | 0 | 97.67 |
| `BatchStatus` | text | 0 | Released |
| `QualityTestStatus` | text | 0 | Passed |
| `QualitySampleDate` | date | 0 | 2023-02-02 |
| `BatchReleaseDate` | date | 0 | 2023-02-04 |
| `ExpiryDate` | date | 0 | 2025-01-24 |
| `StandardBatchSizePacks` | integer | 0 | 15000 |
| `ManufacturingLeadTimeDays` | integer | 0 | 21 |
| `SetupHours` | decimal | 0 | 4.2 |
| `RunHours` | decimal | 0 | 13.1 |
| `DowntimeHours` | decimal | 0 | 1.6 |
| `DelayDays` | integer | 0 | 0 |
| `DelayReason` | text | 0 | None |
| `LaborCostUSD` | decimal | 0 | 793.8 |
| `MaterialCostUSD` | decimal | 0 | 5868.32 |
| `OverheadCostUSD` | decimal | 0 | 1643.08 |
| `TotalManufacturingCostUSD` | decimal | 0 | 8305.2 |
| `CostPerReleasedPackUSD` | decimal | 5 | 0.5738 |
| `DeviationFlag` | text | 0 | N |
| `DeviationCategory` | text | 0 | None |
| `SourceSystem` | text | 0 | MES_QMS_INTEGRATED |
| `RecordCreatedTimestampUTC` | timestamp | 0 | 2023-02-05T06:00:00Z |

## 03_manufacturer_delivery_data.csv

Grain: One shipment line. Primary key: ShipmentID, ShipmentLineNumber.

Date coverage:

- `DispatchDate`: 2023-01-22 to 2026-01-26; 0 nonblank values could not be parsed.
- `ActualDeliveryDate`: 2023-01-23 to 2026-01-27; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `ShipmentID` | text identifier/code | 0 | MFG-SHP-0000001 |
| `ShipmentLineNumber` | text identifier/code | 0 | 1 |
| `SSCC18` | integer | 0 | 095060010008000016 |
| `ManufacturingOrderID` | text identifier/code | 0 | MO-2023-00001 |
| `ProductionBatchID` | text identifier/code | 0 | B23-PLT02-000001 |
| `MedicineID` | text identifier/code | 0 | MED001 |
| `GTIN14` | integer | 0 | 09506000000015 |
| `OriginPlantID` | text identifier/code | 0 | PLT02 |
| `OriginPlantGLN` | text identifier/code | 0 | 0950600100011 |
| `OriginPlantName` | text | 0 | Clarity Pharma Central Plant |
| `DestinationWarehouseID` | text identifier/code | 0 | WH003 |
| `DestinationWarehouseGLN` | text identifier/code | 0 | 0950600200032 |
| `DestinationWarehouseName` | text | 0 | Southern Distribution Center |
| `DestinationCity` | text | 0 | Dallas |
| `DestinationState` | text | 0 | TX |
| `DestinationCountryCode` | text identifier/code | 0 | US |
| `CarrierID` | text identifier/code | 0 | CAR02 |
| `CarrierName` | text | 0 | BlueLine Healthcare Freight |
| `TransportMode` | text | 0 | Road |
| `ColdChainRequiredFlag` | text | 0 | N |
| `DispatchDate` | date | 0 | 2023-02-08 |
| `PromisedDeliveryDate` | date | 0 | 2023-02-10 |
| `ActualDeliveryDate` | date | 0 | 2023-02-14 |
| `ShipmentStatus` | text | 0 | Delivered |
| `ShippedQuantityPacks` | integer | 0 | 7419 |
| `ReceivedQuantityPacks` | integer | 0 | 7419 |
| `DamagedQuantityPacks` | integer | 0 | 0 |
| `ShortQuantityPacks` | integer | 0 | 0 |
| `DistanceMiles` | integer | 0 | 900 |
| `TransitHours` | integer | 0 | 144 |
| `OnTimeDeliveryFlag` | text | 0 | N |
| `InFullDeliveryFlag` | text | 0 | Y |
| `OTIFFlag` | text | 0 | N |
| `FreightCostUSD` | decimal | 0 | 1463.47 |
| `FreightCostPerPackUSD` | decimal | 0 | 0.1973 |
| `SealNumber` | text identifier/code | 0 | SEAL-00800001 |
| `TemperatureMonitoringRequiredFlag` | text | 0 | N |
| `TemperatureExcursionFlag` | text | 0 | N |
| `ProofOfDeliveryFlag` | text | 0 | Y |
| `DeliveryExceptionReason` | text | 0 | Traffic disruption |
| `EPCISEventType` | text | 0 | ShippingEvent / ReceivingEvent |
| `SourceSystem` | text | 0 | TMS_EPCIS_GATEWAY |

## 04_warehouse_data.csv

Grain: One warehouse lot on one snapshot date. Primary key: InventorySnapshotID.

Date coverage:

- `SnapshotDate`: 2023-01-23 to 2025-12-31; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `InventorySnapshotID` | text identifier/code | 0 | INV-000000001 |
| `SnapshotDate` | date | 0 | 2023-02-14 |
| `WarehouseLotID` | text identifier/code | 0 | WHLOT-0000001 |
| `InboundShipmentID` | text identifier/code | 0 | MFG-SHP-0000001 |
| `InboundShipmentLineNumber` | text identifier/code | 0 | 1 |
| `ProductionBatchID` | text identifier/code | 0 | B23-PLT02-000001 |
| `MedicineID` | text identifier/code | 0 | MED001 |
| `GTIN14` | integer | 0 | 09506000000015 |
| `WarehouseID` | text identifier/code | 0 | WH003 |
| `WarehouseGLN` | text identifier/code | 0 | 0950600200032 |
| `WarehouseName` | text | 0 | Southern Distribution Center |
| `StorageZoneID` | text identifier/code | 0 | WH003-AMB-03 |
| `StorageCondition` | text | 0 | 15-25 C |
| `BatchExpiryDate` | date | 0 | 2025-01-24 |
| `DaysToExpiry` | integer | 0 | 710 |
| `InventoryStatus` | text | 0 | Quarantined |
| `OpeningQuantityPacks` | integer | 0 | 0 |
| `ReceivedQuantityPacks` | integer | 0 | 7419 |
| `PutawayQuantityPacks` | integer | 0 | 7407 |
| `QuarantineQuantityPacks` | integer | 0 | 7407 |
| `AvailableQuantityPacks` | integer | 0 | 0 |
| `ReservedQuantityPacks` | integer | 0 | 0 |
| `PickedQuantityPacks` | integer | 0 | 0 |
| `ShippedQuantityPacks` | integer | 0 | 0 |
| `TransferInQuantityPacks` | integer | 0 | 0 |
| `TransferOutQuantityPacks` | integer | 0 | 0 |
| `DamagedQuantityPacks` | integer | 0 | 12 |
| `ExpiredQuantityPacks` | integer | 0 | 0 |
| `AdjustmentQuantityPacks` | integer | 0 | 0 |
| `ClosingQuantityPacks` | integer | 0 | 7407 |
| `StockoutFlag` | text | 0 | N |
| `NearExpiryFlag` | text | 0 | N |
| `FEFOComplianceFlag` | text | 0 | Y |
| `CycleCountPerformedFlag` | text | 0 | N |
| `CycleCountVariancePacks` | integer | 0 | 0 |
| `DockToStockHours` | decimal | 111,220 | 7.2 |
| `OrderPickingAccuracyPct` | decimal | 1,961 | 98.26 |
| `AllocatedBinCapacityPacks` | integer | 0 | 8600 |
| `WarehouseTotalCapacityPacks` | integer | 0 | 900000 |
| `WarehouseActivityStatus` | text | 0 | Receive and putaway |
| `SourceSystem` | text | 0 | WMS_DAILY_SNAPSHOT |

## 05_pharmacy_sales_data.csv

Grain: One sale transaction. Primary key: SalesTransactionID.

Date coverage:

- `SalesDate`: 2023-01-30 to 2025-12-31; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `SalesTransactionID` | text identifier/code | 0 | SALE-000000001 |
| `SalesDate` | date | 0 | 2023-11-12 |
| `SalesTimestampUTC` | timestamp | 0 | 2023-11-12T13:43:13Z |
| `SalesChannel` | text | 0 | Physical Pharmacy |
| `PharmacyID` | text identifier/code | 0 | PHR014 |
| `PharmacyGLN` | text identifier/code | 0 | 0950600300140 |
| `PharmacyName` | text | 0 | WellSpring Pharmacy 14 |
| `PharmacyType` | text | 0 | Chain Pharmacy |
| `HospitalID` | text identifier/code | 390,808 | HOSP005 |
| `PharmacyCity` | text | 0 | Las Vegas |
| `PharmacyState` | text | 0 | NV |
| `CountryCode` | text identifier/code | 0 | US |
| `PharmacyOrderID` | text identifier/code | 0 | PHO-0002583 |
| `PharmacyDeliveryID` | text identifier/code | 0 | PHD-0002583 |
| `PharmacyDeliveryDate` | date | 0 | 2023-09-07 |
| `DeliveryQuantityPacks` | integer | 0 | 1246 |
| `DeliveryOTIFFlag` | text | 0 | Y |
| `WarehouseLotID` | text identifier/code | 0 | WHLOT-0000658 |
| `SourceWarehouseID` | text identifier/code | 0 | WH004 |
| `ProductionBatchID` | text identifier/code | 0 | B23-PLT02-000362 |
| `MedicineID` | text identifier/code | 0 | MED041 |
| `GTIN14` | integer | 0 | 09506000000411 |
| `DiseaseCategory` | text | 0 | Gastrointestinal Disease |
| `GenericName` | text | 0 | Domperidone |
| `BatchExpiryDate` | date | 0 | 2025-07-31 |
| `DaysToExpiryAtSale` | integer | 0 | 627 |
| `QuantitySoldPacks` | integer | 0 | 2 |
| `UnitRetailPriceUSD` | decimal | 0 | 3.96 |
| `GrossSalesAmountUSD` | decimal | 0 | 7.92 |
| `DiscountAmountUSD` | decimal | 0 | 0.4 |
| `NetSalesAmountUSD` | decimal | 0 | 7.52 |
| `SalesTaxUSD` | decimal | 0 | 0.45 |
| `CostOfGoodsSoldUSD` | decimal | 0 | 6 |
| `GrossMarginUSD` | decimal | 0 | 1.52 |
| `PromotionCode` | text identifier/code | 0 | LOYALTY5 |
| `PrescriptionRequiredFlag` | text | 0 | Y |
| `PrescriptionID` | text identifier/code | 37,316 | RX-000000001 |
| `CustomerSegment` | text | 0 | Adult chronic care |
| `PayerType` | text | 0 | Government program |
| `PaymentMethod` | text | 0 | Cash |
| `EcommerceDeliveryStatus` | text | 0 | Not applicable |
| `ReturnFlag` | text | 0 | N |
| `ReturnedQuantityPacks` | integer | 0 | 0 |
| `SaleStatus` | text | 0 | Completed |
| `SourceSystem` | text | 0 | PHARMACY_POS |

## 06_hospital_demand_data.csv

Grain: One hospital, medicine, and month. Primary key: HospitalDemandRecordID.

Date coverage:

- `DemandMonth`: 2023-01-01 to 2025-12-01; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `HospitalDemandRecordID` | text identifier/code | 0 | HDEM-00000001 |
| `DemandMonth` | date | 0 | 2023-01-01 |
| `HospitalID` | text identifier/code | 0 | HOSP001 |
| `HospitalGLN` | text identifier/code | 0 | 0950600400017 |
| `HospitalName` | text | 0 | University Medical Center |
| `HospitalType` | text | 0 | Academic Medical Center |
| `HospitalPharmacyID` | text identifier/code | 0 | PHR001 |
| `City` | text | 0 | Philadelphia |
| `State` | text | 0 | PA |
| `CountryCode` | text identifier/code | 0 | US |
| `LicensedBeds` | integer | 0 | 850 |
| `ICUBeds` | integer | 0 | 96 |
| `AverageOccupancyRatePct` | integer | 0 | 68 |
| `TraumaLevel` | text | 0 | Level I |
| `CatchmentPopulation` | integer | 0 | 1800000 |
| `MedicineID` | text identifier/code | 0 | MED001 |
| `GTIN14` | integer | 0 | 09506000000015 |
| `GenericName` | text | 0 | Metformin |
| `DiseaseCategory` | text | 0 | Diabetes Mellitus |
| `ICD10Category` | text identifier/code | 0 | E11 |
| `EstimatedDiseaseCases` | integer | 0 | 3329 |
| `DiseaseRelatedAdmissions` | integer | 0 | 1769 |
| `OutpatientEncounters` | integer | 0 | 5111 |
| `ForecastDemandPacks` | integer | 0 | 226 |
| `RequestedQuantityPacks` | integer | 0 | 307 |
| `ApprovedQuantityPacks` | integer | 0 | 292 |
| `ReceivedQuantityPacks` | integer | 0 | 282 |
| `EmergencyRequestQuantityPacks` | integer | 0 | 44 |
| `OpeningStockPacks` | integer | 0 | 409 |
| `DispensedQuantityPacks` | integer | 0 | 298 |
| `ConsumedQuantityPacks` | integer | 0 | 291 |
| `WastageQuantityPacks` | integer | 0 | 0 |
| `ClosingStockPacks` | integer | 0 | 393 |
| `UnfulfilledDemandPacks` | integer | 0 | 0 |
| `StockoutDays` | integer | 0 | 0 |
| `ServiceLevelPct` | decimal | 0 | 100 |
| `MedicationRequestStatus` | text | 0 | Completed |
| `FormularyStatus` | text | 0 | Formulary |
| `AverageLeadTimeDays` | integer | 0 | 12 |
| `DemandTrendIndex` | decimal | 0 | 1.215 |
| `SourceSystem` | text | 0 | HOSPITAL_ERP_FHIR_EXPORT |

## 07_iot_streaming_data.csv

Grain: One sensor reading. Primary key: SensorReadingID.

Date coverage:

- `EventTimestampUTC`: 2023-01-01 to 2025-12-31; 0 nonblank values could not be parsed.
- `IngestionTimestampUTC`: 2023-01-01 to 2025-12-31; 0 nonblank values could not be parsed.

| Field | Inferred type | Blank rows | Example |
|---|---|---:|---|
| `SensorReadingID` | text identifier/code | 0 | IOTR-0000000001 |
| `DeviceID` | text identifier/code | 0 | IOT-WH001-AMB-01 |
| `DeviceType` | text | 0 | Temperature-humidity logger |
| `AssetType` | text | 0 | WarehouseZone |
| `ShipmentID` | text identifier/code | 210,432 | MFG-SHP-0000001 |
| `SSCC18` | integer | 210,432 | 095060010008000016 |
| `WarehouseID` | text identifier/code | 82,993 | WH001 |
| `StorageZoneID` | text identifier/code | 82,993 | WH001-AMB-01 |
| `EventTimestampUTC` | timestamp | 0 | 2023-01-01T00:00:00Z |
| `IngestionTimestampUTC` | timestamp | 0 | 2023-01-01T00:00:46Z |
| `EventSequenceNumber` | text identifier/code | 0 | 1 |
| `TemperatureC` | decimal | 0 | 18.51 |
| `RelativeHumidityPct` | decimal | 0 | 56.99 |
| `Latitude` | decimal | 0 | 40.6023 |
| `Longitude` | decimal | 0 | -75.4714 |
| `DoorOpenFlag` | text | 0 | N |
| `ShockG` | decimal | 0 | 0.061 |
| `BatteryLevelPct` | decimal | 0 | 100 |
| `SignalStrengthDbm` | integer | 0 | -51 |
| `StorageMinTempC` | integer | 0 | 15 |
| `StorageMaxTempC` | integer | 0 | 25 |
| `MaxHumidityPct` | integer | 0 | 65 |
| `TemperatureBreachFlag` | text | 0 | N |
| `HumidityBreachFlag` | text | 0 | N |
| `ThresholdBreachFlag` | text | 0 | N |
| `AlertSeverity` | text | 0 | Normal |
| `ReadingQuality` | text | 0 | Valid |
| `DataLatencySeconds` | integer | 0 | 46 |
| `LateArrivalFlag` | text | 0 | N |
| `SourceStream` | text | 0 | mqtt/pharma/warehouse/environment |
