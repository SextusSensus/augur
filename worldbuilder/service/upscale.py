import os
import time
import urllib.request
from pathlib import Path
from typing import Callable

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter


MODEL_URL = os.getenv(
    "UPSCALER_MODEL_URL",
    "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth",
)
MODEL_DIR = Path(os.getenv("UPSCALER_MODEL_DIR", "/models/realesrgan"))
MODEL_PATH = MODEL_DIR / "RealESRGAN_x4plus.pth"
SCALE = 4

_model = None


def load_upscaler():
    global _model
    if _model is not None:
        return _model
    from spandrel import ModelLoader

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if not MODEL_PATH.exists():
        partial = MODEL_PATH.with_suffix(".pth.part")
        last_error = None
        for attempt in range(5):
            try:
                request = urllib.request.Request(MODEL_URL, headers={"User-Agent": "Aetheria-Worker/1.0"})
                with urllib.request.urlopen(request, timeout=90) as response, partial.open("wb") as target:
                    while chunk := response.read(1024 * 1024):
                        target.write(chunk)
                partial.replace(MODEL_PATH)
                break
            except Exception as exc:
                last_error = exc
                partial.unlink(missing_ok=True)
                if attempt < 4:
                    time.sleep(2 ** attempt)
        if not MODEL_PATH.exists():
            raise RuntimeError(f"Upscaler checkpoint is unavailable after 5 attempts: {last_error}")
    descriptor = ModelLoader().load_from_file(str(MODEL_PATH))
    _model = descriptor.model.eval().to(device="cuda:0", dtype=torch.float16)
    return _model


