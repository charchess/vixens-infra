#!/usr/bin/env bash
# The TrueNAS CSI dev Application exclusively owns the canonical classes.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OVERLAY="$ROOT/apps/01-storage/nfs-provisioner/overlays/dev"

if grep -R -E -q 'name: storage-rw[ox]-(retain|delete)' "$OVERLAY"; then
  echo 'FAIL: dev NFS overlay must not claim canonical TrueNAS CSI StorageClasses' >&2
  exit 1
fi

if grep -q 'storage-classes.yaml' "$OVERLAY/kustomization.yaml"; then
  echo 'FAIL: dev NFS overlay must not include retired StorageClass manifests' >&2
  exit 1
fi

echo 'PASS: dev NFS overlay does not own TrueNAS CSI StorageClasses'