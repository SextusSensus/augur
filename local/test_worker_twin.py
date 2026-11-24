"""Self-check for worker_twin.py on synthetic runs (never written to real outputs). A head pitched 35 deg down
and rolled 6 deg sees two known 3D hands at known arm poses, and photos of vertical poles with distractor
counter edges along and across, all through the assumed lens (--hfov 90):
- the head's gravity comes back from the photos (pitch and roll within 1.5 deg), a photo drawn with a level
  head among the pitched ones is dropped, and the wrists land within 1.5 cm in the worker frame;
- the joints reproject within 1 px; a hand below the confidence gate is dropped and counted; a 3 s gap with
  no hands stays null;
- with blank photos the head falls back to assumed level, and the same wrists land far off.

    python -I local/test_worker_twin.py
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worker_twin as wt  # noqa: E402

ma, mr = wt.ma, wt.mr
H, PITCH, ROLL = 1.70, 35.0, 6.0
K = mr.fov_k(1280, 720, 90.0)
BODY = ma.body_model(H)
LIFT = np.array([0, 0, ma.SHOULDER_H * H])


def rot(axis, deg):
    return cv2.Rodrigues(np.array(axis, float) * math.radians(deg))[0]


def camera(pitch, roll):
    """(head rotation in the torso frame, eye in the torso frame), built apart from worker_twin's head_pose."""
    head = rot([0, 1, 0], pitch) @ rot([1, 0, 0], roll)  # REP-103: +pitch about y tilts x (forward) down
    return head, head @ BODY["eye_upright"]


def to_cam(p_torso, head, eye):
    return mr.CAM_TO_ROS.T @ head.T @ (np.asarray(p_torso, float) - eye)


def photo(path, pitch, roll, lines=True):
    """Vertical poles (floor to 2.4 m) and counter edges at 0.9 m running forward and across, drawn from the
    given head pose. Positions in worker metres."""
    head, eye = camera(pitch, roll)
    image = np.full((720, 1280), 40, np.uint8)
    segments = [((x, y, 0.0), (x, y, 2.4)) for x in (0.8, 1.3, 2.0) for y in (-1.2, -0.6, 0.0, 0.5, 1.1)]
    segments += [((0.5, y, 0.9), (3.0, y, 0.9)) for y in (-0.8, 0.8)] + [((x, -1.5, 0.9), (x, 1.5, 0.9)) for x in (0.7, 1.5)]
    for a, b in segments if lines else []:
        pts = [to_cam(np.add(a, s * np.subtract(b, a)) - LIFT, head, eye) for s in np.linspace(0, 1, 25)]
        for p, q in zip(pts, pts[1:]):
            if p[2] > 0.05 and q[2] > 0.05:
                u, v = [tuple(int(round(c)) for c in np.clip((K @ x)[:2] / x[2], -1e5, 1e5)) for x in (p, q)]
                ok, u, v = cv2.clipLine((0, 0, 1280, 720), u, v)
                if ok:
                    cv2.line(image, u, v, 255, 2, cv2.LINE_AA)
    cv2.imwrite(str(path), image)


