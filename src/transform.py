import os
import duckdb
import pandas as pd
from sqlalchemy import text
from proj_config import DUCKDB_PATH
from proj_db import engine, init_db

STATES = (
    "AL;Alabama;South|AK;Alaska;West|AZ;Arizona;West|AR;Arkansas;South|CA;California;West|CO;Colorado;West|"
    "CT;Connecticut;Northeast|DE;Delaware;South|DC;District of Columbia;South|FL;Florida;South|GA;Georgia;South|"
    "HI;Hawaii;West|ID;Idaho;West|IL;Illinois;Midwest|IN;Indiana;Midwest|IA;Iowa;Midwest|KS;Kansas;Midwest|"
    "KY;Kentucky;South|LA;Louisiana;South|ME;Maine;Northeast|MD;Maryland;South|MA;Massachusetts;Northeast|"
    "MI;Michigan;Midwest|MN;Minnesota;Midwest|MS;Mississippi;South|MO;Missouri;Midwest|MT;Montana;West|"
    "NE;Nebraska;Midwest|NV;Nevada;West|NH;New Hampshire;Northeast|NJ;New Jersey;Northeast|NM;New Mexico;West|"
    "NY;New York;Northeast|NC;North Carolina;South|ND;North Dakota;Midwest|OH;Ohio;Midwest|OK;Oklahoma;South|"
    "OR;Oregon;West|PA;Pennsylvania;Northeast|RI;Rhode Island;Northeast|SC;South Carolina;South|SD;South Dakota;Midwest|"
    "TN;Tennessee;South|TX;Texas;South|UT;Utah;West|VT;Vermont;Northeast|VA;Virginia;South|WA;Washington;West|"
    "WV;West Virginia;South|WI;Wisconsin;Midwest|WY;Wyoming;West"
)
STATE_NAME = {}
STATE_REGION = {}
for _item in STATES.split("|"):
    _code, _name, _region = _item.split(";")
    STATE_NAME[_code] = _name
    STATE_REGION[_code] = _region

FORMS = {
    "tablet": "TAB",
    "capsule": "CAP",
    "solution for injection": "INJ",
    "oral solution": "SOL",
}
SHORT_WORDS = {"Pharmacy": "Phcy", "Community": "Comm"}
LIST_STATUS = {
    "Formulary": "On approved list",
    "Restricted": "Limited use",
    "Non-formulary exception": "Special approval",
}

SALES_JUNK = [
    "sales_channel",
    "customer_segment",
    "payer_type",
    "payment_method",
    "promotion_code",
    "rx_required",
    "return_flag",
    "sale_status",
    "online_delivery_status",
    "expiry_band",
]
DEMAND_JUNK = ["request_status", "list_status"]
LOC_COLS = ["city", "state_code", "state_name", "region", "country"]

RAW_SCHEMA = "raw"
TABLES = {
    "master": "raw_master",
    "sales": "raw_pharmacy_sales",
    "hospital": "raw_hospital_demand",
}

