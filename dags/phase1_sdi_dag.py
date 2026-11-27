from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator


def _init_db():
    from proj_db import init_db
    init_db()


def _generate_batch(**context):
    import generator
    dag_run = context.get("dag_run")
    conf = (dag_run.conf or {}) if dag_run else {}
    run_label = conf.get("run_label")
    if not run_label:
        ts = context.get("ts_nodash", "manual")
        run_label = f"sched_{ts}"
    generator.generate_run(run_label=run_label)


def _register_incoming():
    import file_watcher
    file_watcher.scan_once()


def _load_batches():
    import raw_loader
    raw_loader.load_registered_batches()


def _stream_iot(**context):
    import stream_ingest
    run_tag = context.get("ts_nodash", "manual")
    stream_ingest.run_stream_simulation(run_label=f"dag_{run_tag}")


def _transform_star_schema():
    import transform
    transform.run()


def _optimize_and_query():
    import query_layer
    query_layer.run()


def _collect_storage_metrics():
    import storage_metrics
    storage_metrics.collect_storage_metrics()


def _publish_bi_mart(**context):
    import bi_publisher
    dag_run = context.get("dag_run")
    conf = (dag_run.conf or {}) if dag_run else {}
    run_label = conf.get("run_label") or f"dag_{context.get('ts_nodash', 'manual')}"
    bi_publisher.publish_bi_mart(run_label=run_label)


with DAG(
    dag_id="phase1_sdi_pipeline",
    start_date=datetime(2026, 11, 1),
    schedule="0 */6 * * *",
    catchup=False,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=20)},
    tags=["milestone1", "milestone2", "sdi", "bi"],
) as dag:
    t_init = PythonOperator(task_id="init_postgres_schemas", python_callable=_init_db)
    t_gen = PythonOperator(task_id="oversample_batch_data", python_callable=_generate_batch)
    t_reg = PythonOperator(task_id="watch_and_register_api", python_callable=_register_incoming)
    t_load = PythonOperator(task_id="chunk_load_to_postgres", python_callable=_load_batches)
    t_stream = PythonOperator(task_id="stream_iot_events", python_callable=_stream_iot)
    t_trf = PythonOperator(task_id="transform_star_schema", python_callable=_transform_star_schema)
    t_qry = PythonOperator(task_id="optimize_and_query", python_callable=_optimize_and_query)
    t_store = PythonOperator(task_id="collect_storage_metrics", python_callable=_collect_storage_metrics)
    t_bi = PythonOperator(task_id="publish_bi_mart", python_callable=_publish_bi_mart)

    t_init >> t_gen >> t_reg >> t_load >> t_stream >> t_trf >> t_qry >> t_store >> t_bi
