"""Self-check for mentra_arm.py: a synthetic arm at a known pose, seen by a pitched and rolled head
camera, must give the elbow within 2 cm and the human arm angles within 3 degrees. Synthetic only.

    python -I local/test_mentra_arm.py
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mentra_arm as ma  # noqa: E402

mr = ma.mr
K = mr.fov_k(1280, 720, 90.0)
BODY = ma.body_model(1.70)
L1, L2 = BODY["upper_arm_m"], BODY["forearm_m"]


def rot(axis, deg):
    return cv2.Rodrigues(np.array(axis, float) * math.radians(deg))[0]


def camera(pitch_down, roll):
    """(head rotation in torso, eye in torso) built independently of mentra_arm's torso_axes."""
    head = rot([0, 1, 0], pitch_down) @ rot([1, 0, 0], roll)  # REP-103: +pitch about y tilts x down
    return head, head @ BODY["eye_upright"]


def to_cam(p, head, eye):
    return mr.CAM_TO_ROS.T @ head.T @ (p - eye)


def arm(side, az, elev, flex_dir):
    """Shoulder, elbow, wrist in the torso frame from upper-arm azimuth/elevation (deg) and a forearm direction."""
    out = -1 if side == "right" else 1
    a, e = math.radians(az), math.radians(elev)
    upper = np.array([math.sin(e) * math.cos(a), out * math.sin(e) * math.sin(a), -math.cos(e)])
    s = BODY["shoulder"][side]
    elbow = s + L1 * upper
    f = np.array(flex_dir, float) * [1, out, 1]
    return s, elbow, elbow + L2 * f / np.linalg.norm(f)


def truth_angles(side, s, e, w):
    upper, fore, n = e - s, w - e, (w - s) / np.linalg.norm(w - s)
    out = -1 if side == "right" else 1
    centre = s + (upper @ n) * n
    down = np.array([0, 0, -1.0]) - (-n[2]) * n
    down /= np.linalg.norm(down)
    rel = e - centre
    return {"shoulder_azimuth": math.atan2(out * upper[1], upper[0]),
            "shoulder_elevation": math.acos(-upper[2] / np.linalg.norm(upper)),
            "elbow_flexion": math.acos(upper @ fore / (np.linalg.norm(upper) * np.linalg.norm(fore))),
            "swivel": math.atan2(rel @ (np.cross(n, down) * out), rel @ down)}  # + = outward


def palm_record(wrist_cam, side):
    """Vision-style hand record with only the six palm joints (all the arm uses), palm facing down-ish."""
    mirror = side == "left"
    r = rot([1, 0, 0], -70) @ rot([0, 0, 1], 15 if mirror else -15)
    pts = r @ mr.canon(mirror).T + wrist_cam[:, None]
    uv = (K @ pts).T
    uv = uv[:, :2] / uv[:, 2:]
    return {"chirality": side, "confidence": 0.9,
            "joints": [{"name": n, "x": float(x), "y": float(y), "confidence": 0.8} for n, (x, y) in zip(mr.PALM, uv)]}


def check(side, az, elev, flex_dir, pitch, roll, measured, expect_reach=True):
    head, eye = camera(pitch, roll)
    s, e, w = arm(side, az, elev, flex_dir)
    w_cam = to_cam(w, head, eye)
    fit = ma.wrist_fit(palm_record(w_cam, side), K, 1.0, side == "left")
    assert fit["valid"], fit
    up_cam = mr.CAM_TO_ROS.T @ head.T @ [0, 0, 1.0]
    e_cam = to_cam(e, head, eye)
    px = (K @ e_cam)[:2] / e_cam[2] if measured else None
    sol = ma.solve(fit["t"], side, up_cam, BODY, K, px)
    if not expect_reach:
        assert not sol["reach_ok"] and sol["reach"] == "beyond_arm_length", sol["reach"]
        return sol
    assert sol["reach_ok"] and sol["elbow_source"] == ("measured_2d" if measured else "prior"), sol["elbow_source"]
    err = np.linalg.norm(sol["cam"]["elbow"] - e_cam)
    assert err < 0.02, (side, measured, err)
    assert np.linalg.norm(sol["cam"]["shoulder"] - to_cam(s, head, eye)) < 1e-6  # same canonical shoulder
    for key, value in truth_angles(side, s, e, w).items():
        got = sol["angles"][key][0]
        assert abs(math.degrees(got - value)) < 3, (side, measured, key, math.degrees(got), math.degrees(value))
    return sol


# 1. Measured 2D elbow, both arms, head pitched down 40 deg and rolled 8 deg; elbow swung outward.
for side in ("right", "left"):
    sol = check(side, az=25, elev=45, flex_dir=[1.0, -0.15, 0.35], pitch=40, roll=8, measured=True)
    assert sol["elbow_reproj_px"] < 5, sol["elbow_reproj_px"]  # 0.5 deg swivel grid
# 2. "Elbow down" prior: a truth whose elbow is the lowest point of its IK circle is recovered exactly.
for side in ("right", "left"):
    head, eye = camera(30, -5)
    s, _, w = arm(side, 15, 50, [1.0, 0.0, 0.4])
    n = (w - s) / np.linalg.norm(w - s)
    d = np.linalg.norm(w - s)
    along = (d * d + L1 * L1 - L2 * L2) / (2 * d)
    down = np.array([0, 0, -1.0]) - (-n[2]) * n
    e = s + along * n + math.sqrt(L1 * L1 - along * along) * down / np.linalg.norm(down)
    flex_dir = (w - e) * [1, -1 if side == "right" else 1, 1]
    upper = (e - s) / L1
    elev = math.degrees(math.acos(-upper[2]))
    az = math.degrees(math.atan2(upper[1] * (-1 if side == "right" else 1), upper[0]))
    check(side, az, elev, flex_dir, 30, -5, measured=False)
