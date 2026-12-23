import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np


@dataclass
class View:
    name: str
    path: Path
    image: np.ndarray
    K: np.ndarray
    pose: np.ndarray
    model: str
    distortion: np.ndarray

    def ideal_pixels(self, xy):
        if self.model == "pinhole":
            return xy
        undistort = cv2.fisheye.undistortPoints if self.model == "fisheye" else cv2.undistortPoints
        return undistort(xy.reshape(-1, 1, 2), self.K, self.distortion, P=self.K).reshape(-1, 2)


def load_scene(path: Path):
    raw = path.read_bytes()
    digest = sha256(raw)
    scene = json.loads(raw)
    if (scene["schema"], scene["unit"], scene["convention"]) != (1, "m", "opencv_w2c"):
        raise ValueError("Expected schema 1, m, opencv_w2c")
    views = []
    for v in scene["views"]:
        name = v["id"]
        if not isinstance(name, str) or not name or any(x.name == name for x in views):
            raise ValueError(f"Invalid or duplicate view ID {name}")
        K, pose, d = [np.asarray(v[k], dtype=float) for k in ("K", "world_to_camera", "distortion")]
        if not all(np.isfinite(x).all() for x in (K, pose, d)):
            raise ValueError(f"{name}: non-finite calibration")
        if (
            K.shape != (3, 3)
            or min(K[0, 0], K[1, 1]) <= 0
            or not np.allclose(K[[0, 1, 2, 2, 2], [1, 0, 0, 1, 2]], [0, 0, 0, 0, 1])
        ):
            raise ValueError(f"{name}: invalid pinhole matrix")
        R = pose[:3, :3] if pose.shape == (4, 4) else None
        if (
            R is None
            or not np.allclose(pose[3], [0, 0, 0, 1])
            or not np.allclose(R.T @ R, np.eye(3), atol=1e-5)
            or np.linalg.det(R) < 0
        ):
            raise ValueError(f"{name}: invalid rigid transform")
        model = v["model"]
        if d.ndim != 1 or d.size not in {"pinhole": (0,), "opencv": (4, 5, 8), "fisheye": (4,)}.get(
            model, ()
        ):
            raise ValueError(f"{name}: unknown model or distortion coefficients")
        image_path = path.parent / v["image"]
        buf = image_path.read_bytes()
        digest.update(sha256(buf).digest())
        img = cv2.imdecode(
            np.frombuffer(buf, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION
        )
        if img is None or list(img.shape[1::-1]) != v["size"]:
            raise ValueError(f"{name}: image decode or calibration size mismatch")
        views.append(View(name, image_path, img, K, pose, model, d))
    if len(views) < 2:
        raise ValueError("Need at least two views")
    return views, digest.hexdigest()