def hands_check():
    """photo_down's hands check: a wrist below the eye keeps the picture's vertical; with every wrist above the
    shoulders the vertical is refused (hands_above_shoulders), as is any other vertical that would put them there."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "p.png"
        photo(path, 35.0, 0.0)
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    v0, why, _ = wt.photo_down(image, K, None, 1)
    assert v0 is not None and why is None, why
    below, above = 0.5 * v0, -0.5 * v0 + 0.3 * np.array([0, 0, 1.0])
    v1, why1, _ = wt.photo_down(image, K, None, 1, [below, above], 0.2)
    assert v1 is not None and float(v1 @ v0) > 0.999, (why1, v1, v0)
    v2, why2, _ = wt.photo_down(image, K, None, 1, [above], 0.2)
    assert v2 is None and why2 == "hands_above_shoulders", (v2, why2)
    blank = np.full_like(image, 40)  # no lines: still too few lines, not the hands
    assert wt.photo_down(blank, K, None, 1, [above], 0.2)[1] == "too_few_lines"
    print("ok hands check", wt.angles(v0))


def twist_check():
    """estimate_leans' trunk turn: a level head sees the left wrist across the body, beyond the arm from the left
    shoulder of a trunk facing the head (0.67 m, the arm 0.56 m); the trunk turns right (twist < 0) until it reaches,
    then back to the head's heading once the hand is gone, and a wrist within reach keeps the twist at 0."""
    up = np.array([0.0, -1.0, 0.0])  # level head, cam frame
    a, eye = wt.head_pose(up, BODY, 0.0)
    far, near = np.array([0.5, -0.2, -0.15]), np.array([0.35, 0.2, -0.2])  # torso frame
    seen = [[{"side": "left", "wrist_cam": a @ (far - eye), "cue": None}]] * 20 + [[]] * 40         + [[{"side": "left", "wrist_cam": a @ (near - eye), "cue": None}]] * 20
    leans, twists, ev = wt.estimate_leans(np.arange(80) * 0.125, [up] * 80, seen, BODY, 45.0, 0.0)
    held, free, kept = np.degrees(twists[2:18]), np.degrees(twists[45:55]), np.degrees(twists[62:78])
    s = wt.turned(BODY["shoulder"], float(twists[10]))["left"]
    lean = float(leans[10])
    a10, eye10 = wt.head_pose(ma.torso_axes(up) @ [math.sin(lean), 0.0, math.cos(lean)], BODY, 0.0)
    reach = float(np.linalg.norm(a10.T @ (a @ (far - eye)) + eye10 - s))
    assert held.max() < -10 and abs(free).max() < 6 and abs(kept).max() < 1 and ev[30]["kind"] == "assumed", (held, free, kept)
    assert reach < float(np.linalg.norm(far - BODY["shoulder"]["left"])) - 0.07 and reach < BODY["upper_arm_m"] + BODY["forearm_m"] + 0.02, reach
    print("ok twist", {"held_deg": held.mean().round(1), "free_max_deg": abs(free).max().round(1), "reach_m": round(reach, 3)})


def hand_points(mirror):
    """21 joints of a slightly flexed canonical hand in its palm frame (x thumb side on a right hand)."""
    sign = np.array([-1.0 if mirror else 1.0, 1, 1])
    p = dict(zip(mr.PALM, mr.canon(mirror)))
    for name, (names, lengths) in wt.FINGERS.items():
        if name == "thumb":
            d, axis, bends = mr.THUMB_REST * sign, np.cross(mr.THUMB_REST, mr.THUMB_FLEX) * sign, [10, 15, 15]
        else:
            d, axis, bends = mr.CANON_PALM[mr.PALM.index(names[0])] * sign, np.array([1.0, 0, 0]) * sign, [20, 30, 20]
        d, pt = d / np.linalg.norm(d), p[names[0]]
        for n, length, b in zip(names[1:], lengths, bends):
            d = rot(axis / np.linalg.norm(axis), b) @ d
            pt = pt + length * d
            p[n] = pt
    return np.array([p[n] for n in mr.le.HAND_JOINTS])


HEAD, EYE = camera(PITCH, ROLL)
# In the cam frame: fingers ahead and down, backs of the hands to the camera (a worker's hands on a counter)
PALM_R = {m: rot([1, 0, 0], 70) @ rot([0, 1, 0], 180) @ rot([0, 0, 1], 15 if m else -15) for m in (False, True)}


def hand_cam(side, wrist_torso):
    return (PALM_R[side == "left"] @ hand_points(side == "left").T).T + to_cam(wrist_torso, HEAD, EYE)


def hand_record(side, wrist_torso, conf=0.9):
    uv = (K @ hand_cam(side, wrist_torso).T).T
    uv = uv[:, :2] / uv[:, 2:]
    return {"chirality": side, "confidence": conf,
            "joints": [{"name": n, "x": float(x), "y": float(y), "confidence": 0.8} for n, (x, y) in zip(mr.le.HAND_JOINTS, uv)]}


