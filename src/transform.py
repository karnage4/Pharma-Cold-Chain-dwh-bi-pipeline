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

SALES_JUNK = [
    "customer_segment",
    "payer_type",
    "payment_method",
    "promo_applied_flag",
    "prescription_required_flag",
    "sale_status",
    "expiry_band_at_sale",
    "ecommerce_delivery_status",
    "delivery_otif_flag",
    "return_flag",
    "sales_channel",
]
DEMAND_JUNK = [
    "medication_request_status",
    "formulary_status",
    "stockout_occurred_flag",
]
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
        "RouteOfAdministration", "PackSize", "PrescriptionClass", "ColdChainFlag",
        "ShelfLifeMonths", "WholesalePriceUSD", "RecommendedRetailPriceUSD",
        "EffectiveFromDate", "_loaded_at_utc",
    ],
    "sales": [
        "SalesTransactionID", "SalesDate", "SalesChannel", "PharmacyID", "PharmacyGLN",
        "PharmacyName", "PharmacyType", "HospitalID", "PharmacyCity", "PharmacyState",
        "CountryCode", "PharmacyDeliveryDate", "DeliveryOTIFFlag", "MedicineID", "GTIN14",
        "CustomerSegment", "PayerType", "PaymentMethod", "PromotionCode",
        "PrescriptionRequiredFlag", "ReturnFlag", "SaleStatus", "EcommerceDeliveryStatus",
        "DaysToExpiryAtSale", "QuantitySoldPacks", "GrossSalesAmountUSD",
        "DiscountAmountUSD", "NetSalesAmountUSD", "CostOfGoodsSoldUSD",
        "GrossMarginUSD", "ReturnedQuantityPacks", "_loaded_at_utc",
    ],
    "hospital": [
        "HospitalDemandRecordID", "HospitalID", "HospitalGLN", "HospitalName",
        "HospitalType", "HospitalPharmacyID", "LicensedBeds", "ICUBeds",
        "AverageOccupancyRatePct", "TraumaLevel", "CatchmentPopulation", "City",
        "State", "CountryCode", "DemandMonth", "MedicineID",
        "MedicationRequestStatus", "FormularyStatus", "ForecastDemandPacks",
        "RequestedQuantityPacks", "ConsumedQuantityPacks", "UnfulfilledDemandPacks",
        "ClosingStockPacks", "StockoutDays", "WastageQuantityPacks", "_loaded_at_utc",
    ],
}


