from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


@dataclass(frozen=True)
class PanoramaQuality:
    seed: int
    score: float
    sharpness: float
    local_contrast: float
    exposure: float
    detail_balance: float
    seam: float

    def json(self) -> dict:
        return asdict(self)


def _luma(image: Image.Image, size: tuple[int, int] = (960, 480)) -> np.ndarray:
    return np.asarray(image.convert("L").resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0


def _view_strips(gray: np.ndarray) -> Iterable[np.ndarray]:
    """Six overlapping yaw views from an ERP, excluding distorted poles."""
    height, width = gray.shape
    band = gray[int(height * 0.16):int(height * 0.84)]
    view_width = width // 4
    wrapped = np.concatenate((band, band), axis=1)
    for center in np.linspace(0, width, 6, endpoint=False, dtype=int):
        start = center - view_width // 2
        if start < 0:
            start += width
        yield wrapped[:, start:start + view_width]


def _gradient_energy(view: np.ndarray) -> float:
    gx = np.abs(np.diff(view, axis=1)).mean()
    gy = np.abs(np.diff(view, axis=0)).mean()
    return float((gx + gy) * 0.5)


def score_panorama(image: Image.Image, seed: int) -> PanoramaQuality:
    gray = _luma(image)
    views = list(_view_strips(gray))
    gradients = np.asarray([_gradient_energy(view) for view in views], dtype=np.float32)
    contrasts = np.asarray([float(view.std()) for view in views], dtype=np.float32)
    sharpness = float(np.clip(gradients.mean() / 0.055, 0.0, 1.0))
    local_contrast = float(np.clip(contrasts.mean() / 0.22, 0.0, 1.0))
    dark_clip = float((gray < 0.015).mean())
    light_clip = float((gray > 0.985).mean())
    exposure = float(np.clip(1.0 - (dark_clip + light_clip) * 3.5, 0.0, 1.0))
    detail_balance = float(np.clip((gradients.min() + 1e-5) / (gradients.max() + 1e-5), 0.0, 1.0))
    seam_width = max(4, gray.shape[1] // 128)
    seam_error = float(np.abs(gray[:, :seam_width] - gray[:, -seam_width:]).mean())
    seam = float(np.clip(1.0 - seam_error / 0.12, 0.0, 1.0))
    score = 100.0 * (sharpness * 0.30 + local_contrast * 0.18 + exposure * 0.17 + detail_balance * 0.20 + seam * 0.15)
    return PanoramaQuality(seed, round(score, 2), round(sharpness, 4), round(local_contrast, 4), round(exposure, 4), round(detail_balance, 4), round(seam, 4))


def refine_panorama(image: Image.Image) -> Image.Image:
    """Pixel-domain refinement that cannot move or hallucinate scene geometry."""
    source = image.convert("RGB")
    width, height = source.size
    wrap = max(32, width // 32)
    wrapped = Image.new("RGB", (width + wrap * 2, height))
    wrapped.paste(source.crop((width - wrap, 0, width, height)), (0, 0))
    wrapped.paste(source, (wrap, 0))
    wrapped.paste(source.crop((0, 0, wrap, height)), (wrap + width, 0))
    refined = wrapped.filter(ImageFilter.MedianFilter(size=3))
    refined = ImageEnhance.Contrast(refined).enhance(1.045)
    refined = ImageEnhance.Color(refined).enhance(1.025)
    refined = refined.filter(ImageFilter.UnsharpMask(radius=1.0, percent=42, threshold=3))
    return refined.crop((wrap, 0, wrap + width, height))


def finish_panorama(image: Image.Image, lighting: str = "daylight") -> Image.Image:
    """Scene-aware, geometry-preserving photographic finish with wrap-safe filtering."""
    source = image.convert("RGB")
    width, height = source.size
    wrap = max(48, width // 24)
    canvas = Image.new("RGB", (width + 2 * wrap, height))
    canvas.paste(source.crop((width - wrap, 0, width, height)), (0, 0))
    canvas.paste(source, (wrap, 0))
    canvas.paste(source.crop((0, 0, wrap, height)), (wrap + width, 0))

    # Gentle local contrast improves material readability without HDR halos.
    blurred = canvas.filter(ImageFilter.GaussianBlur(radius=max(3, width / 700)))
    base = np.asarray(canvas, dtype=np.float32) / 255.0
    low = np.asarray(blurred, dtype=np.float32) / 255.0
    strength = 0.16 if lighting in {"night", "interior"} else 0.13
    result = np.clip(base + (base - low) * strength, 0, 1)
    # Compress highlights and gently lift shadows for readable windows/dark objects.
    result = np.where(result > 0.72, 0.72 + (result - 0.72) * 0.78, result)
    result = np.where(result < 0.20, 0.20 - (0.20 - result) * 0.88, result)
    if lighting == "golden":
        result[..., 0] *= 1.018; result[..., 2] *= 0.985
    elif lighting == "night":
        result[..., 0] *= 0.99; result[..., 2] *= 1.012
    finished = Image.fromarray((np.clip(result, 0, 1) * 255).astype(np.uint8), "RGB")
    finished = ImageEnhance.Color(finished).enhance(1.035)
    finished = finished.filter(ImageFilter.UnsharpMask(radius=1.05, percent=72, threshold=3))
    return finished.crop((wrap, 0, wrap + width, height))