TRUTH = {"right": np.array([0.35, -0.15, -0.35]), "left": np.array([0.33, 0.17, -0.33])}  # wrists, torso frame
PHOTOS = list(range(1, 242, 30))  # a photo a second, frames 1..241
LEVEL_PHOTO = 91

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp) / "run"
    (root / "frames").mkdir(parents=True)
    stamp = lambda fid: f"2026-11-04T21:00:0{fid // 30}Z"  # noqa: E731
    for fid in PHOTOS:
        photo(root / "frames" / f"V{fid}.jpg", 0.0 if fid == LEVEL_PHOTO else PITCH, 0.0 if fid == LEVEL_PHOTO else ROLL)
    (root / "frames.jsonl").write_text("".join(json.dumps({"frameId": f, "file": f"frames/V{f}.jpg", "timestamp": stamp(f)}) + "\n" for f in PHOTOS))
    (root / "manifest.json").write_text(json.dumps({"source": "mentra-live", "device": "synthetic-test", "session": "synthetic"}))
    lines = []
    for fid in range(1, 240, 5):  # 30 frames a second, a record every 5 frames, 8 s
        second = fid // 30
        hands = [hand_record(s, TRUTH[s]) for s in ("left", "right")] if second <= 1 or second >= 5 else []
        if fid == 61:  # first record of second 2: one right hand under the confidence gate
            hands = [hand_record("right", TRUTH["right"], conf=0.1)]
        lines.append(json.dumps({"frameId": fid, "timestamp": stamp(fid), "frameWidth": 1280, "frameHeight": 720, "hands": hands, "arms": []}))
    (root / "hand_arm_poses.jsonl").write_text("\n".join(lines) + "\n")

    wt.process(root, Path(temp) / "out", H, hfov_deg=90.0, neck_max_deg=90.0, neck_share=1.0)  # the synthetic head turns at the neck only
    back = json.loads((Path(temp) / "out" / "worker_twin.json").read_text())
    s = back["summary"]
    import trimesh  # the Wuji hands' meshes for the dashboard: one node per link, both sides, small
    glb = Path(temp) / "out" / wt.HAND_GLB
    nodes = set(trimesh.load(glb).graph.nodes_geometry)
    assert glb.stat().st_size < 2e6 and nodes == {f"{sd}_{n}" for sd in ("left", "right") for n in wt.HAND_BODIES}, (glb.stat().st_size, nodes)
    assert back["schema"] == wt.SCHEMA and back["synthetic"] is False and back["lens"]["kind"] == "assumed"
    # Gravity from the photos: every pitched photo kept, the level one dropped by its neighbours.
    by_photo = {g["frame_id"]: g for g in back["head"]["photos"]}
    assert by_photo[LEVEL_PHOTO]["reason"] == "disagrees_with_neighbours", by_photo[LEVEL_PHOTO]
    assert s["head"]["kept"] == len(PHOTOS) - 1, s["head"]
    for fid in PHOTOS:
        if fid != LEVEL_PHOTO:
            g = by_photo[fid]
            assert abs(g["pitch_deg"] - PITCH) < 1.5 and abs(abs(g["roll_deg"]) - ROLL) < 1.5, g
    assert all(x["head"]["kind"] == "estimated" for x in back["samples"]), s["head"]
    placed = [x for x in back["samples"] if x["right"]]
    assert placed and all(x["left"] for x in placed), s
    for x in placed:
        for side in ("left", "right"):
            err = np.linalg.norm(np.array(x[side]["wrist"]) - (TRUTH[side] + LIFT))
            assert err < 0.015, (side, err, x["head"])
            assert x[side]["kind"]["shoulder"] == "assumed" and x[side]["kind"]["wrist"] == "estimated"
    assert s["reprojection_px"]["palm"]["median"] < 1.0 and s["reprojection_px"]["fingers"]["median"] < 1.0, s["reprojection_px"]
    assert s["reach"]["counts"] == {"ok": 2 * len(placed)} and s["reach"]["out_of_reach_share"] == 0, s["reach"]
    # Fingers: each one is either placed near its truth or missing with a reason, never far off.
    truth_w = (HEAD @ mr.CAM_TO_ROS @ hand_cam("right", TRUTH["right"]).T).T + EYE + LIFT
    got = placed[0]["right"]["joints"]
    errs = [np.linalg.norm(np.array(g) - t) for g, t in zip(got, truth_w) if g is not None]
    assert max(errs) < 0.02 and len(errs) >= 15, (len(errs), max(errs), placed[0]["right"]["fingers_missing"])
    # The low-confidence hand is dropped and counted, not guessed.
    assert s["hands_dropped"].get("low_hand_confidence") == 1, s["hands_dropped"]
    assert next(x for x in back["samples"] if x["frame_id"] == 61)["right"] is None
    # The 3 s gap with no hands is not interpolated across.
    gap = [x for x in back["samples"] if 2.2 <= x["t"] < 4.9]
    assert gap and all(x["right"] is None and x["left"] is None for x in gap)
    assert s["longest_gap"]["right"]["s"] > 2.5, s["longest_gap"]
    # Claw: at the midpoint of the thumb and index tips, opened by their distance (0.10 m human -> Augur's claw's full stroke, wt.CLAW_OPEN_M).
    hands = [x[side] for x in placed for side in ("left", "right")]
    for d in hands:  # a claw exactly when both tips were placed
        assert (d["claw"] is not None) == all(d["joints"][mr.J[n]] for n in ("thumbTip", "indexTip")), d["fingers_missing"]
    assert s["claw_share"] == round(sum(1 for d in hands if d["claw"]) / len(hands), 3), s["claw_share"]
    # The claw itself: at the tips' midpoint, +Y thumb -> index, opened 5 cm / 10 cm of Augur's claw stroke.
    turn = rot([0, 0, 1], 30)
    c = wt.claw_of({"thumbTip": np.array([0.0, 0.0, 0.4]), "indexTip": np.array([0.05, 0.0, 0.4])}, np.eye(3), turn,
                   lambda q: turn @ q + [1.0, 2.0, 3.0])
    assert np.allclose(c["p"], turn @ [0.025, 0, 0.4] + [1, 2, 3], atol=1e-4) and abs(c["width_m"] - 0.5 * wt.CLAW_OPEN_M) < 1e-4, c
    assert np.allclose(mr._qmat(np.array(c["q"]))[:, 1], turn @ [1, 0, 0], atol=1e-3), c["q"]  # closing axis
    assert wt.claw_of({"thumbTip": np.zeros(3)}, np.eye(3), turn, lambda q: q) is None
    # Posture: with the neck taking 30 deg, the trunk leans the remaining ~5 deg about the hips. The camera moves with the
    # trunk, so distances from the eye and from the shoulders are kept, the head comes forward, and the shoulders swing
    # about the hips.
    bent = wt.process(root, Path(temp) / "out-bent", H, hfov_deg=90.0, neck_max_deg=30.0, neck_share=1.0, robot=False)
    hip = np.array([0, 0, wt.HIP_H * H])
    neck_len = (ma.SHOULDER_H - wt.HIP_H) * H
    for x, y in zip(back["samples"], bent["samples"]):
        assert abs(y["torso"]["lean_deg"] - (PITCH - 30)) < 1.5 and x["torso"]["lean_deg"] == 0, (x["torso"], y["torso"])
        assert y["head"]["p"][0] > x["head"]["p"][0] + 0.02, (x["head"]["p"], y["head"]["p"])  # the head comes forward
        if x["right"] and y["right"]:
            for a, b in (("wrist", "shoulder"), ("wrist", None)):
                d0 = np.linalg.norm(np.subtract(x["right"][a], x["right"][b] if b else x["head"]["p"]))
                d1 = np.linalg.norm(np.subtract(y["right"][a], y["right"][b] if b else y["head"]["p"]))
                assert abs(d0 - d1) < 2e-3, (a, b, d0, d1)
            assert abs(np.linalg.norm(np.array(y["right"]["shoulder"]) - hip) - math.hypot(neck_len, ma.SHOULDER_W * H / 2)) < 1e-3
    print("ok", json.dumps({"head": s["head"], "wrist_height_m_median": s["wrist_height_m_median"]}))

    # Blank photos: no gravity anywhere, so the head is assumed level, and the same wrists land far off.
    for fid in PHOTOS:
        photo(root / "frames" / f"V{fid}.jpg", PITCH, ROLL, lines=False)
    level = wt.process(root, Path(temp) / "out-level", H, hfov_deg=90.0, neck_max_deg=90.0, neck_share=1.0, robot=False)
    assert level["summary"]["head"]["kept"] == 0 and level["summary"]["head"]["dropped"] == {"too_few_lines": len(PHOTOS)}
    assert all(x["head"]["kind"] == "assumed" for x in level["samples"])
    x = next(x for x in level["samples"] if x["right"])
    assert np.linalg.norm(np.array(x["right"]["wrist"]) - (TRUTH["right"] + LIFT)) > 0.1
    print("ok level fallback")
    hands_check()
    twist_check()

    # Full video: two saved stream segments (frames 1-120 and 121-239) of the pitched scene. Every hand sample gets
    # its own picture and head tilt from the video; the one JPEG past the video (frame 241, blank) gives none.
    (root / "video").mkdir()
    scene = root / "scene.jpg"
    photo(scene, PITCH, ROLL)
    picture = cv2.cvtColor(cv2.imread(str(scene), cv2.IMREAD_GRAYSCALE), cv2.COLOR_GRAY2BGR)
    for name, first, count in (("a.mp4", 1, 120), ("b.mp4", 121, 119)):
        writer = cv2.VideoWriter(str(root / "video" / name), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (1280, 720))
        for _ in range(count):
            writer.write(picture)
        writer.release()
    (root / "video.jsonl").write_text("".join(json.dumps({"file": f"video/{n}", "frameId": f, "frames": c}) + "\n"
                                              for n, f, c in (("a.mp4", 1, 120), ("b.mp4", 121, 119))))
    vid = wt.process(root, Path(temp) / "out-video", H, hfov_deg=90.0, neck_max_deg=90.0, neck_share=1.0, robot=False)
    sv = vid["summary"]
    records = 48
    assert sv["video"] == {"segments": 2, "pictures": 239, "samples_with_their_picture": records}, sv["video"]
    assert sv["head"]["from"] == {"video": records, "jpeg": 1} and sv["head"]["kept"] == records, sv["head"]
    assert all(x["head"]["kind"] == "estimated" for x in vid["samples"])
    x = next(x for x in vid["samples"] if x["frame_id"] == 126)
    assert x["photo"]["video"] == 1 and abs(x["photo"]["t_s"] - 5 / 30) < 0.02 and x["photo"]["dt_s"] == 0, x["photo"]
    for x in (x for x in vid["samples"] if x["right"]):
        assert np.linalg.norm(np.array(x["right"]["wrist"]) - (TRUTH["right"] + LIFT)) < 0.015
    assert vid["source"]["video"][1] == {"file": "video/b.mp4", "frame_id": 121, "frames": 119} and vid["source"]["video_frame_ids"] == ["video.jsonl"]
    print("ok video")

