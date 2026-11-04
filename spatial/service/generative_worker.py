from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage


PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
BUCKET = os.environ["GCS_BUCKET"]
JOB_ID = os.environ["JOB_ID"]
PREFIX = f"spatial-jobs/{JOB_ID}"
MODELS = Path(os.environ.get("SPATIAL_MODELS", "/mnt/models"))
VIEWCRAFTER = MODELS / "viewcrafter"
VIEWCRAFTER_PYTHON = os.environ.get("VIEWCRAFTER_PYTHON") or str(MODELS / "viewcrafter-venv/bin/python")
DA3_PYTHON = os.environ.get("DA3_PYTHON") or str(MODELS / "venv/bin/python")
RECONSTRUCTION_WORKER = os.environ.get("RECONSTRUCTION_WORKER", "/tmp/reconstruction-worker.py")

client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(BUCKET)


def upload_json(name: str, value: dict) -> None:
    bucket.blob(f"{PREFIX}/{name}").upload_from_string(
        json.dumps(value, separators=(",", ":")), content_type="application/json"
    )


def status(state: str, progress: int, message: str, **extra) -> None:
    upload_json("status.json", {
        "job_id": JOB_ID, "state": state, "progress": progress,
        "message": message, **extra,
    })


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
        request = urllib.request.Request(url, headers={"User-Agent": "spatial-atlas/0.2"})
        with urllib.request.urlopen(request, timeout=120) as response:
            destination.write_bytes(response.read(30_000_001))


def trajectory_for(preset: str) -> str:
    paths = {
        "orbit": (
            [0, 12, 25, 38, 25, 12, 0, -12, -25, -38, -25, -12, 0],
            [0, -2, -5, -7, -5, -2, 0, 2, 5, 7, 5, 2, 0],
            [0, -0.02, -0.06, -0.1, -0.06, -0.02, 0],
        ),
        "dolly": ([0, 0], [0, 0], [0, -0.08, -0.18, -0.3, -0.42]),
        "crane": ([0, 2, 5, 8], [0, -4, -10, -17, -24], [0, -0.03, -0.08]),
        "drone": ([0, 8, 20, 34, 44], [0, -4, -10, -17, -23], [0, 0.04, 0.1, 0.16]),
    }
    phi, theta, radius = paths[preset]
    return "\n".join(" ".join(str(value) for value in row) for row in (phi, theta, radius)) + "\n"


def run(command: list[str], **kwargs) -> None:
    subprocess.run(command, check=True, **kwargs)


