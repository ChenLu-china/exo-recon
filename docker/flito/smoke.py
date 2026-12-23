"""Exercise the local FLiTo demo with one object image and archive both exports."""

import argparse
import json
import os
import struct
import subprocess
import time
from pathlib import Path


def request(route, **fields):
    port = int(os.getenv("FLITO_PORT", "8016"))
    url = f"http://127.0.0.1:{port}/{route.removeprefix('./')}"
    command = ["curl", "-fsS", "--max-time", "600", url]
    for key, value in fields.items():
        command.extend(["-F", f"{key}={value}"])
    return subprocess.check_output(command)


def generate(route, **fields):
    for line in request(route, **fields).splitlines():
        if not line.startswith(b"data: "):
            continue
        event = json.loads(line[6:])
        if event["type"] == "error":
            raise RuntimeError(event["message"])
        if event["type"] == "complete":
            return event
    raise RuntimeError(f"{route} ended without a result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    (model,) = json.loads(request("models"))["models"]
    if model["checkpoint_name"] != "flito_1step.ckpt" or model["device"] != "cuda:0":
        raise RuntimeError(f"Unexpected FLiTo configuration: {model}")
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    pre = json.loads(request("preprocess", image=f"@{args.image.resolve(strict=True)}"))
    mid = model["model_id"]
    params = {
        key + "_by_model": json.dumps({mid: model["default_" + key]})
        for key in ("sampling_steps", "cfg_scale", "inference_mode", "ode_sampling_method")
    }
    gs = generate("generate-stream", preprocess_id=pre["preprocess_id"], model_ids=mid, **params)
    ply = request(gs["ply_url"])
    if not ply.startswith(b"ply\n") or b"end_header\n" not in ply:
        raise ValueError("Invalid PLY header")
    (args.output / "object.ply").write_bytes(ply)
    mesh = generate("decode-sdf-mesh-stream", result_id=gs["result_id"], model_id=mid)
    glb = request(mesh["glb_url"])
    if struct.unpack("<4sII", glb[:12]) != (b"glTF", 2, len(glb)) or not mesh["stats"]["num_faces"]:
        raise ValueError("Invalid or empty GLB")
    (args.output / "object.glb").write_bytes(glb)
    elapsed = time.monotonic() - start
    report = {
        "image": str(args.image),
        "model": model,
        "gs": gs,
        "mesh": mesh,
        "elapsed_s": elapsed,
    }
    (args.output / "results.json").write_text(json.dumps(report, indent=2))
    print(f"{mesh['stats']['num_faces']} triangles in {elapsed:.2f}s")


if __name__ == "__main__":
    main()
