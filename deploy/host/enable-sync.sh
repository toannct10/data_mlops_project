#!/usr/bin/env bash
# Turn on Snowflake synchronisation on the EC2 host. Safe to run again.
#   sudo FOODY_S3_BUCKET=<bucket> SNOWFLAKE_ACCOUNT=<org-account> bash enable-sync.sh [key file]
set -euo pipefail

: "${FOODY_S3_BUCKET:?set the bucket for event files}"
: "${SNOWFLAKE_ACCOUNT:?set the Snowflake account identifier}"
REGION="${AWS_REGION:-ap-southeast-1}"
key=/opt/foody/snowflake.p8
export KUBECONFIG=/root/.kube/config

if [ -n "${1:-}" ]; then
  install -m 0600 "$1" "$key"
  rm -f "$1"
fi
[ -f "$key" ] || { echo "Snowflake key not found; pass the key file once"; exit 1; }

echo "== Secrets"
kubectl -n foody create secret generic foody-snowflake-key --dry-run=client -o yaml \
  --from-file=key.p8="$key" | kubectl apply -f - >/dev/null
kubectl -n foody create secret generic foody-cloud --dry-run=client -o yaml \
  --from-literal=FOODY_PORTABLE_MODE=cloud \
  --from-literal=SNOWFLAKE_ACCOUNT="$SNOWFLAKE_ACCOUNT" \
  --from-literal=SNOWFLAKE_USER=FOODY_PORTABLE_APP \
  --from-literal=SNOWFLAKE_PRIVATE_KEY_FILE=/opt/foody-keys/key.p8 \
  --from-literal=SNOWFLAKE_DATABASE=FOODY_PORTABLE \
  --from-literal=SNOWFLAKE_WAREHOUSE=FOODY_PORTABLE_WH \
  --from-literal=SNOWFLAKE_PIPELINE_ROLE=FOODY_PORTABLE_PIPELINE \
  --from-literal=SNOWFLAKE_DBT_ROLE=FOODY_PORTABLE_DBT \
  --from-literal=SNOWFLAKE_AI_ROLE=FOODY_PORTABLE_AI_READER \
  --from-literal=SNOWFLAKE_ROLE=FOODY_PORTABLE_DBT \
  --from-literal=PORTABLE_ALLOW_SHARED_ACCOUNT=true \
  --from-literal=FOODY_S3_BUCKET="$FOODY_S3_BUCKET" \
  --from-literal=FOODY_S3_PREFIX=foody-portable \
  --from-literal=FOODY_LIVE_EVENT_PREFIX=foody-portable/events/v1/ \
  --from-literal=AWS_REGION="$REGION" \
  --from-literal=AWS_DEFAULT_REGION="$REGION" \
  --from-literal=AWS_EC2_METADATA_DISABLED=false \
  --from-literal=PORTABLE_PUT_PERMISSION_VERIFIED=true \
  --from-literal=FOODY_LIVE_EVENT_SYNC_ENABLED=true \
  --from-literal=FOODY_PUBLIC_REVIEW_AUTO_SYNC=true \
  --from-literal=FOODY_PUBLIC_SALES_AUTO_SYNC=true \
  --from-literal=FOODY_PUBLIC_SALES_MIN_SEQUENCE=1 \
  --from-literal=FOODY_SYNC_INTERVAL_SECONDS=120 |
  kubectl apply -f - >/dev/null

# Argo CD pods need no cloud identity either.
kubectl apply -f - >/dev/null <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: block-instance-metadata, namespace: argocd}
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector: {}
    - ipBlock: {cidr: 0.0.0.0/0, except: [169.254.169.254/32]}
YAML

echo "== Restart Airflow with the new settings"
kubectl -n foody delete pod -l app=airflow --wait=true >/dev/null
sleep 5
kubectl -n foody rollout status deploy/airflow --timeout=12m
run() { kubectl -n foody exec deploy/airflow -c airflow -- "$@"; }

echo "== First dbt build"
run bash -c 'cd /app && p=/app/dbt_foody/foody_analytics && /home/airflow/dbt-venv/bin/python -m scripts.run_restricted_dbt build --full-refresh --project-dir $p --profiles-dir $p --target prod' | tail -n 25
echo "== Read-only cloud preflight (identity, bucket, roles)"
run bash -c 'cd /app && python -m src.portable.control cloud-preflight'

echo "== Enable the DAG"
run airflow dags unpause foody_cloud_incremental 2>/dev/null | tail -n 3
echo "Synchronisation enabled."
