"""Fetch pinned Diffusers files, sharing identical encoder weights."""

import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "weights/qwen"


def verify(path, digest):
    if len(digest) == 40:
        actual = hashlib.sha1(f"blob {path.stat().st_size}\0".encode() + path.read_bytes())
    else:
        actual = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(4 << 20), b""):
                actual.update(chunk)
    if actual.hexdigest() != digest:
        raise ValueError(f"Checksum failed: {path}")


def fetch(item):
    digest, paths = item
    revision, name = paths[0]
    model, filename = name.split("/", 1)
    dest = ROOT / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        part = dest.with_suffix(dest.suffix + ".part")
        url = f"https://huggingface.co/Qwen/{model}/resolve/{revision}/{filename}"
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "5",
                "--retry-all-errors",
                "--speed-time",
                "90",
                "--speed-limit",
                "1024",
                "-C",
                "-",
                "-o",
                part,
                url,
            ],
            check=True,
        )
        verify(part, digest)
        part.rename(dest)
    else:
        verify(dest, digest)
    for _, other in paths[1:]:
        target = ROOT / other
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.hardlink_to(dest)
        elif not target.samefile(dest):
            verify(target, digest)
    print(name, "OK", flush=True)


if __name__ == "__main__":
    groups = {}
    for line in (HERE / "weights.lock").read_text().splitlines():
        rev, checksum, file = line.split()
        groups.setdefault(checksum, []).append((rev, file))
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(fetch, groups.items()))