NEEDED = {
    "master": [
        "MedicineID", "InternalSKU", "GTIN14", "GenericName", "FictionalBrandName",
        "DiseaseCategory", "ICD10Category", "TherapeuticClass", "DosageForm", "Strength",
        "RouteOfAdministration", "PackSize", "PrescriptionClass", "ControlledMedicineFlag",
        "ColdChainFlag", "ProductStatus", "EffectiveFromDate", "_loaded_at_utc",
    ],
    "sales": [
        "SalesTransactionID", "SalesDate", "SalesChannel", "PharmacyID", "PharmacyGLN",
        "PharmacyName", "PharmacyType", "HospitalID", "PharmacyCity", "PharmacyState",
        "CountryCode", "PharmacyDeliveryDate", "MedicineID", "CustomerSegment",
        "PayerType", "PaymentMethod", "PromotionCode", "PrescriptionRequiredFlag",
        "ReturnFlag", "SaleStatus", "EcommerceDeliveryStatus", "DaysToExpiryAtSale",
        "PharmacyOrderID", "PharmacyDeliveryID", "PrescriptionID", "WarehouseLotID",
        "ProductionBatchID", "QuantitySoldPacks", "NetSalesAmountUSD",
        "DiscountAmountUSD", "CostOfGoodsSoldUSD", "ReturnedQuantityPacks", "_loaded_at_utc",
    ],
    "hospital": [
        "HospitalDemandRecordID", "HospitalID", "HospitalGLN", "HospitalName",
        "HospitalType", "HospitalPharmacyID", "LicensedBeds", "ICUBeds",
        "AverageOccupancyRatePct", "TraumaLevel", "CatchmentPopulation", "City",
        "State", "CountryCode", "DemandMonth", "MedicineID",
        "MedicationRequestStatus", "FormularyStatus", "ForecastDemandPacks",
        "RequestedQuantityPacks", "ConsumedQuantityPacks", "UnfulfilledDemandPacks",
        "ClosingStockPacks", "_loaded_at_utc",
    ],
}


