"""Bundle a single exported scene with the viewer for local file:// use."""

import base64
import json
import re
import sys
from pathlib import Path


def bundle(dist, scene):
    if not re.fullmatch("[a-zA-Z0-9_-]+", scene):
        raise ValueError("Invalid scene ID")
    folder = dist / scene
    manifest = json.loads((folder / "index.json").read_text())
    manifest["name"] = scene
    for view in manifest["views"]:
        name = view["id"]
        if Path(name).name != name:
            raise ValueError("Invalid camera ID")
        files = [("image", "jpg", "image/jpeg")]
        if manifest.get("schema", 1) == 2:
            files.extend([("mask", "png", "image/png"), ("glb", "glb", "model/gltf-binary")])
        else:
            files.append(("ply", "ply", "application/octet-stream"))
        for key, suffix, mime in files:
            data = base64.b64encode((folder / f"{name}.{suffix}").read_bytes()).decode()
            view[key] = f"data:{mime};base64,{data}"
    html = (dist / "index.html").read_text()
    (js,) = (dist / "assets").glob("*.js")
    (css,) = (dist / "assets").glob("*.css")
    html, styles = re.subn(
        r'<link [^>]*href="/assets/[^"]+.css"[^>]*>',
        lambda _: f"<style>{css.read_text()}</style>",
        html,
    )
    js_source = js.read_text().replace("</script", r"<\/script")
    data = json.dumps(manifest).replace("<", r"\u003c")
    html, modules = re.subn(
        r'<script [^>]*src="/assets/[^"]+.js"[^>]*></script>',
        lambda _: (
            f'<script>window.embeddedScene={data}</script><script type="module">{js_source}</script>'
        ),
        html,
    )
    if styles != 1 or modules != 1:
        raise ValueError("Unexpected build layout")
    dest = dist.parent.parent / "runs" / "viewer" / f"{scene}.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html)
    print(dest)


if __name__ == "__main__":
    bundle(
        Path(__file__).resolve().parent / "dist", sys.argv[1] if len(sys.argv) > 1 else "scene_001"
    )
