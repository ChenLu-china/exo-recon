"""Pi3X conditioned on the fixed five-camera rig, exported as AHA-3D references."""

import json
import os
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

SIZE = (672, 378)
IDS = ["GX010429", "GX010436", "GX010505", "GX011465", "GX018036"]


def resize_k(k, src, dst):
    # OpenCV integer pixel centers. Pi3X gets an additional +0.5 at the model boundary.
    x, y = np.array(dst) / src
    return np.array([[x, 0, (x - 1) / 2], [0, y, (y - 1) / 2], [0, 0, 1]]) @ k


def scale_from_baselines(fixed, estimated):
    def distances(poses):
        centers = poses[:, :3, 3]
        i, j = np.triu_indices(len(centers), 1)
        return np.linalg.norm(centers[i] - centers[j], axis=1)

    a, b = distances(fixed), distances(estimated)
    if not np.all(np.isfinite([a, b])) or np.min([a, b]) < 1e-5:
        raise ValueError("Degenerate camera baseline")
    scale = float(np.median(a / b))
    return scale, np.abs(scale * b / a - 1)


def unproject(depth, k, poses):
    y, x = np.indices(depth.shape[1:], dtype=np.float32)
    rays = np.stack((x, y, np.ones_like(x)), axis=-1)
    local = np.einsum("nij,hwj->nhwi", np.linalg.inv(k), rays) * depth[..., None]
    points = np.einsum("nij,nhwj->nhwi", poses[:, :3, :3], local) + poses[:, None, None, :3, 3]
    return local, points


def load(src):
    manifest = json.loads((src / "observations.json").read_text())
    cameras = json.loads((src / "cameras.json").read_text())
    if (
        cameras["units"] != "m"
        or cameras["calibration_mode"] != "per_frame"
        or not np.array_equal(cameras["world_transform"], np.eye(4))
    ):
        raise ValueError("Expected original rig frame in metres")
    rgb = []
    valid = []
    ks = []
    poses = []
    for slot, (key, f, c) in enumerate(
        zip(IDS, manifest["frames"], cameras["frames"], strict=True)
    ):
        if not (
            f["camera_id"] == c["camera_id"] == key
            and f["source_frame"] == c["source_frame"] == f["slot"] == slot
            and f["path"] == key + ".png"
        ):
            raise ValueError("Unexpected camera or slot")
        image = cv2.imread(str(src / f["path"]))
        mask = cv2.imread(str(src / (key + ".valid.png")), 0)
        if (
            image is None
            or mask is None
            or image.shape[:2] != mask.shape
            or list(mask.shape[::-1]) != manifest["size_wh"]
        ):
            raise ValueError(key)
        rgb.append(cv2.resize(image, SIZE, interpolation=cv2.INTER_AREA)[:, :, ::-1])
        valid.append(
            cv2.resize(mask.astype(np.float32), SIZE, interpolation=cv2.INTER_AREA) > 254.99
        )
        k = resize_k(np.array(c["intrinsics_source"]), manifest["size_wh"], SIZE)
        c["intrinsics"] = k.tolist()
        ks.append(k)
        poses.append(c["c2w"])
    cameras["processed_size_wh"] = list(SIZE)
    return (
        cameras,
        np.stack(rgb),
        np.stack(valid),
        np.array(ks, np.float32),
        np.array(poses, np.float32),
    )


