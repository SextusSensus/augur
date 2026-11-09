"""Person masks and object boxes for a capture's chosen frames, from the Windows NPU service.

The capture importer calls annotate() for every upload. The masks (person, including the wearer's own
hands and arms) let the 3D world leave out people and arms that moved; the boxes become labelled
objects in the robotics data. When the service is off, annotate() returns None and the job runs
exactly as before: the NPU makes uploads better, never makes them fail.
"""
from __future__ import annotations

import json
import os
import time

import npu_client

# AUGUR_NPU=0 turns it off. On its CPU fallback the service is about as fast for masks and ~2x
# slower for boxes (measured, local/npu/README.md), so the cap only guards against a stuck service.
ENABLED = os.environ.get("AUGUR_NPU", "1").strip().lower() not in ("0", "false", "no", "off")
CPU_FALLBACK_MAX_FRAMES = int(os.environ.get("AUGUR_NPU_CPU_MAX_FRAMES", 1000))
# Held in a hand: boxed objects that overlap a person box are masked with the hand (they move with it).
HELD = {"bottle", "cup", "wine_glass", "wine glass", "bowl", "fork", "knife", "spoon", "cell_phone", "cell phone",
        "remote", "book", "scissors", "toothbrush", "banana", "apple", "orange", "sandwich", "mouse"}


def mask_boxes(result: dict | None) -> list[list[float]]:
    """Boxes to add to a frame's person mask, normalised [x, y, width, height] in 0..1 of the frame:
    person boxes that touch the bottom edge (the wearer's own hand or arm, which the segmenter often
    misses when it is small or cut off) and held objects that overlap any person box."""
    if not result:
        return []
    width, height = result.get("frameWidth") or 0, result.get("frameHeight") or 0
    if not width or not height:
        return []
    boxes = result.get("detections") or []
    people = [b for b in boxes if b.get("className") == "person"]

    def overlaps(a, b):
        return (a["x"] < b["x"] + b["width"] and b["x"] < a["x"] + a["width"]
                and a["y"] < b["y"] + b["height"] and b["y"] < a["y"] + a["height"])

    chosen = [b for b in people if b["y"] + b["height"] >= 0.97 * height]
    chosen += [b for b in boxes if b.get("className") in HELD and any(overlaps(b, p) for p in people)]
    return [[round(b["x"] / width, 4), round(b["y"] / height, 4), round(b["width"] / width, 4),
             round(b["height"] / height, 4)] for b in chosen]


def annotate(jpegs: list[bytes], names: list[str], store, timeout: float = 10.0) -> dict | None:
    """Masks and boxes for each JPEG. names: one storage-safe name per frame. store(name, data) saves
    bytes next to the capture and returns their URL. Returns {"mask_urls": [url or None per frame],
    "detections_url", "frames", "masked", "boxes", "fallback", "seconds", ...}, a {"skipped": reason}
    record, or None when the NPU is turned off or not running."""
    if not ENABLED:
        return None
    health = npu_client.health()
    if not health:
        return None
    fallback = bool(health.get("fallback"))
    if fallback and len(jpegs) > CPU_FALLBACK_MAX_FRAMES:
        return {"skipped": f"NPU service is on its CPU fallback; {len(jpegs)} frames is over "
                           f"AUGUR_NPU_CPU_MAX_FRAMES ({CPU_FALLBACK_MAX_FRAMES})"}
    start = time.monotonic()
    mask_urls, extra_boxes, detections, failed = [], [], [], 0
    for jpeg, name in zip(jpegs, names):
        mask = npu_client.segment(jpeg, timeout)
        mask_urls.append(store(f"{name}.mask.png", mask) if mask else None)
        boxes = npu_client.detect(jpeg, timeout)
        extra_boxes.append(mask_boxes(boxes))
        failed += mask is None or boxes is None
        if boxes:
            detections.append({"frame": name, **boxes})
    if not any(mask_urls) and not detections:  # the service answered health, then nothing: treat as off
        return None
    record = {"frames": len(jpegs), "masked": sum(url is not None for url in mask_urls),
              "boxes": sum(len(entry.get("detections") or []) for entry in detections), "failed_calls": failed,
              "fallback": fallback, "npu_device": health.get("npu_device"), "models": health.get("models"),
              "seconds": round(time.monotonic() - start, 2)}
    record["detections_url"] = store("detections.json", json.dumps(
        {"source": "augur npu service", "frames": detections}).encode())
    record["mask_urls"] = mask_urls
    record["mask_boxes"] = extra_boxes
    record["boxed_frames"] = sum(bool(boxes) for boxes in extra_boxes)
    return record
