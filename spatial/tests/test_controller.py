import importlib.util
import os
from pathlib import Path

import pytest
from pydantic import ValidationError


module_path = Path(__file__).parents[1] / "service" / "schema.py"
spec = importlib.util.spec_from_file_location("spatial_schema", module_path)
controller = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(controller)


def test_request_accepts_https_and_gcs():
    request = controller.ReconstructionRequest(
        image_urls=["https://example.com/a.jpg", "gs://inputs/b.jpg"]
    )
    assert request.output_format == "splat"
    assert request.confidence_percentile == 50.0


@pytest.mark.parametrize("url", ["http://example.com/a.jpg", "file:///tmp/a.jpg", "bad"])
def test_request_rejects_unsafe_urls(url):
    with pytest.raises(ValidationError):
        controller.ReconstructionRequest(image_urls=[url])


def test_job_ids_are_strict():
    assert controller.JOB_RE.fullmatch("a" * 24)
    assert not controller.JOB_RE.fullmatch("../worldbuilder")


def test_cinematic_request_enforces_camera_contract():
    request = controller.CinematicRequest(
        preset="crane", duration=12, focal_length=50, seed=7, fidelity=0.9
    )
    assert request.preset == "crane"
    assert request.resolution == "standard"
    with pytest.raises(ValidationError):
        controller.CinematicRequest(preset="teleport", duration=1, focal_length=200)
