#!/usr/bin/env bash
# Copy the shared monitoring files from devops/ into the Kubernetes folder.
#   deploy/prepare-manifests.sh [k8s folder, default deploy/k8s]
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
target="${1:-$root/deploy/k8s}/monitoring/files"
mkdir -p "$target"
cp "$root/devops/prometheus/alerts.yml" \
  "$root/devops/grafana/provisioning/datasources/prometheus.yaml" \
  "$root/devops/grafana/provisioning/dashboards/foody.yaml" \
  "$root/devops/grafana/dashboards/foody-devops.json" \
  "$target/"
