# SDI Excel Foundation Review

Reviewed 21 November 2026. Input: `DWH_Template_Filled_KHR.xlsx`. The uploaded workbook is unchanged. All seven design sheets were read, the embedded schema image was inspected, and key assumptions were compared with the original sources. This is a design review, not a claim that the warehouse has been implemented.

Input SHA-256: `6FB66B7855418C6229FA91051726A3BD838A0AE54EADF6C0A3111DF3A1EA375A`.

## Current decision: original workbook selected

On 21 November 2026 the user selected the original `DWH_Template_Filled_KHR.xlsx` as the implementation baseline and deferred these proposals. This document preserves earlier findings for later validation; it does not authorize changes to the original model. The revised copy below is a reference alternative. Revisit a finding when implementation checks expose the corresponding issue.

## Corrected copy (reference alternative)

The requested corrections were applied to `outputs/m1-excel-corrected/Milestone.1.SDI.DWH.Excel.xlsx` on 21 November 2026. The original workbook and the original-cell references below are preserved as review evidence. The copy contains eight dimensions, two facts, updated source transformations, three corrected query descriptions, and a matching schema image. Saved-file mapping checks and visual review were completed; SQL implementation is a later step.

## Overall assessment

The earlier review recommended the changes below; the current user decision is to proceed with the original workbook and defer them. It defines the correct separation between a transactional sales fact and a monthly hospital-demand fact. Conformed medicine, date, and location dimensions, role-playing sale/delivery dates, two junk dimensions, and semi-additive closing stock are appropriate foundations.

The seven sheets are `ReadMe`, `Business.Req.XRay`, `OLTP.XRay`, `Transform.OLTP`, `Dim.Tables`, `Fact.Table`, and `Star.Schema`. This is a design workbook, not an operational dataset: it has no formulas or stored Excel error cells. No workbook recalculation or tab-layout rendering was performed; the embedded schema diagram was visually inspected. The row counts printed in specifications are source counts, not loaded workbook records.

## Deferred review findings

### 1 Sales channel belongs at transaction grain

Locations: `Dim.Tables!B26`, `Dim.Tables!A29:G33`, `Transform.OLTP!B21:G25`, and the dimPharmacy box in `Star.Schema`.

The workbook keys dimPharmacy by PharmacyID and puts SalesChannel inside it. The source has 60 distinct PharmacyIDs, and 48 appear with both Ecommerce and Physical Pharmacy channels. These are simultaneous transaction characteristics; they cannot be handled as one static value or inferred as a sequence of Type 2 changes.

Keep dimPharmacy at pharmacy/version grain and put the transaction channel in a small dimChannel referenced by FactPharmacySales, or in the sales junk combination. Derive a reporting channel explicitly: hospital pharmacy, other physical pharmacy, and e-commerce. A separate dimChannel is the clearest option; if used, add ChannelKey consistently to the mapping, fact specification, diagram, and queries. Do not deduplicate PharmacyID rows by arbitrarily keeping one channel.

### 2 Complete the Type 2 dimension design

Locations: `Dim.Tables!A6:G22`, `Dim.Tables!A28:G33`, `Dim.Tables!A39:G49`, and their diagram boxes.

Several attributes are labeled Type 2, but the dimension definitions omit validity metadata and fact lookups match only the business ID. Add ValidFrom, ValidTo, and IsCurrent to each Type 2 dimension. Define a half-open validity interval and one current row per business key, and resolve the fact to the version valid at the event or snapshot time. State the effective-date policy for monthly facts. Initial source data does not establish historic changes before the first available version; document that limitation.

### 3 Repair GTIN from a precise source

Locations: `Transform.OLTP!B6:G6`, `Dim.Tables!B4`, `Dim.Tables!A9:G9`.

All 63 GTIN14 values in the master CSV are the same rounded scientific-notation string, `9.506E+12`. Padding it cannot recover the original identifiers and it cannot serve as an alternate unique key.

The original consolidated source workbook retains 63 distinct precise master GTIN strings, including `09506000000015` and `09506000000022`. Read them as text and map by MedicineID. Validate uniqueness and agreement against the transactional sources before enforcing an alternate key. Keep MedicineID as the authoritative business join key.