def infer(rgb, k, poses):
    import torch
    from pi3.models.pi3x import Pi3X
    from pi3.utils.geometry import depth_normal_edge
    from safetensors.torch import load_file

    if torch.cuda.device_count() != 1 or not torch.cuda.is_bf16_supported():
        raise RuntimeError("Expose one BF16-capable CUDA GPU")
    torch.manual_seed(42)
    model = Pi3X(use_multimodal=True)
    model.load_state_dict(load_file(os.environ["PI3X_CHECKPOINT"]), strict=True)
    model.eval().cuda()
    x = torch.from_numpy(rgb).cuda().permute(0, 3, 1, 2).float()[None] / 255
    kk = torch.from_numpy(k.copy()).cuda()[None]
    kk[:, :, :2, 2] += 0.5
    prior = torch.ones((1, len(k)), device="cuda", dtype=torch.bool)
    torch.cuda.synchronize()
    start = time.monotonic()
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        out = model(
            x,
            intrinsics=kk,
            poses=torch.from_numpy(poses).cuda()[None],
            mask_add_ray=prior.clone(),
            mask_add_pose=prior.clone(),
            mask_add_depth=~prior,
        )
    torch.cuda.synchronize()
    info = {
        "device": torch.cuda.get_device_name(),
        "torch": str(torch.__version__),
        "inference_seconds": time.monotonic() - start,
        "peak_allocated_mib": torch.cuda.max_memory_allocated() / 2**20,
    }
    conf = out["conf"][..., 0].float()
    edges = depth_normal_edge(out["local_points"].float(), rtol=0.03, mask=conf.sigmoid() > 0.1)

    def array(t):
        return t[0].float().cpu().numpy()

    return (
        array(out["local_points"][..., 2]),
        array(out["camera_poses"]),
        array(conf),
        ~edges[0].cpu().numpy(),
        info,
    )


def main():
    started = time.monotonic()
    dst = Path("pi3x")
    if dst.exists():
        raise FileExistsError(dst)
    cameras, rgb, allowed, k, poses = load(Path("input"))
    depth, estimated, conf, interior, info = infer(rgb, k, poses)
    if not all(np.isfinite(v).all() for v in (depth, estimated, conf)):
        raise ValueError("Nonfinite Pi3X predictions")
    scale, errors = scale_from_baselines(poses, estimated)
    valid = allowed & interior & (conf > 0) & (depth > 0)
    if not np.all(valid.any(axis=(1, 2))):
        raise ValueError("Missing valid depth in a camera")
    local, points = unproject(depth * scale, k, poses)
    local[~valid] = 0
    points[~valid] = poses[:, :3, 3][np.nonzero(~valid)[0]]
    logits = np.where(valid, conf, -80.0)
    info.update(
        scale_from_predicted_to_rig=scale,
        baseline_relative_errors=errors.tolist(),
        camera_ids=IDS,
        valid_fraction=valid.mean(axis=(1, 2)).tolist(),
        valid_points=int(valid.sum()),
        estimated_c2w=estimated.tolist(),
    )
    print(json.dumps({a: b for a, b in info.items() if a != "estimated_c2w"}))
    ids = np.arange(len(poses))
    stamps = np.zeros(len(poses))
    with TemporaryDirectory(dir=".") as temp:
        p = Path(temp)

        def write(name, data):
            (p / name).write_text(json.dumps(data, indent=2, allow_nan=False))

        names = [
            "observations.json",
            "cameras.json",
            *(key + ext for key in IDS for ext in (".png", ".valid.png")),
        ]
        (p / "input.sha256").write_bytes(
            subprocess.check_output(["sha256sum", *names], cwd="input")
        )
        write("cameras.json", cameras)
        write(
            "inputs.json",
            {
                "schema_version": 1,
                "source_kind": "posed_rgb_sequence",
                "frame_indices": ids.tolist(),
                "processed_size_wh": list(SIZE),
                "timestamps_seconds": stamps.tolist(),
                "timestamp_source": "Simultaneous photographs, relative time zero",
            },
        )
        np.savez(p / "inputs.npz", rgb=rgb, frame_indices=ids, timestamps_seconds=stamps)
        np.savez(
            p / "predictions.npz",
            points=points,
            local_points=local,
            camera_poses=poses,
            intrinsics=k,
            conf=logits[..., None],
            non_edge=valid,
        )
        i, y, x = np.nonzero(valid)
        np.savez(
            p / "reference_samples.npz",
            vertices=points[valid],
            colors=rgb[valid],
            frame_slot=i,
            pixel_yx=np.stack((y, x), axis=1),
            frame_indices=ids,
            world_transform=np.eye(4),
            confidence=1 / (1 + np.exp(-conf[valid])),
        )
        info["elapsed_seconds"] = time.monotonic() - started
        write("report.json", info)
        p.rename(dst)


if __name__ == "__main__":
    main()
