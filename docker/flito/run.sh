#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
name=syna-exo-flito
cache="$PWD/.cache/flito"
weights="$PWD/weights/flito"
gpu=${GPU_ID:-6}
port=${FLITO_PORT:-8016}
case ${1:-start} in
  stop) exec docker stop "$name" ;;
  logs) exec docker logs -f "$name" ;;
  check) exec curl -fsS "http://127.0.0.1:$port/models" ;;
  start) ;;
  *) echo "usage: $0 [start|stop|logs|check]" >&2; exit 2 ;;
esac
[[ $gpu =~ ^[0-9]+$ && $port =~ ^[0-9]+$ ]]
(cd "$weights" && sha256sum --check "$OLDPWD/docker/flito/weights.sha256")
exec docker run -d --rm --name "$name" --gpus "device=$gpu" --shm-size=8g \
  --user "$(id -u):$(id -g)" -p "127.0.0.1:$port:8000" \
  -e USER=flito -e ATTN_BACKEND=xformers -e TORCHINDUCTOR_CACHE_DIR="$cache/home/inductor" \
  -e HOME="$cache/home" -e U2NET_HOME=/models/u2net -e OMP_NUM_THREADS=4 \
  -e TORCHINDUCTOR_COMPILE_THREADS=8 -e HF_HUB_OFFLINE=1 \
  -v "$cache:$cache" -w "$cache/work" -v "$weights:/models:ro" \
  -v "$weights/trellis:$cache/work/microsoft/TRELLIS-image-large:ro" \
  -v "$weights/torch/hub/checkpoints:$cache/home/.cache/torch/hub/checkpoints:ro" \
  syna-exo-recon:flito ../pixi run --as-is -e infer python demos/flito/fastapi_flito_demo.py \
  --checkpoint_url /models/flito_1step.ckpt --device cuda:0 --port 8000 \
  --voxel_decoder_checkpoint_url /models/lito_new_ft_voxel.ckpt
