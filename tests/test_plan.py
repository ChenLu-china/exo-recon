import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from syna_exo_recon.artifacts.plan import prepare, read_yaml
from tools.demo import generate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def hub(tmp_path):
    for folder in ("configs", "experiments"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    repo = tmp_path / "deps/mathes"
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.org",
            "commit",
            "--allow-empty",
            "-qm",
            "fixture",
        ],
        cwd=repo,
        check=True,
    )
    lock = read_yaml(ROOT / "repos.lock.yaml")
    lock["repositories"]["deps/mathes"]["version"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=repo, text=True
    ).strip()
    (tmp_path / "repos.lock.yaml").write_text(yaml.safe_dump(lock))
    generate(tmp_path / "data/gopro/scene_001")
    return tmp_path


def test_plan(hub):
    path = prepare(hub, "mathes_gopro", "run1")
    report = read_yaml(path / "run.yaml")
    assert report["status"] == "planned"
    assert report["method"]["dirty"] is False
    assert list((path / "inputs").iterdir()) == [path / "inputs/view_0.png"]
    assert (path / "inputs/view_0.png").read_bytes() == (
        hub / "data/gopro/scene_001/cam0.png"
    ).read_bytes()
    assert (path / report["harness"]["prompt"]).read_bytes() == (
        hub / "experiments/mathes/prompts/single_view.md"
    ).read_bytes()
    assert (path / "config/repos.lock.yaml").read_bytes() == (hub / "repos.lock.yaml").read_bytes()
    with pytest.raises(FileExistsError):
        prepare(hub, "mathes_gopro", "run1")


@pytest.mark.parametrize("views", [["cam0", "cam1"], ["unknown"]])
def test_invalid_views(hub, views):
    recipe = hub / "configs/experiments/mathes_gopro.yaml"
    recipe.write_text(yaml.safe_dump({**read_yaml(recipe), "views": views}))
    with pytest.raises(ValueError, match="view"):
        prepare(hub, "mathes_gopro", "bad")
    assert not (hub / "runs").exists()


def test_lock_mismatch(hub):
    shutil.copyfile(ROOT / "repos.lock.yaml", hub / "repos.lock.yaml")
    with pytest.raises(ValueError, match="expected"):
        prepare(hub, "mathes_gopro", "bad")


def test_no_escape(hub):
    with pytest.raises(ValueError, match="path component"):
        prepare(hub, "mathes_gopro", "../bad")
