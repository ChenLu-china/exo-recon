import json

import cv2
import numpy as np
import pytest

from syna_exo_recon.datasets.scene import load_scene
from tools.demo import generate


@pytest.mark.parametrize(
    "key,value",
    [
        ("size", [360, 640]),
        ("id", "cam1"),
        ("model", "unknown"),
        ("world_to_camera", np.diag([-1, 1, 1, 1]).tolist()),
    ],
)
def test_invalid_input(tmp_path, key, value):
    path = generate(tmp_path / "input")
    data = json.loads(path.read_text())
    data["views"][0][key] = value
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        load_scene(path)


@pytest.mark.parametrize("model", ["opencv", "fisheye"])
def test_undistort(tmp_path, model):
    path = generate(tmp_path / "input")
    scene = json.loads(path.read_text())
    scene["views"][0].update(model=model, distortion=[0.02, 0.001, 0, 0])
    path.write_text(json.dumps(scene))
    v = load_scene(path)[0][0]
    project = cv2.fisheye.projectPoints if model == "fisheye" else cv2.projectPoints
    pixels, _ = project(np.array([[[0.4, 0.2, 1.0]]]), np.zeros(3), np.zeros(3), v.K, v.distortion)
    np.testing.assert_allclose(v.ideal_pixels(pixels), [[520, 280]], atol=1e-5)
