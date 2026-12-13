from sqlalchemy import create_engine, text
from proj_config import PG_URL

engine = create_engine(PG_URL)

DDL = """
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS ops;
CREATE SCHEMA IF NOT EXISTS mart_sdi;
CREATE SCHEMA IF NOT EXISTS mart_ier;
CREATE SCHEMA IF NOT EXISTS mart_eet;
CREATE SCHEMA IF NOT EXISTS mart_efc;

CREATE TABLE IF NOT EXISTS ops.batch_run (
    batch_id SERIAL PRIMARY KEY,
    source_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    sheet_name TEXT,
    sha256 TEXT NOT NULL,
    size_bytes BIGINT NOT NULL,
    detected_at_utc TIMESTAMP NOT NULL,
    started_at_utc TIMESTAMP,
    ended_at_utc TIMESTAMP,
    status TEXT NOT NULL,
    input_rows INT DEFAULT 0,
    accepted_rows INT DEFAULT 0,
    rejected_rows INT DEFAULT 0,
    source_watermark TEXT,
    mart_refresh_sec NUMERIC,
    error_msg TEXT,
    UNIQUE (source_name, sha256)
);

CREATE TABLE IF NOT EXISTS ops.batch_state_history (
    id SERIAL PRIMARY KEY,
    batch_id INT REFERENCES ops.batch_run(batch_id),
    status TEXT NOT NULL,
    changed_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    note TEXT
);

CREATE TABLE IF NOT EXISTS ops.rejected_rows (
    id SERIAL PRIMARY KEY,
    batch_id INT REFERENCES ops.batch_run(batch_id),
    source_name TEXT,
    row_number INT,
    reason TEXT,
    raw_payload TEXT,
    logged_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc')
);

CREATE TABLE IF NOT EXISTS ops.storage_log (
    id SERIAL PRIMARY KEY,
    logged_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    table_name TEXT,
    row_count BIGINT,
    size_mb NUMERIC,
    storage_layer TEXT DEFAULT 'postgres_raw',
    min_date TEXT,
    max_date TEXT,
    distinct_months INT
);

ALTER TABLE ops.storage_log ADD COLUMN IF NOT EXISTS storage_layer TEXT DEFAULT 'postgres_raw';
ALTER TABLE ops.storage_log ADD COLUMN IF NOT EXISTS min_date TEXT;
ALTER TABLE ops.storage_log ADD COLUMN IF NOT EXISTS max_date TEXT;
ALTER TABLE ops.storage_log ADD COLUMN IF NOT EXISTS distinct_months INT;

CREATE TABLE IF NOT EXISTS ops.query_log (
    id SERIAL PRIMARY KEY,
    logged_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    query_name TEXT,
    variant TEXT,
    exec_ms NUMERIC,
    row_count INT,
    status TEXT,
    error_msg TEXT
);

CREATE TABLE IF NOT EXISTS ops.validation_log (
    id SERIAL PRIMARY KEY,
    logged_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    table_name TEXT,
    total_rows INT,
    valid_rows INT,
    rejected_rows INT
);

CREATE TABLE IF NOT EXISTS ops.stream_metrics (
    id SERIAL PRIMARY KEY,
    logged_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    run_label TEXT,
    window_seq INT,
    events_ingested INT,
    dropped_records INT,
    duration_sec NUMERIC,
    throughput_eps NUMERIC,
    avg_latency_sec NUMERIC,
    p95_latency_sec NUMERIC
);

CREATE TABLE IF NOT EXISTS ops.bi_refresh_log (
    id SERIAL PRIMARY KEY,
    refreshed_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    run_label TEXT,
    min_date TEXT,
    max_date TEXT,
    distinct_months INT,
    sales_rows BIGINT,
    hospital_rows BIGINT,
    total_nsv_usd NUMERIC,
    total_margin_usd NUMERIC,
    unconstrained_demand_packs BIGINT,
    coldchain_stockout_days BIGINT,
    total_stockout_days BIGINT,
    otif_pct NUMERIC,
    refresh_duration_sec NUMERIC
);

ALTER TABLE ops.bi_refresh_log ADD COLUMN IF NOT EXISTS total_stockout_days BIGINT;
ALTER TABLE ops.bi_refresh_log ADD COLUMN IF NOT EXISTS otif_pct NUMERIC;

CREATE TABLE IF NOT EXISTS ops.ier_refresh_log (
    id SERIAL PRIMARY KEY,
    refreshed_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    run_label TEXT,
    min_date TEXT,
    max_date TEXT,
    distinct_months INT,
    mfg_rows BIGINT,
    delivery_rows BIGINT,
    warehouse_rows BIGINT,
    total_inventory_value_usd NUMERIC,
    at_risk_90d_value_usd NUMERIC,
    stockout_events BIGINT,
    overstock_events BIGINT,
    fefo_compliance_pct NUMERIC,
    delivery_otif_pct NUMERIC,
    avg_mfg_yield_pct NUMERIC,
    refresh_duration_sec NUMERIC
);

CREATE TABLE IF NOT EXISTS ops.eet_refresh_log (
    id SERIAL PRIMARY KEY,
    refreshed_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    run_label TEXT,
    min_date TEXT,
    max_date TEXT,
    distinct_months INT,
    iot_rows BIGINT,
    delivery_rows BIGINT,
    warehouse_rows BIGINT,
    total_excursions BIGINT,
    critical_excursions BIGINT,
    temp_breaches BIGINT,
    humidity_breaches BIGINT,
    shock_breaches BIGINT,
    compliance_rate_pct NUMERIC,
    delivery_otif_pct NUMERIC,
    avg_temp_deviation_c NUMERIC,
    total_freight_cost_usd NUMERIC,
    total_exposure_hours NUMERIC,
    refresh_duration_sec NUMERIC
);
ALTER TABLE ops.eet_refresh_log ADD COLUMN IF NOT EXISTS total_exposure_hours NUMERIC;

CREATE TABLE IF NOT EXISTS ops.efc_refresh_log (
    id SERIAL PRIMARY KEY,
    refreshed_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    run_label TEXT,
    min_date TEXT,
    max_date TEXT,
    distinct_months INT,
    sales_rows BIGINT,
    hospital_rows BIGINT,
    warehouse_rows BIGINT,
    delivery_rows BIGINT,
    mfg_rows BIGINT,
    iot_rows BIGINT,
    total_nsv_usd NUMERIC,
    gross_margin_pct NUMERIC,
    ending_inventory_usd NUMERIC,
    at_risk_90d_usd NUMERIC,
    fefo_compliance_pct NUMERIC,
    mfg_yield_pct NUMERIC,
    carrier_otif_pct NUMERIC,
    hospital_stockout_days BIGINT,
    coldchain_compliance_pct NUMERIC,
    total_excursions BIGINT,
    critical_excursions BIGINT,
    total_exposure_hours NUMERIC,
    iot_breached_shipments BIGINT,
    refresh_duration_sec NUMERIC
);

CREATE TABLE IF NOT EXISTS ops.efc_simulation_log (
    id SERIAL PRIMARY KEY,
    simulated_at_utc TIMESTAMP DEFAULT (now() AT TIME ZONE 'utc'),
    run_label TEXT,
    target_ym TEXT,
    threads_used INT,
    mfg_generated INT,
    delivery_generated INT,
    warehouse_generated INT,
    sales_generated INT,
    hospital_generated INT,
    iot_streamed INT,
    total_events INT,
    duration_sec NUMERIC,
    throughput_eps NUMERIC,
    status TEXT
);
"""

def init_db():
    with engine.begin() as c:
        for stmt in DDL.split(";"):
            if stmt.strip():
                c.execute(text(stmt))

def transition_batch(batch_id: int, status: str, note: str = None, **fields):
    sets = ["status = :status"]
    params = {"batch_id": batch_id, "status": status, "note": note}
    for k, v in fields.items():
        sets.append(f"{k} = :{k}")
        params[k] = v
    with engine.begin() as c:
        c.execute(
            text(f"UPDATE ops.batch_run SET {', '.join(sets)} WHERE batch_id = :batch_id"),
            params,
        )
        c.execute(
            text("INSERT INTO ops.batch_state_history(batch_id, status, note) VALUES (:batch_id, :status, :note)"),
            params,
        )