def enhance_panorama(
    image: Image.Image,
    on_progress: Callable[[int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
    tile_size: int = 384,
    tile_pad: int = 24,
) -> Image.Image:
    """Upscale a 2:1 panorama 4x while preserving its horizontal wrap seam."""
    model = load_upscaler()
    source = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
    tensor = torch.from_numpy(source).permute(2, 0, 1).unsqueeze(0)
    tensor = torch.cat((tensor[..., -tile_pad:], tensor, tensor[..., :tile_pad]), dim=3)
    tensor = F.pad(tensor, (0, 0, tile_pad, tile_pad), mode="reflect")

    width, height = image.size
    output = torch.empty((height * SCALE, width * SCALE, 3), dtype=torch.uint8)
    tiles_x = (width + tile_size - 1) // tile_size
    tiles_y = (height + tile_size - 1) // tile_size
    total = tiles_x * tiles_y
    completed = 0

    for y in range(0, height, tile_size):
        core_h = min(tile_size, height - y)
        for x in range(0, width, tile_size):
            if is_cancelled and is_cancelled():
                raise InterruptedError("Enhancement cancelled")
            core_w = min(tile_size, width - x)
            patch = tensor[:, :, y:y + core_h + 2 * tile_pad, x:x + core_w + 2 * tile_pad]
            patch = patch.to(device="cuda:0", dtype=torch.float16, non_blocking=True)
            with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
                enhanced = model(patch).clamp_(0, 1)
            inset = tile_pad * SCALE
            enhanced = enhanced[:, :, inset:inset + core_h * SCALE, inset:inset + core_w * SCALE]
            enhanced = (enhanced.squeeze(0).permute(1, 2, 0) * 255.0).round().to(torch.uint8).cpu()
            output[y * SCALE:(y + core_h) * SCALE, x * SCALE:(x + core_w) * SCALE] = enhanced
            completed += 1
            if on_progress:
                on_progress(completed, total)

    restored = Image.fromarray(output.numpy(), mode="RGB")
    # Real-ESRGAN restores structure; a restrained final pass improves fine
    # material readability without producing hard halos around panorama seams.
    return restored.filter(ImageFilter.UnsharpMask(radius=1.15, percent=55, threshold=3))


_CUBE_FACES = (
    ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    ((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)),
    ((0.0, 0.0, -1.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)),
    ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
)


def _face_basis(face, device):
    return tuple(torch.tensor(axis, device=device, dtype=torch.float32) for axis in face)


def _extract_tangent_face(source: torch.Tensor, face, size: int, tan_half_fov: float) -> torch.Tensor:
    """Project a spherical panorama into an overlapping perspective face."""
    device = source.device
    forward, right, up = _face_basis(face, device)
    axis = torch.linspace(-1.0, 1.0, size, device=device)
    yy, xx = torch.meshgrid(axis, axis, indexing="ij")
    directions = (
        forward[:, None, None]
        + right[:, None, None] * xx * tan_half_fov
        - up[:, None, None] * yy * tan_half_fov
    )
    directions = F.normalize(directions, dim=0)
    longitude = torch.atan2(directions[0], directions[2])
    latitude = torch.asin(directions[1].clamp(-1.0, 1.0))
    grid = torch.stack((longitude / torch.pi, -2.0 * latitude / torch.pi), dim=-1)[None]
    pad = max(2, source.shape[-1] // 128)
    wrapped = torch.cat((source[..., -pad:], source, source[..., :pad]), dim=-1)
    source_x = (grid[..., 0] + 1.0) * (source.shape[-1] - 1) * 0.5 + pad
    grid[..., 0] = source_x * 2.0 / (wrapped.shape[-1] - 1) - 1.0
    return F.grid_sample(wrapped, grid, mode="bicubic", padding_mode="border", align_corners=True)


def enhance_panorama_tangent(
    image: Image.Image,
    on_progress: Callable[[int, int, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
    face_size: int = 640,
    band_height: int = 128,
) -> Image.Image:
    """Restore six overlapping perspective views and blend them into an 8K ERP."""
    model = load_upscaler()
    device = "cuda:0"
    source_array = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
    source = torch.from_numpy(source_array).permute(2, 0, 1)[None].to(device)
    tan_half_fov = float(np.tan(np.deg2rad(52.0)))
    restored_faces = []
    total_bands = (image.height * SCALE + band_height - 1) // band_height
    total = len(_CUBE_FACES) + total_bands

    for index, face in enumerate(_CUBE_FACES):
        if is_cancelled and is_cancelled():
            raise InterruptedError("Enhancement cancelled")
        tangent = _extract_tangent_face(source, face, face_size, tan_half_fov)
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
            restored = model(tangent.to(dtype=torch.float16)).clamp_(0, 1)
        restored_faces.append(restored.to(dtype=torch.float32).cpu())
        if on_progress:
            on_progress(index + 1, total, f"Restoring perspective {index + 1}/6")
    del source
    torch.cuda.empty_cache()

    out_width, out_height = image.width * SCALE, image.height * SCALE
    output = np.empty((out_height, out_width, 3), dtype=np.uint8)
    longitude = torch.linspace(-torch.pi, torch.pi, out_width, device=device)

    for band_index, y0 in enumerate(range(0, out_height, band_height)):
        if is_cancelled and is_cancelled():
            raise InterruptedError("Enhancement cancelled")
        y1 = min(y0 + band_height, out_height)
        rows = torch.arange(y0, y1, device=device, dtype=torch.float32)
        latitude = torch.pi / 2.0 - rows / max(out_height - 1, 1) * torch.pi
        lat, lon = torch.meshgrid(latitude, longitude, indexing="ij")
        directions = torch.stack((torch.cos(lat) * torch.sin(lon), torch.sin(lat), torch.cos(lat) * torch.cos(lon)), dim=0)
        accum = torch.zeros((1, 3, y1 - y0, out_width), device=device)
        weights = torch.zeros((1, 1, y1 - y0, out_width), device=device)

        for face, restored_cpu in zip(_CUBE_FACES, restored_faces):
            forward, right, up = _face_basis(face, device)
            depth = (directions * forward[:, None, None]).sum(0)
            safe_depth = depth.clamp_min(1e-5)
            u = (directions * right[:, None, None]).sum(0) / safe_depth / tan_half_fov
            v = -(directions * up[:, None, None]).sum(0) / safe_depth / tan_half_fov
            edge = torch.maximum(u.abs(), v.abs())
            weight = ((1.0 - edge) / 0.18).clamp(0.0, 1.0).square() * (depth > 0).float()
            grid = torch.stack((u, v), dim=-1)[None]
            face_tensor = restored_cpu.to(device=device, non_blocking=True)
            sampled = F.grid_sample(face_tensor, grid, mode="bicubic", padding_mode="border", align_corners=True)
            accum += sampled * weight[None, None]
            weights += weight[None, None]
            del face_tensor, sampled

        band = (accum / weights.clamp_min(1e-5)).clamp(0, 1)
        output[y0:y1] = (band[0].permute(1, 2, 0) * 255.0).round().byte().cpu().numpy()
        if on_progress:
            on_progress(len(_CUBE_FACES) + band_index + 1, total, f"Blending panorama band {band_index + 1}/{total_bands}")

    restored = Image.fromarray(output, mode="RGB")
    wrap = 24
    wrapped = Image.new("RGB", (restored.width + wrap * 2, restored.height))
    wrapped.paste(restored.crop((restored.width - wrap, 0, restored.width, restored.height)), (0, 0))
    wrapped.paste(restored, (wrap, 0))
    wrapped.paste(restored.crop((0, 0, wrap, restored.height)), (wrap + restored.width, 0))
    wrapped = wrapped.filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=3))
    return wrapped.crop((wrap, 0, wrap + restored.width, restored.height))
