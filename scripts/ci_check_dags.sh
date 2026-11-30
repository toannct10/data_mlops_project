#!/usr/bin/env bash
# CI smoke test, run inside the Airflow image: dependencies resolve and every DAG imports.
set -euo pipefail

pip check
/home/airflow/dbt-venv/bin/pip check

python - <<'PY'
from airflow.models import DagBag

for folder in ("/app/review_dags", "/app/dags"):
    bag = DagBag(folder, include_examples=False)
    assert bag.dags and not bag.import_errors, (folder, bag.import_errors)
    print(folder, sorted(bag.dags))
PY
