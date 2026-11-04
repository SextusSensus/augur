from __future__ import annotations

import json
import multiprocessing
import os
import signal
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import imageio_ffmpeg
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage
from PIL import Image


PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
BUCKET = os.environ["GCS_BUCKET"]
JOB_ID = os.environ["JOB_ID"]
PREFIX = f"spatial-jobs/{JOB_ID}"
ROOT = Path(os.environ.get("FRAMECRAFTER_ROOT", "/mnt/framecrafter"))
DA3_PYTHON = os.environ.get("DA3_PYTHON") or str(Path(os.environ.get("SPATIAL_MODELS", "/mnt/models")) / "venv/bin/python")
RECONSTRUCTION_WORKER = os.environ.get("RECONSTRUCTION_WORKER", "/tmp/reconstruction-worker.py")
client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(BUCKET)


def upload_json(name: str, value: dict) -> None:
    bucket.blob(f"{PREFIX}/{name}").upload_from_string(json.dumps(value, separators=(",", ":")), content_type="application/json")


def status(state: str, progress: int, message: str, **extra) -> None:
    upload_json("status.json", {"job_id": JOB_ID, "state": state, "progress": progress, "message": message, **extra})


def viewer_camera(metadata: dict) -> dict:
    extrinsics = np.asarray(metadata["extrinsic"], dtype=np.float64)
    intrinsics = np.asarray(metadata["intrinsic"], dtype=np.float64)
    rotation_error = np.linalg.norm(extrinsics[:, :3, :3] - np.eye(3), axis=(1, 2))
    translation_error = np.linalg.norm(extrinsics[:, :3, 3], axis=1)
    index = int(np.argmin(rotation_error + 0.25 * translation_error))
    rotation = extrinsics[index, :3, :3]
    translation = extrinsics[index, :3, 3]
    position = -(rotation.T @ translation)
    forward = rotation.T @ np.array([0.0, 0.0, 1.0])
    up = rotation.T @ np.array([0.0, -1.0, 0.0])
    height = float(metadata["image_shape"][0])
    fov = float(np.degrees(2.0 * np.arctan(height / (2.0 * intrinsics[index, 1, 1]))))
    return {
        "view_index": index,
        "position": position.tolist(),
        "look_at": (position + forward * 5.0).tolist(),
        "up": up.tolist(),
        "fov": fov,
    }


def download(url: str, destination: Path) -> None:
    parsed = urlparse(url)
    if parsed.scheme == "gs":
        client.bucket(parsed.netloc).blob(parsed.path.lstrip("/")).download_to_filename(destination)
    else:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "spatial-atlas/0.2"}), timeout=180) as response:
            destination.write_bytes(response.read())


def normalize(vector: np.ndarray) -> np.ndarray:
    return vector / max(float(np.linalg.norm(vector)), 1e-8)


def camera_center(extrinsic: np.ndarray) -> np.ndarray:
    return -(extrinsic[:3, :3].T @ extrinsic[:3, 3])


def look_at_w2c(position: np.ndarray, focus: np.ndarray, world_up: np.ndarray) -> np.ndarray:
    z_axis = normalize(focus - position)
    x_axis = normalize(np.cross(z_axis, world_up))
    y_axis = normalize(np.cross(z_axis, x_axis))
    rotation = np.stack((x_axis, y_axis, z_axis), axis=0)
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, :3] = rotation
    matrix[:3, 3] = -(rotation @ position)
    return matrix


def target_cameras(context: np.ndarray, preset: str, count: int = 8) -> np.ndarray:
    rotations = context[:, :3, :3]
    centers = np.stack([camera_center(ext) for ext in context])
    forward = np.stack([rotation.T @ np.array([0.0, 0.0, 1.0]) for rotation in rotations])
    world_up = normalize(np.mean([rotation.T @ np.array([0.0, -1.0, 0.0]) for rotation in rotations], axis=0))
    projectors = np.eye(3)[None] - forward[:, :, None] * forward[:, None, :]
    try:
        focus = np.linalg.solve(projectors.sum(axis=0), np.einsum("nij,nj->i", projectors, centers))
    except np.linalg.LinAlgError:
        focus = centers.mean(axis=0) + normalize(forward.mean(axis=0)) * max(np.ptp(centers, axis=0).max() * 3.0, 3.0)
    origin = centers.mean(axis=0)
    radius = max(float(np.median(np.linalg.norm(centers - focus, axis=1))), float(np.ptp(centers, axis=0).max()), 0.5)
    forward_mean = normalize(focus - origin)
    right = normalize(np.cross(forward_mean, world_up))
    angles = np.linspace(-0.42, 0.42, count)
    cameras = []
    for index, angle in enumerate(angles):
        if preset == "dolly":
            position = origin + forward_mean * radius * (0.18 + 0.55 * index / max(count - 1, 1))
        elif preset == "crane":
            position = origin + world_up * radius * (index / max(count - 1, 1) - 0.5) * 0.8
        else:
            spread = 1.25 if preset == "drone" else 0.85
            position = focus - forward_mean * radius * np.cos(angle * spread) + right * radius * np.sin(angle * spread)
            if preset == "drone":
                position += world_up * radius * (0.15 + 0.25 * np.sin(np.pi * index / max(count - 1, 1)))
        cameras.append(look_at_w2c(position, focus, world_up))
    return np.stack(cameras)


