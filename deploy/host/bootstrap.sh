#!/usr/bin/env bash
# Prepare the Ubuntu EC2 host. Safe to run again: existing data, secrets and cluster are kept.
#   sudo FOODY_ARTIFACT_BUCKET=<bucket> FOODY_PUBLIC_IP=<elastic ip> bash bootstrap.sh
set -euo pipefail

: "${FOODY_ARTIFACT_BUCKET:?set the artifact bucket name}"
: "${FOODY_PUBLIC_IP:?set the public IP address}"
REGION="${FOODY_ARTIFACT_REGION:-ap-southeast-1}"
REPO_URL=https://github.com/toannct10/data_mlops_project.git
APP_IMAGE=ghcr.io/toannct10/data_mlops_project-app
KIND_VERSION=v0.33.0
KUBECTL_VERSION=v1.37.0
ARGOCD_VERSION=v3.6.3
ROOT=/srv/foody
REPO=/opt/foody/repo
export KUBECONFIG=/root/.kube/config

step() { printf '\n== %s\n' "$*"; }

step "Docker and base tools"
if ! command -v docker >/dev/null; then
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker.io git curl openssl >/dev/null
fi
systemctl enable --now docker
# kind needs more inotify watches than the Ubuntu default.
printf 'fs.inotify.max_user_watches=524288\nfs.inotify.max_user_instances=512\n' >/etc/sysctl.d/99-foody.conf
sysctl -q --system
if [ ! -f /swapfile ]; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap -q /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >>/etc/fstab
fi

step "kind and kubectl (checksum verified)"
work=$(mktemp -d)
if ! kind version 2>/dev/null | grep -q "$KIND_VERSION"; then
  curl -fsSL -o "$work/kind-linux-amd64" "https://github.com/kubernetes-sigs/kind/releases/download/$KIND_VERSION/kind-linux-amd64"
  curl -fsSL -o "$work/kind.sum" "https://github.com/kubernetes-sigs/kind/releases/download/$KIND_VERSION/kind-linux-amd64.sha256sum"
  (cd "$work" && sha256sum -c kind.sum)
  install -m 0755 "$work/kind-linux-amd64" /usr/local/bin/kind
fi
if ! kubectl version --client 2>/dev/null | grep -q "$KUBECTL_VERSION"; then
  curl -fsSL -o "$work/kubectl" "https://dl.k8s.io/release/$KUBECTL_VERSION/bin/linux/amd64/kubectl"
  echo "$(curl -fsSL "https://dl.k8s.io/release/$KUBECTL_VERSION/bin/linux/amd64/kubectl.sha256")  $work/kubectl" | sha256sum -c -
  install -m 0755 "$work/kubectl" /usr/local/bin/kubectl
fi

step "Repository"
if [ -d "$REPO/.git" ]; then
  git -C "$REPO" fetch -q origin
  git -C "$REPO" reset -q --hard origin/main
else
  git clone -q "$REPO_URL" "$REPO"
fi
tag=$(git -C "$REPO" show origin/deploy:deploy/k8s/kustomization.yaml | awk '/newTag:/ && !seen {print $2; seen=1}')
[[ "$tag" =~ ^[0-9a-f]{40}$ ]] || { echo "No tested image tag on the deploy branch yet"; exit 1; }
echo "image tag $tag"

step "Seed files and S3 artifacts"
mkdir -p "$ROOT/bootstrap" "$ROOT/reports" "$ROOT/models" "$ROOT/data" "$ROOT/app/assets"
cp "$REPO"/bootstrap/*.sql "$REPO"/bootstrap/*.sh "$REPO"/bootstrap/*.json "$ROOT/bootstrap/"
cp -r "$REPO"/reports/. "$ROOT/reports/"
docker pull -q "$APP_IMAGE:$tag"
# Host networking lets only this one-off container use the instance role.
docker run --rm --network host -v "$ROOT:/artifacts" \
  -e FOODY_ARTIFACT_BUCKET="$FOODY_ARTIFACT_BUCKET" -e FOODY_ARTIFACT_REGION="$REGION" \
  "$APP_IMAGE:$tag" python -m src.portable.artifacts download --root /artifacts | tail -n 5
chmod -R a+rX "$ROOT"
# Executed (not sourced) by the PostgreSQL entrypoint.
chmod 0755 "$ROOT/bootstrap/10_restore.sh"

step "Private settings (generated once, readable by root only)"
secrets=/opt/foody/secrets.env
if [ ! -f "$secrets" ]; then
  (
    umask 077
    {
      for name in DB_PASSWORD AI_PASSWORD OPERATOR_TOKEN ORDERING_CODE TRACKING_KEY; do
        echo "$name=$(openssl rand -hex 24)"
      done
      echo "WEB_USER=foody"
      echo "WEB_PASSWORD=$(openssl rand -hex 10)"
    } >"$secrets"
  )
fi
# Added after the first release: keep existing values, create only what is missing.
grep -q '^GRAFANA_PASSWORD=' "$secrets" || echo "GRAFANA_PASSWORD=$(openssl rand -hex 12)" >>"$secrets"
# shellcheck disable=SC1090
source "$secrets"
dashed=${FOODY_PUBLIC_IP//./-}
ordering_host="order.$dashed.sslip.io"
bi_host="bi.$dashed.sslip.io"

step "Kubernetes cluster"
if ! kind get clusters | grep -qx foody; then
  kind create cluster --config "$REPO/deploy/host/kind-cluster.yaml" --wait 5m
fi
# Come back automatically after the instance is stopped and started.
docker update --restart unless-stopped foody-control-plane >/dev/null
kind export kubeconfig --name foody

step "Secrets"
kubectl create namespace foody --dry-run=client -o yaml | kubectl apply -f -
kubectl -n foody create secret generic foody-app --dry-run=client -o yaml \
  --from-literal=DB_PASSWORD="$DB_PASSWORD" --from-literal=AI_PASSWORD="$AI_PASSWORD" \
  --from-literal=OPERATOR_TOKEN="$OPERATOR_TOKEN" --from-literal=ORDERING_CODE="$ORDERING_CODE" \
  --from-literal=TRACKING_KEY="$TRACKING_KEY" | kubectl apply -f - >/dev/null
kubectl -n foody create secret generic foody-grafana --dry-run=client -o yaml \
  --from-literal=ADMIN_PASSWORD="$GRAFANA_PASSWORD" | kubectl apply -f - >/dev/null
caddy_image=$(awk '/image: caddy@/ {print $2}' "$REPO/deploy/k8s/edge.yaml")
hash=$(printf '%s\n' "$WEB_PASSWORD" | docker run --rm -i "$caddy_image" caddy hash-password)
kubectl -n foody create secret generic foody-edge --dry-run=client -o yaml \
  --from-literal=WEB_USER="$WEB_USER" --from-literal=WEB_PASSWORD_HASH="$hash" \
  --from-literal=ORDERING_HOST="$ordering_host" --from-literal=BI_HOST="$bi_host" |
  kubectl apply -f - >/dev/null

step "Argo CD"
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd --server-side --force-conflicts \
  -f "https://raw.githubusercontent.com/argoproj/argo-cd/$ARGOCD_VERSION/manifests/install.yaml" >/dev/null
kubectl -n argocd rollout status deploy/argocd-repo-server --timeout=5m
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=5m
kubectl apply -f "$REPO/deploy/argocd/application.yaml"
rm -rf "$work"

printf '\nOrdering:     https://%s\nIntelligence: https://%s\n' "$ordering_host" "$bi_host"
echo "Argo CD now syncs the application. Check with: sudo kubectl get pods -n foody"
