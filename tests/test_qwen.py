import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
QWEN = ROOT / "docker/qwen"


def test_image_service_is_private_and_matches_mathes():
    compose = yaml.safe_load((QWEN / "compose.yaml").read_text())
    server = compose["services"]["qwen"]
    client = compose["services"]["mathes"]
    assert "ports" not in server and server["networks"] == ["images"]
    assert compose["networks"]["images"]["internal"]
    assert "images" in client["networks"]
    assert "qwen" in client["environment"]["NO_PROXY"].split(",")
    config = json.loads((ROOT / "docker/mathes/mathes.json").read_text())
    image = config["providers"][config["modules"]["creator"]["image"]]
    assert image["type"] == "openai_image"
    assert image["base_url"] == "http://qwen:8000/v1"
    assert image["model"] == "qwen-image+edit-2509"
    key = server["environment"]["QWEN_LOCAL_KEY"]
    assert key == "${QWEN_LOCAL_KEY:-}"
    base = yaml.safe_load((ROOT / "docker/mathes/compose.yaml").read_text())
    assert base["services"]["mathes"]["environment"][image["api_key_env"]] == key
    assert image["image_slots"] == 1


def test_qwen_lock_has_shared_weights_and_both_transformers():
    files = {}
    for row in (QWEN / "weights.lock").read_text().splitlines():
        revision, digest, path = row.split()
        assert len(revision) == 40 and int(revision, 16)
        assert path not in files and ".." not in Path(path).parts
        if path.endswith(".safetensors"):
            assert len(digest) == 64 and int(digest, 16)
        files[path] = digest
    models = ["Qwen-Image", "Qwen-Image-Edit-2509"]
    for model, count in zip(models, [9, 5], strict=True):
        assert f"{model}/model_index.json" in files
        assert (
            sum(
                path.startswith(f"{model}/transformer/") and path.endswith(".safetensors")
                for path in files
            )
            == count
        )
    for part in ["vae/diffusion_pytorch_model.safetensors"] + [
        f"text_encoder/model-{i:05d}-of-00004.safetensors" for i in range(1, 5)
    ]:
        assert files[f"{models[0]}/{part}"] == files[f"{models[1]}/{part}"]
