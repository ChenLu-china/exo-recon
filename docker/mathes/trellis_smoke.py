"""Run Mathes' single-image mesh provider offline, without an image API."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import trimesh
from native3d.config import load_config
from native3d.specialists import legacy_imports
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    generation = load_config(offline=True)["generation"]
    settings = generation["trellis"]
    if generation["mesh_provider"] != "trellis" or settings["backend"] != "cpp":
        raise RuntimeError("Expected TRELLIS.2 via trellis.cpp")
    legacy_imports()
    from providers.contracts import GenerationRequest
    from providers.local_image_mesh import LocalImageMeshProvider

    output = Path("/runtime/trellis")
    output.mkdir(exist_ok=True)
    with Image.open(args.image) as image:
        name = hashlib.sha256(args.image.read_bytes()).hexdigest()[:16]
        png = output / f"{name}.png"
        image.convert("RGBA").save(png)
    provider = LocalImageMeshProvider("trellis", output, settings)
    asset = provider.generate(
        GenerationRequest(
            asset_id=name,
            display_name=args.image.stem,
            reference_type="image",
            reference_image_uri=str(png),
        )
    )
    scene = trimesh.load_scene(asset.glb_path)
    if not scene.geometry or any(
        not len(mesh.faces) or not np.isfinite(mesh.vertices).all()
        for mesh in scene.geometry.values()
    ):
        raise RuntimeError("Empty or invalid mesh")
    print(asset.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
