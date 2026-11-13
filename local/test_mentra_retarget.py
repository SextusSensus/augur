"""Self-check for mentra_retarget.py: synthetic hands at known poses and pinch apertures are projected
with a known K, retargeted, and compared with the truth. Synthetic only; nothing here is real data.

    python -I local/test_mentra_retarget.py
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mentra_retarget as mr  # noqa: E402

K = mr.fov_k(1280, 720, 90.0)
RNG = np.random.default_rng(0)
AMBIGUOUS = ("thumb_depth_ambiguous", "index_depth_ambiguous")


def synthetic_hand(rot, t, mirror, flex, index_flex=None):
    """Truth joints (cam frame) of the canonical hand: palm rigid; index bent by `flex` radians per joint
    in the palm's flexion plane, thumb bent by `flex` per joint toward THUMB_FLEX (across the palm)."""
    sign = np.array([-1.0 if mirror else 1.0, 1.0, 1.0])
    p = {n: rot @ c + t for n, c in zip(mr.PALM, mr.canon(mirror))}
    for name, (names, lengths) in mr.CHAINS.items():
        d = np.array([0.0, 1.0, 0.0]) if name == "index" else mr.THUMB_REST * sign
        axis = np.array([1.0, 0, 0]) if name == "index" else np.cross(d, mr.THUMB_FLEX * sign)
        if name == "thumb":
            d = cv2.Rodrigues(axis / np.linalg.norm(axis) * 0.2)[0] @ d  # metacarpal a little past rest
        for parent, joint, length in zip(names, names[1:], lengths):
            if parent != "thumbCMC":
                bend = index_flex if name == "index" and index_flex is not None else flex
                d = cv2.Rodrigues(axis / np.linalg.norm(axis) * bend)[0] @ d
            p[joint] = p[parent] + rot @ d * length
    return p


def as_record(p, noise=0.0, chirality="right"):
    names = [n for n in mr.le.HAND_JOINTS if n in p]
    uv = cv2.projectPoints(np.array([p[n] for n in names]), np.zeros(3), np.zeros(3), K, None)[0][:, 0]
    uv = uv + RNG.normal(0, noise, uv.shape)
    return {"chirality": chirality, "confidence": 0.9,
            "joints": [{"name": n, "x": float(x), "y": float(y), "confidence": 0.8} for n, (x, y) in zip(names, uv)]}


def angle_deg(a, b):
    return math.degrees(cv2.norm(cv2.Rodrigues(a.T @ b)[0]))


# 1. Position, rotation and aperture for both hands, palm seen obliquely from above as on the glasses,
#    from nearly straight to curled fingers (flex 0.15-0.8 rad per joint, the pinch/grasp case). Other
#    fingers are absent: the retarget uses only the palm and the pinch chains. Noiseless, every
#    accepted fit must meet 1 cm / 3 deg / 5 mm; with 0.3 px joint noise, the median over 30 draws must
#    too, the p90 must stay under 1 cm / 8 deg / 8 mm, and no draw may fail grossly. The only allowed rejection is depth
#    ambiguity, which a single view really has (most curled-thumb views here are rejected for it).
#    MENTRA_CLAW.md gives the errors at real noise.
accepted = set()
for mirror, side in ((False, "right"), (True, "left")):
    for depth, yaw, flex in ((0.35, 20, 0.25), (0.5, -30, 0.35), (0.6, 60, 0.15), (0.45, 0, 0.3),
                             (0.6, 60, 0.6), (0.5, -30, 0.6), (0.45, 0, 0.8), (0.4, 30, 0.5)):
        rot = cv2.Rodrigues(np.array([math.radians(-60), math.radians(yaw), 0.0]))[0]
        truth = synthetic_hand(rot, np.array([-0.1 if mirror else 0.1, 0.15, depth]), mirror, flex)
        tpos, taxes, tap = mr.gripper(truth, rot)
        for noise, draws in ((0.0, 1), (0.3, 30)):
            errors = []
            for _ in range(draws):
                fit = mr.lift(as_record(truth, noise), K, mirror=mirror)
                if fit["valid"]:
                    pos, axes, ap = mr.gripper(fit["joints"], fit["rot"])
                    errors.append([np.linalg.norm(pos - tpos), angle_deg(axes, taxes), abs(ap - tap)])
                else:
                    assert fit["reason"] in AMBIGUOUS, (side, depth, flex, noise, fit)
            e = np.array(errors).reshape(-1, 3)
            if noise == 0 and len(e):
                accepted.add((side, depth, flex))
                assert e[0, 0] < 0.01 and e[0, 1] < 3 and e[0, 2] < 0.005, (side, depth, flex, e)
            if noise and len(e) >= 10:
                p50, p90 = np.percentile(e, [50, 90], axis=0)
                assert p50[0] < 0.01 and p50[1] < 3 and p50[2] < 0.005, (side, depth, flex, p50)
                assert p90[0] < 0.01 and p90[1] < 8 and p90[2] < 0.008, (side, depth, flex, p90)
                assert e[:, 1].max() < 20 and e[:, 2].max() < 0.02, (side, depth, flex, e.max(axis=0))
