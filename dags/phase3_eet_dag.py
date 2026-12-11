from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator


def _init_db():
    from proj_db import init_db
    init_db()


def _generate_eet_microbatch(**context):
    import eet_generator
    dag_run = context.get("dag_run")
    conf = (dag_run.conf or {}) if dag_run else {}
    run_label = conf.get("run_label") or f"eet_dag_{context.get('ts_nodash', 'manual')}"
    eet_generator.generate_eet_run(run_label=run_label)


def _stream_live_iot(**context):
    import stream_ingest
    run_tag = context.get("ts_nodash", "manual")
    stream_ingest.run_stream_simulation(run_label=f"eet_dag_{run_tag}")


def _register_incoming():
    import file_watcher
    file_watcher.scan_once()


def _load_batches():
    import raw_loader
    raw_loader.load_registered_batches()


def _transform_eet_star_schema():
    import eet_transform
    eet_transform.run()


def _optimize_and_query_eet():
    import eet_query_layer
    eet_query_layer.run()


def _publish_eet_bi_mart(**context):
    import eet_bi_publisher
    import storage_metrics
    dag_run = context.get("dag_run")
    conf = (dag_run.conf or {}) if dag_run else {}
    run_label = conf.get("run_label") or f"eet_dag_{context.get('ts_nodash', 'manual')}"
    storage_metrics.collect_storage_metrics()
    eet_bi_publisher.publish_eet_bi_mart(run_label=run_label)


with DAG(
    dag_id="phase3_eet_pipeline",
    start_date=datetime(2026, 11, 1),
    schedule="*/5 * * * *",  # High-frequency micro-batch schedule (every 5 minutes, paused by default)
    is_paused_upon_creation=True,
    catchup=False,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=15)},
    tags=["milestone4", "phase3", "eet", "traceability", "iot", "dwh", "bi"],
) as dag:
    t_init = PythonOperator(task_id="init_postgres_schemas", python_callable=_init_db)
    t_gen = PythonOperator(task_id="generate_eet_microbatch", python_callable=_generate_eet_microbatch)
    t_stream = PythonOperator(task_id="stream_live_iot_telemetry", python_callable=_stream_live_iot)
    t_reg = PythonOperator(task_id="watch_and_register_api", python_callable=_register_incoming)
    t_load = PythonOperator(task_id="chunk_load_to_postgres", python_callable=_load_batches)
    t_trf = PythonOperator(task_id="transform_eet_star_schema", python_callable=_transform_eet_star_schema)
    t_qry = PythonOperator(task_id="optimize_and_query_eet", python_callable=_optimize_and_query_eet)
    t_bi = PythonOperator(task_id="publish_eet_bi_mart", python_callable=_publish_eet_bi_mart)

    t_init >> t_gen >> t_stream >> t_reg >> t_load >> t_trf >> t_qry >> t_bi
