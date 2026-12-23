import json

import cv2
import numpy as np
import pytest

from experiments.aha3d.prepare import IDS, prepare


def test_aha_fixed_views(tmp_path):
    for d in ("images", "masks", "valid_masks"):
        (tmp_path / d).mkdir()
    views = []
    for i, name in enumerate([*IDS, "GX018087"]):
        pose = np.eye(4)
        pose[0, 3] = i
        views.append(
            {
                "id": name,
                "size": [1920, 1080],
                "model": "pinhole",
                "distortion": [],
                "image": f"images/{name}.png",
                "K": np.diag([800 + i, 800, 1]).tolist(),
                "world_to_camera": pose.tolist(),
            }
        )
        if name not in IDS:
            continue
        mask = np.zeros((1080, 1920), np.uint8)
        assert cv2.imwrite(str(tmp_path / "images" / f"{name}.png"), mask)
        mask[0, 0] = 255
        assert cv2.imwrite(str(tmp_path / "masks" / f"{name}.png"), mask)
        mask[:] = 255
        mask[0, 1] = 0
        assert cv2.imwrite(str(tmp_path / "valid_masks" / f"{name}.png"), mask)
    source = tmp_path / "scene.json"
    scene = {"unit": "m", "convention": "opencv_w2c", "views": views[::-1]}
    source.write_text(json.dumps(scene))
    dst = tmp_path / "out"
    prepare(tmp_path, dst, repaired=False)
    cam = json.loads((dst / "cameras.json").read_text())
    assert [v["camera_id"] for v in cam["frames"]] == IDS
    assert cam["frames"][3]["c2w"][0][3] == -3
    assert cam["frames"][3]["intrinsics_source"][0][0] == 803
    assert not list(dst.glob("GX018087*"))
    assert cv2.imread(str(dst / f"{IDS[0]}.png"), 0)[0, :3].tolist() == [127, 127, 0]
    repaired = tmp_path / "repaired"
    prepare(tmp_path, repaired)
    for key in IDS:
        np.testing.assert_array_equal(
            cv2.imread(str(repaired / f"{key}.png")),
            cv2.imread(str(tmp_path / "images" / f"{key}.png")),
        )
    assert cv2.imread(str(repaired / f"{IDS[0]}.valid.png"), 0)[0, :3].tolist() == [0, 0, 255]
    source.write_text(json.dumps(dict(scene, unit="mm")))
    with pytest.raises(ValueError):
        prepare(tmp_path, tmp_path / "fail")


def test_sam3_runtime_is_opt_in(tmp_path, monkeypatch):
    from docker.aha3d.entry import configure

    for enabled in (False, True):
        folder = tmp_path / str(enabled)
        inputs = folder / "input"
        inputs.mkdir(parents=True)
        (inputs / "observations.json").write_text(
            json.dumps({"frames": [{"camera_id": key} for key in IDS]})
        )
        monkeypatch.delenv("AHA_PI3X", raising=False)
        monkeypatch.setenv("AHA_SAM3", str(int(enabled)))
        monkeypatch.setenv("SAM3_PYTHON", "/opt/sam3-env/bin/python")
        monkeypatch.setenv("SAM3_CHECKPOINT", "/models/sam3/sam3.pt")
        configure(folder, "gpt-6.3-astra")
        runtime = json.loads((folder / "runtime.json").read_text())
        assert ("sam3" in runtime) == enabled
        if enabled:
            assert runtime["sam3"]["checkpoint"] == "/models/sam3/sam3.pt"
