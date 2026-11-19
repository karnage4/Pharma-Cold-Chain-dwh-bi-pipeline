from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator

def _init_db():
    from proj_db import init_db
    init_db()

def _generate_run_1():
    import generator
    generator.generate_run("run_001")

def _register_incoming():
    import file_watcher
    file_watcher.scan_once()

def _load_batches():
    import raw_loader
    raw_loader.load_registered_batches()

with DAG(
    dag_id="phase1_sdi_pipeline",
    start_date=datetime(2026, 11, 1),
    schedule=None,
    catchup=False,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=20)},
    tags=["milestone1", "sdi"],
) as dag:
    t_init = PythonOperator(task_id="init_postgres_schemas", python_callable=_init_db)
    t_gen = PythonOperator(task_id="oversample_batch_data", python_callable=_generate_run_1)
    t_reg = PythonOperator(task_id="watch_and_register_api", python_callable=_register_incoming)
    t_load = PythonOperator(task_id="chunk_load_to_postgres", python_callable=_load_batches)

    t_init >> t_gen >> t_reg >> t_load