# The Booster T2's own arms (MuJoCo, robot_sim's model) with Booster's Wuji hands. Each palm frame is a proper rotation
# whose Y is where the fingers curl and whose Z points from the wrist to the middle finger's base.
arms = wt.T2Arms(ma.SHOULDER_H * H)
for side in ("left", "right"):
    axes = arms.palm[side]["axes"]
    assert np.allclose(axes.T @ axes, np.eye(3), atol=1e-9) and np.linalg.det(axes) > 0.999, axes
    assert axes[:, 2] @ arms.palm[side]["origin"] > 0.15, arms.palm[side]["origin"]
# Fingers: a pose of the robot's own hand, handed back as a "worker's" hand in its palm frame at the worker's size
# (robot metres x scale, as reach hands it worker metres), is found again: every fingertip within 2 mm, from the open hand.
hand, hd, palm = arms.hand, arms.hand_d, arms.palm["right"]
w = arms.mj.mj_name2id(hand, arms.mj.mjtObj.mjOBJ_BODY, "right_wrist_roll_link")
ranges = np.concatenate([palm["fingers"][f]["range"] for f in range(1, 6)])
truth = ranges[:, 0] + np.tile([0.45, 0.5, 0.4, 0.35], 5) * (ranges[:, 1] - ranges[:, 0])
hd.qpos[:] = hand.qpos0
hd.qpos[np.concatenate([palm["fingers"][f]["qadr"] for f in range(1, 6)])] = truth
arms.mj.mj_kinematics(hand, hd)
in_palm = lambda x: (hd.xmat[w].reshape(3, 3) @ palm["axes"]).T @ (x - hd.xpos[w])  # noqa: E731
worker = {}
for f, chain in wt.HAND_CHAINS.items():
    fg = palm["fingers"][f]
    tip = hd.xpos[fg["links"][2]] + hd.xmat[fg["links"][2]].reshape(3, 3) @ fg["tip"]
    for name, x in zip(chain, (hd.xpos[fg["links"][0]], hd.xpos[fg["links"][1]], hd.xpos[fg["links"][2]], tip)):
        worker[name] = in_palm(x) * arms.scale