def run(command: list[str], **kwargs) -> None:
    subprocess.run(command, check=True, **kwargs)


def generate_views(images: list, poses: np.ndarray, intrinsics: np.ndarray, camera: dict, orig_wh: tuple) -> list:
    # Runs in a spawned child process (see main), so FrameCrafter's VRAM, its CUDA
    # context and its host RAM are all released before the DA3 subprocess starts.
    import torch
    import model as framecrafter

    vram_gib = torch.cuda.get_device_properties(0).total_memory / 2**30
    ram_gib = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    # vram_limit=72 with bf16 weights in RAM is the original 80 GB A100 setup; it stays
    # untouched there. Smaller cards stream DiT weights from RAM in bf16 (~43 GB RAM peak),
    # fp8 (~26 GB) or straight from disk (~10 GB).
    # ponytail: RAM thresholds are tensor-size estimates, not measurements. Calibrate with
    # FRAMECRAFTER_PROFILE=full|bf16|fp8|disk and FRAMECRAFTER_VRAM_HEADROOM_GB.
    profile = os.environ.get("FRAMECRAFTER_PROFILE") or (
        "full" if vram_gib >= 76 else "bf16" if ram_gib >= 56 else "fp8" if ram_gib >= 28 else "disk"
    )
    vram_limit = 72 if profile == "full" else vram_gib - float(os.environ.get("FRAMECRAFTER_VRAM_HEADROOM_GB", "2"))
    print(f"FrameCrafter profile={profile} vram={vram_gib:.1f}GiB ram={ram_gib:.1f}GiB vram_limit={vram_limit:.1f}GiB", flush=True)
    if profile != "full":
        bf16, fp8 = torch.bfloat16, torch.float8_e4m3fn
        disk = dict(offload_dtype="disk", offload_device="disk", onload_dtype="disk", onload_device="disk")
        dit = {"bf16": {}, "fp8": dict(offload_dtype=fp8, onload_dtype=fp8, preparing_dtype=fp8), "disk": disk}[profile]
        t5 = ROOT / "models/Kijai/WanVideo_comfy/umt5-xxl-enc-bf16.safetensors"  # fetched by framecrafter-bootstrap.sh
        model_config = framecrafter.ModelConfig

        def low_vram_config(path=None, **kwargs):
            # FrameCrafter hardcodes bf16 CPU offload for every model. Retarget the 14B DiT,
            # and stream T5 (run once, on an empty prompt) from disk in exact bf16 instead of
            # holding the 11 GB .pth in RAM; disk offload needs safetensors, so a missing copy
            # keeps the original setting. VAE, CLIP and the tokenizer stay as they are.
            # ponytail: CLIP still costs ~6 GB transient RAM from its .pth although FrameCrafter
            # never calls it (individual encoding); drop it from from_pretrained if RAM binds.
            if "diffusion_pytorch_model" in str(path):
                kwargs.update(dit)
            elif "models_t5_umt5" in str(path) and t5.exists():
                path, kwargs = str(t5), {**kwargs, **disk}
            return model_config(path=path, **kwargs)

        framecrafter.ModelConfig = low_vram_config
    if profile in ("fp8", "disk"):
        modify_channels = framecrafter.FrameCrafter._modify_channels

        def modify_channels_bf16(self, new_in_dim):
            modify_channels(self, new_in_dim)
            # The re-created patch_embedding copies its sibling's fp8/disk settings, so the
            # trained FrameCrafter input layer (raymap channels) would be rounded to fp8, or
            # land in meta tensors with no disk map behind them. Keep this 17 MB layer in bf16
            # RAM; _load_checkpoint fills it right after this.
            pe = self.pipe.dit.patch_embedding
            pe.module.to_empty(device="cpu").to(bf16)
            pe.set_dtype_and_device(bf16, "cpu", bf16, "cpu", bf16, "cuda", bf16, "cuda", pe.vram_limit)
            pe.disk_offload = False

        framecrafter.FrameCrafter._modify_channels = modify_channels_bf16
    if profile == "disk":
        from diffsynth.core.vram.disk_map import DiskMap

        # ponytail: this vendored diffsynth deep-copies every DiTBlock it computes straight from
        # disk, and the copy reaches safe_open handles, which cannot be copied. Share the map, as
        # upstream DiffSynth-Studio d6adcc57 (#1773) does; drop once FrameCrafter vendors that fix.
        DiskMap.__deepcopy__ = lambda self, memo: self
    generator = framecrafter.FrameCrafter(
        str(ROOT / "FrameCrafter/ckpt/framecrafter.safetensors"),
        vram_limit=vram_limit,
        base_model_dir=str(ROOT / "models"),
    )
    status("running", 42, "generating pose-exact completion views")
    return generator.generate(
        images=images,
        w2c_poses=poses,
        intrinsics=intrinsics,
        height=480,
        width=832,
        num_inference_steps=20 if camera.get("fidelity", 0.75) < 0.85 else 30,
        seed=int(camera.get("seed", 42)),
        resize_mode="crop",
        orig_wh=orig_wh,
    )


