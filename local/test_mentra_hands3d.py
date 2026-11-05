"""Self-check for mentra_hands3d.py geometry (no MediaPipe needed): a synthetic hand 10% larger than the
canonical one, given as MediaPipe-style world landmarks (metres, hand-centred, camera-aligned) plus
its 2D landmarks, must give scale 1.10, the palm orientation within 3 deg and the wrist within 2 cm;
the scale-corrected 2D-only fit must then put the wrist within 2 cm where scale 1 is ~10% short.

    python -I local/test_mentra_hands3d.py
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mentra_hands3d as mh  # noqa: E402

mr = mh.mr
K = mr.fov_k(1280, 720, 90.0)


def hand21(mirror):
    """Canonical palm plus simple bent fingers, 21 points in HAND_JOINTS order (palm coords, metres)."""
    pts = np.zeros((21, 3))
    sign = -1 if mirror else 1
    for name, p in zip(mr.PALM, mr.canon(mirror)):
        pts[mr.J[name]] = p
    for finger in ("index", "middle", "ring", "little"):
        base, d = pts[mr.J[f"{finger}MCP"]], np.array([0.0, 1.0, 0.0])
        for joint, length in zip(("PIP", "DIP", "Tip"), (0.04, 0.025, 0.02)):
            d = cv2.Rodrigues(np.array([0.3, 0, 0]))[0] @ d  # flex toward palmar
            base = base + length * d
            pts[mr.J[f"{finger}{joint}"]] = base
    base, d = pts[mr.J["thumbCMC"]], np.array([0.5 * sign, 0.7, 0.5]) / np.linalg.norm([0.5, 0.7, 0.5])
    for joint, length in zip(("MP", "IP", "Tip"), (0.046, 0.031, 0.025)):
        base = base + length * d
        pts[mr.J[f"thumb{joint}"]] = base
    return pts


for mirror in (False, True):
    for rvec, t in (([-1.1, 0.3, 0.1], [0.08, 0.12, 0.42]), ([-0.7, -0.4, 0.5], [-0.1, 0.2, 0.55])):
        r_true = cv2.Rodrigues(np.array(rvec))[0]
        local = 1.10 * hand21(mirror)
        cam = local @ r_true.T + t
        uv = (cam @ K.T)[:, :2] / cam[:, 2:]
        world = cam - cam.mean(axis=0)  # MediaPipe-style: metres, hand-centred, camera-aligned
        pose = mh.mp_hand_pose(world, uv, K, mirror)
        assert abs(pose["scale"] - 1.10) < 0.01 and pose["shape_rms_m"] < 1e-6, pose["scale"]
        assert mr.rot_deg(pose["rot"], r_true) < 3, mr.rot_deg(pose["rot"], r_true)
        assert np.linalg.norm(pose["wrist"] - cam[0]) < 0.02, pose["wrist"]
        # The 2D-only palm fit of the same view: scale 1 puts the wrist ~10% short, the run scale fixes it.
        hand = {"confidence": 0.9, "joints": [{"name": n, "x": float(uv[mr.J[n], 0]), "y": float(uv[mr.J[n], 1]),
                                               "confidence": 0.8} for n in mr.PALM]}
        z1 = mh.ma.wrist_fit(hand, K, 1.0, mirror)["t"][2]
        zs = mh.ma.wrist_fit(hand, K, pose["scale"], mirror)["t"][2]
        assert abs(zs - cam[0, 2]) < 0.02 and abs(z1 - cam[0, 2] / 1.10) < 0.02, (z1, zs, cam[0, 2])
        assert mr.rot_deg(mh.ma.wrist_fit(hand, K, pose["scale"], mirror)["rot"], r_true) < 3

# Umeyama recovers a known similarity exactly.
src = np.random.default_rng(0).normal(size=(6, 3))
r = cv2.Rodrigues(np.array([0.2, -0.5, 1.0]))[0]
s, rr, tt, rms = mh.umeyama(src, 0.8 * src @ r.T + [1, 2, 3])
assert abs(s - 0.8) < 1e-9 and np.allclose(rr, r) and np.allclose(tt, [1, 2, 3]) and rms < 1e-9
print("ok")
