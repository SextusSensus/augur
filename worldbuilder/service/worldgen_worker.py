import json
import os
import traceback
from pathlib import Path

import numpy as np
import torch
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage
from PIL import Image

JOB_ID = os.environ["JOB_ID"]
GCS_BUCKET = os.environ["GCS_BUCKET"]
ROOT = Path(os.environ.get("WORLDGEN_ROOT", "/mnt/models/WorldGen"))
WORK = Path(os.environ.get("WORLDGEN_WORK_ROOT", "/mnt/work")) / JOB_ID
BUCKET = storage.Client().bucket(GCS_BUCKET)


def write_splat_ply(splat, path: str):
    """Same PLY as WorldGen's SplatFile.save, without its per-splat Python tuples.

    SplatFile.save fills the table with list(map(tuple, ...)), ~1.1 KB of RAM per
    splat (~38 GB at 8K). Same fields, order, float32 values and plyfile writer.
    """
    from plyfile import PlyData, PlyElement

    attributes = np.concatenate(
        (
            splat.centers,
            np.zeros_like(splat.centers),
            (splat.rgbs - 0.5) / 0.28209479177387814,
            splat.opacities,
            np.log(splat.scales),
            splat.rotations,
        ),
        axis=1,
    )
    names = ["x", "y", "z", "nx", "ny", "nz", "f_dc_0", "f_dc_1", "f_dc_2", "opacity",
             "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    elements = np.empty(attributes.shape[0], dtype=[(name, "f4") for name in names])
    for index, name in enumerate(names):
        elements[name] = attributes[:, index]
    PlyData([PlyElement.describe(elements, "vertex")]).write(path)


def export_browser_ply(splat, path: Path, opacity_threshold: float = 0.015) -> dict:
    """Write a standard 3DGS PLY that public viewers interpret correctly.

    WorldGen's SplatFile stores activated alpha in [0, 1], while the standard
    PLY opacity field stores the pre-sigmoid logit. WorldGen's native Viser
    demo consumes activated alpha directly, but browser viewers sigmoid the
    PLY value. Exporting raw alpha therefore makes weak/background splats
    incorrectly opaque and produces a foggy scene.
    """
    alpha = np.asarray(splat.opacities, dtype=np.float32).reshape(-1, 1)
    finite = (
        np.isfinite(splat.centers).all(axis=1)
        & np.isfinite(splat.scales).all(axis=1)
        & np.isfinite(alpha[:, 0])
    )
    keep = finite & (alpha[:, 0] >= opacity_threshold)
    if not np.any(keep):
        raise RuntimeError("No valid Gaussians survived browser-export filtering")

    clipped_alpha = np.clip(alpha[keep], 1e-6, 1.0 - 1e-6)
    opacity_logits = np.log(clipped_alpha / (1.0 - clipped_alpha))
    # WorldGen follows OpenCV (+Y down, +Z forward). Public web 3D engines use
    # +Y up. Rotate 180 degrees around X into a right-handed Three.js frame.
    centers = splat.centers[keep].copy()
    centers[:, 1] *= -1
    centers[:, 2] *= -1
    rotations = splat.rotations[keep].copy()
    w, x, y, z = (rotations[:, index].copy() for index in range(4))
    rotations[:, 0] = -x
    rotations[:, 1] = w
    rotations[:, 2] = -z
    rotations[:, 3] = y
    export_splat = type(splat)(
        centers=centers,
        rgbs=np.clip(splat.rgbs[keep], 0.0, 1.0),
        opacities=opacity_logits,
        covariances=splat.covariances[keep],
        rotations=rotations,
        scales=np.clip(splat.scales[keep], 1e-7, None),
    )
    write_splat_ply(export_splat, str(path))
    return {
        "input_gaussians": int(alpha.shape[0]),
        "exported_gaussians": int(keep.sum()),
        "pruned_gaussians": int((~keep).sum()),
        "opacity_threshold": opacity_threshold,
        "opacity_encoding": "logit",
    }


def emit(progress: int, message: str, kind: str = "progress", **extra):
    payload = {"type": kind, "progress": progress, "message": message, **extra}
    BUCKET.blob(f"jobs/{JOB_ID}/status.json").upload_from_string(
        json.dumps(payload), content_type="application/json"
    )


def cancelled() -> bool:
    return BUCKET.blob(f"jobs/{JOB_ID}/cancel").exists()


def main():
    request = json.loads(BUCKET.blob(f"jobs/{JOB_ID}/world-request.json").download_as_text())
    source_name = Path(request["panorama_url"]).name
    WORK.mkdir(parents=True, exist_ok=True)
    panorama_path = WORK / source_name
    BUCKET.blob(f"panoramas/{source_name}").download_to_filename(panorama_path)

    image = Image.open(panorama_path).convert("RGB")
    width, height = image.size
    if width != height * 2:
        raise ValueError(f"WorldGen requires an exact 2:1 panorama; received {width}x{height}")
    if cancelled():
        emit(100, "World build cancelled", "cancelled")
        return

    # Import only WorldGen's panorama reconstruction path. Its text-to-panorama
    # FLUX model is intentionally omitted because Qwen 360 already produced the
    # approved source panorama.
    from worldgen.pano_depth import build_depth_model, pred_pano_depth
    from worldgen.utils.splat_utils import convert_rgbd_to_gs

    emit(18, "Loading spatial understanding")
    depth_model = build_depth_model(torch.device("cuda"))
    emit(34, "Estimating globally consistent 360 depth")
    depth = pred_pano_depth(depth_model, image)
    if cancelled():
        emit(100, "World build cancelled", "cancelled")
        return

    # Follow WorldGen's default panorama-to-scene path. Every Gaussian is
    # back-projected from the same spherical RGB-D prediction, so colors and
    # geometry share one coordinate frame. The former SHARP path independently
    # reconstructed perspective crops and could not guarantee cross-view
    # correspondence; WorldGen documents that path as experimental.
    emit(58, "Back-projecting one coherent spherical RGB-D world")
    # ponytail: back-projection holds ~250 bytes per panorama pixel on its device (~8.5 GB at
    # 8192x4096), too much beside DA-2 on 8-12 GB cards. Below WORLDGEN_LOW_VRAM_GIB, free DA-2
    # and run it on the CPU: same splats, ~9 GB more system RAM at 8K. Upgrade: back-project
    # in row chunks on the GPU.
    if torch.cuda.get_device_properties(0).total_memory < float(os.environ.get("WORLDGEN_LOW_VRAM_GIB", "12")) * 1024**3:
        depth = {key: value.cpu() for key, value in depth.items()}
        depth_model = None
        torch.cuda.empty_cache()
    splat = convert_rgbd_to_gs(depth["rgb"], depth["distance"], depth["rays"])
    del depth_model, depth
    torch.cuda.empty_cache()

    emit(88, "Filtering and writing browser-compatible Gaussian PLY")
    ply_name = f"{JOB_ID}-world.ply"
    ply_path = WORK / ply_name
    export_stats = export_browser_ply(splat, ply_path)
    if not ply_path.exists() or ply_path.stat().st_size < 1024:
        raise RuntimeError("WorldGen did not produce a valid PLY")

    manifest_name = f"{JOB_ID}-world.json"
    manifest = {
        "version": 8,
        "format": "spherical-rgbd-3dgs",
        "pipeline": "WorldGen-DA2-RGBD-official",
        "splat_url": f"/worlds/{ply_name}",
        "panorama_url": request["panorama_url"],
        "source_bytes": ply_path.stat().st_size,
        "gaussian_count": export_stats["exported_gaussians"],
        "source_gaussian_count": export_stats["input_gaussians"],
        "pruned_gaussian_count": export_stats["pruned_gaussians"],
        "opacity_threshold": export_stats["opacity_threshold"],
        "opacity_encoding": export_stats["opacity_encoding"],
        "perspective_views": 1,
        "projection": "equirectangular",
        "depth_alignment": "single-spherical-depth-field",
        "coordinate_system": {"up": [0, 1, 0], "forward": [0, 0, -1]},
        "far_field": {"center": [0, 0, 0], "radius": 35, "rotationY": 1.5707963267948966},
        "start": {"position": [0, 0, 0], "target": [0, 0, -1], "fov": 78},
        "movement": {"radius": 0.8, "vertical": 0.35, "collision": "bounded"},
    }
    BUCKET.blob(f"worlds/{ply_name}").upload_from_filename(ply_path)
    BUCKET.blob(f"worlds/{manifest_name}").upload_from_string(
        json.dumps(manifest), content_type="application/json"
    )
    emit(
        100,
        "Aetheria spatial world is ready",
        "complete",
        splat_url=manifest["splat_url"],
        manifest_url=f"/worlds/{manifest_name}",
        pipeline=manifest["pipeline"],
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit(100, f"Spatial reconstruction failed: {exc}", "error", trace=traceback.format_exc())
        raise
