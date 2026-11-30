#!/usr/bin/env bash
# CI smoke test, run inside the Airflow image: dependencies resolve, every DAG imports
# and every module the sync tasks load at run time is installed.
set -euo pipefail

pip check
/home/airflow/dbt-venv/bin/pip check

cd /app
PYTHONPATH=/app python - <<'PY'
import importlib

from airflow.models import DagBag

for folder in ("/app/review_dags", "/app/dags"):
    bag = DagBag(folder, include_examples=False)
    assert bag.dags and not bag.import_errors, (folder, bag.import_errors)
    print(folder, sorted(bag.dags))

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
