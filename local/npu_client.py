"""Client for the Windows-side NPU service (local/npu/npu_service.py), stdlib only.

From the augur container the service is at http://host.docker.internal:8790; AUGUR_NPU_URL
overrides it. Every call returns None when the service is off, slow or failing, so Augur keeps
working without the NPU: treat None as "no mask / no boxes", never as an error.
"""
import json
import os
import urllib.error
import urllib.request

URL = os.environ.get("AUGUR_NPU_URL", "http://host.docker.internal:8790").rstrip("/")


def _call(path: str, body: bytes | None, timeout: float):
    request = urllib.request.Request(URL + path, data=body, method="POST" if body is not None else "GET",
                                     headers={"Content-Type": "image/jpeg"} if body is not None else {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(), response.headers
    except (urllib.error.URLError, OSError, ValueError):  # refused, timeout, HTTP 4xx/5xx, bad URL
        return None


def health(timeout: float = 2.0) -> dict | None:
    """The service's /health JSON (providers, NPU device, models, "fallback"), or None if it is off."""
    reply = _call("/health", None, timeout)
    try:
        return json.loads(reply[0]) if reply else None
    except ValueError:
        return None


def segment(jpeg: bytes, timeout: float = 10.0) -> bytes | None:
    """PNG person mask (0/255, frame size; 255 = person incl. the wearer's hands and arms), or None.
    The X-NPU-Fallback response header is "1" when the service ran it on the CPU."""
    reply = _call("/segment", jpeg, timeout)
    return reply[0] if reply and reply[0][:8] == b"\x89PNG\r\n\x1a\n" else None


def detect(jpeg: bytes, timeout: float = 10.0) -> dict | None:
    """{"detections": [{className, classId, confidence, x, y, width, height}], frameWidth, frameHeight,
    detector, provider, fallback, inferenceMs}; boxes in frame pixels, x/y top-left. None if off."""
    reply = _call("/detect", jpeg, timeout)
    try:
        return json.loads(reply[0]) if reply else None
    except ValueError:
        return None
