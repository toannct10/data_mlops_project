import os
import subprocess
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.exceptions import AirflowFailException
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule

from src.cloud_incremental import (
    load_incremental_events,
    verify_cloud_quality,
)
from src.monitoring.cloud_pipeline import task_failure, task_success

DBT_PROJECT = "/app/dbt_foody/foody_analytics"
REVIEWS_ONLY = os.getenv("FOODY_PUBLIC_REVIEW_AUTO_SYNC", "false").lower() == "true"
SALES_ENABLED = os.getenv("FOODY_PUBLIC_SALES_AUTO_SYNC", "false").lower() == "true"
SCHEDULE_ENABLED = REVIEWS_ONLY or os.getenv("FOODY_CLOUD_INCREMENTAL_ENABLED", "false").lower() == "true"


def publish_reviews():
    from src.ordering.review_automation import publish_reviews as publish

    return publish()


def ingest_reviews(ti):
    from src.ordering.review_automation import ingest_reviews as ingest

    batch = ti.xcom_pull(task_ids="publish_committed_events")
    if not isinstance(batch, dict) or "event_ids" not in batch:
        raise AirflowFailException("Missing scoped publication batch")
    return ingest(batch["event_ids"])


def publish_sales():
    from src.ordering.sales_automation import publish_sales as publish

    return publish()


def ingest_sales(ti):
    from src.ordering.sales_automation import ingest_sales as ingest

    batch = ti.xcom_pull(task_ids="publish_sales_events")
    return ingest(batch["event_ids"])


def refresh_sales(ti):
    from src.ordering.sales_automation import refresh_marts

    return refresh_marts(ti.xcom_pull(task_ids="ingest_sales_events"))


def run_dbt_build():
    command = [
        sys.executable,
        "-m",
        "scripts.run_restricted_dbt",
        "build",
        "--project-dir",
        DBT_PROJECT,
        "--profiles-dir",
        DBT_PROJECT,
        "--target",
        "prod",
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=600,
    )

    print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        raise RuntimeError(f"dbt build failed with exit code {result.returncode}")

    return {
        "status": "SUCCESS",
        "returncode": result.returncode,
    }


def refresh_reviews(ti):
    from src.ordering.review_automation import refresh_marts

    batch = ti.xcom_pull(task_ids="load_snowflake_incremental")
    if not isinstance(batch, dict):
        raise AirflowFailException("Review ingestion did not complete")
    return refresh_marts(batch)


def quality_gate(ti):
    if REVIEWS_ONLY:
        tasks = ["publish_committed_events"] + (["publish_sales_events"] if SALES_ENABLED else [])
        batches = [ti.xcom_pull(task_ids=task) or {} for task in tasks]
        # Querying would resume the warehouse on every schedule tick.
        if not any(batch.get("event_ids") for batch in batches):
            return {"status": "IDLE"}
    return verify_cloud_quality()


default_args = {
    "owner": "foody",
    "on_success_callback": task_success,
    "on_failure_callback": task_failure,
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=5),
    "execution_timeout": timedelta(minutes=5),
}


with DAG(
    dag_id="foody_cloud_incremental",
    description=("Scoped public review outbox -> immutable S3 -> RAW/STAGING" if REVIEWS_ONLY else "S3 live events -> RAW -> dbt"),
    default_args=default_args,
    start_date=datetime(2026, 11, 22),
    schedule=timedelta(seconds=max(60, int(os.getenv("FOODY_SYNC_INTERVAL_SECONDS", "120"))))
    if SCHEDULE_ENABLED
    else None,
    max_active_runs=1,
    is_paused_upon_creation=not SCHEDULE_ENABLED,
    catchup=False,
    tags=[
        "foody",
        "cloud",
        "incremental",
        "snowflake",
        "dbt",
    ],
) as dag:
    load_snowflake_incremental = PythonOperator(
        task_id="load_snowflake_incremental",
        python_callable=ingest_reviews if REVIEWS_ONLY else load_incremental_events,
    )

    if REVIEWS_ONLY:
        publish = PythonOperator(task_id="publish_committed_events", python_callable=publish_reviews)
    else:
        dbt_build = PythonOperator(task_id="dbt_build", python_callable=run_dbt_build)

    quality_gate_task = PythonOperator(
        task_id="quality_gate",
        python_callable=quality_gate,
    )

    if REVIEWS_ONLY:
        review_marts = PythonOperator(
            task_id="dbt_review_refresh",
            python_callable=refresh_reviews,
            trigger_rule=TriggerRule.ALL_DONE,
        )
        publish >> load_snowflake_incremental >> review_marts >> quality_gate_task
        # A failed upstream task must still fail the run.
        publish >> quality_gate_task
        load_snowflake_incremental >> quality_gate_task
        if SALES_ENABLED:
            sales_publish = PythonOperator(task_id="publish_sales_events", python_callable=publish_sales)
            sales_ingest = PythonOperator(task_id="ingest_sales_events", python_callable=ingest_sales)
            sales_marts = PythonOperator(task_id="dbt_sales_refresh", python_callable=refresh_sales)
            sales_publish >> sales_ingest >> sales_marts >> quality_gate_task
            sales_publish >> quality_gate_task
            sales_ingest >> quality_gate_task
            # Reviews load after the orders they refer to, but a Sales failure must not
            # block them: the parent-order check inside the loader still protects them.
            load_snowflake_incremental.trigger_rule = TriggerRule.ALL_DONE
            sales_ingest >> load_snowflake_incremental
            # One dbt run at a time: both branches rebuild the same summary tables.
            sales_marts >> review_marts
    else:
        load_snowflake_incremental >> dbt_build >> quality_gate_task
