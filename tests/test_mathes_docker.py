import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_mathes_offline_checks():
    folder = ROOT / "docker/mathes"
    offline = yaml.safe_load((folder / "offline.yaml").read_text())["services"]["mathes"]
    assert offline["network_mode"] == "none"
    assert offline["environment"]["MATHES_LLM_KEY"] == ""
    assert offline["environment"]["MATHES_GEN_KEY"] == ""
    config = json.loads((folder / "mathes.json").read_text())
    assert config["local_models"]["install"] == ["moge2", "sam2", "trellis_cpp"]
    assert config["modules"]["creator"]["mesh"] == "local_mesh"
    assert config["providers"]["local_mesh"] == {"type": "trellis", "backend": "cpp"}
    assert config["modules"]["creator"]["mesh_fallback"] is None
    assert config["paths"]["models"] == "/models"


def test_mathes_openai_and_proxy():
    folder = ROOT / "docker/mathes"
    config = json.loads((folder / "mathes.json").read_text())
    assert config["providers"]["main_llm"] == {
        "type": "openai_responses",
        "base_url": "${MATHES_LLM_URL}",
        "api_key_env": "MATHES_LLM_KEY",
        "model": "gpt-6.1-sol",
        "models": {"taxonomy": "gpt-6.1-sol"},
    }
    online = yaml.safe_load((folder / "compose.yaml").read_text())["services"]["mathes"]
    offline = yaml.safe_load((folder / "offline.yaml").read_text())["services"]["mathes"]
    assert online["environment"]["MATHES_LLM_URL"] == "https://api.modelgo.ai/v1"
    assert online["environment"]["MATHES_LLM_KEY"] == "${MODELGO_API_KEY:-}"
    assert offline["environment"]["MATHES_LLM_URL"] == "http://127.0.0.1:1"
    for key in ("HTTPS_PROXY", "NO_PROXY"):
        assert online["environment"][key] is None
        assert offline["environment"][key] == ""


def test_pinned_sources():
    tracked, locked = [
        yaml.safe_load((ROOT / name).read_text())["repositories"]
        for name in ("repos.yaml", "repos.lock.yaml")
    ]
    assert tracked.keys() == locked.keys()
    for name in ("mathes", "MoGe", "sam2", "utils3d", "ml-flito", "aha-3d", "Pi3", "sam3"):
        key = f"deps/{name}"
        assert tracked[key]["url"] == locked[key]["url"]
        assert len(locked[key]["version"]) == 40
        int(locked[key]["version"], 16)