q_hand, misses = arms.fingers("right", worker)
assert all(m is not None and m < 0.002 for m in misses.values()), misses
# A fist (every finger flexed to 97 % of the retarget's bounds, wt.finger_range, its DIP coupled to its PIP and no
# spread: a human fist) is found too, on both hands, from the open start.
def human_q(pl, flex, dip_of_pip=wt.FINGER_COUPLE):
    """The 20 finger joints at `flex` of each finger's retarget bounds, abduction 0, DIP = dip_of_pip x PIP."""
    q = []
    for f in range(1, 6):
        lo, hi = wt.finger_range(f, pl["fingers"][f]["range"])
        x = lo + flex * (hi - lo)
        if f > 1:
            x[1], x[3] = 0.0, dip_of_pip * x[2]
        q.append(x)
    return np.concatenate(q)


for side in ("left", "right"):
    pl = arms.palm[side]
    wb = arms.mj.mj_name2id(hand, arms.mj.mjtObj.mjOBJ_BODY, f"{side}_wrist_roll_link")
    hd.qpos[:] = hand.qpos0
    hd.qpos[np.concatenate([pl["fingers"][f]["qadr"] for f in range(1, 6)])] = human_q(pl, 0.97)
    arms.mj.mj_kinematics(hand, hd)
    to_palm = lambda x: (hd.xmat[wb].reshape(3, 3) @ pl["axes"]).T @ (x - hd.xpos[wb]) * arms.scale  # noqa: E731
    fist = {}
    for f, chain in wt.HAND_CHAINS.items():
        fg = pl["fingers"][f]
        tip = hd.xpos[fg["links"][2]] + hd.xmat[fg["links"][2]].reshape(3, 3) @ fg["tip"]
        fist.update(zip(chain, map(to_palm, (hd.xpos[fg["links"][0]], hd.xpos[fg["links"][1]], hd.xpos[fg["links"][2]], tip))))
    _, fist_miss = arms.fingers(side, fist)
    assert all(m < 0.002 for m in fist_miss.values()), (side, fist_miss)