assert len(accepted) >= 4 and {a[0] for a in accepted} == {"right", "left"}, accepted

# 2. Rejections: too far, low confidence, a finger no plausible chain explains.
rot = cv2.Rodrigues(np.array([-1.0, 0.2, 0.0]))[0]
far = synthetic_hand(rot, np.array([0, 0.1, 2.0]), False, 0.2)
assert mr.lift(as_record(far), K)["reason"] == "depth_out_of_range"
low = as_record(far)
low["confidence"] = 0.1
assert mr.lift(low, K)["reason"] == "low_hand_confidence"
# An index bent back 50 deg at every joint (impossible) must not come out as a valid finger.
bent_back = synthetic_hand(cv2.Rodrigues(np.array([math.radians(-60), 0.0, 0.0]))[0], np.array([0.1, 0.15, 0.45]), False,
                           0.3, index_flex=-0.87)
assert mr.lift(as_record(bent_back), K)["reason"] in ("index_implausible", "index_depth_ambiguous")

# 3. Frame conversions: axes, and quat_ros / quat_world equal the rotated matrices (not just a round trip).
assert np.allclose(mr.CAM_TO_ROS @ [0, 0, 1], [1, 0, 0]) and np.allclose(mr.CAM_TO_ROS @ [1, 0, 0], [0, -1, 0])
assert np.allclose(mr.CAM_TO_ROS @ [0, 1, 0], [0, 0, -1]) and np.isclose(np.linalg.det(mr.CAM_TO_ROS), 1)


def same_rot(q, r):
    return np.allclose(q, mr.le.quat_xyzw(r), atol=1e-4) or np.allclose(-q, mr.le.quat_xyzw(r), atol=1e-4)  # rows keep 5 decimals


axes = cv2.Rodrigues(np.array([0.3, -0.2, 0.9]))[0]
assert same_rot(mr.le.qmul(mr.Q_CAM_TO_ROS, mr.le.quat_xyzw(axes)), mr.CAM_TO_ROS @ axes)

# 4. Smoothing: never across a gap or a jump; grasp hysteresis counts onsets only inside a segment.
rows = [{"t": t, "hand": "right", "track": 0, "valid": True, "pos_cam": np.array([x, 0, 0.4]),
         "quat_cam": np.array([0, 0, 0, 1.0]), "aperture_m": 0.05}
        for t, x in ((0.0, 0.0), (0.125, 0.1), (1.0, 0.2), (1.125, 0.5))]
