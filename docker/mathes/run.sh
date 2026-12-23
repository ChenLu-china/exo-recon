#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export HOST_UID="$(id -u)" HOST_GID="$(id -g)"
mkdir -p runs/mathes/runtime data/prepared .cache/mathes/cuda-cache
files=(-f docker/mathes/compose.yaml)
args=()
case "${1:-}" in
    check|smoke|trellis) files+=(-f docker/mathes/offline.yaml) ;;
    *) files+=(-f docker/qwen/compose.yaml) ;;
esac
if [[ ! -t 0 || ! -t 1 || ${1:-} == serve ]]; then args+=(-T); fi
case "${1:-}" in
    bash|python|blender|nvidia-smi) ;;
    modelgo-smoke) args+=(-e MATHES_GEN_KEY=); set -- env PYTHONPATH=/opt/mathes python /opt/modelgo_smoke.py ;;
    qwen-smoke) shift; args+=(-e MATHES_LLM_KEY= -e MATHES_LLM_URL=http://127.0.0.1:1 -e HTTPS_PROXY=); set -- env PYTHONPATH=/opt/mathes python /opt/qwen_smoke.py "$@" ;;
    trellis) shift; set -- env PYTHONPATH=/opt/mathes python /opt/trellis_smoke.py "$@" ;;
    smoke) shift; set -- python /opt/smoke.py "$@" ;;
    "") set -- mathes doctor ;;
    *) set -- mathes "$@" ;;
esac
exec docker compose -p syna-exo-mathes "${files[@]}" run --rm "${args[@]}" mathes "$@"