# A claw (the robot's own DIPs on their stops with the PIPs half bent, the spread at its stop) handed over as a worker's
# hand: the retarget keeps every joint within finger_range (DIP off its stop, no spread past FINGER_ABD_MAX) and the
# DIP near FINGER_COUPLE x PIP, and its tips still land within 1.5 cm.
pl = arms.palm["right"]
rg = np.concatenate([pl["fingers"][f]["range"] for f in range(1, 6)])
claw_q = human_q(pl, 0.5)
for f in range(2, 6):
    claw_q[4 * (f - 1) + 3] = rg[4 * (f - 1) + 3, 1]
    claw_q[4 * (f - 1) + 1] = rg[4 * (f - 1) + 1, 1]
hd.qpos[:] = hand.qpos0
hd.qpos[np.concatenate([pl["fingers"][f]["qadr"] for f in range(1, 6)])] = claw_q
arms.mj.mj_kinematics(hand, hd)
claw = {}
for f, chain in wt.HAND_CHAINS.items():
    fg = pl["fingers"][f]
    tip = hd.xpos[fg["links"][2]] + hd.xmat[fg["links"][2]].reshape(3, 3) @ fg["tip"]
    claw.update(zip(chain, (in_palm(x) * arms.scale for x in (hd.xpos[fg["links"][0]], hd.xpos[fg["links"][1]], hd.xpos[fg["links"][2]], tip))))
