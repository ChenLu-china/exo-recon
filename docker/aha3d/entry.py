import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path


def smoke(model):
    from PIL import Image

    token = secrets.token_hex(5)
    Path("probe.txt").write_text(token)
    Image.new("RGB", (160, 160), "blue").save("sample.png")
    cmd = [
        "codex",
        "exec",
        "--skip-git-repo-check",
        "--ephemeral",
        "--model",
        model,
        "--json",
        "--sandbox",
        "danger-full-access",
        "-i",
        "sample.png",
        "--",
        "Run cat probe.txt exactly once via the shell. Reply only with the dominant color of the attached image in English followed by the file content, separated by one space.",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=150)
    events = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
    items = [e["item"] for e in events if e.get("type") == "item.completed"]
    tool = any(
        i.get("type") == "command_execution" and token in i.get("aggregated_output", "")
        for i in items
    )
    vision = any(
        i.get("type") == "agent_message" and i.get("text", "").strip().lower() == "blue " + token
        for i in items
    )
    print(
        model,
        "tool",
        tool,
        "image_and_token",
        vision,
        [e.get("usage") for e in events if e.get("type") == "turn.completed"],
    )
    if not (r.returncode == 0 and tool and vision):
        print(
            (
                r.stderr[-500:]
                + str([e for e in events if e.get("type") in ["error", "turn.failed"]])[-500:]
            ).replace(os.environ["MODELGO_API_KEY"], "***")
        )
        sys.exit(1)


def configure(folder, model):
    inputs = folder / "input"
    manifest = json.loads((inputs / "observations.json").read_text())
    expected = ["GX010429", "GX010436", "GX010505", "GX011465", "GX018036"]
    if [row["camera_id"] for row in manifest["frames"]] != expected:
        raise ValueError("Expected the five ordered training cameras")
    if any("GX018087" in f.name for f in folder.rglob("*")) or (folder / "held.json").exists():
        raise ValueError("Use a fresh work directory without holdout data")
    runtime = {
        "schema_version": 1,
        "python": sys.executable,
        "blender": shutil.which("blender"),
        "gpu": 0,
        "threads": 8,
    }
    config = {
        "schema_version": 1,
        "name": "gopro5",
        "out": str(folder / "output"),
        "runtime": str(folder / "runtime.json"),
        "input": {
            "frames": str(inputs / "observations.json"),
            "cameras": str(inputs / "cameras.json"),
        },
        "minimum": {
            "enabled": True,
            "rounds": 2,
            "model": model,
            "reasoning_effort": "high",
            "timeout_seconds": 3600,
            "task_instructions": "Use one shared metric scene. Keep source cameras fixed. Use repaired photos for appearance. Exclude zero pixels in CAMERA_ID.valid.png from landmark measurements. Check each camera for self-occlusion by the modeled capture rig. Compare multiple views before and after revisions and report residual errors.",
        },
        "geometry": {"enabled": False},
        "appearance": {"enabled": False},
    }
    if os.getenv("AHA_PI3X") == "1":
        bundle = folder / "pi3x"
        subprocess.run(["sha256sum", "--check", bundle / "input.sha256"], cwd=inputs, check=True)
        runtime["pi3x"] = {
            key: os.environ["PI3X_" + key.upper()] for key in ("python", "repo", "checkpoint")
        }
        config["input"].update(
            pi3x=str(bundle),
            cameras=str(bundle / "cameras.json"),
            reference=str(bundle / "reference_samples.npz"),
        )
        config["minimum"]["task_instructions"] += (
            " Use the calibrated Pi3X samples and dense depth for geometry checks. Treat predicted depth as an estimate."
        )
    if os.getenv("AHA_SAM3") == "1":
        runtime["sam3"] = {
            "python": os.environ["SAM3_PYTHON"],
            "checkpoint": os.environ["SAM3_CHECKPOINT"],
        }
        if "pi3x" in runtime:
            config["minimum"]["task_instructions"] += (
                " Use sam3_measure to locate visible objects in Pi3X. Inspect overlays across"
                " views before fitting geometry. A mask may combine multiple instances."
            )
    for name, data in [("runtime", runtime), ("run", config)]:
        path = folder / (name + ".json")
        if path.exists() and json.loads(path.read_text()) != data:
            raise ValueError("Configuration differs. Use a fresh work directory")
        if not path.exists():
            path.write_text(json.dumps(data, indent=2))
    return folder / "run.json"


if __name__ == "__main__":
    mode, model = sys.argv[1:]
    shutil.copyfile("/opt/modelgo.toml", "/codex/config.toml")
    if mode == "smoke":
        smoke(model)
    elif mode in ("check", "run"):
        config = configure(Path("/work"), model)
        subprocess.run(["aha3d", "check-config", "--config", config], check=True)
        cmd = ["aha3d", "run", "--config", config]
        subprocess.run([*cmd, "--dry-run"], check=True)
        if mode == "run":
            subprocess.run(cmd, check=True)