def txt(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.strip()


def yn(s: pd.Series, yes: str, no: str) -> pd.Series:
    return txt(s).str.upper().isin(["Y", "YES", "TRUE", "1"]).map({True: yes, False: no})


def num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def to_date(s: pd.Series) -> pd.Series:
    d = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    missing = d.isna() & s.notna()
    if missing.any():
        d[missing] = pd.to_datetime(s[missing], format="%m/%d/%Y", errors="coerce")
    missing = d.isna() & s.notna()
    if missing.any():
        d[missing] = pd.to_datetime(s[missing], errors="coerce")
    return d


def latest(df: pd.DataFrame, key: str) -> pd.DataFrame:
    ts_col = "_loaded_at_utc" if "_loaded_at_utc" in df.columns else "_loaded_at"
    return df.sort_values(ts_col, ascending=False).drop_duplicates(key)


def place(city: pd.Series, state: pd.Series, country: pd.Series) -> pd.DataFrame:
    c = txt(country).replace({"US": "United States"})
    st = txt(state).str.upper()
    return pd.DataFrame({
        "city": txt(city).str.title(),
        "state_code": st,
        "state_name": st.map(STATE_NAME).fillna("Unknown"),
        "region": st.map(STATE_REGION).fillna("Unknown"),
        "country": c,
    })


def clean_master(raw: pd.DataFrame) -> pd.DataFrame:
    df = latest(raw, "MedicineID")
    form = txt(df["DosageForm"])
    code = form.str.lower().map(FORMS).fillna(form.str.upper().str[:3])
    return pd.DataFrame({
        "medicine_id": txt(df["MedicineID"]),
        "internal_sku": txt(df["InternalSKU"]),
        "gtin14": txt(df["GTIN14"]).str.zfill(14),
        "med_name": txt(df["GenericName"]).str.title(),
        "brand_name": txt(df["FictionalBrandName"]),
        "disease_category": txt(df["DiseaseCategory"]).str.title(),
        "icd10_category": txt(df["ICD10Category"]).str.upper(),
        "therapeutic_class": txt(df["TherapeuticClass"]).str.title(),
        "dose_form_strength": code + " " + txt(df["Strength"]),
        "route": txt(df["RouteOfAdministration"]),
        "pack_size": num(df["PackSize"]).astype("Int64"),
        "prescription_class": txt(df["PrescriptionClass"]).replace({"OTC": "Over the counter"}),
        "controlled_flag": yn(df["ControlledMedicineFlag"], "Controlled", "Not controlled"),
        "cold_storage_flag": yn(df["ColdChainFlag"], "Keep cold", "Room temp"),
        "product_status": txt(df["ProductStatus"]),
        "effective_from": to_date(df["EffectiveFromDate"]),
    })


def clean_sales(raw: pd.DataFrame) -> pd.DataFrame:
    df = latest(raw, "SalesTransactionID")
    days = num(df["DaysToExpiryAtSale"])
    band = pd.Series("Over 365 days", index=df.index)
    band[days < 180] = "Under 180 days"
    band[(days >= 180) & (days <= 365)] = "180 to 365 days"
    band[days.isna()] = "N/A"

    promo = txt(df["PromotionCode"])
    promo = promo.where(~promo.str.lower().isin(["", "none", "nan"]), "No promo")

    name = txt(df["PharmacyName"])
    for a, b in SHORT_WORDS.items():
        name = name.str.replace(a, b, regex=False)

    gln = txt(df["PharmacyGLN"]).replace({"": None}) if "PharmacyGLN" in df.columns else None

    out = pd.DataFrame({
        "sales_id": txt(df["SalesTransactionID"]),
        "sales_date": to_date(df["SalesDate"]),
        "delivery_date": to_date(df["PharmacyDeliveryDate"]),
        "medicine_id": txt(df["MedicineID"]),
        "pharmacy_id": txt(df["PharmacyID"]),
        "pharmacy_gln": gln,
        "pharmacy_name": name,
        "pharmacy_type": txt(df["PharmacyType"]).str.replace("Pharmacy", "", regex=False).str.strip(),
        "hospital_id": txt(df["HospitalID"]).replace({"": "N/A"}),
        "pharmacy_order_id": txt(df["PharmacyOrderID"]),
        "pharmacy_delivery_id": txt(df["PharmacyDeliveryID"]),
        "prescription_id": txt(df["PrescriptionID"]).replace({"": "N/A"}),
        "warehouse_lot_id": txt(df["WarehouseLotID"]),
        "production_batch_id": txt(df["ProductionBatchID"]),
        "qty": num(df["QuantitySoldPacks"]),
        "net_sales": num(df["NetSalesAmountUSD"]),
        "discount": num(df["DiscountAmountUSD"]).fillna(0),
        "cogs": num(df["CostOfGoodsSoldUSD"]),
        "returned_qty": num(df["ReturnedQuantityPacks"]).fillna(0),
        "sales_channel": txt(df["SalesChannel"]).replace({"Physical Pharmacy": "In store", "Ecommerce": "Online"}),
        "customer_segment": txt(df["CustomerSegment"]).str.title(),
        "payer_type": txt(df["PayerType"]),
        "payment_method": txt(df["PaymentMethod"]),
        "promotion_code": promo,
        "rx_required": yn(df["PrescriptionRequiredFlag"], "Required", "Not required"),
        "return_flag": yn(df["ReturnFlag"], "Returned", "Not returned"),
        "sale_status": txt(df["SaleStatus"]),
        "online_delivery_status": txt(df["EcommerceDeliveryStatus"]).replace({"": "N/A"}),
        "expiry_band": band,
    })
    return pd.concat([out, place(df["PharmacyCity"], df["PharmacyState"], df["CountryCode"])], axis=1)


def clean_hospital(raw: pd.DataFrame) -> pd.DataFrame:
    df = latest(raw, "HospitalDemandRecordID")
    beds = num(df["LicensedBeds"])
    size = pd.Series("Medium", index=df.index)
    size[beds < 400] = "Small"
    size[beds > 700] = "Large"

    status = txt(df["MedicationRequestStatus"]).replace({"": "N/A"})
    gln = txt(df["HospitalGLN"]).replace({"": None}) if "HospitalGLN" in df.columns else None

    out = pd.DataFrame({
        "record_id": txt(df["HospitalDemandRecordID"]),
        "hospital_id": txt(df["HospitalID"]),
        "hospital_gln": gln,
        "hospital_name": txt(df["HospitalName"]),
        "hospital_type": txt(df["HospitalType"]),
        "hospital_pharmacy_id": txt(df["HospitalPharmacyID"]),
        "trauma_level": txt(df["TraumaLevel"]).replace({"": "Not rated"}),
        "licensed_beds": beds.astype("Int64"),
        "bed_size_band": size,
        "icu_beds": num(df["ICUBeds"]).astype("Int64"),
        "occupancy_pct": num(df["AverageOccupancyRatePct"]).round(2),
        "catchment_population": num(df["CatchmentPopulation"]).astype("Int64"),
        "month_date": to_date(df["DemandMonth"]).dt.to_period("M").dt.to_timestamp(),
        "medicine_id": txt(df["MedicineID"]),
        "request_status": status,
        "list_status": txt(df["FormularyStatus"]).replace(LIST_STATUS),
        "forecast": num(df["ForecastDemandPacks"]),
        "requested": num(df["RequestedQuantityPacks"]),
        "consumed": num(df["ConsumedQuantityPacks"]),
        "unfulfilled": num(df["UnfulfilledDemandPacks"]).fillna(0),
        "closing_stock": num(df["ClosingStockPacks"]),
    })
    return pd.concat([out, place(df["City"], df["State"], df["CountryCode"])], axis=1)


DDL = """
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER, full_date DATE, year SMALLINT, quarter VARCHAR,
    month_number TINYINT, month_name VARCHAR, day TINYINT, day_name VARCHAR,
    is_weekend VARCHAR, season VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_medicine (
    medicine_key INTEGER, medicine_id VARCHAR, internal_sku VARCHAR, gtin14 VARCHAR,
    med_name VARCHAR, brand_name VARCHAR, disease_category VARCHAR, icd10_category VARCHAR,
    therapeutic_class VARCHAR, dose_form_strength VARCHAR, route VARCHAR, pack_size SMALLINT,
    prescription_class VARCHAR, controlled_flag VARCHAR, cold_storage_flag VARCHAR,
    product_status VARCHAR, effective_from DATE, effective_to DATE, is_current VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_pharmacy (
    pharmacy_key INTEGER, pharmacy_id VARCHAR, pharmacy_gln VARCHAR, pharmacy_name VARCHAR,
    pharmacy_type VARCHAR, hospital_id VARCHAR, effective_from DATE, effective_to DATE,
    is_current VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_hospital (
    hospital_key INTEGER, hospital_id VARCHAR, hospital_gln VARCHAR, hospital_name VARCHAR,
    hospital_type VARCHAR, hospital_pharmacy_id VARCHAR, trauma_level VARCHAR,
    licensed_beds SMALLINT, bed_size_band VARCHAR, icu_beds SMALLINT,
    occupancy_pct DECIMAL(5,2), catchment_population INTEGER,
    effective_from DATE, effective_to DATE, is_current VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_location (
    location_key INTEGER, city VARCHAR, state_code VARCHAR, state_name VARCHAR,
    region VARCHAR, country VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_sales_junk (
    sales_junk_key INTEGER, sales_channel VARCHAR, customer_segment VARCHAR,
    payer_type VARCHAR, payment_method VARCHAR, promotion_code VARCHAR,
    rx_required VARCHAR, return_flag VARCHAR, sale_status VARCHAR,
    online_delivery_status VARCHAR, expiry_band VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_demand_junk (
    demand_junk_key INTEGER, request_status VARCHAR, list_status VARCHAR
);
CREATE TABLE IF NOT EXISTS fact_pharmacy_sales (
    sales_key BIGINT, sales_date_key INTEGER, delivery_date_key INTEGER,
    medicine_key INTEGER, pharmacy_key INTEGER, pharmacy_location_key INTEGER,
    sales_junk_key INTEGER, sales_transaction_id VARCHAR, pharmacy_order_id VARCHAR,
    pharmacy_delivery_id VARCHAR, prescription_id VARCHAR, warehouse_lot_id VARCHAR,
    production_batch_id VARCHAR, quantity_sold_packs INTEGER,
    net_sales_amount DECIMAL(12,2), discount_amount DECIMAL(12,2),
    cost_of_goods_sold DECIMAL(12,2), returned_quantity_packs INTEGER
);
CREATE TABLE IF NOT EXISTS fact_hospital_demand (
    demand_key BIGINT, month_date_key INTEGER, hospital_key INTEGER,
    hospital_location_key INTEGER, medicine_key INTEGER, demand_junk_key INTEGER,
    hospital_demand_record_id VARCHAR, forecast_demand_packs INTEGER,
    requested_quantity_packs INTEGER, consumed_quantity_packs INTEGER,
    unfulfilled_demand_packs INTEGER, closing_stock_packs INTEGER
);
CREATE OR REPLACE VIEW dim_sale_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_delivery_date AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_demand_month AS SELECT * FROM dim_date;
CREATE OR REPLACE VIEW dim_pharmacy_location AS SELECT * FROM dim_location;
CREATE OR REPLACE VIEW dim_hospital_location AS SELECT * FROM dim_location
"""

DATE_SQL = """
DELETE FROM dim_date;
INSERT INTO dim_date
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER), d, year(d), 'Q' || quarter(d),
       month(d), monthname(d), day(d), dayname(d),
       CASE WHEN dayofweek(d) IN (0, 6) THEN 'Y' ELSE 'N' END,
       CASE
           WHEN month(d) IN (12, 1, 2) THEN 'Winter'
           WHEN month(d) IN (3, 4, 5) THEN 'Spring'
           WHEN month(d) IN (6, 7, 8) THEN 'Summer'
           ELSE 'Fall'
       END
FROM (SELECT CAST(unnest(generate_series(DATE '2023-01-01', DATE '2025-12-31', INTERVAL 1 DAY)) AS DATE) AS d)
"""


def run_sql(con, script: str):
    for stmt in script.split(";"):
        if stmt.strip():
            con.execute(stmt)


def scd_load(con, dim: str, key: str, nk: str, src: str, type1: list[str], type2: list[str]):
    cols = [nk] + type1 + type2
    names = ", ".join(cols)
    picked = ", ".join(f"s.{c}" for c in cols)
    changed = " OR ".join(f"{dim}.{c} IS DISTINCT FROM s.{c}" for c in type2)

    if type1:
        sets = ", ".join(f"{c} = s.{c}" for c in type1)
        con.execute(f"UPDATE {dim} SET {sets} FROM {src} s WHERE {dim}.{nk} = s.{nk}")

    con.execute(
        f"""
        UPDATE {dim}
        SET effective_to = current_date, is_current = 'N'
        FROM {src} s
        WHERE {dim}.{nk} = s.{nk} AND {dim}.is_current = 'Y' AND ({changed})
        """
    )

    con.execute(
        f"""
        INSERT INTO {dim} ({key}, {names}, effective_from, effective_to, is_current)
        SELECT (SELECT coalesce(max({key}), 0) FROM {dim}) + row_number() OVER (ORDER BY s.{nk}),
               {picked},
               CASE
                   WHEN EXISTS (SELECT 1 FROM {dim} x WHERE x.{nk} = s.{nk}) THEN current_date
                   ELSE coalesce(CAST(s.effective_from AS DATE), DATE '2023-01-01')
               END,
               DATE '9999-12-31',
               'Y'
        FROM {src} s
        WHERE NOT EXISTS (SELECT 1 FROM {dim} y WHERE y.{nk} = s.{nk} AND y.is_current = 'Y')
        """
    )


def add_combos(con, dim: str, key: str, src: str, cols: list[str]):
    names = ", ".join(cols)
    con.execute(
        f"""
        INSERT INTO {dim} ({key}, {names})
        SELECT (SELECT coalesce(max({key}), 0) FROM {dim}) + row_number() OVER (ORDER BY {names}),
               {names}
        FROM (SELECT DISTINCT {names} FROM {src} EXCEPT SELECT {names} FROM {dim})
        """
    )


def same(a: str, b: str, cols: list[str]) -> str:
    return " AND ".join(f"{a}.{c} = {b}.{c}" for c in cols)


def log_validation(name: str, total: int, valid: int):
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO ops.validation_log(table_name, total_rows, valid_rows, rejected_rows) "
                "VALUES (:n, :t, :v, :r)"
            ),
            {"n": name, "t": int(total), "v": int(valid), "r": int(total - valid)},
        )


