"""
Phase 4 (Milestone 5 Bonus): Consolidated Master Enterprise Fact Constellation Airflow DAG.
Unifies Phases 1 (SDI), 2 (IER), and 3 (EET) under one master orchestrated workflow with:
  - 5-Thread 24/7 Real-Time Operations Simulator across all 5 operational domains
  - Cross-Mart Dependency Sensor (PythonSensor) verifying Bronze & Silver readiness
  - SLA Monitoring (3-minute task SLA + custom sla_miss_callback alerting)
  - Exponential Backoff Retry Policy (retries=2, retry_exponential_backoff=True)
  - End-to-End Refresh: Upstream Marts -> EFC Constellation -> Multi-Fact OLAP -> 360 Gold BI Mart
"""
from datetime import datetime, timedelta
import logging
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.sensors.python import PythonSensor

logger = logging.getLogger("phase4_efc_master_pipeline")


def _on_sla_miss(dag, task_list, blocking_task_list, slas, blocking_tis):
    logger.warning(
        "[EFC SLA ALERT] DAG=%s missed SLA | tasks=%s | blocking=%s",
        dag.dag_id, task_list, blocking_task_list,
    )


def _init_enterprise_schemas():
    from proj_db import init_db
    init_db()


def _run_24x7_multithreaded_sim(**context):
    import efc_realtime_simulator
    dag_run = context.get("dag_run")
    conf = (dag_run.conf or {}) if dag_run else {}
    run_label = conf.get("run_label") or f"efc_dag_{context.get('ts_nodash', 'manual')}"
    efc_realtime_simulator.run_24x7_simulation(run_label=run_label)


def _watch_and_register_all():
    import file_watcher
    file_watcher.scan_once()


def _load_enterprise_bronze():
    import raw_loader
    raw_loader.load_registered_batches()


def _sense_cross_mart_readiness() -> bool:
    """Cross-Mart Dependency Sensor: confirms all 6 raw/staging domains are populated and ready."""
    from proj_db import engine, text
    required = [
        ("raw_pharmacy_sales", 500000),
        ("raw_hospital_demand", 25000),
        ("raw_warehouse", 100000),
        ("raw_manufacturer_delivery", 900),
        ("raw_manufacturing", 500),
        ("raw_iot_streaming", 290000),
    ]
    with engine.connect() as conn:
        for tbl, min_rows in required:
            cnt = int(conn.execute(text(f"SELECT count(*) FROM raw.{tbl}")).scalar() or 0)
            if cnt < min_rows:
                logger.info("[EFC SENSOR WAIT] raw.%s has %d rows (< %d)", tbl, cnt, min_rows)
                return False
    logger.info("[EFC SENSOR READY] All 6 cross-mart domains verified in PostgreSQL Bronze!")
    return True


def _build_efc_constellation():
    import efc_transform
    efc_transform.run(refresh_upstream=True)


def _optimize_multifact_olap():
    import efc_query_layer
    efc_query_layer.run()


def _publish_efc_360_bi(**context):
    import efc_bi_publisher
    import storage_metrics
    dag_run = context.get("dag_run")
    conf = (dag_run.conf or {}) if dag_run else {}
    run_label = conf.get("run_label") or f"efc_dag_{context.get('ts_nodash', 'manual')}"
    storage_metrics.collect_storage_metrics()
    efc_bi_publisher.publish_efc_bi_mart(run_label=run_label)


with DAG(
    dag_id="phase4_efc_master_pipeline",
    start_date=datetime(2026, 11, 1),
    schedule="*/5 * * * *",           # High-frequency 5-minute enterprise schedule (paused by default)
    is_paused_upon_creation=True,
    catchup=False,
    max_active_runs=1,
    sla_miss_callback=_on_sla_miss,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(seconds=20),
        "retry_exponential_backoff": True,
        "max_retry_delay": timedelta(minutes=2),
        "sla": timedelta(minutes=3),
    },
    tags=["milestone5", "phase4", "efc", "bonus", "constellation", "master", "dwh", "bi"],
) as dag:
    t_init = PythonOperator(task_id="init_enterprise_schemas", python_callable=_init_enterprise_schemas)
    t_sim = PythonOperator(task_id="run_24x7_multithreaded_sim", python_callable=_run_24x7_multithreaded_sim)
    t_reg = PythonOperator(task_id="watch_and_register_all_domains", python_callable=_watch_and_register_all)
    t_load = PythonOperator(task_id="chunk_load_enterprise_bronze", python_callable=_load_enterprise_bronze)
    t_sense = PythonSensor(
        task_id="sense_cross_mart_readiness",
        python_callable=_sense_cross_mart_readiness,
        poke_interval=5,
        timeout=60,
        mode="poke",
    )
    t_efc = PythonOperator(task_id="build_efc_constellation_duckdb", python_callable=_build_efc_constellation)
    t_opt = PythonOperator(task_id="optimize_multifact_olap_parquet", python_callable=_optimize_multifact_olap)
    t_bi = PythonOperator(task_id="publish_efc_360_bi_mart", python_callable=_publish_efc_360_bi)

    t_init >> t_sim >> t_reg >> t_load >> t_sense >> t_efc >> t_opt >> t_bi
