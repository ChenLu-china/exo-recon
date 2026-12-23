#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=${AHA_WORK:-$PWD/.cache/aha3d/pilot}
test -d "$work/input"
args=()
source docker/aha3d/models.sh
exec docker run --rm -i --network none --gpus "device=${GPU_ID:-0}" --user "$(id -u):$(id -g)" \
 -e HOME=/tmp -e PYTHONPATH=/opt/aha/src -e AHA3D_ROOT=/opt/aha \
 -v "$work:/work" -v "$work/input:/work/input:ro" -v "$PWD/experiments/aha3d:/scripts:ro" \
 "${args[@]}" -w /work syna-exo-recon:aha3d "$@"