### 4 Make source-to-target field mappings explicit

| Workbook locator | Target or template label | Actual source and action |
|---|---|---|
| `Transform.OLTP!B84:G84` | RecommendedSalesPriceUSD | Source is master `RecommendedRetailPriceUSD`; document the rename or retain its original name. |
| `Transform.OLTP!B58:G58` | DayToExpiryAtSale / ExpiryBandAtSale | Source is sales `DaysToExpiryAtSale` (plural Days). Define negative, zero, 90, and 180-day boundaries explicitly. |
| `Transform.OLTP!B34:G34` | AverageOccupancyRate% | Source is hospital `AverageOccupancyRatePct`; prefer a SQL-safe target identifier. |
| `Transform.OLTP!B97:G97` | OccupancyRate | There is no separate OccupancyRate source column. Map from AverageOccupancyRatePct only with its source meaning preserved. |
| `Transform.OLTP!B60:G60` | DeliveryOTIF_Flag | Available directly as sales `DeliveryOTIFFlag`; no separate PHARMACY_DELIVERY input file exists. |
| `Transform.OLTP!B73:G73` | DeliveryDateKey | Source `PharmacyDeliveryDate` is already present in the sales file. |
| `Transform.OLTP!B71:G71`, `B87:G87` | LocationKey | Sales uses PharmacyCity, PharmacyState, CountryCode; hospital uses City, State, CountryCode. Match the full city/state/country tuple. |
| `Transform.OLTP!B78:G78` | Gross amount validation | Use actual source `UnitRetailPriceUSD`, rather than an unspecified UnitPrice. |

PrescriptionClass currently contains Prescription and OTC. Any change to Rx Only or other controlled vocabulary needs an explicit mapping. Controlled status is a separate master flag, not an observed third PrescriptionClass value. Preserve unrecognized values for review rather than silently assigning a different category.

### 5 Align the SQL design with PostgreSQL and future dates

Locations: `Transform.OLTP!E3`, `Transform.OLTP!E43:E49`, `Dim.Tables!G58`, `Fact.Table!B6:B7`, and `Fact.Table!B31:B32`.

The workbook uses SQL Server-style IDENTITY(1,1), DATENAME, DATEPART, and clustered/non-clustered index terminology. PostgreSQL implementation should use identity columns, PostgreSQL date expressions, and actual supported index/partition definitions. PostgreSQL CLUSTER is a physical reordering operation, not an automatically maintained clustered index.

Generate dimDate from the earliest relevant date through all generated demo periods, and create partitions for those periods. A hard stop at 31 December 2025 will reject future refresh data. Define an ISO-week/year policy if weekly reporting is retained.

### 6 Preserve real source grains and lineage

Locations: `Fact.Table!B3:B5`, `Fact.Table!H16`, `Fact.Table!B28:B30`.

All 500,000 sales source rows have unique SalesTransactionID values. Treat that as the source natural uniqueness rule. The source does not demonstrate several medicine lines sharing one receipt, so label ATV and basket calculations as per source transaction, not verified per receipt or basket. Retain SalesTransactionID as a degenerate source identifier.

Enforce hospital uniqueness on the business tuple HospitalID, MedicineID, DemandMonth before dimension resolution; surrogate version changes must not allow duplicate business-month facts. Retain HospitalDemandRecordID and batch lineage for reconciliation even if they are not analytical measures. Preserve upstream lot, batch, and warehouse identifiers in staging for the later traceability phase.

## Query and KPI corrections

### Query 1 Commercial performance

Locations: `Star.Schema!M6:N6`, `Fact.Table!H16:H25`.

The requested sales measures are implementable after the channel correction. Gross margin percentage is SUM(GrossMarginUSD) / SUM(NetSalesAmountUSD), with explicit zero-denominator handling. Return rate is SUM(ReturnedQuantityPacks) / SUM(QuantitySoldPacks); it does not imply that source revenue already includes refund adjustments. Reviewed returned-row examples still show the original gross/net sale amounts. Keep recorded revenue and any derived refund estimate separately named.

