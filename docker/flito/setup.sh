#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
cache="$PWD/.cache/flito"
src="$PWD/deps/ml-flito"
work="$cache/work"
hub="$cache/home/.cache/torch/hub"
mkdir -p "$work/microsoft/TRELLIS-image-large" "$hub/checkpoints" weights/flito
revision=$(awk '/^  deps\/ml-flito:/{p=1} p && /version:/{print $2;exit}' repos.lock.yaml)
if [[ ! -d "$src/.git" ]]; then
  git clone --no-checkout https://github.com/apple-aiml-research/ml-flito.git "$src"
  git -C "$src" checkout --detach "$revision"
fi
[[ $(git -C "$src" rev-parse HEAD) == "$revision" ]] || { echo "Expected ml-flito $revision" >&2; exit 1; }
git -C "$src" submodule update --init --recursive --checkout
git -C "$src" archive HEAD | tar xf - -C "$work"
export work
git -C "$src" submodule foreach --quiet --recursive 'mkdir -p "$work/$displaypath" && git archive HEAD | tar xf - -C "$work/$displaypath"'
sed -i 's/^TORCH_CUDA_ARCH_LIST = .*/TORCH_CUDA_ARCH_LIST = "12.0"/' "$work/pyproject.toml"

fetch() {
  local path=$1 url=$2 sha=$3
  mkdir -p "$(dirname "$path")"
  if [[ ! -f "$path" ]]; then
    curl -fLSs --retry 5 -C - "$url" -o "$path.part"
    echo "$sha  $path.part" | sha256sum -c -
    mv "$path.part" "$path"
  fi
  echo "$sha  $path" | sha256sum -c -
}
fetch "$cache/pixi.tar.gz" https://github.com/prefix-dev/pixi/releases/download/v0.82.0/pixi-x86_64-unknown-linux-musl.tar.gz d305406a7630aab6484419833f9204b2fe9ea40632da8bb536496f123ca86e7f
tar xzf "$cache/pixi.tar.gz" -C "$cache" pixi
fetch "$cache/dino.tar.gz" https://codeload.github.com/facebookresearch/dinov2/tar.gz/7764ea0f912e53c92e82eb78a2a1631e92725fc8 c27dcdaf50e9fb5bbdf2bb529da357716372e19c6afab17d5350f3f0094aed4b
mkdir -p "$hub/facebookresearch_dinov2_main"
tar xzf "$cache/dino.tar.gz" --strip-components=1 -C "$hub/facebookresearch_dinov2_main"
while read -r sha path; do
  case "$path" in
    *.ckpt) url="https://huggingface.co/apple/FLiTo/resolve/71f2c7acec78052066baf44b5d54f5b305ed76d7/$path" ;;
    trellis/*) url="https://huggingface.co/microsoft/TRELLIS-image-large/resolve/25e0d31ffbebe4b5a97464dd851910efc3002d96/${path#trellis/}" ;;
    */dinov2*) url="https://dl.fbaipublicfiles.com/dinov2/dinov2_vitl14/${path##*/}" ;;
    */vgg16*) url="https://download.pytorch.org/models/${path##*/}" ;;
    u2net/*) url=https://github.com/danielgatis/rembg/releases/download/v0.0.0/bria-rmbg-2.0.onnx ;;
    *) exit 1 ;;
  esac
  fetch "weights/flito/$path" "$url" "$sha"
done <docker/flito/weights.sha256
docker build --network host --build-arg HTTPS_PROXY --build-arg https_proxy -t syna-exo-recon:flito docker/flito
docker run --rm --network host --gpus "device=${GPU_ID:-6}" --user "$(id -u):$(id -g)" \
  -e USER=flito -e HOME="$cache/home" -e MAX_JOBS="${MAX_JOBS:-16}" -e NVCC_THREADS=1 -e FLASH_ATTN_CUDA_ARCHS=120 \
  -v "$cache:$cache" -w "$work" syna-exo-recon:flito bash -ec '
    export PATH="$(realpath ..):$PATH"
    pixi install --locked -e infer
    pixi run --as-is -e infer post-install'