def load_raw_tables() -> dict[str, pd.DataFrame]:
    data = {}
    with engine.connect() as c:
        for k, tbl in TABLES.items():
            existing_cols = {
                row[0]
                for row in c.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = :s AND table_name = :t"
                    ),
                    {"s": RAW_SCHEMA, "t": tbl},
                ).fetchall()
            }
            cols_to_read = [col for col in NEEDED[k] if col in existing_cols]
            data[k] = pd.read_sql_table(tbl, engine, schema=RAW_SCHEMA, columns=cols_to_read)
    return data


def run(staging: dict[str, pd.DataFrame] | None = None):
    init_db()
    os.makedirs(os.path.dirname(DUCKDB_PATH), exist_ok=True)
    staging = staging or load_raw_tables()

    mdf = clean_master(staging["master"])
    sdf = clean_sales(staging["sales"])
    hdf = clean_hospital(staging["hospital"])

    pharm = sdf.sort_values("sales_date").drop_duplicates("pharmacy_id", keep="last")[
        ["pharmacy_id", "pharmacy_gln", "pharmacy_name", "pharmacy_type", "hospital_id"]
    ].copy()
    pharm["effective_from"] = pd.NaT

    hosp = hdf.sort_values("month_date").drop_duplicates("hospital_id", keep="last")[
        [
            "hospital_id", "hospital_gln", "hospital_name", "hospital_type",
            "hospital_pharmacy_id", "trauma_level", "licensed_beds", "bed_size_band",
            "icu_beds", "occupancy_pct", "catchment_population",
        ]
    ].copy()
    hosp["effective_from"] = pd.NaT

    locs = pd.concat([sdf[LOC_COLS], hdf[LOC_COLS]]).drop_duplicates()

    con = duckdb.connect(DUCKDB_PATH)
    try:
        run_sql(con, DDL)
        run_sql(con, DATE_SQL)

        for name, df in [("m", mdf), ("s", sdf), ("h", hdf), ("p", pharm), ("hp", hosp), ("loc", locs)]:
            con.register(name, df)

        scd_load(
            con, "dim_medicine", "medicine_key", "medicine_id", "m",
            ["internal_sku", "gtin14", "med_name", "brand_name", "icd10_category", "dose_form_strength", "route", "cold_storage_flag"],
            ["disease_category", "therapeutic_class", "pack_size", "prescription_class", "controlled_flag", "product_status"],
        )
        scd_load(
            con, "dim_pharmacy", "pharmacy_key", "pharmacy_id", "p",
            ["pharmacy_gln", "pharmacy_name", "hospital_id"],
            ["pharmacy_type"],
        )
        scd_load(
            con, "dim_hospital", "hospital_key", "hospital_id", "hp",
            ["hospital_gln", "hospital_name", "hospital_pharmacy_id", "trauma_level", "licensed_beds", "bed_size_band", "icu_beds", "occupancy_pct", "catchment_population"],
            ["hospital_type"],
        )
        add_combos(con, "dim_location", "location_key", "loc", LOC_COLS)
        add_combos(con, "dim_sales_junk", "sales_junk_key", "s", SALES_JUNK)
        add_combos(con, "dim_demand_junk", "demand_junk_key", "h", DEMAND_JUNK)

        # Validation rules
        con.execute(
            """
            CREATE OR REPLACE TEMP TABLE s_ok AS
            SELECT * FROM s
            WHERE qty > 0 AND net_sales IS NOT NULL AND sales_id <> ''
              AND medicine_id <> '' AND pharmacy_id <> ''
              AND sales_date BETWEEN DATE '2023-01-01' AND DATE '2025-12-31'
            """
        )
        con.execute(
            """
            CREATE OR REPLACE TEMP TABLE h_ok AS
            SELECT * FROM h
            WHERE record_id <> '' AND forecast >= 0 AND requested >= 0
              AND consumed >= 0 AND closing_stock >= 0
              AND month_date BETWEEN DATE '2023-01-01' AND DATE '2025-12-31'
            """
        )

        s_valid = con.execute("SELECT count(*) FROM s_ok").fetchone()[0]
        h_valid = con.execute("SELECT count(*) FROM h_ok").fetchone()[0]
        log_validation("sales", len(sdf), s_valid)
        log_validation("hospital", len(hdf), h_valid)

        # Incremental fact loads (idempotent by transaction/record ID)
        con.execute(
            f"""
            INSERT INTO fact_pharmacy_sales
            SELECT (SELECT coalesce(max(sales_key), 0) FROM fact_pharmacy_sales) + row_number() OVER (ORDER BY s.sales_id),
                   CAST(strftime(s.sales_date, '%Y%m%d') AS INTEGER),
                   CASE WHEN s.delivery_date BETWEEN DATE '2023-01-01' AND DATE '2025-12-31'
                        THEN CAST(strftime(s.delivery_date, '%Y%m%d') AS INTEGER) END,
                   m.medicine_key, p.pharmacy_key, l.location_key, j.sales_junk_key,
                   s.sales_id, s.pharmacy_order_id, s.pharmacy_delivery_id,
                   s.prescription_id, s.warehouse_lot_id, s.production_batch_id,
                   s.qty, s.net_sales, s.discount, s.cogs, s.returned_qty
            FROM s_ok s
            JOIN dim_medicine m ON m.medicine_id = s.medicine_id AND m.is_current = 'Y'
            JOIN dim_pharmacy p ON p.pharmacy_id = s.pharmacy_id AND p.is_current = 'Y'
            JOIN dim_location l ON l.city = s.city AND l.state_code = s.state_code
            JOIN dim_sales_junk j ON {same('j', 's', SALES_JUNK)}
            WHERE NOT EXISTS (SELECT 1 FROM fact_pharmacy_sales f WHERE f.sales_transaction_id = s.sales_id)
            """
        )

        con.execute(
            f"""
            INSERT INTO fact_hospital_demand
            SELECT (SELECT coalesce(max(demand_key), 0) FROM fact_hospital_demand) + row_number() OVER (ORDER BY h.record_id),
                   CAST(strftime(h.month_date, '%Y%m%d') AS INTEGER),
                   hd.hospital_key, l.location_key, m.medicine_key, j.demand_junk_key,
                   h.record_id, h.forecast, h.requested, h.consumed, h.unfulfilled, h.closing_stock
            FROM h_ok h
            JOIN dim_hospital hd ON hd.hospital_id = h.hospital_id AND hd.is_current = 'Y'
            JOIN dim_location l ON l.city = h.city AND l.state_code = h.state_code
            JOIN dim_medicine m ON m.medicine_id = h.medicine_id AND m.is_current = 'Y'
            JOIN dim_demand_junk j ON {same('j', 'h', DEMAND_JUNK)}
            WHERE NOT EXISTS (SELECT 1 FROM fact_hospital_demand f WHERE f.hospital_demand_record_id = h.record_id)
            """
        )
        print(f"[TRANSFORM DONE] sales_valid={s_valid}/{len(sdf)} hospital_valid={h_valid}/{len(hdf)}")
    finally:
        con.close()


if __name__ == "__main__":
    run()
