#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HOST_UID="$(id -u)" HOST_GID="$(id -g)"
compose_files=()
case "${1:-}" in
  build) shift; exec docker compose build --build-arg HTTPS_PROXY --build-arg https_proxy --build-arg NO_PROXY --build-arg no_proxy "$@" hub ;;
  test) set -- bash -ec 'python -m pytest -q && ruff check . && ruff format --check .' ;;
  gpu) shift; compose_files=(-f compose.yaml -f docker/gpu.yaml) ;;
esac
# Absolute links in /workspace need the same target inside the container.
mounts=()
for dir in runs weights; do
  if [[ -L $dir ]]; then
    target=$(readlink "$dir")
    if [[ $target != /* || ! -d $target ]]; then
      echo "$dir must link to an existing absolute directory: $target" >&2
      exit 1
    fi
    mounts+=(-v "$target:$target")
  fi
done
exec docker compose "${compose_files[@]}" run --rm "${mounts[@]}" hub "$@"
