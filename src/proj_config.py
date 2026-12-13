import os

PG_DB = os.getenv("POSTGRES_DB", "pharma_dwh")
PG_USER = os.getenv("POSTGRES_USER", "pharma")
PG_PASS = os.getenv("POSTGRES_PASSWORD", "pharma_pass")
PG_HOST = os.getenv("POSTGRES_HOST", "localhost")
PG_PORT = os.getenv("POSTGRES_PORT", "5433")

PG_URL = f"postgresql+psycopg2://{PG_USER}:{PG_PASS}@{PG_HOST}:{PG_PORT}/{PG_DB}"

BASE = os.getenv("PROJECT_DIR", ".")
INCOMING_DIR = os.getenv("INGESTION_INCOMING_DIR", f"{BASE}/incoming")
SOURCE_DIR = os.getenv("SOURCE_DIR", f"{BASE}/Pharma.Supply.Chain.Dataset")
DUCKDB_PATH = f"{BASE}/warehouse/sdi.duckdb"
IER_DUCKDB_PATH = f"{BASE}/warehouse/ier.duckdb"
EET_DUCKDB_PATH = f"{BASE}/warehouse/eet.duckdb"
EFC_DUCKDB_PATH = f"{BASE}/warehouse/efc.duckdb"
API_URL = os.getenv("API_URL", "http://localhost:8000")

APPROVED_DOMAINS = {
    "01_master_data": "master",
    "02_manufacturing_data": "manufacturing",
    "03_manufacturer_delivery_data": "manufacturer_delivery",
    "04_warehouse_data": "warehouse",
    "05_pharmacy_sales_data": "pharmacy_sales",
    "06_hospital_demand_data": "hospital_demand",
    "07_iot_streaming_data": "iot_streaming",
}

def resolve_domain(filename: str) -> str | None:
    lower = os.path.basename(filename).lower()
    for prefix, domain in APPROVED_DOMAINS.items():
        if prefix in lower or domain in lower:
            return domain
    if "master" in lower:
        return "master"
    if "sales" in lower:
        return "pharmacy_sales"
    if "hospital" in lower:
        return "hospital_demand"
    return None