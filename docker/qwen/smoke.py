"""End-to-end Mathes ImageAPI smoke test using local, synthetic inputs only."""

import os
from datetime import datetime, timezone
from pathlib import Path

import requests
from native3d.config import load_config
from native3d.specialists import legacy_imports
from PIL import Image, ImageChops


def main():
    legacy_imports()
    from providers.openrouter_image import build_image_client

    cfg = load_config(offline=True)["generation"]
    if cfg["image"]["base_url"] != "http://qwen:8000/v1":
        raise RuntimeError("Refusing to send the smoke test to a nonlocal provider")
    health = requests.get("http://qwen:8000/health", timeout=8)
    health.raise_for_status()
    if health.json()["model"] != cfg["image"]["model"]:
        raise RuntimeError("Unexpected Qwen model")
    client = build_image_client(cfg, api_key=os.environ["MATHES_GEN_KEY"])
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = Path("/runtime/qwen") / run
    folder.mkdir(parents=True)
    source = folder / "chair.png"
    edited = folder / "chair_edit.png"
    print(folder, flush=True)
    client.generate(
        prompt="Studio product photograph of one mustard yellow upholstered armchair with "
        "four visible tapered walnut legs, viewed from the front at a three-quarter angle. "
        "Entire chair centered, seamless white background, soft light, no other objects.",
        output_path=source,
    )
    client.generate(
        prompt="Change all mustard yellow upholstery to deep teal blue. Preserve the exact "
        "chair shape, wooden legs, camera angle, white background and lighting.",
        reference_image_uris=[str(source)],
        output_path=edited,
    )
    with Image.open(source) as a, Image.open(edited) as b:
        if a.size != (1024, 1024) or b.size != a.size:
            raise RuntimeError("Unexpected image dimensions")
        if not ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox():
            raise RuntimeError("Unchanged edit")
    print("Mathes generation and edit passed")


if __name__ == "__main__":
    main()