got, claw_miss = arms.fingers("right", claw)
bounds = np.concatenate([np.array(wt.finger_range(f, pl["fingers"][f]["range"])) for f in range(1, 6)], axis=1)
assert ((got >= bounds[0] - 1e-9) & (got <= bounds[1] + 1e-9)).all(), (got, bounds)
couple = [abs(got[4 * k + 3] - wt.FINGER_COUPLE * got[4 * k + 2]) for k in range(1, 5)]
assert max(couple) < 0.35 and all(m < 0.015 for m in claw_miss.values()), (couple, claw_miss)
print("ok claw", {f: round(m * 1000, 1) for f, m in claw_miss.items()}, "mm; |DIP - 0.7 PIP|", np.round(couple, 2).tolist())
assert arms.fingers("right", {})[1] == {f: None for f in range(1, 6)}
print("ok hand", {f: round(m * 1000, 2) for f, m in misses.items()}, "mm")
# Standing, its shoulder joints sit above the worker frame's origin. Its standing palm point, scaled to the worker, is
# reached exactly, also with the trunk leaned 20 deg (the target turned about the same hip axis); 2 m away is not.
d, site, body = arms.task.d, arms.site["right"], lambda n: arms.mj.mj_name2id(arms.task.m, arms.mj.mjtObj.mjOBJ_BODY, n)
arms.mj.mj_forward(arms.task.m, d)
assert abs(d.xpos[body("left_shoulder_pitch_link")][0] + d.xpos[body("right_shoulder_pitch_link")][0]) < 1e-6
home, frame = d.site_xpos[site] * arms.scale, d.site_xmat[site].reshape(3, 3).copy()
# palm_on_wrist (T2_RETARGET "wrist"): the standing wrist roll joint as the worker's wrist gives the standing palm point
# back, and the palm turns with the axes about that wrist.
wrist = d.xanchor[arms.mj.mj_name2id(arms.task.m, arms.mj.mjtObj.mjOBJ_JOINT, "right_wrist_roll_joint")] * arms.scale
assert np.allclose(arms.palm_on_wrist("right", wrist, frame), home, atol=1e-6)
spin = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
assert np.allclose(arms.palm_on_wrist("right", wrist, spin @ frame), wrist + spin @ (home - wrist), atol=1e-6)
assert 0.1 < np.linalg.norm(home - wrist) < 0.35, np.linalg.norm(home - wrist)  # the Wuji palm: wrist to the knuckle site
print("ok palm_on_wrist", round(float(np.linalg.norm(home - wrist)), 3), "m wrist to palm site")
got = arms.reach("right", 0.0, home, frame)
assert got["reach_error_m"] < 0.005 and got["approach_error_deg"] < 3 and got["closing_error_deg"] < 3, got
assert got["reach_error_m"] <= got["pose_error_m"] + 1e-3 and len(got["bodies"]) == len(wt.T2_BODIES), got
# The hand model's wrist roll link lands where the IK model's does (the same arm, joints copied by name).
ik = arms.task.ik_data
ik.qpos[arms.robot.qadr(arms.joint_names["right"])] = got["q"]
arms.mj.mj_kinematics(arms.task.m, ik)
assert np.allclose(got["bodies"][len(wt.T2_ARM)][:3], arms.rs.to_augur(ik.xpos[body("right_wrist_roll_link")], 0.0), atol=2e-4)
lean = math.radians(20)
turn = np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1, 0], [-math.sin(lean), 0, math.cos(lean)]])
hips = arms.pivot * arms.scale
got = arms.reach("right", lean, hips + turn @ (home - hips), turn @ frame)
assert got["reach_error_m"] < 0.005 and got["approach_error_deg"] < 3, got
far = arms.reach("right", 0.0, home + [2.0, 0, 0], frame)
assert far["reach_error_m"] > 1.0 and far["pose_error_m"] > 1.0, far
# A sample's answer does not depend on the samples before it.
plain = lambda a: {k: v for k, v in a.items() if k != "_axis_errors"}  # noqa: E731  (a function, popped before writing)
first = plain(arms.reach("right", 0.0, home + [0.1, 0.05, -0.1], frame))
arms.reach("right", 0.0, home + [-0.3, 0.2, 0.2], frame)
assert plain(arms.reach("right", 0.0, home + [0.1, 0.05, -0.1], frame)) == first
# The T2's head on its own neck: a 10 deg nod is the neck's; at 40 deg the neck stops at its limit and the rest is
# reported short (the trunk no longer bows to make it up); the trunk leans only as the worker's does. Its neck has no roll.
lean_r, nod = arms.posture(0.0, 10.0, 3.0)
assert lean_r == 0 and abs(nod["q"][1] - math.radians(10)) < 1e-4 and nod["pitch_short_deg"] == 0 and nod["roll_short_deg"] == 3, nod
lean_r, deep = arms.posture(0.0, 40.0, 0.0)
limit = math.degrees(arms.neck_range[1])
assert lean_r == 0 and abs(deep["q"][1] - arms.neck_range[1]) < 1e-4 and abs(deep["pitch_short_deg"] - (40 - limit)) < 0.1, deep
look = ik.xmat[arms.head_bodies[1]].reshape(3, 3)[:, 0]  # the head's forward axis
assert abs(math.degrees(math.asin(-look[2])) - limit) < 2 and len(deep["bodies"]) == 2, (look, deep)
lean_r, over = arms.posture(math.radians(45), 95.0, 0.0)
assert abs(math.degrees(lean_r) - 45) < 1e-6 and abs(over["pitch_short_deg"] - (95 - 45 - limit)) < 0.1, over
# The synthetic run: every placed hand has a T2 arm, posed and summarised; its palms point ahead, so the palm axes are held, and its fingers follow.
assert len(back["samples"][0]["right"]["t2"]["q"]) == 7 if back["samples"][0]["right"] else True
placed_t2 = [x[sd]["t2"] for x in back["samples"] for sd in ("left", "right") if x[sd]]
assert placed_t2 and all(t2 and len(t2["bodies"]) == len(wt.T2_BODIES) for t2 in placed_t2), back["robot"]
st = back["summary"]["t2"]
assert st["all"]["hands"] == len(placed_t2) and st["all"]["approach_error_deg_p50"] < 15, st
# The position pass never ends worse than solve_arm's answer, and the same hands held still give the same arm.
assert all(t2["reach_error_m"] <= max(t2["pose_error_m"] + 1e-4, wt.T2_REACH_OK_M) for t2 in placed_t2)  # smoothing keeps the reach
assert all(t2["self_overlap_m"] <= wt.SELF_OVERLAP_OK_M for t2 in placed_t2), [t2["self_overlap_m"] for t2 in placed_t2]
assert st["joint_step_rad"]["pairs"] > 0 and st["joint_step_rad"]["p50_p90"][1] < 0.05, st["joint_step_rad"]
assert all(x.get("t2_head") for x in back["samples"]) and back["robot"]["hand"]["glb"] == wt.HAND_GLB
assert back["robot"]["gripper"]["glb"] == wt.YS_GLB and back["summary"]["t2_gripper"]["hands"] == len(placed_t2), back["summary"]["t2_gripper"]
assert all(x[sd]["t2_gripper"] and len(x[sd]["t2_gripper"]["bodies"]) == len(wt.T2_ARM + wt.YS_BODIES) for x in back["samples"] for sd in ("left", "right") if x[sd])
assert back["summary"]["t2"]["fingers"]["all"]["tips"] > 0 and all(len(t2["hand_q"]) == 20 for t2 in placed_t2), back["summary"]["t2"]["fingers"]
print("ok t2", json.dumps(st))
