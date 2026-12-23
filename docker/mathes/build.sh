#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .cache/mathes weights/mathes/weights/{moge,sam2}
for name in mathes utils3d MoGe sam2; do
    sha=$(awk -v key="deps/$name:" '$1==key {found=1} found && $1=="version:" {print $2;exit}' repos.lock.yaml)
    if [[ ! -d deps/$name/.git || $(git -C "deps/$name" rev-parse HEAD) != "$sha" ]]; then
        echo "Check deps/$name against repos.lock.yaml (vcs import --input repos.lock.yaml)" >&2
        exit 1
    fi
    case "$name" in
        mathes|utils3d) git -C "deps/$name" archive --format=tar.gz "$sha" > ".cache/mathes/$name.tar.gz" ;;
    esac
done
download_verified() {
    local file=$1 url=$2 sha=$3
    if [[ ! -e $file ]]; then
        curl -fLsS --retry 3 "$url" -o "$file.part"
        echo "$sha  $file.part" | sha256sum --check
        mv "$file.part" "$file"
    fi
    echo "$sha  $file" | sha256sum --check
}
download_verified .cache/mathes/blender.tar.xz \
    https://download.blender.org/release/Blender5.2/blender-5.2.6-linux-x64.tar.xz \
    cb46b4a3f2cb033e4a1813d024ca5b184bd8738194e5aca8e6d313cd8a4cde4e
download_verified weights/mathes/weights/moge/model.pt \
    https://huggingface.co/microsoft/moge-2-vits-normal/resolve/3e105a1bb4e1b8e432f7533703854b9397fd8905/model.pt \
    79a16621928c2bf0ed04659218c55c01075e950507f40bb3332fb4c873d3e1dc
download_verified weights/mathes/weights/sam2/sam2.1_hiera_tiny.pt \
    https://huggingface.co/facebook/sam2.1-hiera-tiny/resolve/de431c4043854a71d8101e17995dfe596bf101a5/sam2.1_hiera_tiny.pt \
    7402e0d864fa82708a20fbd15bc84245c2f26dff0eb43a4b5b93452deb34be69
docker build --build-arg HTTPS_PROXY --build-arg https_proxy --build-arg NO_PROXY --build-arg no_proxy \
    -f docker/mathes/Dockerfile -t syna-exo-recon:mathes "$@" .cache/mathes
