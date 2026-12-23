"""Exercise upstream SAM3 image segmentation and Pi3X lifting without an Agent."""

import json
import runpy
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def make_summary(out, result, frames):
    sheet = Image.new("RGB", (3 * 512, 5 * 320), "#101719")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=17)
    for column, item in enumerate(result["items"]):
        for view in item["overlays"]:
            slot = view["slot"]
            x, y = column * 512, slot * 320
            label = frames[slot]["camera_id"] + "  /  " + item["id"]
            draw.text((x + 10, y + 6), label, font=font, fill="#abede0")
            with Image.open(view["path"]) as photo:
                sheet.paste(photo.resize((512, 288), Image.Resampling.LANCZOS), (x, y + 32))
    sheet.save(out / "summary.jpg", quality=92)


def main():
    config = json.loads(
        subprocess.check_output(["aha3d", "run", "--config", "/work/run.json", "--dry-run"])
    )["pipeline_config"]
    out = Path("/work/sam3")
    out.mkdir()
    context = out / "context.json"
    context.write_text(json.dumps(config, indent=2))
    spec = {
        "config": str(context),
        "confidence": 0.3,
        "items": [
            {"id": key, "prompt": text}
            for key, text in (("desk", "desk"), ("shelf", "shelving unit"), ("tripod", "tripod"))
        ],
    }
    (out / "spec.json").write_text(json.dumps(spec, indent=2))
    measure = runpy.run_path("/opt/aha/tools/reconstruction_scripts/sam3_measure.py")["run"]
    result = measure(spec, out)
    (out / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    with np.load(Path(config["pi3x"]) / "predictions.npz") as archive:
        valid = archive["non_edge"]
        xyz = archive["points"]
    for item in result["items"]:
        points = []
        if [v["slot"] for v in item["overlays"]] != list(range(5)):
            raise ValueError("Expected all five views")
        for view in item["overlays"]:
            i = view["slot"]
            with np.load(view["mask"]) as a:
                mask = a["mask"]
            if mask.shape != (1080, 1920) or mask.dtype != bool:
                raise ValueError("Expected a native-resolution binary mask")
            selected = np.asarray(
                Image.fromarray(mask).resize(valid.shape[1:][::-1], Image.Resampling.NEAREST)
            )
            points.append(xyz[i][selected & valid[i]])
        with np.load(item["cloud"]) as a:
            np.testing.assert_allclose(a["vertices"], np.concatenate(points), atol=1e-6)
        print(item["id"], item["count"], [len(p) for p in points])
        if not item["count"]:
            raise ValueError("No visible reference points for " + item["id"])

    make_summary(out, result, json.loads(Path(config["frames"]).read_text())["frames"])


if __name__ == "__main__":
    main()