# 3. Reach failure is flagged, not hidden: wrist 0.9 m from the shoulder.
head, eye = camera(20, 0)
w = BODY["shoulder"]["right"] + np.array([0.85, 0.0, -0.3])
fit = ma.wrist_fit(palm_record(to_cam(w, head, eye), "right"), K, 1.0, False)
sol = ma.solve(fit["t"], "right", mr.CAM_TO_ROS.T @ head.T @ [0, 0, 1.0], BODY, K)
assert not sol["reach_ok"] and sol["reach"] == "beyond_arm_length" and not sol["angles"]["elbow_flexion"][1]
# 4. A 2D elbow that the IK circle cannot reach falls back to the prior.
sol = ma.solve(fit["t"] * 0.6, "right", mr.CAM_TO_ROS.T @ head.T @ [0, 0, 1.0], BODY, K, np.array([5.0, 5.0]))
assert sol["elbow_source"] == "prior", sol["elbow_source"]

# 5. End to end on a tiny fake run (synthetic here only; never written to real outputs).
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp) / "run"
    (root / "frames").mkdir(parents=True)
    cv2.imwrite(str(root / "frames" / "V1.jpg"), np.zeros((720, 1280, 3), np.uint8))
    (root / "frames.jsonl").write_text(json.dumps({"frameId": 1, "file": "frames/V1.jpg", "timestamp": "2026-11-04T21:00:00Z"}) + "\n")
    head, eye = camera(40, 8)
    s, e, w = arm("right", 25, 45, [1.0, -0.15, 0.35])
    hand = palm_record(to_cam(w, head, eye), "right")
    e_cam = to_cam(e, head, eye)
    e_px = (K @ e_cam)[:2] / e_cam[2]
    wrist_px = hand["joints"][0]
    record = {"frameId": 1, "timestamp": "2026-11-04T21:00:00Z", "frameWidth": 1280, "frameHeight": 720, "hands": [hand],
              "arms": [{"side": "left", "wrist": {"x": wrist_px["x"], "y": wrist_px["y"], "confidence": 0.5},
                        "elbow": {"x": float(e_px[0]), "y": float(e_px[1]), "confidence": 0.6}}]}
    (root / "hand_arm_poses.jsonl").write_text(json.dumps(record) + "\n")
    meta = ma.process(root, Path(temp) / "out")
    rows = [json.loads(line) for line in (Path(temp) / "out" / "arm_chain.jsonl").read_text().splitlines()]
    assert meta["summary"]["arm_rows"] == 1 and rows[0]["hand"] == "right", (meta["summary"], rows[0].get("reason"))
    r = rows[0]
    # No pose given: gravity is assumed level and flagged; the 2D elbow is still matched by wrist pixel.
    assert r["gravity"]["source"] == "assumed_level" and r["elbow_source"] == "measured_2d"
    assert r["joints"]["wrist"]["kind"] == "measured_2d_lifted" and r["joints"]["shoulder"]["kind"] == "inferred_canonical"
    assert np.allclose(r["joints"]["wrist"]["ros"], mr.CAM_TO_ROS @ r["joints"]["wrist"]["cam"], atol=1e-3)
    assert len(meta["summary"]["overlays"]) == 1

    # Same run with an SfM job posing its JPEG (load_sfm via --recon): "up" comes from that levelled pose,
    # the true 40 deg pitch / 8 deg roll, instead of the assumed-level head.
    job = Path(temp) / "job"
    (job / "inputs").mkdir(parents=True)
    (job / "inputs" / "in-0.jpg").write_bytes((root / "frames" / "V1.jpg").read_bytes())
    to_world = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])  # torso REP-103 (z up) -> world (+Y up)
    c2w = np.eye(4)
    c2w[:3, :3] = to_world @ head @ mr.CAM_TO_ROS
    (job / "request.json").write_text(json.dumps({"image_urls": ["gs://x/inputs/in-0.jpg"],
                                                  "capture_report": {"frames": [{"frame_id": 1, "file": "V1.jpg"}]}}))
    (job / "reconstruction.json").write_text(json.dumps({"job_id": "j", "pose_source": "sfm", "up_source": "floor_plane",
                                                         "fitted_views": [0], "extrinsic": [np.linalg.inv(c2w)[:3].tolist()]}))
    meta = ma.process(root, Path(temp) / "out-sfm", recon=job / "reconstruction.json", hfov_deg=90.0)
    r = json.loads((Path(temp) / "out-sfm" / "arm_chain.jsonl").read_text().splitlines()[0])
    assert r["gravity"]["source"] == "posed_jpeg" and r["gravity"]["head_near_frames"] == 0, r["gravity"]
    assert meta["intrinsics"]["source"].startswith("SfM lens")  # recon implies the solved lens (K + undistortion)
    assert np.allclose(r["gravity"]["up_cam"], mr.CAM_TO_ROS.T @ head.T @ [0, 0, 1.0], atol=1e-3)

print("ok")
