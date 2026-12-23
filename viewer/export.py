"""Export local Mathes perception previews. Run inside the offline Mathes container."""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image


def export(image, out, runner):
    result, stats = runner(image, device="cuda:0")
    rgb = Image.open(image).convert("RGB")
    points = result["points"]
    valid = result["mask"].astype(bool) & np.isfinite(points).all(axis=2) & (points[..., 2] > 0)
    if valid.shape != (rgb.height, rgb.width):
        raise ValueError(f"Resolution mismatch: {image}")
    # Uniform 2x sampling keeps each preview under 8 MB for 1080p.
    valid[1::2] = False
    valid[:, 1::2] = False
    xyz = points[valid] * [1, -1, -1]
    if not len(xyz):
        raise ValueError(f"No geometry: {image}")
    buf = np.empty(len(xyz), dtype=[("pos", "<f4", (3,)), ("rgb", "u1", (3,))])
    buf["pos"] = xyz
    buf["rgb"] = np.asarray(rgb)[valid]
    with (out / f"{image.stem}.ply").open("wb") as f:
        f.write(
            f"""ply
format binary_little_endian 1.0
element vertex {len(xyz)}
property float x
property float y
property float z
property uchar red
property uchar green
property uchar blue
end_header
""".encode()
        )
        buf.tofile(f)
    rgb.thumbnail((1280, 720))
    rgb.save(out / f"{image.stem}.jpg", quality=92)
    print(image.stem, len(xyz), stats, flush=True)
    return {
        "id": image.stem,
        "width": valid.shape[1],
        "height": valid.shape[0],
        "points": len(xyz),
        **stats,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "/opt/mathes")
    from native3d.config import load_config
    from native3d.dependencies import apply_backend

    cfg = load_config(Path(os.environ["MATHES_CONFIG"]), offline=True)
    apply_backend(cfg)
    sys.path.insert(0, cfg["local_models"]["layout_stack"])
    from pipeline.runners import run_moge2

    files = sorted(args.source.glob("*.png"))
    if not files:
        raise ValueError("No input PNGs")
    args.out.mkdir(parents=True, exist_ok=False)
    views = [export(p, args.out, run_moge2) for p in files]
    report = {
        "schema": 1,
        "model": "Mathes · MoGe-2",
        "gpu": torch.cuda.get_device_name(),
        "torch": torch.__version__,
        "axes": "camera: right, up, backward",
        "views": views,
    }
    (args.out / "index.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
