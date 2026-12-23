#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
rev=bb1deea4d7423de5b30691739cb451a3f57dc1d5
sha=69972d6e1c4492cb4d737a84fe940e357087d81c52f5c9b7c160b49c1f41669a
mkdir -p weights/pi3x .cache/aha3d
file=weights/pi3x/model.safetensors
if [[ ! -e $file ]]; then
  part=.cache/aha3d/pi3x.part
  curl -fsSL --retry 3 -C - "https://huggingface.co/yyfz233/Pi3X/resolve/$rev/model.safetensors" -o "$part"
  echo "$sha  $part" | sha256sum -c -
  cp "$part" "$file.partial"
  echo "$sha  $file.partial" | sha256sum -c -
  mv "$file.partial" "$file"
  rm "$part"
else
  echo "$sha  $file" | sha256sum -c -
fi
