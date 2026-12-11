#!/usr/bin/env bash
# Deploy ke klaster yang sedang aktif. Image sudah harus ada di klaster (lihat k8s/README.md).
set -euo pipefail
cd "$(dirname "$0")/.."
kubectl apply -k k8s/
for d in model-service backend frontend; do
  kubectl -n ringkasbencana rollout status "deploy/$d" --timeout=1800s
done
kubectl -n ringkasbencana get pods,svc,hpa
