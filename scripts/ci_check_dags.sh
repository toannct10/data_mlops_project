#!/usr/bin/env bash
# CI smoke test, run inside the Airflow image: dependencies resolve, every DAG imports
# and every module the sync tasks load at run time is installed.
set -euo pipefail

pip check
/home/airflow/dbt-venv/bin/pip check

cd /app
export FOODY_PUBLIC_REVIEW_AUTO_SYNC=true FOODY_PUBLIC_SALES_AUTO_SYNC=true
PYTHONPATH=/app python - <<'PY'
import importlib

from airflow.models import DagBag

for folder in ("/app/review_dags", "/app/dags"):
    bag = DagBag(folder, include_examples=False)
    assert bag.dags and not bag.import_errors, (folder, bag.import_errors)
    print(folder, sorted(bag.dags))

# Without upstream output the dependent tasks must fail without retrying.
from airflow.exceptions import AirflowFailException


class NoOutput:
    def xcom_pull(self, task_ids):
        return None


dag = DagBag("/app/review_dags", include_examples=False)
for task_id in ("load_snowflake_incremental", "dbt_review_refresh"):
    task = dag.dags["foody_cloud_incremental"].get_task(task_id) if task_id in dag.dags["foody_cloud_incremental"].task_ids else None
    if task is None:
        continue
    try:
        task.python_callable(NoOutput())
    except AirflowFailException:
        print(task_id, "fails fast")
    else:
        raise AssertionError(task_id + " accepted a missing batch")

# Tasks import these lazily, so loading the DAG alone does not exercise them.
for name in (
    "src.cloud_incremental",
    "src.cloud_foundation",
    "src.monitoring.metrics",
    "src.ordering.event_export",
    "src.ordering.sales_automation",
    "src.ordering.review_automation",
    "src.ordering.snowflake_sync",
    "src.ordering.service",
    "src.warehouse.loader",
    "src.security.audit",
    "src.portable.control",
    "scripts.run_restricted_dbt",
    "boto3",
    "snowflake.connector",
):
    importlib.import_module(name)
print("task modules import")
PY
