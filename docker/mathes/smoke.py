"""Check the selected Mathes vision backends locally, without model APIs."""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "/opt/mathes")
    from native3d.config import load_config
    from native3d.dependencies import apply_backend

    cfg = load_config(Path(os.environ["MATHES_CONFIG"]), offline=True)
    apply_backend(cfg)
    sys.path.insert(0, cfg["local_models"]["layout_stack"])
    from pipeline.runners import run_moge2, run_sam2_boxes

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA device unavailable")
    with Image.open(args.image) as image:
        w, h = image.size
    geo, depth_stats = run_moge2(args.image, device="cuda:0")
    depth = geo["depth"]
    if depth.shape != (h, w) or not np.any(np.isfinite(depth) & (depth > 0)):
        raise RuntimeError("Invalid MoGe depth")
    box = [w * 0.25, h * 0.25, w * 0.75, h * 0.75]
    masks, mask_stats = run_sam2_boxes(args.image, [{"bbox_xyxy": box}], device="cuda:0")
    mask = masks[0]["mask"]
    if mask.shape != (h, w) or not mask.any():
        raise RuntimeError("Invalid SAM 2 mask")
    print(
        json.dumps(
            {
                "input": str(args.image),
                "size": [w, h],
                "gpu": torch.cuda.get_device_name(),
                "torch": torch.__version__,
                "cuda": torch.version.cuda,
                "moge2": depth_stats,
                "sam2": mask_stats,
                "test_box": box,
                "mask_pixels": int(mask.sum()),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
