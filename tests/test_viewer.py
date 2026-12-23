import json

import pytest

from viewer.offline import bundle


def test_offline_embeds_only_selected_assets(tmp_path):
    dist = tmp_path / "viewer/dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (assets / "viewer.js").write_text("console.log('loaded')")
    (assets / "viewer.css").write_text("body{margin:0}")
    (dist / "index.html").write_text(
        '<script type="module" src="/assets/viewer.js"></script>'
        '<link rel="stylesheet" href="/assets/viewer.css">'
    )
    folder = dist / "scene"
    folder.mkdir()
    (folder / "index.json").write_text(json.dumps({"views": [{"id": "cam0"}]}))
    (folder / "cam0.jpg").write_bytes(b"photo")
    (folder / "cam0.ply").write_bytes(b"points")
    (folder / "notes.txt").write_text("not for sharing")
    bundle(dist, "scene")
    html = (tmp_path / "runs/viewer/scene.html").read_text()
    assert "data:image/jpeg;base64,cGhvdG8=" in html
    assert "data:application/octet-stream;base64,cG9pbnRz" in html
    assert "not for sharing" not in html
    assert "/assets/" not in html
    with pytest.raises(ValueError, match="scene ID"):
        bundle(dist, "../scene")


def test_offline_flito_includes_mask_and_mesh_only(tmp_path):
    dist = tmp_path / "viewer/dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (assets / "viewer.js").write_text("void 0")
    (assets / "viewer.css").write_text("body{margin:0}")
    (dist / "index.html").write_text(
        '<script type="module" src="/assets/viewer.js"></script>'
        '<link rel="stylesheet" href="/assets/viewer.css">'
    )
    folder = dist / "flito"
    folder.mkdir()
    manifest = {"schema": 2, "axes": "lito-z-up", "views": [{"id": "cam0", "faces": 42}]}
    (folder / "index.json").write_text(json.dumps(manifest))
    for ext in ("jpg", "png", "glb", "ply"):
        (folder / f"cam0.{ext}").write_bytes(ext.encode())
    bundle(dist, "flito")
    html = (tmp_path / "runs/viewer/flito.html").read_text()
    assert "data:image/png;base64,cG5n" in html
    assert "data:model/gltf-binary;base64,Z2xi" in html
    assert "application/octet-stream" not in html
