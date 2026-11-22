import duckdb
import pandas as pd
from sqlalchemy import text
from proj_config import DUCKDB_PATH
from proj_db import engine
import transform


def test_dimensional_model():
    print("=== STEP 4: TRANSFORMATION & DIMENSIONAL MODELING TESTS ===")

    # 1. Verify idempotency (re-running transform.run() creates 0 duplicate rows)
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    before_sales = con.execute("SELECT count(*) FROM fact_pharmacy_sales").fetchone()[0]
    before_hosp = con.execute("SELECT count(*) FROM fact_hospital_demand").fetchone()[0]
    before_med = con.execute("SELECT count(*) FROM dim_medicine").fetchone()[0]
    con.close()

    transform.run()

    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    after_sales = con.execute("SELECT count(*) FROM fact_pharmacy_sales").fetchone()[0]
    after_hosp = con.execute("SELECT count(*) FROM fact_hospital_demand").fetchone()[0]
    after_med = con.execute("SELECT count(*) FROM dim_medicine").fetchone()[0]
    assert (before_sales, before_hosp, before_med) == (after_sales, after_hosp, after_med), (
        f"Idempotency failed: before={(before_sales, before_hosp, before_med)} after={(after_sales, after_hosp, after_med)}"
    )
    print(f"[PASS 1] Idempotency verified (sales={after_sales:,}, hosp={after_hosp:,}, med={after_med})")

    # 2. Verify all 7 dimensions, 5 role-playing views, and 2 fact tables exist
    objs = {
        r[0]
        for r in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='main'").fetchall()
    }
    required = {
        "dim_date", "dim_medicine", "dim_pharmacy", "dim_hospital",
        "dim_location", "dim_sales_junk", "dim_demand_junk",
        "dim_sale_date", "dim_delivery_date", "dim_demand_month",
        "dim_pharmacy_location", "dim_hospital_location",
        "fact_pharmacy_sales", "fact_hospital_demand",
    }
    missing = required - objs
    assert not missing, f"Missing DWH tables/views: {missing}"
    print(f"[PASS 2] All 14 Star Schema objects verified (7 dims + 5 role-playing views + 2 facts)")

    # 3. Referential integrity across all 11 FK joins
    fk_sqls = [
        "SELECT count(*) FROM fact_pharmacy_sales f LEFT JOIN dim_medicine d ON f.medicine_key=d.medicine_key WHERE d.medicine_key IS NULL",
        "SELECT count(*) FROM fact_pharmacy_sales f LEFT JOIN dim_pharmacy d ON f.pharmacy_key=d.pharmacy_key WHERE d.pharmacy_key IS NULL",
        "SELECT count(*) FROM fact_pharmacy_sales f LEFT JOIN dim_location d ON f.location_key=d.location_key WHERE d.location_key IS NULL",
        "SELECT count(*) FROM fact_pharmacy_sales f LEFT JOIN dim_date d ON f.sales_date_key=d.date_key WHERE d.date_key IS NULL",
        "SELECT count(*) FROM fact_pharmacy_sales f LEFT JOIN dim_date d ON f.delivery_date_key=d.date_key WHERE f.delivery_date_key IS NOT NULL AND d.date_key IS NULL",
        "SELECT count(*) FROM fact_pharmacy_sales f LEFT JOIN dim_sales_junk d ON f.sales_junk_key=d.sales_junk_key WHERE d.sales_junk_key IS NULL",
        "SELECT count(*) FROM fact_hospital_demand f LEFT JOIN dim_hospital d ON f.hospital_key=d.hospital_key WHERE d.hospital_key IS NULL",
        "SELECT count(*) FROM fact_hospital_demand f LEFT JOIN dim_medicine d ON f.medicine_key=d.medicine_key WHERE d.medicine_key IS NULL",
        "SELECT count(*) FROM fact_hospital_demand f LEFT JOIN dim_date d ON f.demand_month_date_key=d.date_key WHERE d.date_key IS NULL",
        "SELECT count(*) FROM fact_hospital_demand f LEFT JOIN dim_location d ON f.location_key=d.location_key WHERE d.location_key IS NULL",
        "SELECT count(*) FROM fact_hospital_demand f LEFT JOIN dim_demand_junk d ON f.demand_junk_key=d.demand_junk_key WHERE d.demand_junk_key IS NULL",
    ]
    total_orphans = sum(con.execute(q).fetchone()[0] for q in fk_sqls)
    assert total_orphans == 0, f"Found {total_orphans} orphan foreign keys!"
    print("[PASS 3] Referential integrity verified: 0 orphan FKs across all 11 joins")

    # 4. Exact source-to-mart reconciliation (PostgreSQL staging.* vs DuckDB fact_*)
    d_sal = con.execute("SELECT count(*), sum(quantity_sold_packs), round(sum(net_sales_amount_usd), 2), round(sum(gross_margin_usd), 2) FROM fact_pharmacy_sales").fetchone()
    d_hos = con.execute("SELECT count(*), sum(forecast_demand_packs), sum(consumed_quantity_packs), sum(unfulfilled_demand_packs), sum(wastage_quantity_packs) FROM fact_hospital_demand").fetchone()
    con.close()

    with engine.connect() as c:
        p_sal = c.execute(text("SELECT count(*), sum(quantity_sold_packs), round(sum(net_sales_amount_usd), 2), round(sum(gross_margin_usd), 2) FROM staging.stg_pharmacy_sales")).fetchone()
        p_hos = c.execute(text("SELECT count(*), sum(forecast_demand_packs), sum(consumed_quantity_packs), sum(unfulfilled_demand_packs), sum(wastage_quantity_packs) FROM staging.stg_hospital_demand")).fetchone()

    assert tuple(round(float(x), 2) for x in d_sal) == tuple(round(float(x), 2) for x in p_sal), f"Sales recon mismatch: {d_sal} vs {p_sal}"
    assert tuple(int(x) for x in d_hos) == tuple(int(x) for x in p_hos), f"Hosp recon mismatch: {d_hos} vs {p_hos}"
    print(f"[PASS 4] Exact $0.00 / 0-pack Postgres-to-DuckDB reconciliation verified (NSV=${float(d_sal[2]):,.2f}, Margin=${float(d_sal[3]):,.2f})")

    # 5. Live SCD Type 0 + Type 1 + Type 2 behavior proof (in isolated in-memory DuckDB)
    mem = duckdb.connect(":memory:")
    transform.run_sql(mem, transform.DDL)

    v1 = pd.DataFrame([{
        "medicine_id": "MED001", "internal_sku": "SKU-01-0001", "gtin14": "09506000000015",
        "med_name": "Metformin", "fictional_brand_name": "ClariMetform01", "icd10_category": "E11",
        "dosage_form": "Tablet", "strength": "500 mg", "dosage_strength_label": "TAB 500 mg",
        "route_of_administration": "Oral", "disease_category": "Diabetes Mellitus",
        "therapeutic_class": "Biguanide", "pack_size": 30, "prescription_class": "Rx Only",
        "cold_chain_flag": "N", "shelf_life_months": 36, "effective_from": pd.Timestamp("2023-01-01"),
    }])
    mem.register("m_src", v1)
    transform.scd_load(
        mem, "dim_medicine", "medicine_key", "medicine_id", "m_src",
        type0=["internal_sku", "gtin14", "dosage_form", "strength", "route_of_administration"],
        type1=["med_name", "fictional_brand_name", "icd10_category", "dosage_strength_label"],
        type2=["disease_category", "therapeutic_class", "pack_size", "prescription_class", "cold_chain_flag", "shelf_life_months"],
    )

    # Simulate: Type 0 attempted change (gtin14 -> 99999999999999 should be IGNORED on v1),
    # Type 1 change (med_name -> Metformin HCl should OVERWRITE),
    # Type 2 change (prescription_class Rx Only -> OTC should EXPIRE v1 and INSERT v2)
    v2 = v1.copy()
    v2["gtin14"] = "99999999999999"
    v2["med_name"] = "Metformin HCl"
    v2["prescription_class"] = "OTC"
    mem.register("m_src", v2)
    transform.scd_load(
        mem, "dim_medicine", "medicine_key", "medicine_id", "m_src",
        type0=["internal_sku", "gtin14", "dosage_form", "strength", "route_of_administration"],
        type1=["med_name", "fictional_brand_name", "icd10_category", "dosage_strength_label"],
        type2=["disease_category", "therapeutic_class", "pack_size", "prescription_class", "cold_chain_flag", "shelf_life_months"],
    )

    rows = mem.execute(
        "SELECT medicine_key, gtin14, med_name, prescription_class, is_current FROM dim_medicine ORDER BY medicine_key"
    ).fetchall()
    mem.close()
    assert len(rows) == 2, f"Expected 2 SCD2 versions, got {rows}"
    assert rows[0][1] == "09506000000015" and rows[0][2] == "Metformin HCl" and rows[0][3] == "Rx Only" and rows[0][4] == "N"
    assert rows[1][3] == "OTC" and rows[1][4] == "Y"
    print(f"[PASS 5] Live SCD Type 0 / Type 1 / Type 2 verified: v1={rows[0]} | v2={rows[1]}")
    print("=== ALL 5 STEP 4 DIMENSIONAL MODELING TESTS PASSED ===")


if __name__ == "__main__":
    test_dimensional_model()
