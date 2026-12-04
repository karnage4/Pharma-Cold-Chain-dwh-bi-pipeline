# Phase 2 (Milestone 3): IER Dashboard KPI Analysis & Verified Insights

**Serving Layer**: PostgreSQL `mart_ier.*` (10 Star-Schema tables) + `ops.ier_refresh_log`
**Warehouse Source**: DuckDB `warehouse/ier.duckdb` (`01_master_data.xlsx`, `02_manufacturing_data.csv`, `03_manufacturer_delivery_data.csv`, `04_warehouse_data.csv`)
**Verified Snapshot**: Refresh `#2` (`ier_refresh_02`, `2023-01-23` through `2026-02-28`, **38 months**, `$0.00` reconciliation drift, `0` orphan FKs)

---

## 1. Live 2x Airflow Refresh Progression (`ops.ier_refresh_log`)

| Refresh | Run Label | Date Coverage | Months | Mfg Batches | Delivery Lines | Warehouse Snapshots | Ending Inv ($) [EOM] | At-Risk 90d ($) [EOM Cum.] | Stockout Events | Overstock Events | FEFO (%) | Delivery OTIF (%) | Mfg Yield (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **#0** | `ier_baseline_2023_2025` | `2023-01-23 -> 2025-12-31` | **36** | 561 | 999 | 112,184 | \$4,866,976.70 | \$1,143,690.30 | 541 | 3,803 | 96.43% | 88.99% | 97.13% |
| **#1** | `ier_refresh_01` | `2023-01-23 -> 2026-01-31` | **37** | 591 (+30) | 1,059 (+60) | 115,684 (+3,500) | \$4,605,670.70 (-5.4%) | \$1,617,459.50 (+\$473.8K) | 640 (+99) | 4,157 (+354) | 96.40% | 89.14% | 97.17% |
| **#2** | `ier_refresh_02` | `2023-01-23 -> 2026-02-28` | **38** | 621 (+30) | 1,119 (+60) | 119,184 (+3,500) | \$6,312,348.50 (+37.1%) | \$1,858,330.50 (+\$240.9K) | 718 (+78) | 4,494 (+337) | 96.39% | 88.83% | 97.19% |

> **Kimball Semi-Additive Verification**: Naive summation of daily `inventory_value_usd` across 1,133 snapshot days would double-count inventory to >\$5.1B. By pre-computing exact month-end snapshot balances (`eom_inventory_value_usd`, `eom_at_risk_90d_value_usd`) in `mart_ier.warehouse_stock_cube` and evaluating `Ending Inventory Value ($)` at the latest month in filter context, our Power BI KPI reflects true balance-sheet stock (**\$6.31M** at Feb 2026 EOM).

---

## 2. Regional Warehouse Hub Performance (Refresh #2 — 38 Months)

| Hub ID | Warehouse Name | Region | Lot Snapshots | 90d At-Risk ($) | 30d Critical ($) | Stockouts | Overstocks | FEFO (%) | Avg Bin Util (%) |
|---|---|---|---|---|---|---|---|---|---|
| **WH006** | New England Cold Chain Hub | Northeast | 23,527 | **\$503,749.90** | **\$123,685.20** | **130** | **814** | 96.43% | 46.71% |
| **WH002** | Midwest Distribution Center | Midwest | 20,037 | \$400,767.90 | \$48,158.90 | 120 | 769 | 96.33% | 46.54% |
| **WH003** | Southern Distribution Center | South | 21,890 | \$385,115.30 | \$97,992.60 | 121 | 804 | **96.46%** | 48.05% |
| **WH004** | Western Distribution Center | West | 19,550 | \$225,949.60 | \$58,868.80 | 119 | 778 | 96.42% | 48.48% |
| **WH001** | Northeast Distribution Center | Northeast | 19,457 | \$194,243.90 | \$6,858.60 | 126 | 717 | 96.37% | 46.72% |
| **WH005** | Southeast Distribution Center | South | 14,723 | \$148,503.90 | \$97,556.70 | 102 | 612 | 96.26% | 48.05% |

- **Key Finding**: `WH006` (New England Cold Chain Hub) concentrates **27.1%** of total network 90-day expiry risk (**\$503.75K**) and the highest stockout (**130**) and overstock (**814**) event counts—indicating simultaneous cold-bin congestion on slow-moving lots and depletion on fast-moving SKUs.

---

## 3. Expiry Financial Exposure: Cold-Chain Disproportionate Risk

| Expiry Risk Band | Ambient (`15-25 C`) EOM Value | Cold-Chain (`2-8 C`) EOM Value | Combined Exposure | Cold-Chain Share |
|---|---|---|---|---|
| **Critical (1–30d)** | \$332,183.80 | \$100,937.00 | **\$433,120.80** | **23.3%** |
| **High Risk (31–60d)** | \$621,829.40 | \$132,125.00 | **\$753,954.40** | 17.5% |
| **Watch (61–90d)** | \$506,836.30 | \$164,419.00 | **\$671,255.30** | **24.5%** |
| **Total Near-Expiry (<=90d)** | **\$1,460,849.50** | **\$397,481.00** | **\$1,858,330.50** | **21.4%** |

- **Key Finding**: Cold-Chain biologics represent only **3.1%** of daily lot snapshots (`3,720 / 119,184`), yet account for **21.4%** of total 90-day financial exposure (**\$397.48K**) and **23.3%** of critical 30-day write-off danger (**\$100.94K**) because unit cost per refrigerated pack is 6–9x higher than ambient generics.
- **Disease Concentration**: **Diabetes Mellitus (\$732.48K, 39.4%)** and **Respiratory Disease (\$581.10K, 31.3%)** together generate **70.7%** of all near-expiry financial exposure.

---

## 4. Upstream Carrier OTIF & Manufacturing Plant Reliability

### Carrier Replenishment Scorecard (`fact_manufacturer_delivery`, `1,119` lines)
| Carrier | Mode | Lines | OTIF (%) | Total Freight ($) | Avg Transit (hrs) | SLA Status |
|---|---|---|---|---|---|---|
| **CAR01** NorthStar Medical Logistics | Road | 201 | **91.04%** | \$369,635.91 | 62.81 | Exceeds 90% SLA |
| **CAR04** SecureCold Transport | Refrigerated Road | 240 | **90.83%** | \$636,361.16 | 67.10 | Exceeds 90% SLA |
| **CAR03** MedExpress Air Cargo | Air | 260 | **90.00%** | \$1,395,166.21 | **25.57** | Meets SLA (45.1% of freight spend) |
| **CAR05** Continental Pharma Transport | Road | 198 | 87.37% | \$321,895.91 | 68.36 | Watch (-2.63 pts) |
| **CAR02** BlueLine Healthcare Freight | Road | 220 | **84.55%** | \$370,797.90 | 66.00 | **Breach (-5.45 pts)** |

### Manufacturing Plant Yield (`fact_manufacturing_batch`, `621` batches)
| Plant | Batches | Avg Yield (%) | Avg Lead Time (days) | Total Mfg Cost ($) |
|---|---|---|---|---|
| **PLT03** Clarity Pharma South Plant | 141 | **97.91%** | **22.7** | \$3,492,584.10 |
| **PLT02** Clarity Pharma Central Plant | 183 | 97.34% | 25.1 | \$6,855,104.66 |
| **PLT01** Clarity Pharma Northeast Plant | 140 | 97.29% | 25.8 | \$8,111,583.83 |
| **PLT04** Clarity Pharma West Plant | 157 | **96.29%** | 25.1 | \$5,605,829.10 |

---

## 5. Top Prescriptive Action Queue Priorities (Page 2 Workbench)
1. **WH006 — Insulin Aspart (Cold-Chain, Diabetes)**: **\$57,313** at 30d risk / **\$231,953** at 90d risk, `70` overstock events -> **`CRITICAL: 30d FEFO Markdown/Transfer`** (redistribute surplus refrigerated pens to WH001/WH005 before 30-day expiry cliff).
2. **WH006 — Insulin Glargine (Cold-Chain, Diabetes)**: **\$43,624** at 30d risk / **\$165,528** at 90d risk -> **`CRITICAL: 30d FEFO Markdown/Transfer`**.
3. **WH005 — Salbutamol (Ambient, Respiratory)**: **\$78,974** concentrated entirely in the 1–30d window -> **`CRITICAL: 30d FEFO Markdown/Transfer`**.
4. **WH002 — Sitagliptin (Ambient, Diabetes)**: **\$178,524** at 90d risk with **92.71% FEFO** (below 94% floor) -> **`ROUTE FEFO (<90d Expiry)` + Warehouse FEFO Audit**.
5. **CAR02 — BlueLine Healthcare Freight**: **84.55% OTIF** -> Reallocate 25–30% of non-cold-chain lanes to **CAR01 NorthStar (91.04% OTIF)** at virtually identical freight cost per shipment.
