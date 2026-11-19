"""Profile the seven immutable source CSVs and build a technical data dictionary.

Usage: python src/profile_sources.py
No third-party packages or database connection are required.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Pharma.Supply.Chain.Dataset"
OUTPUT = ROOT / "docs"

KEYS = {
    "01_master_data.csv": ("MedicineID",),
    "02_manufacturing_data.csv": ("ManufacturingOrderID",),
    "03_manufacturer_delivery_data.csv": ("ShipmentID", "ShipmentLineNumber"),
    "04_warehouse_data.csv": ("InventorySnapshotID",),
    "05_pharmacy_sales_data.csv": ("SalesTransactionID",),
    "06_hospital_demand_data.csv": ("HospitalDemandRecordID",),
    "07_iot_streaming_data.csv": ("SensorReadingID",),
}

GRAINS = {
    "01_master_data.csv": "One sellable medicine SKU",
    "02_manufacturing_data.csv": "One manufacturing order / production batch",
    "03_manufacturer_delivery_data.csv": "One shipment line",
    "04_warehouse_data.csv": "One warehouse lot on one snapshot date",
    "05_pharmacy_sales_data.csv": "One sale transaction",
    "06_hospital_demand_data.csv": "One hospital, medicine, and month",
    "07_iot_streaming_data.csv": "One sensor reading",
}

DATE_FIELDS = {
    "01_master_data.csv": ("EffectiveFromDate",),
    "02_manufacturing_data.csv": ("OrderDate", "BatchReleaseDate"),
    "03_manufacturer_delivery_data.csv": ("DispatchDate", "ActualDeliveryDate"),
    "04_warehouse_data.csv": ("SnapshotDate",),
    "05_pharmacy_sales_data.csv": ("SalesDate",),
    "06_hospital_demand_data.csv": ("DemandMonth",),
    "07_iot_streaming_data.csv": ("EventTimestampUTC", "IngestionTimestampUTC"),
}

IDENTIFIER_HINTS = ("ID", "SKU", "GTIN", "GLN", "SSCC", "Code", "Number")
INTEGER = re.compile(r"^[+-]?\d+$")
DECIMAL = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)$")


def infer_type(name: str, examples: list[str]) -> str:
    if name.endswith(IDENTIFIER_HINTS) or name in {"ATCCode", "ICD10Category"}:
        return "text identifier/code"
    if "Timestamp" in name or name in {"EventTimestampUTC", "IngestionTimestampUTC"}:
        return "timestamp"
    if "Date" in name or name == "DemandMonth":
        return "date"
    if examples and all(INTEGER.fullmatch(v) for v in examples):
        return "integer"
    if examples and all(DECIMAL.fullmatch(v) for v in examples):
        return "decimal"
    return "text"


def parse_date(value: str) -> str | None:
    if not value:
        return None
    try:
        if len(value) >= 10 and value[4] == "-":
            return datetime.fromisoformat(value[:10]).date().isoformat()
        if "/" in value:
            return datetime.strptime(value, "%m/%d/%Y").date().isoformat()
    except ValueError:
        pass
    return None


def profile_file(path: Path) -> dict:
    filename = path.name
    key_fields = KEYS[filename]
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if not fields or len(fields) != len(set(fields)):
            raise ValueError(f"Missing or duplicate headers in {filename}")
        for field in (*key_fields, *DATE_FIELDS[filename]):
            if field not in fields:
                raise ValueError(f"Expected field {field} missing in {filename}")

        nulls = Counter({field: 0 for field in fields})
        examples: dict[str, list[str]] = {field: [] for field in fields}
        dates = {field: {"min": None, "max": None, "invalid": 0} for field in DATE_FIELDS[filename]}
        keys: set[tuple[str, ...]] = set()
        duplicates = 0
        blank_keys = 0
        rows = 0
        for row in reader:
            rows += 1
            key = tuple(row[field].strip() for field in key_fields)
            blank_keys += any(not value for value in key)
            if key in keys:
                duplicates += 1
            keys.add(key)
            for field in fields:
                value = (row[field] or "").strip()
                if not value:
                    nulls[field] += 1
                elif len(examples[field]) < 3 and value not in examples[field]:
                    examples[field].append(value)
            for field in dates:
                raw = (row[field] or "").strip()
                if not raw:
                    continue
                parsed = parse_date(raw)
                if parsed is None:
                    dates[field]["invalid"] += 1
                else:
                    prior_min, prior_max = dates[field]["min"], dates[field]["max"]
                    dates[field]["min"] = min(prior_min, parsed) if prior_min else parsed
                    dates[field]["max"] = max(prior_max, parsed) if prior_max else parsed

    return {
        "file": filename,
        "grain": GRAINS[filename],
        "primary_key": list(key_fields),
        "rows": rows,
        "duplicate_primary_keys": duplicates,
        "blank_primary_keys": blank_keys,
        "date_coverage": dates,
        "fields": [
            {"name": field, "inferred_type": infer_type(field, examples[field]),
             "blank_rows": nulls[field], "examples": examples[field]}
            for field in fields
        ],
    }


def markdown(profiles: list[dict]) -> str:
    lines = [
        "# Source Data Dictionary",
        "",
        "Generated from the seven supplied CSVs with `python src/profile_sources.py`. Types are technical inferences; confirm business meanings and target SQL types during modeling. Blank counts cover all rows. Examples are source values, not validated identifiers.",
        "",
        "| Source | Rows | Grain | Primary key | Duplicate keys | Blank keys |",
        "|---|---:|---|---|---:|---:|",
    ]
    for item in profiles:
        lines.append(f"| `{item['file']}` | {item['rows']:,} | {item['grain']} | "
                     f"{', '.join(item['primary_key'])} | {item['duplicate_primary_keys']} | {item['blank_primary_keys']} |")
    lines += [
        "",
        "## Modeling cautions",
        "",
        "- Keep GTIN, GLN, SSCC, and other identifiers as text. The master CSV contains scientific notation in `GTIN14`; do not assume those displayed digits preserve an exact identifier.",
        "- Shipment rows require (`ShipmentID`, `ShipmentLineNumber`); `ShipmentID` alone repeats.",
        "- `WarehouseLotID` repeats across dates. Inventory balances are snapshots, so aggregate only for one selected snapshot date or the latest record per lot.",
        "- Hospital pharmacy sales use `PharmacyType` and `HospitalID`; `SalesChannel` alone is insufficient to identify the hospital channel.",
        "- Warehouse-zone IoT readings have no direct medicine key. Relate them to medicines only through a valid zone and time mapping.",
        "",
    ]
    for item in profiles:
        lines += [f"## {item['file']}", "", f"Grain: {item['grain']}. Primary key: {', '.join(item['primary_key'])}.", ""]
        if item["date_coverage"]:
            lines += ["Date coverage:", ""]
            for field, span in item["date_coverage"].items():
                lines.append(f"- `{field}`: {span['min']} to {span['max']}; {span['invalid']} nonblank values could not be parsed.")
            lines.append("")
        lines += ["| Field | Inferred type | Blank rows | Example |", "|---|---|---:|---|"]
        for field in item["fields"]:
            example = field["examples"][0] if field["examples"] else ""
            example = example.replace("|", "\\|")
            lines.append(f"| `{field['name']}` | {field['inferred_type']} | {field['blank_rows']:,} | {example} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    profiles = [profile_file(SOURCE / filename) for filename in KEYS]
    (OUTPUT / "source_profile.json").write_text(json.dumps(profiles, indent=2) + "\n", encoding="utf-8")
    (OUTPUT / "source_data_dictionary.md").write_text(markdown(profiles), encoding="utf-8")
    for item in profiles:
        print(f"{item['file']}: {item['rows']:,} rows; {len(item['fields'])} fields; "
              f"{item['duplicate_primary_keys']} duplicate keys")


if __name__ == "__main__":
    main()
