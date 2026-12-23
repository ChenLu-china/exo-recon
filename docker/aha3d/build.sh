#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
for repo in Pi3 aha-3d sam3; do
  sha=$(awk -v key="deps/$repo:" '$1==key {f=1} f && $1=="version:" {print $2;exit}' repos.lock.yaml)
  test "$(git -C "deps/$repo" rev-parse HEAD)" = "$sha"
  test -z "$(git -C "deps/$repo" status --porcelain)"
done
docker build --build-arg HTTPS_PROXY --build-arg https_proxy --build-arg NO_PROXY --build-arg no_proxy \
 --build-context sam3src=deps/sam3 --build-context pi3src=deps/Pi3 -f docker/aha3d/Dockerfile -t "${AHA_IMAGE:-syna-exo-recon:aha3d}" "$@" deps/aha-3d
