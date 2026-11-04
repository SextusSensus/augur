import re
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

JOB_RE = re.compile(r"^[a-f0-9]{24}$")


class ReconstructionRequest(BaseModel):
    image_urls: list[str] = Field(min_length=1, max_length=100)
    output_format: Literal["splat", "pointcloud"] = "splat"
    confidence_percentile: float = Field(default=50.0, ge=0.0, le=99.0)
    max_points: int = Field(default=1_000_000, ge=10_000, le=5_000_000)

    @field_validator("image_urls")
    @classmethod
    def validate_urls(cls, urls: list[str]) -> list[str]:
        for value in urls:
            parsed = urlparse(value)
            if parsed.scheme not in {"https", "gs"} or not parsed.netloc:
                raise ValueError("each image URL must use https:// or gs://")
        return urls


class CinematicRequest(BaseModel):
    preset: Literal["orbit", "dolly", "crane", "drone"] = "orbit"
    duration: int = Field(default=8, ge=3, le=30)
    focal_length: int = Field(default=35, ge=18, le=85)
    seed: int = Field(default=123, ge=0, le=2_147_483_647)
    fidelity: float = Field(default=0.75, ge=0.0, le=1.0)
    resolution: Literal["preview", "standard"] = "standard"
