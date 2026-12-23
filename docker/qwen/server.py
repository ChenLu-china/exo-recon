"""Local subset of the OpenAI Images protocol used by Mathes."""

import asyncio
import base64
import hmac
import io
import json
import os
import time
from contextlib import asynccontextmanager

import torch
import uvicorn
from accelerate import dispatch_model
from diffusers import QwenImageEditPlusPipeline, QwenImagePipeline
from PIL import Image
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.routing import Route

MODEL = "qwen-image+edit-2509"


def place(transformer):
    # Keep the input/output projections with the shared text encoder and VAE.
    blocks = transformer.transformer_blocks
    if len(blocks) != 60:
        raise RuntimeError("Unexpected Qwen transformer layout")
    mapping = {k: 0 for k, _ in transformer.named_children() if k != "transformer_blocks"}
    mapping.update({f"transformer_blocks.{i}": 1 + i // 20 for i in range(60)})
    dispatch_model(transformer, device_map=mapping, main_device=0)


@asynccontextmanager
async def lifespan(app):
    if not os.getenv("QWEN_LOCAL_KEY"):
        raise RuntimeError("Missing QWEN_LOCAL_KEY")
    if torch.cuda.device_count() != 4:
        raise RuntimeError("Expected four CUDA devices")
    for i in range(4):
        print(i, torch.cuda.get_device_properties(i), flush=True)
    options = {"torch_dtype": torch.bfloat16, "local_files_only": True}
    gen = QwenImagePipeline.from_pretrained("/models/Qwen-Image", **options)
    gen.text_encoder.to("cuda:0")
    gen.vae.to("cuda:0")
    place(gen.transformer)
    edit = QwenImageEditPlusPipeline.from_pretrained(
        "/models/Qwen-Image-Edit-2509", text_encoder=gen.text_encoder, vae=gen.vae, **options
    )
    place(edit.transformer)
    app.state.pipes = {"generations": gen, "edits": edit}
    app.state.lock = asyncio.Lock()
    for pipe in app.state.pipes.values():
        pipe.set_progress_bar_config(disable=True)
    yield


@torch.inference_mode()
def render(pipe, prompt, refs, size):
    for i in range(4):
        torch.cuda.reset_peak_memory_stats(i)
    start = time.perf_counter()
    # The official edit example samples its initial noise with a CPU generator.
    steps, seed, rng = (40, 0, "cpu") if refs else (50, 42, "cuda:0")
    result = pipe(
        prompt=prompt,
        negative_prompt=" ",
        height=size,
        width=size,
        true_cfg_scale=4.0,
        num_inference_steps=steps,
        generator=torch.Generator(device=rng).manual_seed(seed),
        **({"image": refs} if refs else {}),
    ).images[0]
    low, high = result.convert("L").getextrema()
    if result.size != (size, size) or low == high:
        raise RuntimeError("Unexpected size or empty output")
    buf = io.BytesIO()
    result.save(buf, format="PNG")
    metrics = {
        "pipeline": type(pipe).__name__,
        "seconds": round(time.perf_counter() - start, 2),
        "peak_allocated_mib": [round(torch.cuda.max_memory_allocated(i) / 2**20) for i in range(4)],
        "size": size,
        "steps": steps,
        "seed": seed,
        "references": len(refs),
    }
    print(json.dumps(metrics), flush=True)
    return JSONResponse({"data": [{"b64_json": base64.b64encode(buf.getvalue()).decode()}]})


async def images(request):
    expected = "Bearer " + os.environ["QWEN_LOCAL_KEY"]
    if not hmac.compare_digest(
        request.headers.get("authorization", "").encode(), expected.encode()
    ):
        raise HTTPException(401)
    length = int(request.headers.get("content-length", "0"))
    if not 0 < length <= 48 * 1024**2:
        raise HTTPException(413)
    mode = request.path_params["mode"]
    if mode not in request.app.state.pipes:
        raise HTTPException(404)
    refs = []
    async with request.app.state.lock:
        if mode == "edits":
            async with request.form(max_files=3, max_fields=3) as form:
                payload = dict(form)
                files = form.getlist("image[]") or form.getlist("image")
                if not files or any(not hasattr(f, "file") for f in files):
                    raise HTTPException(400, "Expected image[]")
                for upload in files:
                    try:
                        with Image.open(upload.file) as img:
                            if img.width * img.height > 24000000 or max(img.size) > 12 * min(
                                img.size
                            ):
                                raise HTTPException(400, "Invalid reference dimensions")
                            refs.append(img.convert("RGB"))
                    except (OSError, Image.DecompressionBombError) as exc:
                        raise HTTPException(400, "Invalid image") from exc
        else:
            try:
                payload = await request.json()
            except ValueError as exc:
                raise HTTPException(400, "Invalid JSON") from exc
        if not isinstance(payload, dict) or payload.get("model") != MODEL:
            raise HTTPException(400, "Unknown model")
        prompt = payload.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise HTTPException(400, "Missing prompt")
        size = payload.get("size", "1024x1024")
        if size not in ("512x512", "1024x1024"):
            raise HTTPException(400, "Unsupported size")
        return await asyncio.to_thread(
            render, request.app.state.pipes[mode], prompt, refs, int(size.split("x")[0])
        )


async def health(request):
    return JSONResponse({"model": MODEL, "ready": list(request.app.state.pipes)})


app = Starlette(
    routes=[Route("/health", health), Route("/v1/images/{mode}", images, methods=["POST"])],
    lifespan=lifespan,
)
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, access_log=False)
