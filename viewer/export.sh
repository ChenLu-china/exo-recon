#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! ${1:-scene_001} =~ ^[a-zA-Z0-9_-]+$ ]]; then echo "Invalid scene ID" >&2; exit 2; fi
export HOST_UID="$(id -u)" HOST_GID="$(id -g)"
mkdir -p runs/mathes/runtime viewer/public
docker compose -p syna-exo-mathes -f docker/mathes/compose.yaml -f docker/mathes/offline.yaml run --rm -T \
    -v "$PWD/viewer/export.py:/opt/export.py:ro" -v "$PWD/viewer/public:/preview" \
    mathes python /opt/export.py "/inputs/gopro/${1:-scene_001}/no_people/images" "/preview/${1:-scene_001}"