def main() -> None:
    request = json.loads(bucket.blob(f"{PREFIX}/request.json").download_as_text())
    if request.get("task") != "generative_cinematic":
        raise ValueError("unsupported generative worker task")
    # ViewCrafter_25 keeps DUSt3R and an fp32 576x1024 video model on the GPU: 23.5 GB peak
    # on the authors' A100 (ViewCrafter README). The 320x512 ViewCrafter_25_512 checkpoint
    # still needs 13.8 GB, and inference.py resizes renders to a hardcoded 576x1024 anyway.
    # The pinned torch 1.13.1+cu117 ships kernels only up to sm_86 (runs on Ada too), so
    # Hopper/Blackwell (RTX 50xx) fail as well. Refuse up front with a readable status.
    # ponytail: hard gate. Upgrade path: fp16 weights, free DUSt3R before diffusion, 512 render
    # size in viewcrafter.py, plus a cu128 stack with pytorch3d built for sm_86/sm_120.
    gpu = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
    total_mib, capability = subprocess.run(
        ["nvidia-smi", "-i", gpu, "--query-gpu=memory.total,compute_cap", "--format=csv,noheader,nounits"],
        check=True, capture_output=True, text=True,
    ).stdout.split(",")
    floor_gib = float(os.environ.get("VIEWCRAFTER_MIN_VRAM_GB", "24"))
    if float(total_mib) / 1024 < floor_gib or float(capability) >= 9:
        raise RuntimeError(
            f"ViewCrafter cannot run on this GPU ({float(total_mib) / 1024:.1f} GB, compute {capability.strip()}): "
            f"it needs >= {floor_gib:g} GB VRAM and compute capability below 9.0 (torch 1.13.1+cu117). "
            "Use 3+ captured views for the FrameCrafter path, or set VIEWCRAFTER_MIN_VRAM_GB to try anyway."
        )
    camera = request["camera_path"]
    status("running", 5, "downloading captured spatial context", source_job_id=request["source_job_id"])
    with tempfile.TemporaryDirectory(prefix="spatial-generative-") as temporary:
        root = Path(temporary)
        source = root / "reference.png"
        download(request["image_urls"][0], source)
        trajectory = root / "trajectory.txt"
        trajectory.write_text(trajectory_for(camera["preset"]), encoding="utf-8")
        output = root / "viewcrafter-output"
        status("running", 15, "loading the camera-conditioned world generator")
        run([
            VIEWCRAFTER_PYTHON, "inference.py",
            "--image_dir", str(source), "--out_dir", str(output),
            "--exp_name", "camera-path", "--traj_txt", str(trajectory),
            "--mode", "single_view_txt", "--center_scale", "1.0", "--elevation", "5",
            "--seed", str(camera["seed"]), "--ckpt_path", "checkpoints/model.ckpt",
            "--config", "configs/inference_pvd_1024.yaml", "--ddim_steps", "50",
            "--video_length", "25", "--device", "cuda:0", "--height", "576", "--width", "1024",
            "--model_path", "checkpoints/DUSt3R_ViTLarge_BaseDecoder_512_dpt.pth",
        ], cwd=VIEWCRAFTER)
        generated = output / "camera-path/diffusion0.mp4"
        if not generated.exists():
            raise RuntimeError("ViewCrafter completed without diffusion0.mp4")
        status("running", 58, "generating consistent completion views along the camera path")
        cinematic = root / "cinematic-generative.mp4"
        duration = int(camera["duration"])
        run([
            "ffmpeg", "-y", "-i", str(generated),
            "-vf", f"scale=1512:840:flags=lanczos,minterpolate=fps=24,setpts={duration / 3.125:.6f}*PTS",
            "-t", str(duration), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(cinematic),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        frames = root / "generated-frames"
        frames.mkdir()
        run([
            "ffmpeg", "-y", "-i", str(cinematic), "-vf", f"fps={8 / duration:.6f}",
            "-frames:v", "8", str(frames / "frame-%02d.png"),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        generated_urls = []
        for frame in sorted(frames.glob("*.png")):
            object_name = f"{PREFIX}/generated-views/{frame.name}"
            bucket.blob(object_name).upload_from_filename(frame, content_type="image/png")
            generated_urls.append(f"gs://{BUCKET}/{object_name}")
        bucket.blob(f"{PREFIX}/cinematic-generative.mp4").upload_from_filename(
            cinematic, content_type="video/mp4"
        )
        reconstruction_inputs = [request["image_urls"][0]] + generated_urls
        expanded_request = {
            "job_id": JOB_ID, "task": "generative_reconstruction",
            "source_job_id": request["source_job_id"],
            "image_urls": reconstruction_inputs,
            "captured_view_count": len(request["image_urls"]),
            "generated_view_count": len(generated_urls),
            "camera_path": camera,
            "reconstruction_view_count": len(reconstruction_inputs),
            "confidence_percentile": max(65.0, request.get("confidence_percentile", 50.0)),
            "optimize_gaussians": True,
            "optimization_steps": 3000,
            "gaussian_use_original_images": True,
            "gaussian_render_max_side": 960,
            "gaussian_max_gaussians": 500_000,
            "max_points": request.get("max_points", 1_000_000),
        }
        upload_json("request.json", expanded_request)
        status("running", 62, "rebuilding the Gaussian world from captured and generated views")
        env = os.environ.copy()
        env.update({"PROGRESS_BASE": "60", "PROGRESS_SPAN": "38"})
        run([DA3_PYTHON, RECONSTRUCTION_WORKER], env=env)
        metadata = json.loads(bucket.blob(f"{PREFIX}/reconstruction.json").download_as_text())
        metadata.update({
            "schema": "spatial-atlas.generative-world.v1",
            "source_job_id": request["source_job_id"],
            "generator": "Drexubery/ViewCrafter_25",
            "generator_revision": "97cdb8634b28708cbd50912d57c52f23c5ffbf09",
            "captured_view_count": len(request["image_urls"]),
            "generated_view_count": len(generated_urls),
            "reconstruction_view_count": len(reconstruction_inputs),
            "camera_path": camera,
            "provenance": {"captured": request["image_urls"], "generated": generated_urls},
        })
        metadata["viewer_camera"] = viewer_camera(metadata)
        metadata["artifacts"]["cinematic"] = "cinematic.mp4"
        metadata["artifacts"]["geometric_preview"] = "cinematic-geometric.mp4"
        da3_cinematic = bucket.blob(f"{PREFIX}/cinematic.mp4")
        if da3_cinematic.exists():
            bucket.copy_blob(da3_cinematic, bucket, f"{PREFIX}/cinematic-geometric.mp4")
        bucket.blob(f"{PREFIX}/cinematic.mp4").upload_from_filename(
            cinematic, content_type="video/mp4"
        )
        upload_json("reconstruction.json", metadata)
        status(
            "complete", 100, "generative Gaussian world and directed cinematic complete",
            source_job_id=request["source_job_id"], point_count=metadata["point_count"],
            splat_count=metadata.get("splat_count"),
            output_format="splat", artifacts=metadata["artifacts"],
            captured_view_count=len(request["image_urls"]), generated_view_count=len(generated_urls),
            reconstruction_view_count=len(reconstruction_inputs), camera_path=camera,
            viewer_camera=metadata["viewer_camera"],
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        status("error", 100, f"{type(error).__name__}: {error}")
        raise