mr.smooth(rows, 0.12, 0.4)
# Centred, zero lag: the first two rows are pulled toward each other symmetrically (an EMA would leave row 0).
assert 0 < rows[0]["pos_cam"][0] < 0.05 and np.isclose(rows[0]["pos_cam"][0] + rows[1]["pos_cam"][0], 0.1)
assert rows[0]["segment"] == rows[1]["segment"]
assert np.isclose(rows[2]["pos_cam"][0], 0.2) and rows[2]["segment"] != rows[1]["segment"]  # 0.875 s gap
assert np.isclose(rows[3]["pos_cam"][0], 0.5) and rows[3]["segment"] != rows[2]["segment"]  # 0.3 m jump
rows = [{"valid": True, "segment": s, "gripper_open_0_1": g}
        for s, g in ((0, 0.8), (0, 0.5), (0, 0.2), (0, 0.4), (0, 0.5), (1, 0.1), (1, 0.6))]
assert mr.grasp(rows, 0.3, 0.45) == (1, 1)
assert [r["grasp"] for r in rows] == [False, False, True, True, False, True, False]

# 5. End to end on a tiny fake run: sides come from where each forearm enters the image, not from
#    Vision's label (here wrong, missing or "unknown"); a rotated ARKit c2w gives world targets; a run
#    without JPEGs still gets its clock from the hand records.
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp) / "run"
    (root / "frames").mkdir(parents=True)
    cv2.imwrite(str(root / "frames" / "V1.jpg"), np.zeros((720, 1280, 3), np.uint8))
    (root / "frames.jsonl").write_text("".join(json.dumps({"frameId": f, "file": "frames/V1.jpg", "timestamp": s}) + "\n"
                                               for f, s in ((1, "2026-11-04T21:00:00Z"), (25, "2026-11-04T21:00:01Z"))))
    # Two views that section 1 found unambiguous.
    rot_r, rot_l = (cv2.Rodrigues(np.array([math.radians(-60), math.radians(y), 0.0]))[0] for y in (20, -30))
    truth_r = synthetic_hand(rot_r, np.array([0.1, 0.15, 0.35]), False, 0.25)
    truth_l = synthetic_hand(rot_l, np.array([-0.1, 0.15, 0.5]), True, 0.35)
    labels = [("left", None), ("right", "unknown"), ("left", "left")]  # Vision's labels for (right hand, left hand)
    (root / "hand_arm_poses.jsonl").write_text("".join(json.dumps(
        {"frameId": f, "timestamp": "2026-11-04T21:00:00Z", "frameWidth": 1280, "frameHeight": 720,
         "hands": [as_record(truth_r, 0, a), as_record(truth_l, 0, b)]}) + "\n" for f, (a, b) in zip((1, 4, 7), labels)))
    c2w = np.eye(4)
    c2w[:3, :3] = cv2.Rodrigues(np.array([0.0, 0.7, 0.0]))[0]  # ARKit camera axes (+Y up, -Z forward)
    c2w[:3, 3] = [1, 2, 3]
    (root / "poses.json").write_text(json.dumps({"world": "test", "frames": [{"frame_id": 1, "c2w": c2w.tolist()}]}))
    meta = mr.process(root, Path(temp) / "out", root / "poses.json", hfov_deg=90.0)
    rows = [json.loads(line) for line in (Path(temp) / "out" / "claw_actions.jsonl").read_text().splitlines()]
    assert meta["synthetic"] is False and meta["provenance"]["manifest"] is False  # no manifest: not claimed synthetic
    assert [r["hand"] for r in rows] == ["right", "left"] * 3, [r["hand"] for r in rows]
    valid = [r for r in rows if r["valid"]]
    assert len(valid) == 6, rows
    for r in valid:
        truth, rot = (truth_r, rot_r) if r["hand"] == "right" else (truth_l, rot_l)
        assert np.linalg.norm(np.array(r["pos_cam"]) - mr.gripper(truth, rot)[0]) < 0.01, r
        m = c2w[:3, :3] @ np.diag([1.0, -1, -1])  # OpenCV camera -> ARKit world
        assert np.allclose(r["pos_world"], m @ r["pos_cam"] + c2w[:3, 3], atol=1e-4)
        q_cam = np.array(r["quat_cam"])
        axes =np.array([[1 - 2 * (q_cam[1] ** 2 + q_cam[2] ** 2), 2 * (q_cam[0] * q_cam[1] - q_cam[2] * q_cam[3]),
                          2 * (q_cam[0] * q_cam[2] + q_cam[1] * q_cam[3])],
                         [2 * (q_cam[0] * q_cam[1] + q_cam[2] * q_cam[3]), 1 - 2 * (q_cam[0] ** 2 + q_cam[2] ** 2),
                          2 * (q_cam[1] * q_cam[2] - q_cam[0] * q_cam[3])],
                         [2 * (q_cam[0] * q_cam[2] - q_cam[1] * q_cam[3]), 2 * (q_cam[1] * q_cam[2] + q_cam[0] * q_cam[3]),
                          1 - 2 * (q_cam[0] ** 2 + q_cam[1] ** 2)]])
        assert same_rot(np.array(r["quat_ros"]), mr.CAM_TO_ROS @ axes) and same_rot(np.array(r["quat_world"]), m @ axes)
        assert np.allclose(r["pos_ros"], mr.CAM_TO_ROS @ r["pos_cam"], atol=1e-4)
    assert len(meta["summary"]["overlays"]) >= 1 and (Path(temp) / "out" / meta["summary"]["overlays"][0]["file"]).is_file()

    (root / "frames.jsonl").unlink()
    for jpg in (root / "frames").glob("*.jpg"):
        jpg.unlink()
    meta = mr.process(root, Path(temp) / "out2")
    assert meta["summary"]["hand_samples"] == 6 and meta["summary"]["overlays"] == []

