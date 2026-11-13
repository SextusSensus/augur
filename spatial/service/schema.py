import re
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator

JOB_RE = re.compile(r"^[a-f0-9]{24}$")


def _check_url(value: str, what: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme not in {"https", "gs"} or not parsed.netloc:
        raise ValueError(f"each {what} URL must use https:// or gs://")


class ReconstructionRequest(BaseModel):
    image_urls: list[str] = Field(min_length=1, max_length=4000)  # the server caps it per box (hardware.py)
    output_format: Literal["splat", "pointcloud"] = "splat"
    confidence_percentile: float = Field(default=50.0, ge=0.0, le=99.0)
    max_points: int = Field(default=1_000_000, ge=10_000, le=5_000_000)
    # iOS captures (local/CAPTURE_DEPTH.md). "lidar" fits Gaussians to ARKit poses + LiDAR depth
    # without DA3 and takes the box's frames per scan (1000 on 12 GiB of RAM; hardware.py); DA3 stays at 100. Lists align 1:1 with image_urls.
    geometry: Literal["da3", "lidar"] = "da3"
    holdout_views: list[int] | None = Field(default=None, max_length=3999)
    depth_urls: list[str | None] | None = None
    # Person masks (PNG, 255 = person incl. the wearer's arms) from the NPU service, one per image.
    mask_urls: list[str | None] | None = None
    # Extra boxes per image added to its mask, normalised [x, y, width, height] (npu_annotate.mask_boxes).
    mask_boxes: list[list[list[float]] | None] | None = None
    depth_confidence_urls: list[str | None] | None = None
    depth_intrinsics: list[list[list[float]] | None] | None = None
    depth_turns_cw: int = Field(default=0, ge=0, le=3)
    view_timestamps: list[float] | None = None
    # Seed depth: every vetted depth frame of the capture (not only the fitted ones), each with its
    # upright OpenCV world-to-camera 3x4 and upright depth K. The four lists align with each other.
    seed_depth_urls: list[str] | None = Field(default=None, max_length=20_000)
    seed_depth_confidence_urls: list[str] | None = Field(default=None, max_length=20_000)
    seed_depth_extrinsics: list[list[list[float]]] | None = Field(default=None, max_length=20_000)
    seed_depth_intrinsics: list[list[list[float]]] | None = Field(default=None, max_length=20_000)
    # LiDAR fit options (worker.fit_options; env knobs give the defaults).
    densify: Literal["default", "mcmc"] | None = None
    appearance: bool | None = None
    pose_refine: bool | None = None
    antialiased: bool | None = None
    sh_degree: int | None = Field(default=None, ge=0, le=1)
    depth_loss_weight: float | None = Field(default=None, ge=0.0, le=100.0)
    depth_loss_weight_end: float | None = Field(default=None, ge=0.0, le=100.0)
    eval_pose_steps: int | None = Field(default=None, ge=0, le=1000)
    optimization_steps: int | None = Field(default=None, ge=1, le=100_000)

    @field_validator("image_urls")
    @classmethod
    def validate_urls(cls, urls: list[str]) -> list[str]:
        for value in urls:
            _check_url(value, "image")
        return urls

    @field_validator("depth_urls", "depth_confidence_urls", "seed_depth_urls", "seed_depth_confidence_urls", "mask_urls")
    @classmethod
    def validate_depth_urls(cls, urls: list[str | None] | None) -> list[str | None] | None:
        for value in urls or []:
            if value is not None:
                _check_url(value, "depth")
        return urls

    @model_validator(mode="before")
    @classmethod
    def lidar_needs_cameras(cls, data):
        # extrinsics/intrinsics pass through undeclared (the local server keeps the raw request).
        if isinstance(data, dict) and data.get("geometry") == "lidar":
            count = len(data.get("image_urls") or [])
            for key in ("extrinsics", "intrinsics"):
                if not isinstance(data.get(key), list) or len(data[key]) != count:
                    raise ValueError(f"geometry lidar needs {key}: one camera per image")
        return data

    @model_validator(mode="after")
    def check_views(self):
        count = len(self.image_urls)
        if self.geometry == "da3" and count > 100:
            raise ValueError("geometry da3 takes at most 100 images (geometry lidar takes more)")
        seeds = [self.seed_depth_urls, self.seed_depth_confidence_urls, self.seed_depth_extrinsics, self.seed_depth_intrinsics]
        if any(value is not None for value in seeds) and len({-1 if value is None else len(value) for value in seeds}) != 1:
            raise ValueError("seed_depth_urls, _confidence_urls, _extrinsics and _intrinsics need one entry each per seed frame")
        for w2c in self.seed_depth_extrinsics or []:
            if len(w2c) != 3 or any(len(row) != 4 for row in w2c):
                raise ValueError("each seed depth extrinsic must be a 3x4 world-to-camera matrix")
        for k in self.seed_depth_intrinsics or []:
            if len(k) != 3 or any(len(row) != 3 for row in k) or not (0 < k[0][0] < 1e6 and 0 < k[1][1] < 1e6):
                raise ValueError("each seed depth intrinsic must be a 3x3 matrix with positive focal lengths")
        for name in ("depth_urls", "depth_confidence_urls", "depth_intrinsics", "view_timestamps", "mask_urls",
                     "mask_boxes"):
            value = getattr(self, name)
            if value is not None and len(value) != count:
                raise ValueError(f"{name} needs one entry (null for none) per image")
        if self.depth_urls is not None:
            confidence = self.depth_confidence_urls or [None] * count
            intrinsics = self.depth_intrinsics or [None] * count
            if any(url and not (confidence[i] and intrinsics[i]) for i, url in enumerate(self.depth_urls)):
                raise ValueError("every depth URL needs its confidence map URL and its depth_intrinsics")
        for k in self.depth_intrinsics or []:
            if k is not None and (len(k) != 3 or any(len(row) != 3 for row in k)
                                  or not (0 < k[0][0] < 1e6 and 0 < k[1][1] < 1e6)):
                raise ValueError("each depth intrinsic must be a 3x3 matrix with positive focal lengths")
        if self.holdout_views is not None and (
                len(set(self.holdout_views)) != len(self.holdout_views)
                or not all(0 <= index < count for index in self.holdout_views) or len(self.holdout_views) >= count):
            raise ValueError("holdout_views must be distinct image indices that leave at least one image to fit")
        if self.geometry == "lidar" and not any(self.depth_urls or []):
            raise ValueError("geometry lidar needs depth_urls")
        return self


class CinematicRequest(BaseModel):
    preset: Literal["orbit", "dolly", "crane", "drone"] = "orbit"
    duration: int = Field(default=8, ge=3, le=30)
    focal_length: int = Field(default=35, ge=18, le=85)
    seed: int = Field(default=123, ge=0, le=2_147_483_647)
    fidelity: float = Field(default=0.75, ge=0.0, le=1.0)
    resolution: Literal["preview", "standard"] = "standard"
