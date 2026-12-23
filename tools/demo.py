"""Five parallel cameras see a textured plane at z=3 m."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np


def generate(root):
    root.mkdir(parents=True)
    texture = np.random.default_rng(42).integers(0, 256, (360, 720, 3), dtype=np.uint8)
    views = []
    for i in range(5):
        pose = np.eye(4)
        pose[0, 3] = -0.12 * i
        image = f"cam{i}.png"
        if not cv2.imwrite(str(root / image), texture[:, 20 * i : 20 * i + 640]):
            raise OSError(image)
        views.append(
            {
                "id": f"cam{i}",
                "image": image,
                "size": [640, 360],
                "model": "pinhole",
                "K": [[500, 0, 320], [0, 500, 180], [0, 0, 1]],
                "distortion": [],
                "world_to_camera": pose.tolist(),
            }
        )
    path = root / "scene.json"
    path.write_text(
        json.dumps({"schema": 1, "unit": "m", "convention": "opencv_w2c", "views": views}, indent=2)
    )
    return path


if __name__ == "__main__":
    print(generate(Path(sys.argv[1])))