# 6. SfM head poses (load_sfm, head_at): only fitted views carry a camera, mapped through fitted_views and
#    checked by md5; held-out views have none; slerp/lerp on the frameId clock; a DA3 fallback gives no poses.
def yaw(deg, x):
    m = np.eye(4)
    m[:3, :3] = cv2.Rodrigues(np.array([0.0, math.radians(deg), 0.0]))[0] @ np.diag([1.0, -1, -1])  # upright OpenCV camera
    m[:3, 3] = [x, 0, 0]
    return m


with tempfile.TemporaryDirectory() as temp:
    root, job = Path(temp) / "run", Path(temp) / "job"
    (root / "frames").mkdir(parents=True)
    (job / "inputs").mkdir(parents=True)
    fids = [1, 31, 61, 200]
    for n, f in enumerate(fids):
        cv2.imwrite(str(root / "frames" / f"V{f}.jpg"), np.full((8, 8, 3), n * 40, np.uint8))
        (job / "inputs" / f"in-{n}.jpg").write_bytes((root / "frames" / f"V{f}.jpg").read_bytes())
    c2w = {1: yaw(0, 0.0), 61: yaw(40, 1.0), 200: yaw(80, 2.0)}  # view 1 (frameId 31) held out
    request = {"image_urls": [f"gs://x/inputs/in-{n}.jpg" for n in range(4)],
               "capture_report": {"frames": [{"frame_id": f, "file": f"V{f}.jpg"} for f in fids]}}
    recon = {"job_id": "j", "pose_source": "sfm", "up_source": "floor_plane", "fitted_views": [3, 0, 2],
             "extrinsic": [np.linalg.inv(c2w[f])[:3].tolist() for f in (200, 1, 61)], "evaluation": {"holdout_views": [1]}}
    (job / "request.json").write_text(json.dumps(request))
    (job / "reconstruction.json").write_text(json.dumps(recon))
    ids, c2ws, meta = mr.load_sfm(job / "reconstruction.json", root)
    assert ids == [1, 61, 200] and meta["holdout_frame_ids"] == [31] and meta["frame_mapping"].startswith("md5 of 4")
    assert all(np.allclose(m, c2w[f]) for f, m in zip(ids, c2ws))
    h = mr.head_at(ids, c2ws, 31)  # half way from frameId 1 to 61: 20 deg yaw, x 0.5
    assert h["interpolated"] and h["near"] == 30 and h["far"] and h["between"] == (1, 61)
    assert np.allclose(h["c2w"], yaw(20, 0.5), atol=1e-9)
    assert not mr.head_at(ids, c2ws, 61)["interpolated"] and mr.head_at(ids, c2ws, 61)["near"] == 0
    assert mr.head_at(ids, c2ws, 0) is None and mr.head_at(ids, c2ws, 201) is None
    assert mr.head_at(ids, c2ws, 130) is None  # 61 -> 200 is over HEAD_MAX_SPAN_FRAMES apart
    assert meta["interpolation_check"] is None  # 61 has neighbours 1 and 200, too far apart to interpolate
    (job / "inputs" / "in-2.jpg").write_bytes(b"not the capture frame")
    try:
        mr.load_sfm(job / "reconstruction.json", root)
        raise AssertionError("md5 mismatch not caught")
    except SystemExit as e:
        assert "is not" in str(e)
    (job / "inputs" / "in-2.jpg").write_bytes((root / "frames" / "V61.jpg").read_bytes())
    # Jobs since 2026-11-09 also publish the held-out views' SfM cameras: frameId 31 is then measured, not interpolated.
    c2w[31] = yaw(25, 0.4)
    recon |= {"holdout_extrinsic": [np.linalg.inv(c2w[31])[:3].tolist()], "holdout_extrinsic_views": [1]}
    (job / "reconstruction.json").write_text(json.dumps(recon))
    ids, c2ws, meta = mr.load_sfm(job / "reconstruction.json", root)
    assert ids == [1, 31, 61, 200] and meta["posed_holdout_frame_ids"] == [31] and meta["holdout_frame_ids"] == [31]
    assert all(np.allclose(m, c2w[f]) for f, m in zip(ids, c2ws))
    assert not mr.head_at(ids, c2ws, 31)["interpolated"] and np.allclose(mr.head_at(ids, c2ws, 31)["c2w"], c2w[31])
    recon["holdout_extrinsic_views"] = [3]  # a view that is also fitted: refused
    (job / "reconstruction.json").write_text(json.dumps(recon))
    try:
        mr.load_sfm(job / "reconstruction.json", root)
        raise AssertionError("held-out camera on a fitted view not caught")
    except SystemExit as e:
        assert "held-out cameras" in str(e)
    del recon["holdout_extrinsic"], recon["holdout_extrinsic_views"]
    recon["pose_source"] = "da3"
    (job / "reconstruction.json").write_text(json.dumps(recon))
    ids, c2ws, meta = mr.load_sfm(job / "reconstruction.json", root)
    assert ids == [] and "fell back" in meta["no_poses"]

# 7. undistort: a point pushed through the solved lens's distortion comes back on the pinhole image.
k, dist = mr.lens_k(), np.array(mr.LENS["dist"])
p3 = np.array([[0.85, 0.45, 1.0], [-0.6, -0.25, 1.0], [0.0, 0.0, 1.0]])
raw = cv2.projectPoints(p3, np.zeros(3), np.zeros(3), k, dist)[0][:, 0]
pin = (k @ p3.T).T[:, :2]
rec = {"hands": [{"joints": [{"name": "wrist", "x": float(x), "y": float(y)} for x, y in raw]}],
       "arms": [{"elbow": {"x": float(raw[0, 0]), "y": float(raw[0, 1]), "confidence": 0.5}}]}
mr.undistort([rec])
got = np.array([[j["x"], j["y"]] for j in rec["hands"][0]["joints"]])
assert np.abs(raw - pin).max() > 20 and np.abs(got - pin).max() < 0.05, np.abs(got - pin).max()
assert abs(rec["arms"][0]["elbow"]["x"] - pin[0, 0]) < 0.05

print("ok")
