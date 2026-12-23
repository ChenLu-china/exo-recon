"""Probe Mathes perception with one synthetic image, without reading scene data."""

import base64
import io
import json
import os

from native3d.config import load_config
from native3d.providers.language import stream_json
from openai import APIError, OpenAI
from PIL import Image


def main():
    cfg = load_config()["perception"]
    key = os.environ.get("MATHES_LLM_KEY", "").strip()
    if not key:
        raise SystemExit("Set MODELGO_API_KEY in docker/mathes/.env")
    if cfg["base_url"].rstrip("/") != "https://api.modelgo.ai/v1" or cfg["model"] != "gpt-6.1-sol":
        raise SystemExit("Unexpected ModelGo endpoint or model")
    buf = io.BytesIO()
    Image.new("RGB", (128, 128), "blue").save(buf, format="JPEG")
    url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    content = [
        {"type": "input_text", "text": "Return JSON with color set to red, green or blue."},
        {"type": "input_image", "image_url": url, "detail": "high"},
    ]
    answer = ""
    completed = False
    try:
        with OpenAI(api_key=key, base_url=cfg["base_url"], max_retries=0, timeout=45) as client:
            events = stream_json(
                client, cfg, cfg["model"], "Identify the image color.", content, "low", 512, key
            )
            for event in events:
                if event.type == "response.output_text.delta":
                    answer += event.delta
                elif event.type == "response.completed":
                    completed = event.response.status == "completed"
                    usage = event.response.usage
                    if usage:
                        print("Input/output tokens:", usage.input_tokens, usage.output_tokens)
    except APIError as exc:
        raise SystemExit(f"{type(exc).__name__} HTTP {getattr(exc, 'status_code', None)}") from None
    if not completed or json.loads(answer) != {"color": "blue"}:
        raise SystemExit("Incomplete stream or incorrect JSON color")
    print("ModelGo gpt-6.1-sol vision + streaming JSON OK")


if __name__ == "__main__":
    main()
