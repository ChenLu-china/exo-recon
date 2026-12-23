"""Prepare the five fixed GoPro views. Never copy the sixth into the agent workspace."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

IDS = ["GX010429", "GX010436", "GX010505", "GX011465", "GX018036"]


def prepare(src, dst, *, repaired=True):
    scene = json.loads((src / "scene.json").read_text())
    if (scene["unit"], scene["convention"]) != ("m", "opencv_w2c"):
        raise ValueError("Expected metric OpenCV W2C")
    views = {v["id"]: v for v in scene["views"]}
    if len(views) != len(scene["views"]) or set(views) != set(IDS + ["GX018087"]):
        raise ValueError("Unexpected camera set")
    dst.mkdir(parents=True, exist_ok=False)
    frames = []
    cams = []
    for i, key in enumerate(IDS):
        v = views[key]
        if (
            v["size"] != [1920, 1080]
            or v["model"] != "pinhole"
            or v["distortion"]
            or v["image"] != f"images/{key}.png"
        ):
            raise ValueError(key)
        rgb = cv2.imread(str(src / v["image"]))
        masks = [cv2.imread(str(src / d / (key + ".png")), 0) for d in ["valid_masks", "masks"]]
        if (
            rgb is None
            or rgb.shape != (1080, 1920, 3)
            or any(m is None or m.shape != rgb.shape[:2] for m in masks)
        ):
            raise ValueError(key)
        valid = (masks[0] == 255) & (masks[1] == 0)
        if not valid.any():
            raise ValueError(key)
        if not repaired:
            rgb[~valid] = 127
        if not cv2.imwrite(str(dst / (key + ".png")), rgb) or not cv2.imwrite(
            str(dst / (key + ".valid.png")), valid.astype("uint8") * 255
        ):
            raise OSError(key)
        frames.append(
            {
                "slot": i,
                "source_frame": i,
                "timeline_frame": i + 1,
                "camera_id": key,
                "path": key + ".png",
            }
        )
        cams.append(
            {
                "source_frame": i,
                "camera_id": key,
                "intrinsics": v["K"],
                "intrinsics_source": v["K"],
                "c2w": np.linalg.inv(v["world_to_camera"]).tolist(),
            }
        )
    for name, obj in [
        (
            "observations",
            {"source_kind": "posed_rgb_sequence", "size_wh": [1920, 1080], "frames": frames},
        ),
        (
            "cameras",
            {
                "calibration_mode": "per_frame",
                "processed_size_wh": [1920, 1080],
                "units": "m",
                "world_transform": np.eye(4).tolist(),
                "frames": cams,
            },
        ),
    ]:
        (dst / (name + ".json")).write_text(json.dumps(obj, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=Path)
    parser.add_argument("dst", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--repaired",
        default=True,
        action="store_true",
        help="Keep repaired RGB and store the validity mask separately",
    )
    mode.add_argument(
        "--legacy-gray",
        dest="repaired",
        action="store_false",
        help="Reproduce modules_001 by filling excluded pixels with gray",
    )
    args = parser.parse_args()
    prepare(args.src, args.dst, repaired=args.repaired)
