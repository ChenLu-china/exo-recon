"""Prepare a local experiment folder without launching the upstream project."""

import argparse
import re
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path

import yaml

from syna_exo_recon.datasets.scene import load_scene


def component(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w-][\w.-]*", value):
        raise ValueError(f"Invalid path component: {value!r}")
    return value


def read_yaml(path):
    return yaml.safe_load(path.read_text())


def prepare(root, recipe, run_id):
    config = root / "configs"
    experiment = config / "experiments" / f"{component(recipe)}.yaml"
    spec = read_yaml(experiment)
    method = component(spec["method"])
    dataset = component(spec["dataset"])
    scene = component(spec["scene"])
    method_path = config / "methods" / f"{method}.yaml"
    dataset_path = config / "datasets" / f"{dataset}.yaml"
    settings = read_yaml(method_path)
    source = read_yaml(dataset_path)
    repo = settings["repository"]
    lock = root / "repos.lock.yaml"
    commit = read_yaml(lock)["repositories"][repo]["version"]
    checkout = root / repo
    if not (checkout / ".git").exists():
        raise FileNotFoundError(f"Run vcs import --input repos.lock.yaml first: {checkout}")
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    if actual != commit:
        raise ValueError(f"{repo}: expected {commit}, found {actual}")
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=checkout))
    ids = spec["views"]
    if (
        not isinstance(ids, list)
        or len(ids) != settings["input_views"]
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("Invalid input view count or duplicate IDs")
    manifest = root / source["root"] / scene / source["manifest"]
    views, digest = load_scene(manifest)
    by_id = {v.name: v for v in views}
    if not set(ids) <= by_id.keys():
        raise ValueError(f"Unknown views: {set(ids) - by_id.keys()}")
    prompt = root / "experiments" / method / "prompts" / component(spec["prompt"])
    prompt_bytes = prompt.read_bytes()
    out = root / "runs" / method / scene / component(run_id)
    out.mkdir(parents=True)
    for folder in ("config", "prompts", "inputs", "logs", "native", "artifacts"):
        (out / folder).mkdir()
    for path, name in [
        (experiment, "experiment.yaml"),
        (method_path, "method.yaml"),
        (dataset_path, "dataset.yaml"),
        (lock, "repos.lock.yaml"),
    ]:
        shutil.copyfile(path, out / "config" / name)
    (out / "prompts" / prompt.name).write_bytes(prompt_bytes)
    selected = {}
    for index, name in enumerate(ids):
        image = by_id[name].path
        target = out / "inputs" / f"view_{index}{image.suffix}"
        shutil.copyfile(image, target)
        selected[name] = {
            "path": target.relative_to(out).as_posix(),
            "sha256": sha256(target.read_bytes()).hexdigest(),
        }
    report = {
        "schema": 1,
        "experiment_id": run_id,
        "status": "planned",
        "method": {"name": method, "commit": commit, "dirty": dirty},
        "dataset": {
            "name": dataset,
            "scene": scene,
            "scene_sha256": digest,
            "views": ids,
            "inputs": selected,
            "use_calibration": settings["use_calibration"],
        },
        "harness": {
            "agent": settings["agent"],
            "prompt": f"prompts/{prompt.name}",
            "prompt_sha256": sha256(prompt_bytes).hexdigest(),
            "model": None,
            "tools": None,
        },
        "runtime": spec["runtime"],
    }
    for file in ("metrics.json", "resources.json"):
        (out / file).write_text("{}\n")
    (out / "notes.md").write_text("# 实验记录\n")
    (out / "run.yaml").write_text(yaml.safe_dump(report, sort_keys=False, allow_unicode=True))
    return out


def main():
    parser = argparse.ArgumentParser(
        description="Prepare an experiment only. Run from the repository root."
    )
    parser.add_argument("recipe")
    parser.add_argument("run_id")
    args = parser.parse_args()
    print(prepare(Path.cwd(), args.recipe, args.run_id))


if __name__ == "__main__":
    main()
