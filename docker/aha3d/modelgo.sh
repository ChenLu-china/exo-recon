#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mode=${1:-}
model=${2:-}
case "$model" in
  gpt-6.2-astra|gpt-6.3-astra|gpt-6.1-sol) ;;
  *) echo "Specify a supported ModelGo model ID" >&2; exit 2 ;;
esac
args=()
case "$mode" in
  smoke) ;;
  check|run)
    work=$(realpath -e "${AHA_WORK:?Set AHA_WORK to a dedicated five-view directory}")
    test -d "$work/input"
    source docker/aha3d/models.sh
    args+=(--gpus "device=${GPU_ID:-0}" -v "$work:/work" -v "$work/input:/work/input:ro")
    ;;
  *) echo "Usage: $0 smoke|check|run MODEL" >&2; exit 2 ;;
esac
if [[ $mode == check ]]; then
  args+=(--network none)
else
  if [[ -z ${MODELGO_API_KEY:-} ]]; then
    MODELGO_API_KEY=$(python3 - <<'PY'
from pathlib import Path
for line in Path('docker/mathes/.env').read_text().splitlines():
    if line.startswith('MODELGO_API_KEY='):
        print(line.split('=',1)[1].strip().strip('"').strip("'"))
        break
PY
)
  fi
  export MODELGO_API_KEY="${MODELGO_API_KEY:?Missing ModelGo key}"
  args+=(-e MODELGO_API_KEY -e HTTPS_PROXY -e NO_PROXY)
fi
exec docker run --rm -i --user "$(id -u):$(id -g)" \
  --tmpfs "/codex:uid=$(id -u),gid=$(id -g),mode=0700,exec" \
  -e CODEX_HOME=/codex -e HOME=/tmp -e PYTHONPATH=/opt/aha/src -e AHA3D_ROOT=/opt/aha \
  -v "$(readlink -f "$(command -v codex)"):/usr/local/bin/codex:ro" \
  -v "$(readlink -f "$(command -v codex)"):/usr/local/bin/apply_patch:ro" \
  -v "$PWD/docker/aha3d/modelgo.toml:/opt/modelgo.toml:ro" \
  -v "$PWD/docker/aha3d/entry.py:/opt/entry.py:ro" \
  "${args[@]}" -w /tmp syna-exo-recon:aha3d python /opt/entry.py "$mode" "$model"
