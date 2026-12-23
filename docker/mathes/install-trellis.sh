#!/usr/bin/env bash
# Mathes native 512 px backend. No build or account required.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$here/../../weights/mathes/trellis_cpp"
cd "$here/../../weights/mathes"
revision=b351a711f70feb136c98297c501a69b28586e594
while read -r digest file; do
    if [[ "$file" == trellis.tar.gz ]]; then
        url=https://github.com/pwilkin/trellis.cpp/releases/download/v0.8.1/trellis-cuda12-linux-x64.tar.gz
    else
        url="https://huggingface.co/ilintar/trellis2-gguf/resolve/$revision/q8/${file##*/}"
    fi
    if [[ ! -f "$file" ]]; then
        curl -fL --retry 4 -C - "$url" -o "$file.part"
        echo "$digest  $file.part" | sha256sum -c -
        mv "$file.part" "$file"
    else
        echo "$digest  $file" | sha256sum -c -
    fi
done < "$here/trellis.sha256"
tar xzf trellis.tar.gz -C trellis_cpp --no-same-owner
test -x trellis_cpp/trellis-cli
