"""Read the bundle with the AHA-3D interpreter, offline."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from aha3d.video_input.depth_review import pi3x_depths
from aha3d.video_input.fixed_inputs import load_inputs
from aha3d.video_input.survey import Survey


def cross_view_errors(root):
    """Compare projected Z with nearest valid target depth, including occlusions."""
    with np.load(root / "predictions.npz") as a:
        points, valid, depth = a["points"], a["non_edge"], a["local_points"][..., 2]
        cameras, intrinsics = a["camera_poses"], a["intrinsics"]
    n, h, w = valid.shape
    errors = []
    for i in range(n):
        world = points[i][valid[i]]
        for j in range(n):
            if i == j:
                continue
            pose = cameras[j]
            xyz = (world - pose[:3, 3]) @ pose[:3, :3]
            uvz = xyz[xyz[:, 2] > 1e-5] @ intrinsics[j].T
            x, y = np.rint(uvz[:, :2] / uvz[:, 2:]).astype(np.int64).T
            keep = (x >= 0) & (x < w) & (y >= 0) & (y < h)
            x, y, z = x[keep], y[keep], uvz[keep, 2]
            errors.append(np.abs(z - depth[j, y, x])[valid[j, y, x]])
    e = np.concatenate(errors)
    if not e.size:
        raise ValueError("No valid cross-view overlap")
    return {
        "overlap_samples": len(e),
        "median_abs_z_m": float(np.median(e)),
        "p90_abs_z_m": float(np.percentile(e, 90)),
    }


def main():
    ctx = json.loads(Path("run.json").read_text())["input"]
    data = load_inputs(ctx["frames"], ctx["cameras"])
    root = Path(ctx["pi3x"])
    info = json.loads((root / "report.json").read_text())
    with TemporaryDirectory() as temp:
        grid = Survey.open(ctx, scratch=Path(temp)).measured()
        n, h, w = grid.valid.shape
        samples = {
            i: {"c2w": data.pose(i), "K": data.K(i), "depth": np.zeros((h, w))} for i in range(n)
        }
        depths = pi3x_depths(data, root, samples)
        counts = [int(depths[i][1].sum()) for i in range(n)]
        if n != 5 or min(counts) == 0 or grid.valid.sum() != info["valid_points"]:
            raise ValueError("Missing Pi3X samples or camera")
        print(
            json.dumps(
                {
                    "survey_points": int(grid.valid.sum()),
                    "depth_pixels": counts,
                    **cross_view_errors(root),
                }
            )
        )


if __name__ == "__main__":
    main()
