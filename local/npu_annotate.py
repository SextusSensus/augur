"""Person masks and object boxes for a capture's chosen frames, from the Windows NPU service.

The capture importer calls annotate() for every upload. The masks (person, including the wearer's own
hands and arms) let the 3D world leave out people and arms that moved; the boxes become labelled
objects in the robotics data. When the service is off, annotate() returns None and the job runs
exactly as before: the NPU makes uploads better, never makes them fail.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import struct
import time
import zlib
from itertools import accumulate

import npu_client

# AUGUR_NPU=0 turns it off. On its CPU fallback the service is about as fast for masks and ~2x
# slower for boxes (measured, local/npu/README.md), so the cap only guards against a stuck service.
ENABLED = os.environ.get("AUGUR_NPU", "1").strip().lower() not in ("0", "false", "no", "off")
CPU_FALLBACK_MAX_FRAMES = int(os.environ.get("AUGUR_NPU_CPU_MAX_FRAMES", 1000))
# Held in a hand: a box of these classes is masked with the hand (it moves with it) when a hand joint
# lies in it, or failing joints, when it is mostly person mask. A bottle, cup or phone standing near a
# person is room, not hand: on Mentra 163110 masking every one that touched a person box took the
# masked area from 3.3% to 9.4% of the frames and deleted those objects from the world.
HELD = {"bottle", "cup", "wine_glass", "wine glass", "bowl", "fork", "knife", "spoon", "cell_phone", "cell phone",
        "remote", "book", "scissors", "toothbrush", "banana", "apple", "orange", "sandwich", "mouse"}
HELD_MIN_OVERLAP = float(os.environ.get("AUGUR_NPU_HELD_OVERLAP", 0.3))  # share of the box in the widened mask
HELD_JOINT_CONF = 0.3  # hand joints below this confidence are not evidence of a grip
WIDEN = 0.016  # the worker's PERSON_MARGIN: its person masks are grown by this share of the width
ARM_GROW = float(os.environ.get("AUGUR_NPU_ARM_GROW", 0.02))  # bottom-edge person box: mask grown by this share
_BITS = bytes(48 + (value > 127) for value in range(256))  # grey byte -> "0" / "1"


def _mask_rows(png: bytes | None) -> tuple[int, list[int]] | None:
    """(width, one int per row with bit x set where pixel x is person) of the service's 8-bit grey
    PNG mask, or None when it is missing or another kind of PNG. Stdlib only: the server has no numpy."""
    try:
        pos, head, data = 8, None, []
        while pos < len(png):
            size, kind = struct.unpack(">I4s", png[pos:pos + 8])
            body, pos = png[pos + 8:pos + 8 + size], pos + 12 + size
            if kind == b"IHDR":
                head = struct.unpack(">IIBBBBB", body)
            elif kind == b"IDAT":
                data.append(body)
        width, height, depth, colour, _, _, interlace = head
        raw = zlib.decompress(b"".join(data))
    except (TypeError, ValueError, struct.error, zlib.error):
        return None
    if (depth, colour, interlace) != (8, 0, 0) or len(raw) < height * (width + 1):
        return None
    low, high = int.from_bytes(b"\x7f" * width, "big"), int.from_bytes(b"\x80" * width, "big")
    rows, prev = [], bytes(width)
    for y in range(height):
        kind, line = raw[y * (width + 1)], raw[y * (width + 1) + 1:(y + 1) * (width + 1)]
        if kind == 1:  # Sub
            line = bytes(accumulate(line, lambda a, b: (a + b) & 255))
        elif kind == 2:  # Up: bytewise add mod 256, all bytes at once
            a, b = int.from_bytes(line, "big"), int.from_bytes(prev, "big")
            line = (((a & low) + (b & low)) ^ ((a ^ b) & high)).to_bytes(width, "big")
        elif kind in (3, 4):  # Average, Paeth
            out = bytearray(line)
            for i in range(width):
                left, up, corner = (out[i - 1] if i else 0), prev[i], (prev[i - 1] if i else 0)
                if kind == 3:
                    guess = (left + up) // 2
                else:
                    p = left + up - corner
                    guess = min((abs(p - left), 0, left), (abs(p - up), 1, up), (abs(p - corner), 2, corner))[2]
                out[i] = (out[i] + guess) & 255
            line = bytes(out)
        prev = line
        rows.append(int(line.translate(_BITS)[::-1], 2) if width else 0)
    return width, rows


def _grow(width: int, rows: list[int], radius: int) -> list[int]:
    """`rows` dilated by a (2 radius + 1) square."""
    full, wide = (1 << width) - 1, []
    for row in rows:
        span = 0
        while span < radius:
            step = min(span + 1, radius - span)
            row |= (row << step) | (row >> step)
            span += step
        wide.append(row & full)
    return [_or(wide[max(0, y - radius):y + radius + 1]) for y in range(len(wide))]


def _or(rows: list[int]) -> int:
    out = 0
    for row in rows:
        out |= row
    return out


def mask_boxes(result: dict | None, mask_png: bytes | None = None, joints=None) -> list[list[float]]:
    """Boxes to add to a frame's person mask, normalised [x, y, width, height] in 0..1 of the frame.

    - A person box touching the bottom edge (the wearer's own hand or arm, which the segmenter comes
      up short on when it is small or cut off) adds only the person mask grown by ARM_GROW of the
      width inside it, in bands of the segmenter's ~1/45-height grid: never the counter around the hand.
    - A HELD-class box (bottle, cup, phone...) is added whole when a hand joint lies in it (`joints`:
      normalised (x, y) of the frame's measured hand joints; Mentra hand_arm_poses), or when at least
      HELD_MIN_OVERLAP of it is person mask widened like the worker widens it. Not merely for
      touching a person box.
    mask_png is the segmenter's mask for the frame; without it only joints can mark a held box."""
    if not result:
        return []
    width, height = result.get("frameWidth") or 0, result.get("frameHeight") or 0
    if not width or not height:
        return []
    boxes = result.get("detections") or []
    norm = lambda b: (b["x"] / width, b["y"] / height, b["width"] / width, b["height"] / height)  # noqa: E731
    arms = [norm(b) for b in boxes if b.get("className") == "person" and b["y"] + b["height"] >= 0.97 * height]
    held = [norm(b) for b in boxes if b.get("className") in HELD]
    joints = list(joints or ())
    gripped = lambda x, y, w, h: any(x - 0.1 * w <= jx <= x + 1.1 * w and y - 0.1 * h <= jy <= y + 1.1 * h  # noqa: E731
                                     for jx, jy in joints)
    chosen = [box for box in held if gripped(*box)]
    held = [box for box in held if box not in chosen]
    mask = _mask_rows(mask_png) if (arms or held) and mask_png else None
    if mask:
        mask_w, rows = mask
        mask_h = len(rows)

        def span(x, y, w, h):  # the box in mask pixels: columns x0..x1, rows y0..y1
            x0, y0 = max(0, int(x * mask_w)), max(0, int(y * mask_h))
            return x0, y0, max(x0 + 1, min(mask_w, math.ceil((x + w) * mask_w))), max(y0 + 1, min(mask_h, math.ceil((y + h) * mask_h)))

        if held:
            wide = _grow(mask_w, rows, max(1, round(WIDEN * mask_w)))
            for box in held:
                x0, y0, x1, y1 = span(*box)
                bits = ((1 << (x1 - x0)) - 1) << x0
                inside = sum((row & bits).bit_count() for row in wide[y0:y1])
                if inside >= HELD_MIN_OVERLAP * (x1 - x0) * (y1 - y0):
                    chosen.append(box)
        if arms:
            grown, band = _grow(mask_w, rows, max(1, round(ARM_GROW * mask_w))), max(1, mask_h // 45)
            for x, y, w, h in arms:
                x0, y0, x1, y1 = span(x, y, w, h)
                bits, above = ((1 << (x1 - x0)) - 1) << x0, {}
                for top in range(y0, y1, band):
                    line, here = bin(_or(grown[top:min(y1, top + band)]) & bits)[2:][::-1], {}
                    for run in re.finditer("1+", line):
                        left, right = max(x, run.start() / mask_w), min(x + w, run.end() / mask_w)
                        upper, lower = max(y, top / mask_h), min(y + h, min(y1, top + band) / mask_h)
                        if right <= left or lower <= upper:
                            continue
                        if (left, right) in above:  # the same run as the band above: one taller box
                            n = above[(left, right)]
                            chosen[n] = (left, chosen[n][1], right - left, lower - chosen[n][1])
                        else:
                            chosen.append((left, upper, right - left, lower - upper))
                            n = len(chosen) - 1
                        here[(left, right)] = n
                    above = here
    return [[round(v, 4) for v in box] for box in chosen]


def annotate(jpegs: list[bytes], names: list[str], store, timeout: float = 10.0, joints=None) -> dict | None:
    """Masks and boxes for each JPEG. names: one storage-safe name per frame. store(name, data) saves
    bytes next to the capture and returns their URL. joints: per frame, the normalised (x, y) of its
    measured hand joints (see mask_boxes), or None. Returns {"mask_urls": [url or None per frame],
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
    for n, (jpeg, name) in enumerate(zip(jpegs, names)):
        mask = npu_client.segment(jpeg, timeout)
        mask_urls.append(store(f"{name}.mask.png", mask) if mask else None)
        boxes = npu_client.detect(jpeg, timeout)
        extra_boxes.append(mask_boxes(boxes, mask, joints[n] if joints else None))
        failed += mask is None or boxes is None
        if boxes:
            detections.append({"frame": name, **boxes})
    if not any(mask_urls) and not detections:  # the service answered health, then nothing: treat as off
        return None
    record = {"frames": len(jpegs), "masked": sum(url is not None for url in mask_urls),
              "boxes": sum(len(entry.get("detections") or []) for entry in detections), "failed_calls": failed,
              "fallback": fallback, "npu_device": health.get("npu_device"), "models": health.get("models"),
              "seconds": round(time.monotonic() - start, 2)}
    # Named by content: every job of a capture shares its npu/ folder, and one detections.json was
    # overwritten by the next job's frames while the first job still pointed at it.
    data = json.dumps({"source": "augur npu service", "frames": detections}).encode()
    record["detections_url"] = store(f"detections-{hashlib.sha256(data).hexdigest()[:16]}.json", data)
    record["mask_urls"] = mask_urls
    record["mask_boxes"] = extra_boxes
    record["boxed_frames"] = sum(bool(boxes) for boxes in extra_boxes)
    return record