Wholesale and retail catalog values looked up at load time are current/load-time benchmarks unless an effective-dated price history exists. Do not describe them as verified historical sale-time catalog prices (`Transform.OLTP!E83:E84`, `Fact.Table!H24:H25`). For price realization, compare aggregate sales with quantity-weighted catalog values rather than summing unit prices.

### Query 2 Hospital shortages and forecast accuracy

Location: `Star.Schema!M18:N18`.

WAPE should be SUM(ABS(ForecastDemandPacks - ConsumedQuantityPacks)) / SUM(ConsumedQuantityPacks) across the chosen hospital-medicine-month observations, with a documented zero-actual rule. StockoutDays sums across medicines represent medicine-days, not distinct calendar days of hospital stockout. Label that scope. ClosingStockPacks is a balance: use an end-period value for end-period reporting, or a clearly named average for average-stock analysis.

WastageQuantityPacks has no cause code identifying expiry versus thermal spoilage. Report wastage packs, optionally restricted to cold-chain medicines, without asserting a known spoilage cause or a dollar loss absent a valuation policy.

### Query 3 Combined demand and delivery measures

Location: `Star.Schema!M31:N31`.

Aggregate the two facts separately to medicine, city, and month before combining them. Exclude hospital pharmacy sales from the retail contribution before adding hospital consumption, and label the result a demand proxy because the source does not guarantee all channels are disjoint.

ExpiryBandAtSale exists only on sales, so the combined hospital-plus-retail total cannot honestly be broken down by that band without an allocation rule or additional hospital lot evidence. Present expiry-band sales alongside the common-grain demand proxy instead.

SalesDate minus PharmacyDeliveryDate measures elapsed time since replenishment receipt, not replenishment lead time. Rename it or use the hospital source AverageLeadTimeDays for a separately scoped hospital lead-time measure. True order-to-delivery lead time needs the order date, which is absent from the sales file.

Delivery OTIF must count distinct PharmacyDeliveryIDs, not sales transactions. The source contains 3,774 distinct deliveries and consistent OTIF flags within each. Retain PharmacyDeliveryID in the sales fact or a distinct delivery relation; the current diagram omits that identifier, so it cannot calculate a delivery-weighted percentage. Define how delivery metrics are scoped when sales-date filters differ from delivery-date filters.

## Occupancy and other design refinements

Locations: `OLTP.XRay!E93:F93`, `Dim.Tables!A47:G47`, `Fact.Table!B46:H46`.

AverageOccupancyRatePct is constant for each of the 12 hospitals across the source data. There is no evidence of a separate changing monthly rate. Keep it as a hospital attribute or an explicitly named snapshot copy. Occupancy percentages are non-additive; do not sum across medicines/hospitals or assume a simple average is universally correct. A consumption-per-occupied-bed-day metric needs licensed beds, occupancy fraction, days in month, and a denominator counted once per hospital-month rather than repeated for each medicine.

Replace unverified numeric defaults for clinical/catalog attributes with validation or clearly marked imputation. Use actual days in month for StockoutDays validation. The strong competitor and case-study numbers in `Business.Req.XRay!C6:C7` have no sources in the workbook; add supporting references or label those scenarios illustrative before submission.

The schema image calls this a fact constellation, which is technically reasonable for two facts sharing dimensions. Label it the SDI two-fact model so it is not confused with the optional enterprise constellation across all three project phases.

## Scope conclusion and next checkpoint

Milestone 1 is Phase 1 SDI DWH through the query layer, plus its data engineering observability and submission artifacts. Phase 1 Milestone 2 adds business BI and automated dashboard refresh. See `docs/milestone_scope.md` for the instruction wording and branch/folder naming distinction.

Next: fix the generator and loader, then implement typed staging, dimensions, facts, and the three query objectives using the original workbook. Capture source-to-mart and query checks plus ingestion/storage/query monitoring. Revisit the deferred findings when concrete implementation evidence warrants it. Keep the original unchanged; use the required Milestone.1.SDI.DWH.Excel label on the final submission copy.