def main() -> None:
    request = json.loads(bucket.blob(f"{PREFIX}/request.json").download_as_text())
    source_job = request["source_job_id"]
    source_metadata = json.loads(bucket.blob(f"spatial-jobs/{source_job}/reconstruction.json").download_as_text())
    camera = request["camera_path"]
    # The source DA3 job may drop views (capture holdouts, low-VRAM subsampling), so its pose
    # rows map to image_urls through view_indices. Without that map, only an unchanged view
    # count proves row i is image_urls[i].
    views = source_metadata.get("view_indices", range(len(request["image_urls"])))
    if len(source_metadata["extrinsic"]) != len(views) or len(source_metadata["intrinsic"]) != len(views):
        raise ValueError(
            f"source job {source_job} has {len(source_metadata['extrinsic'])} camera poses for {len(views)} views; "
            "it dropped views without recording view_indices, so poses cannot be paired with images"
        )
    urls = [request["image_urls"][i] for i in views][:9]
    if len(urls) < 3:
        raise ValueError("FrameCrafter requires at least three captured views")
    status("running", 5, "downloading multi-reference scene views")
    with tempfile.TemporaryDirectory(prefix="spatial-framecrafter-") as temporary:
        root = Path(temporary)
        image_paths = []
        images = []
        for index, url in enumerate(urls):
            path = root / f"context-{index:03d}.png"
            download(url, path)
            image_paths.append(path)
            images.append(Image.open(path).convert("RGB"))
        context_ext = np.asarray(source_metadata["extrinsic"][:len(urls)], dtype=np.float32)
        context_ext4 = np.tile(np.eye(4, dtype=np.float32), (len(urls), 1, 1))
        context_ext4[:, :3, :4] = context_ext
        context_K = np.asarray(source_metadata["intrinsic"][:len(urls)], dtype=np.float32)
        target_ext = target_cameras(context_ext4, camera["preset"])
        target_K = np.repeat(np.median(context_K, axis=0, keepdims=True), len(target_ext), axis=0)
        all_ext = np.concatenate((context_ext4, target_ext), axis=0)
        all_K = np.concatenate((context_K, target_K), axis=0)

        status("running", 18, "loading the multi-reference world generator")
        # DA3 reports K in its processed image coordinate system, not in
        # the original upload's pixels. FrameCrafter needs that reference
        # size so it can apply the same resize/crop transform to K. Using
        # the original portrait dimensions here makes the focal length far
        # too small and collapses generation into ray-map noise.
        orig_wh = (int(source_metadata["image_shape"][1]), int(source_metadata["image_shape"][0]))
        # The child process exits when the pool closes, which hands every byte of
        # FrameCrafter's VRAM and RAM back before DA3 reconstruction runs below.
        with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
            output = pool.submit(generate_views, images, all_ext, all_K, camera, orig_wh).result()
        generated = output[len(images):]
        generated_urls = []
        for index, image in enumerate(generated):
            path = root / f"generated-{index:03d}.png"
            image.save(path)
            name = f"generated-views/frame-{index + 1:02d}.png"
            bucket.blob(f"{PREFIX}/{name}").upload_from_filename(path, content_type="image/png")
            generated_urls.append(f"gs://{BUCKET}/{PREFIX}/{name}")

        cinematic = root / "cinematic.mp4"
        run([
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-framerate", "1", "-i", str(root / "generated-%03d.png"),
            "-vf", "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir,scale=1512:840:flags=lanczos",
            "-t", str(camera["duration"]), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(cinematic),
        ], stdout=subprocess.DEVNULL)  # ffmpeg's error text goes to worker.log via stderr
        # FrameCrafter is excellent for the directed cinematic, but its far
        # novel views can legitimately invent fine architectural detail. Do
        # not average that appearance drift into the explicit 3D asset: fit
        # the splat to the grounded multi-view captures and keep every
        # generated view for the cinematic/provenance record.
        reconstruction_urls = urls
        source_h, source_w = (int(value) for value in source_metadata["image_shape"])
        reconstruction_K = context_K.copy()
        for index, image in enumerate(images):
            # Depth Anything expects user-supplied K in the downloaded image's
            # native pixel coordinates and scales it internally to process_res.
            reconstruction_K[index, 0, :] *= image.width / source_w
            reconstruction_K[index, 1, :] *= image.height / source_h
        expanded = {
            "task": "multi_reference_reconstruction",
            "job_id": JOB_ID,
            "image_urls": reconstruction_urls,
            "captured_view_count": len(urls),
            "generated_view_count": len(generated_urls),
            "reconstruction_view_count": len(reconstruction_urls),
            "splat_basis": "captured_views",
            "confidence_percentile": max(65.0, request.get("confidence_percentile", 50.0)),
            "optimize_gaussians": True,
            "optimization_steps": 3000,
            "gaussian_use_original_images": True,
            "gaussian_render_max_side": 960,
            "gaussian_max_gaussians": 500_000,
            "max_points": request.get("max_points", 1_000_000),
            "extrinsics": context_ext4.tolist(),
            "intrinsics": reconstruction_K.tolist(),
        }
        upload_json("request.json", expanded)
        status("running", 62, "reconstructing from pose-exact captured and generated views")
        environment = os.environ.copy()
        environment.update({"PROGRESS_BASE": "60", "PROGRESS_SPAN": "38"})
        try:
            run([DA3_PYTHON, RECONSTRUCTION_WORKER], env=environment)
        except subprocess.CalledProcessError as error:
            # The nested worker already wrote its own error to status.json; keep that cause
            # instead of the generic exit status (it is gone if the worker was killed outright).
            nested = json.loads(bucket.blob(f"{PREFIX}/status.json").download_as_text())
            cause = nested.get("message") if nested.get("state") == "error" else None
            raise RuntimeError(f"reconstruction failed: {cause or error}") from None
        metadata = json.loads(bucket.blob(f"{PREFIX}/reconstruction.json").download_as_text())
        metadata.update({
            "schema": "spatial-atlas.multi-reference-world.v1",
            "source_job_id": source_job,
            "generator": "szqwu/FrameCrafter",
            "generator_revision": "7b64e98a045fe076354958cddcdeea08bcd432f3",
            "captured_view_count": len(urls),
            "generated_view_count": len(generated_urls),
            "reconstruction_view_count": len(reconstruction_urls),
            "splat_basis": "captured_views",
            "camera_path": camera,
            "provenance": {"captured": urls, "generated": generated_urls},
        })
        metadata["viewer_camera"] = viewer_camera(metadata)
        metadata["artifacts"]["cinematic"] = "cinematic.mp4"
        da3_video = bucket.blob(f"{PREFIX}/cinematic.mp4")
        if da3_video.exists():
            bucket.copy_blob(da3_video, bucket, f"{PREFIX}/cinematic-geometric.mp4")
        bucket.blob(f"{PREFIX}/cinematic.mp4").upload_from_filename(cinematic, content_type="video/mp4")
        upload_json("reconstruction.json", metadata)
        status(
            "complete", 100, "multi-reference generative Gaussian world complete",
            source_job_id=source_job, point_count=metadata["point_count"], splat_count=metadata.get("splat_count"),
            output_format="splat", artifacts=metadata["artifacts"], captured_view_count=len(urls),
            generated_view_count=len(generated_urls), reconstruction_view_count=len(reconstruction_urls),
            camera_path=camera, generator_backend="framecrafter",
            viewer_camera=metadata["viewer_camera"],
        )


if __name__ == "__main__":
    # The server SIGTERMs this process group on cancel/timeout. Exit through SystemExit so the
    # temporary directory is removed; it bypasses `except Exception`, so the server's
    # "cancelled" state is not overwritten.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        main()
    except Exception as error:
        status("error", 100, f"{type(error).__name__}: {error}")
        raise