def txt(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.strip()


def yn(s: pd.Series, yes: str = "Y", no: str = "N") -> pd.Series:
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
    c = txt(country).replace({"US": "United States", "": "United States"})
    st = txt(state).str.upper()
    return pd.DataFrame({
        "city": txt(city).str.title(),
        "state_code": st,
        "state_name": st.map(STATE_NAME).fillna("Unknown"),
        "region": st.map(STATE_REGION).fillna("Unknown"),
        "country": c,
    })


def clean_master(raw: pd.DataFrame, sales_raw: pd.DataFrame | None = None) -> pd.DataFrame:
    df = latest(raw, "MedicineID")
    form = txt(df["DosageForm"])
    code = form.str.lower().map(FORMS).fillna(form.str.upper().str[:3])
    strength = txt(df["Strength"])
    shelf_raw = num(df["ShelfLifeMonths"])
    median_shelf = int(shelf_raw[shelf_raw > 0].median()) if (shelf_raw > 0).any() else 24
    shelf = shelf_raw.where(shelf_raw > 0, median_shelf).astype("Int64")

    brand = txt(df["FictionalBrandName"]).replace({"": "Generic / Unbranded"})
    icd10 = txt(df["ICD10Category"]).str.upper().replace({"": "UNKNOWN"})
    rx_class = txt(df["PrescriptionClass"]).replace({
        "Rx": "Rx Only",
        "Prescription": "Rx Only",
        "OTC": "OTC",
        "Over the counter": "OTC",
    })

    med_ids = txt(df["MedicineID"]).str.upper()
    gtin = txt(df["GTIN14"]).str.replace(r"\.0$", "", regex=True)

    # Recover exact 14-digit GTIN14 from 05_pharmacy_sales when 01_master_data was float-rounded
    if sales_raw is not None and "GTIN14" in sales_raw.columns and "MedicineID" in sales_raw.columns:
        s_gtin = pd.DataFrame({
            "mid": txt(sales_raw["MedicineID"]).str.upper(),
            "g": txt(sales_raw["GTIN14"]).str.replace(r"\.0$", "", regex=True),
        })
        s_gtin = s_gtin[(s_gtin["g"] != "") & (~s_gtin["g"].str.endswith("0000000"))].drop_duplicates("mid")
        gtin_map = s_gtin.set_index("mid")["g"]
        rounded_mask = gtin.str.endswith("0000000") | (gtin == "")
        recovered = med_ids.map(gtin_map)
        gtin = gtin.where(~(rounded_mask & recovered.notna()), recovered)

    gtin = gtin.str.zfill(14)

    return pd.DataFrame({
        "medicine_id": med_ids,
        "internal_sku": txt(df["InternalSKU"]).str.upper(),
        "gtin14": gtin,
        "med_name": txt(df["GenericName"]).str.title(),
        "fictional_brand_name": brand,
        "disease_category": txt(df["DiseaseCategory"]).str.title(),
        "icd10_category": icd10,
        "therapeutic_class": txt(df["TherapeuticClass"]).str.title(),
        "dosage_form": form.str.title(),
        "strength": strength,
        "dosage_strength_label": (code + " " + strength).str.strip(),
        "route_of_administration": txt(df["RouteOfAdministration"]).str.title(),
        "pack_size": num(df["PackSize"]).astype("Int64"),
        "prescription_class": rx_class,
        "cold_chain_flag": yn(df["ColdChainFlag"], "Y", "N"),
        "shelf_life_months": shelf,
        "wholesale_price_usd": num(df["WholesalePriceUSD"]).round(2),
        "recommended_sales_price_usd": num(df["RecommendedRetailPriceUSD"]).round(2),
        "effective_from": to_date(df["EffectiveFromDate"]),
    })


def clean_sales(raw: pd.DataFrame, mdf: pd.DataFrame) -> pd.DataFrame:
    df = latest(raw, "SalesTransactionID")

    # ExpiryBandAtSale per final Excel: <90 Days (Critical), 90-180 Days, >180 Days (Safe)
    days = num(df["DaysToExpiryAtSale"])
    band = pd.Series(">180 Days (Safe)", index=df.index)
    band[days < 90] = "<90 Days (Critical)"
    band[(days >= 90) & (days <= 180)] = "90-180 Days"
    band[days.isna()] = "N/A"

    promo_raw = txt(df["PromotionCode"])
    promo_flag = (~promo_raw.str.lower().isin(["", "none", "nan"])).map({True: "Y", False: "N"})

    # Derive standardized 3-way SalesChannel per final Excel
    raw_ch = txt(df["SalesChannel"]).str.lower()
    raw_ptype = txt(df["PharmacyType"])
    hosp_id = txt(df["HospitalID"])
    channel = pd.Series("In-Store Retail", index=df.index)
    channel[(raw_ptype.str.lower().str.contains("hospital")) | (hosp_id != "")] = "Hospital Dispensary"
    channel[raw_ch.str.contains("ecom|online")] = "Online E-Commerce"

    ecom_status = txt(df["EcommerceDeliveryStatus"]).replace({"": "N/A - In-Store"})
    ecom_status = ecom_status.where(channel == "Online E-Commerce", "N/A - In-Store")

    gln = txt(df["PharmacyGLN"]).str.zfill(13).replace({"0000000000000": "UNKNOWN"}) if "PharmacyGLN" in df.columns else "UNKNOWN"
    otif = yn(df["DeliveryOTIFFlag"], "Y", "N") if "DeliveryOTIFFlag" in df.columns else "Y"

    qty = num(df["QuantitySoldPacks"])
    net_sales = num(df["NetSalesAmountUSD"]).round(2)
    discount = num(df["DiscountAmountUSD"]).fillna(0).round(2)
    cogs = num(df["CostOfGoodsSoldUSD"]).round(2)
    gross_sales = num(df["GrossSalesAmountUSD"]).round(2) if "GrossSalesAmountUSD" in df.columns else (net_sales + discount).round(2)
    gross_sales = gross_sales.fillna((net_sales + discount).round(2))
    gross_margin = num(df["GrossMarginUSD"]).round(2) if "GrossMarginUSD" in df.columns else (net_sales - cogs).round(2)
    gross_margin = gross_margin.fillna((net_sales - cogs).round(2))

    price_map = mdf.set_index("medicine_id")[["wholesale_price_usd", "recommended_sales_price_usd"]]
    med_ids = txt(df["MedicineID"]).str.upper()

    out = pd.DataFrame({
        "sales_id": txt(df["SalesTransactionID"]),
        "sales_date": to_date(df["SalesDate"]),
        "delivery_date": to_date(df["PharmacyDeliveryDate"]),
        "medicine_id": med_ids,
        "pharmacy_id": txt(df["PharmacyID"]).str.upper(),
        "pharmacy_gln": gln,
        "pharmacy_name": txt(df["PharmacyName"]).str.title(),
        "pharmacy_type": raw_ptype.str.title(),
        "qty": qty,
        "returned_qty": num(df["ReturnedQuantityPacks"]).fillna(0),
        "gross_sales": gross_sales,
        "discount": discount,
        "net_sales": net_sales,
        "cogs": cogs,
        "gross_margin": gross_margin,
        "wholesale_price_usd": med_ids.map(price_map["wholesale_price_usd"]).round(2),
        "recommended_sales_price_usd": med_ids.map(price_map["recommended_sales_price_usd"]).round(2),
        "customer_segment": txt(df["CustomerSegment"]).str.title().replace({"": "General Retail"}),
        "payer_type": txt(df["PayerType"]).replace({"": "Self-Pay"}),
        "payment_method": txt(df["PaymentMethod"]).replace({"": "Cash"}),
        "promo_applied_flag": promo_flag,
        "prescription_required_flag": yn(df["PrescriptionRequiredFlag"], "Y", "N"),
        "sale_status": txt(df["SaleStatus"]).replace({"": "Completed"}),
        "expiry_band_at_sale": band,
        "ecommerce_delivery_status": ecom_status,
        "delivery_otif_flag": otif,
        "return_flag": yn(df["ReturnFlag"], "Y", "N"),
        "sales_channel": channel,
    })
    return pd.concat([out, place(df["PharmacyCity"], df["PharmacyState"], df["CountryCode"])], axis=1)


def clean_hospital(raw: pd.DataFrame) -> pd.DataFrame:
    df = latest(raw, "HospitalDemandRecordID")
    beds = num(df["LicensedBeds"]).fillna(0).clip(lower=0).astype("Int64")
    icu = num(df["ICUBeds"]).fillna(0).clip(lower=0).astype("Int64")
    icu = pd.Series([min(i, b) for i, b in zip(icu, beds)], index=df.index, dtype="Int64")

    stockout_days = num(df["StockoutDays"]).fillna(0).clip(lower=0, upper=31).astype("Int64") if "StockoutDays" in df.columns else pd.Series(0, index=df.index, dtype="Int64")
    wastage = num(df["WastageQuantityPacks"]).fillna(0).clip(lower=0).astype("Int64") if "WastageQuantityPacks" in df.columns else pd.Series(0, index=df.index, dtype="Int64")
    occ = num(df["AverageOccupancyRatePct"]).fillna(0).clip(lower=0, upper=100).round(2)

    stockout_flag = (stockout_days > 0).map({True: "Y", False: "N"})
    gln = txt(df["HospitalGLN"]).str.zfill(13).replace({"0000000000000": "UNKNOWN"}) if "HospitalGLN" in df.columns else "UNKNOWN"
    formulary = txt(df["FormularyStatus"]).replace({
        "Formulary": "On Formulary",
        "Non-formulary exception": "Non-Formulary",
        "Restricted": "On Formulary",
    })

    out = pd.DataFrame({
        "record_id": txt(df["HospitalDemandRecordID"]),
        "hospital_id": txt(df["HospitalID"]).str.upper(),
        "hospital_gln": gln,
        "hospital_name": txt(df["HospitalName"]).str.title(),
        "hospital_type": txt(df["HospitalType"]).str.title(),
        "hospital_pharmacy_id": txt(df["HospitalPharmacyID"]).str.upper().replace({"": "NONE"}),
        "licensed_beds": beds,
        "icu_beds": icu,
        "average_occupancy_rate_pct": occ,
        "trauma_level": txt(df["TraumaLevel"]).replace({"": "Non-Trauma"}),
        "catchment_population": num(df["CatchmentPopulation"]).fillna(0).astype("Int64"),
        "month_date": to_date(df["DemandMonth"]).dt.to_period("M").dt.to_timestamp(),
        "medicine_id": txt(df["MedicineID"]).str.upper(),
        "medication_request_status": txt(df["MedicationRequestStatus"]).replace({"": "Completed"}),
        "formulary_status": formulary,
        "stockout_occurred_flag": stockout_flag,
        "forecast": num(df["ForecastDemandPacks"]).fillna(0),
        "requested": num(df["RequestedQuantityPacks"]).fillna(0),
        "consumed": num(df["ConsumedQuantityPacks"]).fillna(0),
        "unfulfilled": num(df["UnfulfilledDemandPacks"]).fillna(0),
        "closing_stock": num(df["ClosingStockPacks"]).fillna(0),
        "stockout_days": stockout_days,
        "wastage_quantity_packs": wastage,
        "occupancy_rate_pct": occ,
    })
    return pd.concat([out, place(df["City"], df["State"], df["CountryCode"])], axis=1)


DDL = """
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER, full_date DATE, day_of_week VARCHAR, week_of_year TINYINT,
    month_number TINYINT, month_name VARCHAR, quarter VARCHAR, year SMALLINT,
    season VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_medicine (
    medicine_key INTEGER, medicine_id VARCHAR, internal_sku VARCHAR, gtin14 VARCHAR,
    med_name VARCHAR, fictional_brand_name VARCHAR, disease_category VARCHAR,
    icd10_category VARCHAR, therapeutic_class VARCHAR, dosage_form VARCHAR,
    strength VARCHAR, dosage_strength_label VARCHAR, route_of_administration VARCHAR,
    pack_size SMALLINT, prescription_class VARCHAR, cold_chain_flag VARCHAR,
    shelf_life_months SMALLINT, effective_from DATE, effective_to DATE, is_current VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_pharmacy (
    pharmacy_key INTEGER, pharmacy_id VARCHAR, pharmacy_gln VARCHAR,
    pharmacy_name VARCHAR, pharmacy_type VARCHAR,
    effective_from DATE, effective_to DATE, is_current VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_hospital (
    hospital_key INTEGER, hospital_id VARCHAR, hospital_gln VARCHAR,
    hospital_name VARCHAR, hospital_type VARCHAR, hospital_pharmacy_id VARCHAR,
    licensed_beds SMALLINT, icu_beds SMALLINT, average_occupancy_rate_pct DECIMAL(5,2),
    trauma_level VARCHAR, catchment_population INTEGER,
    effective_from DATE, effective_to DATE, is_current VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_location (
    location_key INTEGER, city VARCHAR, state_code VARCHAR, state_name VARCHAR,
    region VARCHAR, country VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_sales_junk (
    sales_junk_key INTEGER, customer_segment VARCHAR, payer_type VARCHAR,
    payment_method VARCHAR, promo_applied_flag VARCHAR, prescription_required_flag VARCHAR,
    sale_status VARCHAR, expiry_band_at_sale VARCHAR, ecommerce_delivery_status VARCHAR,
    delivery_otif_flag VARCHAR, return_flag VARCHAR, sales_channel VARCHAR
);
CREATE TABLE IF NOT EXISTS dim_demand_junk (
    demand_junk_key INTEGER, medication_request_status VARCHAR,
    formulary_status VARCHAR, stockout_occurred_flag VARCHAR
);
CREATE TABLE IF NOT EXISTS fact_pharmacy_sales (
    pharmacy_sales_key BIGINT, medicine_key INTEGER, pharmacy_key INTEGER,
    location_key INTEGER, sales_date_key INTEGER, delivery_date_key INTEGER,
    sales_junk_key INTEGER, sales_transaction_id VARCHAR,
    quantity_sold_packs INTEGER, returned_quantity_packs INTEGER,
    gross_sales_amount_usd DECIMAL(12,2), discount_amount_usd DECIMAL(12,2),
    net_sales_amount_usd DECIMAL(12,2), cost_of_goods_sold_usd DECIMAL(12,2),
    gross_margin_usd DECIMAL(12,2), wholesale_price_usd DECIMAL(10,2),
    recommended_sales_price_usd DECIMAL(10,2)
);
CREATE TABLE IF NOT EXISTS fact_hospital_demand (
    demand_key BIGINT, hospital_key INTEGER, medicine_key INTEGER,
    demand_month_date_key INTEGER, location_key INTEGER, demand_junk_key INTEGER,
    hospital_demand_record_id VARCHAR, forecast_demand_packs INTEGER,
    requested_quantity_packs INTEGER, consumed_quantity_packs INTEGER,
    unfulfilled_demand_packs INTEGER, closing_stock_packs INTEGER,
    stockout_days INTEGER, wastage_quantity_packs INTEGER,
    occupancy_rate_pct DECIMAL(5,2)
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
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER),
       d,
       dayname(d),
       weekofyear(d),
       month(d),
       monthname(d),
       'Q' || quarter(d),
       year(d),
       CASE
           WHEN month(d) IN (12, 1, 2) THEN 'Winter/Flu'
           WHEN month(d) IN (3, 4, 5) THEN 'Spring'
           WHEN month(d) IN (6, 7, 8) THEN 'Summer'
           ELSE 'Autumn'
       END
FROM (SELECT CAST(unnest(generate_series(DATE '2023-01-01', DATE '2026-12-31', INTERVAL 1 DAY)) AS DATE) AS d)
"""


def run_sql(con, script: str):
    for stmt in script.split(";"):
        if stmt.strip():
            con.execute(stmt)


def scd_load(con, dim: str, key: str, nk: str, src: str, type0: list[str], type1: list[str], type2: list[str]):
    """
    Implements true SCD Type 0 + Type 1 + Type 2 matching DWH_Template_KHR.xlsx:
      - Type 0 (Fixed): inserted on first load and NEVER overwritten.
      - Type 1 (Overwrite): updated in place across existing rows.
      - Type 2 (Track History): expires active row (effective_to = current_date, is_current = 'N')
        and inserts a new active version (is_current = 'Y') with a new surrogate key.
    """
    cols = [nk] + type0 + type1 + type2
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

    mdf = clean_master(staging["master"], staging.get("sales"))
    sdf = clean_sales(staging["sales"], mdf)
    hdf = clean_hospital(staging["hospital"])

    pharm = sdf.sort_values("sales_date").drop_duplicates("pharmacy_id", keep="last")[
        ["pharmacy_id", "pharmacy_gln", "pharmacy_name", "pharmacy_type"]
    ].copy()
    pharm["effective_from"] = pd.NaT

    hosp = hdf.sort_values("month_date").drop_duplicates("hospital_id", keep="last")[
        [
            "hospital_id", "hospital_gln", "hospital_name", "hospital_type",
            "hospital_pharmacy_id", "licensed_beds", "icu_beds",
            "average_occupancy_rate_pct", "trauma_level", "catchment_population",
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

        # True SCD Type 0 (fixed) / Type 1 (overwrite) / Type 2 (track history) per DWH_Template_KHR.xlsx
        scd_load(
            con, "dim_medicine", "medicine_key", "medicine_id", "m",
            type0=["internal_sku", "gtin14", "dosage_form", "strength", "route_of_administration"],
            type1=["med_name", "fictional_brand_name", "icd10_category", "dosage_strength_label"],
            type2=["disease_category", "therapeutic_class", "pack_size", "prescription_class", "cold_chain_flag", "shelf_life_months"],
        )
        scd_load(
            con, "dim_pharmacy", "pharmacy_key", "pharmacy_id", "p",
            type0=["pharmacy_gln"],
            type1=["pharmacy_name"],
            type2=["pharmacy_type"],
        )
        scd_load(
            con, "dim_hospital", "hospital_key", "hospital_id", "hp",
            type0=["hospital_gln"],
            type1=["hospital_name", "hospital_pharmacy_id", "average_occupancy_rate_pct", "catchment_population"],
            type2=["hospital_type", "licensed_beds", "icu_beds", "trauma_level"],
        )
        add_combos(con, "dim_location", "location_key", "loc", LOC_COLS)
        add_combos(con, "dim_sales_junk", "sales_junk_key", "s", SALES_JUNK)
        add_combos(con, "dim_demand_junk", "demand_junk_key", "h", DEMAND_JUNK)

        # Comprehensive Data Validation Gates (Master, Sales, Hospital) logged to ops.validation_log
        con.execute(
            """
            CREATE OR REPLACE TEMP TABLE m_ok AS
            SELECT * FROM m
            WHERE medicine_id <> '' AND internal_sku <> ''
              AND regexp_matches(gtin14, '^[0-9]{14}$')
              AND pack_size > 0 AND shelf_life_months > 0
              AND wholesale_price_usd > 0 AND recommended_sales_price_usd > 0
            """
        )
        con.execute(
            """
            CREATE OR REPLACE TEMP TABLE s_ok AS
            SELECT * FROM s
            WHERE sales_id <> '' AND medicine_id <> '' AND pharmacy_id <> ''
              AND qty > 0
              AND returned_qty >= 0 AND returned_qty <= qty
              AND gross_sales > 0 AND net_sales > 0
              AND discount >= 0 AND cogs >= 0
              AND (wholesale_price_usd IS NULL OR wholesale_price_usd > 0)
              AND (recommended_sales_price_usd IS NULL OR recommended_sales_price_usd > 0)
              AND sales_date BETWEEN DATE '2023-01-01' AND DATE '2026-12-31'
              AND (delivery_date IS NULL OR delivery_date <= sales_date)
            """
        )
        con.execute(
            """
            CREATE OR REPLACE TEMP TABLE h_ok AS
            SELECT * FROM h
            WHERE record_id <> '' AND hospital_id <> '' AND medicine_id <> ''
              AND forecast >= 0 AND requested >= 0 AND consumed >= 0
              AND unfulfilled >= 0 AND closing_stock >= 0 AND wastage_quantity_packs >= 0
              AND stockout_days BETWEEN 0 AND 31
              AND occupancy_rate_pct BETWEEN 0 AND 100
              AND month_date BETWEEN DATE '2023-01-01' AND DATE '2026-12-31'
            """
        )

        m_valid = con.execute("SELECT count(*) FROM m_ok").fetchone()[0]
        s_valid = con.execute("SELECT count(*) FROM s_ok").fetchone()[0]
        h_valid = con.execute("SELECT count(*) FROM h_ok").fetchone()[0]
        log_validation("master", len(mdf), m_valid)
        log_validation("sales", len(sdf), s_valid)
        log_validation("hospital", len(hdf), h_valid)

        # Incremental fact loads (idempotent by natural transaction/record ID)
        con.execute(
            f"""
            INSERT INTO fact_pharmacy_sales
            SELECT (SELECT coalesce(max(pharmacy_sales_key), 0) FROM fact_pharmacy_sales) + row_number() OVER (ORDER BY s.sales_id),
                   m.medicine_key, p.pharmacy_key, l.location_key,
                   CAST(strftime(s.sales_date, '%Y%m%d') AS INTEGER),
                   CASE WHEN s.delivery_date BETWEEN DATE '2023-01-01' AND DATE '2026-12-31'
                        THEN CAST(strftime(s.delivery_date, '%Y%m%d') AS INTEGER) END,
                   j.sales_junk_key,
                   s.sales_id,
                   s.qty, s.returned_qty,
                   s.gross_sales, s.discount, s.net_sales, s.cogs, s.gross_margin,
                   s.wholesale_price_usd, s.recommended_sales_price_usd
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
                   hd.hospital_key, m.medicine_key,
                   CAST(strftime(h.month_date, '%Y%m%d') AS INTEGER),
                   l.location_key, j.demand_junk_key,
                   h.record_id,
                   h.forecast, h.requested, h.consumed, h.unfulfilled,
                   h.closing_stock, h.stockout_days, h.wastage_quantity_packs,
                   h.occupancy_rate_pct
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
