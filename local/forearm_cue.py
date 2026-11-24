"""Where the forearm leaves the wrist in an egocentric picture: its 2D direction from the wrist, from bare skin.

    direction(picture_bgr, uv, conf) -> (unit (dx, dy) in pixels, wrist (u, v), score 0-1) or None
    plane_cam(k, wrist_uv, d) -> unit normal (cam frame) of the plane through the camera centre holding the forearm

No model: a fixed skin colour range in YCrCb (Cr 133-173, Cb 77-127: Chai & Ngan 1999, "Face segmentation using
skin-color map in videophone applications") read along rays from the wrist landmark, between FROM_H and TO_H hand
lengths (wrist -> middle knuckle in the picture) out, at most MAX_BEND_DEG off straight behind the hand (the wrist
bends about that far). The middle of the rays within 0.05 of the most skin wins, if that is mostly skin (MIN_SKIN) over at least MIN_POINTS pixels
inside the picture. ponytail: a fixed colour range, so sleeves, gloves, skin-coloured worktops and very dark or very
pale skin give no cue or a wrong one; a learned arm segmenter would replace it (none is installed). The elbow is never
seen: this only says which plane through the camera the forearm lies in.
"""
from __future__ import annotations

import math

import numpy as np

CR, CB = (133, 173), (77, 127)
FROM_H, TO_H, STEP_DEG, MAX_BEND_DEG = 0.8, 3.0, 5.0, 100.0
MIN_SKIN, MIN_POINTS, MIN_HAND_PX = 0.6, 8, 15.0


def skin(picture_bgr) -> np.ndarray:
    import cv2

    ycc = cv2.cvtColor(picture_bgr, cv2.COLOR_BGR2YCrCb)
    return (ycc[..., 1] >= CR[0]) & (ycc[..., 1] <= CR[1]) & (ycc[..., 2] >= CB[0]) & (ycc[..., 2] <= CB[1])


def direction(picture_bgr, uv, conf=None, mask=None):
    """uv: the hand's 21 landmarks in the picture's own pixels (MediaPipe order: 0 wrist, 9 middle knuckle)."""
    uv = np.asarray(uv, float)
    if uv.shape[0] < 10 or np.isnan(uv[[0, 9]]).any() or (conf is not None and min(conf[0], conf[9]) <= 0):
        return None
    w, hand = uv[0], uv[9] - uv[0]
    h = float(np.linalg.norm(hand))
    if h < MIN_HAND_PX:
        return None
    mask = skin(picture_bgr) if mask is None else mask
    rows, cols = mask.shape
    back = math.atan2(-hand[1], -hand[0])
    radii = np.linspace(FROM_H * h, TO_H * h, 24)
    rays = []
    for off in np.arange(-MAX_BEND_DEG, MAX_BEND_DEG + 1e-6, STEP_DEG):
        a = back + math.radians(off)
        p = w + radii[:, None] * [math.cos(a), math.sin(a)]
        inside = (p[:, 0] >= 0) & (p[:, 0] < cols) & (p[:, 1] >= 0) & (p[:, 1] < rows)
        if inside.sum() < MIN_POINTS:
            continue
        q = p[inside].astype(int)
        frac = float(mask[q[:, 1], q[:, 0]].mean())
        rays.append((frac, a))
    if not rays or max(r[0] for r in rays) < MIN_SKIN:
        return None
    top = max(r[0] for r in rays)  # a wide forearm fills several rays: the middle of those within 0.05 of the most
    near = [a for f, a in rays if f >= top - 0.05]
    a = math.atan2(sum(math.sin(x) for x in near), sum(math.cos(x) for x in near))
    return np.array([math.cos(a), math.sin(a)]), w, round(top, 3)


def plane_cam(k, wrist_uv, d) -> tuple[np.ndarray, np.ndarray]:
    """(unit normal, unit side) in the cam frame (OpenCV optical) of the plane through the camera centre and the image
    line from the wrist along d (pixels of the pinhole k: undistort first). side: in the plane, square to the wrist's
    ray, toward d (where the elbow is)."""
    kinv = np.linalg.inv(np.asarray(k, float))
    a = kinv @ [wrist_uv[0], wrist_uv[1], 1.0]
    b = kinv @ [wrist_uv[0] + 50.0 * d[0], wrist_uv[1] + 50.0 * d[1], 1.0]
    n, a = np.cross(a, b), a / np.linalg.norm(a)
    s = b - (b @ a) * a
    return n / np.linalg.norm(n), s / np.linalg.norm(s)
