from __future__ import annotations

import functools
import json
import os
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage
import struct
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import torch
import imageio_ffmpeg
from PIL import Image
from plyfile import PlyData
from depth_anything_3.api import DepthAnything3

from gaussian_refiner import refine_gaussians

# gsplat compiles its CUDA extension on first use and discovers Ninja from PATH.
os.environ["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"


PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
BUCKET = os.environ["GCS_BUCKET"]
JOB_ID = os.environ["JOB_ID"]
PREFIX = f"spatial-jobs/{JOB_ID}"

client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(BUCKET)


def upload_json(name: str, value: dict) -> None:
    bucket.blob(f"{PREFIX}/{name}").upload_from_string(
        json.dumps(value, separators=(",", ":")), content_type="application/json"
    )


def status(state: str, progress: int, message: str, **extra) -> None:
    progress_base = int(os.environ.get("PROGRESS_BASE", "0"))
    progress_span = int(os.environ.get("PROGRESS_SPAN", "100"))
    progress = min(100, progress_base + round(progress * progress_span / 100))
    if state == "complete" and progress_base:
        state = "running"
        message = "Gaussian reconstruction complete; finalizing generative world"
    upload_json("status.json", {
        "job_id": JOB_ID, "state": state, "progress": progress,
        "message": message, **extra,
    })


def download(url: str, destination: Path) -> None:
    parsed = urlparse(url)
    if parsed.scheme == "gs":
        source_bucket = client.bucket(parsed.netloc)
        source_bucket.blob(parsed.path.lstrip("/")).download_to_filename(destination)
    else:
        request = urllib.request.Request(url, headers={"User-Agent": "spatial-atlas/0.1"})
        with urllib.request.urlopen(request, timeout=120) as response:
            if int(response.headers.get("Content-Length", "0")) > 30_000_000:
                raise ValueError("input image exceeds 30 MB")
            destination.write_bytes(response.read(30_000_001))
            if destination.stat().st_size > 30_000_000:
                raise ValueError("input image exceeds 30 MB")
    with Image.open(destination) as image:
        image.verify()


def write_binary_ply(path: Path, points: np.ndarray, colors: np.ndarray) -> None:
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"element vertex {len(points)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\n"
        "end_header\n"
    ).encode("ascii")
    with path.open("wb") as stream:
        stream.write(header)
        for point, color in zip(points, colors):
            stream.write(struct.pack("<fffBBB", *point, *color))


def write_web_splat(source: Path, destination: Path) -> int:
    vertices = PlyData.read(source)["vertex"]
    count = len(vertices)
    output = np.zeros(count, dtype=np.dtype([
        ("position", "<f4", (3,)), ("scale", "<f4", (3,)),
        ("color", "u1", (4,)), ("rotation", "u1", (4,)),
    ]))
    output["position"] = np.column_stack((vertices["x"], vertices["y"], vertices["z"]))
    output["scale"] = np.exp(np.column_stack((vertices["scale_0"], vertices["scale_1"], vertices["scale_2"])))
    dc = np.column_stack((vertices["f_dc_0"], vertices["f_dc_1"], vertices["f_dc_2"]))
    output["color"][:, :3] = np.clip((0.5 + 0.28209479177387814 * dc) * 255, 0, 255).astype(np.uint8)
    output["color"][:, 3] = np.clip((1 / (1 + np.exp(-vertices["opacity"]))) * 255, 0, 255).astype(np.uint8)
    # The standard 32-byte .splat layout stores quaternions as W, X, Y, Z.
    # Inria/gsplat PLY uses rot_0=W, rot_1=X, rot_2=Y, rot_3=Z.
    rotation = np.column_stack((vertices["rot_0"], vertices["rot_1"], vertices["rot_2"], vertices["rot_3"]))
    rotation /= np.maximum(np.linalg.norm(rotation, axis=1, keepdims=True), 1e-8)
    output["rotation"] = np.clip(rotation * 128 + 128, 0, 255).astype(np.uint8)
    output.tofile(destination)
    return count


def unproject(depth: np.ndarray, extrinsic: np.ndarray, intrinsic: np.ndarray) -> np.ndarray:
    height, width = depth.shape
    u, v = np.meshgrid(np.arange(width), np.arange(height))
    camera = np.stack([
        (u - intrinsic[0, 2]) * depth / intrinsic[0, 0],
        (v - intrinsic[1, 2]) * depth / intrinsic[1, 1],
        depth,
    ], axis=-1)
    rotation, translation = extrinsic[:, :3], extrinsic[:, 3]
    return (camera.reshape(-1, 3) - translation) @ rotation


def viewer_camera(extrinsics: np.ndarray, intrinsics: np.ndarray, image_shape: tuple[int, int]) -> dict:
    """Start the web viewer at an observed camera, never inside the scene."""
    index = len(extrinsics) // 2
    rotation = np.asarray(extrinsics[index, :3, :3], dtype=np.float64)
    translation = np.asarray(extrinsics[index, :3, 3], dtype=np.float64)
    position = -(rotation.T @ translation)
    forward = rotation.T @ np.array([0.0, 0.0, 1.0])
    up = rotation.T @ np.array([0.0, -1.0, 0.0])
    height = float(image_shape[0])
    fy = float(intrinsics[index, 1, 1])
    return {
        "view_index": index,
        "position": position.tolist(),
        "look_at": (position + forward * 5.0).tolist(),
        "up": up.tolist(),
        "fov": float(np.degrees(2.0 * np.arctan(height / (2.0 * fy)))),
    }


def main() -> None:
    request = json.loads(bucket.blob(f"{PREFIX}/request.json").download_as_text())
    status("running", 5, "downloading input images")
    with tempfile.TemporaryDirectory(prefix="spatial-atlas-") as temp:
        root = Path(temp)
        image_paths = []
        for index, url in enumerate(request["image_urls"]):
            path = root / f"input-{index:04d}.jpg"
            download(url, path)
            image_paths.append(str(path))

        status("running", 20, "loading the Gaussian world model")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model_id = "depth-anything/DA3NESTED-GIANT-LARGE"
        model = DepthAnything3.from_pretrained(model_id)
        # Cards below A100-class (40/80 GB) get the low-VRAM profile. SPATIAL_VRAM_GB replaces the
        # detected size (GiB): lower it if a desktop shares the card, or set 80 for the full path.
        vram_gb = float(os.environ.get("SPATIAL_VRAM_GB") or (
            torch.cuda.get_device_properties(0).total_memory / 2**30 if device == "cuda" else 0))
        low_vram = device == "cuda" and vram_gb < 32
        if low_vram:
            # DA3 runs its ViT backbones under autocast, which already rounds every Linear/Conv
            # weight to this dtype for each matmul (api.py forward). Storing them in it gives the
            # same numbers, halves 5.8 GB of fp32 weights and drops autocast's cached copies.
            # Norms, layer scales, the camera encoder and all heads run in fp32 and stay fp32.
            half = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            for branch in (model.model.da3, model.model.da3_metric):
                for module in branch.backbone.modules():
                    if isinstance(module, (torch.nn.Linear, torch.nn.Conv2d)):
                        module.to(half)
            # ponytail: DA3's heads decode 8 frames per chunk (~3 GB of fp32 maps at 504 px); one
            # frame gives the same per-frame convs, slower. Re-check the kwarg when DA3's pin moves.
            for head in (model.model.da3.head, model.model.da3.gs_head, model.model.da3_metric.head):
                head.forward = functools.partial(head.forward, chunk_size=1)
            # gsplat JIT-builds its kernels with these archs; matching worker-bootstrap.sh reuses its build.
            os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "8.0;8.6;12.0")
        model = model.to(device=torch.device(device)).eval()

        status("running", 38, "estimating cameras, depth, and Gaussian appearance")
        export_dir = root / "exports"
        export_dir.mkdir()
        supplied_extrinsics = np.asarray(request["extrinsics"], dtype=np.float32) if request.get("extrinsics") else None
        supplied_intrinsics = np.asarray(request["intrinsics"], dtype=np.float32) if request.get("intrinsics") else None
        process_res = 504
        if low_vram:
            # Peak is ~4.7 GiB fixed (weights, CUDA context, one-frame head chunk) plus ~0.3 GiB per
            # square 504 px view (backbone features + GS head and adapter), scaling with pixels.
            # Shrink process_res to fit all views; below 280 px keep evenly spaced views instead.
            with Image.open(image_paths[0]) as first:
                aspect = min(first.size) / max(first.size)
            fit = max(1.0, 0.85 * (vram_gb - 4.7) / (0.3 * aspect))
            process_res = max(280, min(504, int(504 * (fit / len(image_paths)) ** 0.5) // 14 * 14))
            keep = max(1, int(fit * (504 / process_res) ** 2))
            if len(image_paths) > keep:
                index = np.linspace(0, len(image_paths) - 1, keep).round().astype(int)
                image_paths = [image_paths[i] for i in index]
                supplied_extrinsics = None if supplied_extrinsics is None else supplied_extrinsics[index]
                supplied_intrinsics = None if supplied_intrinsics is None else supplied_intrinsics[index]
        prediction = model.inference(
            image_paths,
            extrinsics=supplied_extrinsics,
            intrinsics=supplied_intrinsics,
            align_to_input_ext_scale=True,
            infer_gs=True,
            ref_view_strategy="saddle_balanced",
            process_res=process_res,
            export_dir=str(export_dir),
            export_format="glb-gs_ply-gs_video",
            conf_thresh_percentile=float(request.get("confidence_percentile", 50.0)),
            num_max_points=int(request["max_points"]),
            show_cameras=False,
            export_kwargs={
                "gs_ply": {"gs_views_interval": 1},
                "gs_video": {
                    "trj_mode": "interpolate_smooth",
                    "chunk_size": 1,
                    "vis_depth": None,
                    "output_name": "cinematic.mp4",
                    "video_quality": "high",
                },
            },
        )
        if low_vram:
            # The refiner needs the card; nothing below uses the network or DA3's GPU Gaussians.
            del model
            prediction.gaussians = None
            torch.cuda.empty_cache()
        status("running", 72, "cleaning geometry and packaging the world")
        points = np.concatenate([
            unproject(depth, extrinsic, intrinsic)
            for depth, extrinsic, intrinsic in zip(
                prediction.depth, prediction.extrinsics, prediction.intrinsics
            )
        ], axis=0).astype(np.float32)
        confidence = prediction.conf.reshape(-1)
        colors = prediction.processed_images.reshape(-1, 3).astype(np.uint8)
        finite_confidence = confidence[np.isfinite(confidence)]
        threshold = np.percentile(
            finite_confidence, float(request.get("confidence_percentile", 50.0))
        )
        valid = np.isfinite(points).all(axis=1) & np.isfinite(confidence) & (confidence >= threshold)
        points, colors = points[valid], colors[valid]
        max_points = int(request["max_points"])
        if len(points) > max_points:
            rng = np.random.default_rng(0)
            selected = rng.choice(len(points), max_points, replace=False)
            points, colors = points[selected], colors[selected]
        if not len(points):
            raise RuntimeError("no points passed the confidence threshold")

        status("running", 84, "uploading splat and cinematic outputs")
        ply_path = root / "scene.ply"
        write_binary_ply(ply_path, points, colors)
        exported = [path for path in export_dir.rglob("*") if path.is_file()]
        splat_candidates = [
            path for path in exported
            if path.suffix.lower() == ".ply" and ("gs" in path.name.lower() or "splat" in path.name.lower())
        ]
        if not splat_candidates:
            splat_candidates = [path for path in exported if path.suffix.lower() == ".ply"]
        video_candidates = [path for path in exported if path.suffix.lower() in {".mp4", ".webm"}]
        glb_candidates = [path for path in exported if path.suffix.lower() in {".glb", ".gltf"}]
        if not splat_candidates:
            raise RuntimeError("Gaussian export completed without a splat artifact")
        raw_splat_path = max(splat_candidates, key=lambda path: path.stat().st_size)
        splat_path = raw_splat_path
        refinement = None
        refinement_error = None
        if request.get("optimize_gaussians", False):
            status("running", 78, "optimizing one coherent Gaussian scene")
            optimized_path = root / "scene-splat-optimized.ply"
            try:
                refinement_images = prediction.processed_images
                refinement_intrinsics = prediction.intrinsics
                if request.get("gaussian_use_original_images", False):
                    native_images = [np.asarray(Image.open(path).convert("RGB")) for path in image_paths]
                    native_shapes = {(image.shape[0], image.shape[1]) for image in native_images}
                    if len(native_shapes) != 1:
                        raise ValueError("original-image refinement requires equal input dimensions")
                    refinement_images = np.stack(native_images)
                    native_height, native_width = refinement_images.shape[1:3]
                    processed_height, processed_width = prediction.processed_images.shape[1:3]
                    refinement_intrinsics = np.asarray(prediction.intrinsics, dtype=np.float32).copy()
                    refinement_intrinsics[:, 0, :] *= native_width / processed_width
                    refinement_intrinsics[:, 1, :] *= native_height / processed_height
                max_side = int(request.get("gaussian_render_max_side", 384))
                max_total_gaussians = None
                if low_vram:
                    # Fit-time calibration knobs: densification stops at the Gaussian budget
                    # (~0.7 KB of VRAM each while fitting); the fit resolution can be capped too.
                    max_side = min(max_side, int(os.environ.get("SPATIAL_REFINE_MAX_SIDE") or max_side))
                    max_total_gaussians = int(os.environ.get("SPATIAL_REFINE_MAX_GAUSSIANS") or (vram_gb - 2) * 500_000)
                refinement = refine_gaussians(
                    raw_splat_path,
                    optimized_path,
                    refinement_images,
                    prediction.extrinsics,
                    refinement_intrinsics,
                    iterations=int(request.get("optimization_steps", 600)),
                    max_side=max_side,
                    max_gaussians=int(request.get("gaussian_max_gaussians", 500_000)),
                    max_total_gaussians=max_total_gaussians,
                )
                splat_path = optimized_path
            except Exception as error:
                refinement_error = f"{type(error).__name__}: {error}"
        web_splat_path = root / "scene.splat"
        write_web_splat(splat_path, web_splat_path)
        cinematic_path = max(video_candidates, key=lambda path: path.stat().st_size) if video_candidates else None
        glb_path = max(glb_candidates, key=lambda path: path.stat().st_size) if glb_candidates else None
        if cinematic_path:
            hd_cinematic = root / "cinematic-hd.mp4"
            subprocess.run([
                imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", str(cinematic_path),
                "-vf", "scale=1512:840:flags=lanczos,unsharp=5:5:0.65:3:3:0.25",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(hd_cinematic),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cinematic_path = hd_cinematic
        image_shape = tuple(int(value) for value in prediction.depth.shape[-2:])
        initial_viewer_camera = viewer_camera(prediction.extrinsics, prediction.intrinsics, image_shape)
        metadata = {
            "schema": "spatial-atlas.reconstruction.v1",
            "job_id": JOB_ID,
            "model": model_id,
            "input_count": len(image_paths),
            "point_count": int(len(points)),
            "splat_count": int(refinement["optimized_gaussians"]) if refinement else None,
            "confidence_percentile": float(request.get("confidence_percentile", 50.0)),
            "gaussian_refinement": refinement,
            "gaussian_refinement_error": refinement_error,
            "artifacts": {
                "splat": "scene.splat",
                "splat_ply": "scene-splat.ply",
                "pointcloud": "scene.ply",
                "cinematic": "cinematic.mp4" if cinematic_path else None,
                "glb": "scene.glb" if glb_path else None,
            },
            "image_shape": list(image_shape),
            "extrinsic": prediction.extrinsics.tolist(),
            "intrinsic": prediction.intrinsics.tolist(),
            "viewer_camera": initial_viewer_camera,
        }
        bucket.blob(f"{PREFIX}/scene.ply").upload_from_filename(
            ply_path, content_type="application/octet-stream"
        )
        bucket.blob(f"{PREFIX}/scene-splat.ply").upload_from_filename(
            splat_path, content_type="application/octet-stream"
        )
        if splat_path != raw_splat_path:
            bucket.blob(f"{PREFIX}/scene-splat-raw.ply").upload_from_filename(
                raw_splat_path, content_type="application/octet-stream"
            )
        bucket.blob(f"{PREFIX}/scene.splat").upload_from_filename(
            web_splat_path, content_type="application/octet-stream"
        )
        if cinematic_path:
            bucket.blob(f"{PREFIX}/cinematic.mp4").upload_from_filename(
                cinematic_path, content_type="video/mp4"
            )
        if glb_path:
            bucket.blob(f"{PREFIX}/scene.glb").upload_from_filename(
                glb_path, content_type="model/gltf-binary"
            )
        upload_json("reconstruction.json", metadata)
        status(
            "complete", 100, "Gaussian world and cinematic render complete",
            point_count=len(points), splat_count=metadata["splat_count"], output_format="splat",
            artifacts=metadata["artifacts"], viewer_camera=initial_viewer_camera,
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        status("error", 100, f"{type(error).__name__}: {error}")
        raise
