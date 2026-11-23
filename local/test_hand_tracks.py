"""Self-check for hand_tracks.py's placing and smoothing on a synthetic hand (no mediapipe needed, nothing real
written). A known 21-point hand moves away from the camera at a steady speed with noise on its range:
- place() puts the wrist within 2 mm and the palm rotation within 1 deg, whatever size the model's shape has;
- a hand whose label is the other side comes back relabelled, and still at the right place;
- smooth() cuts the range error by at least 30 %, fills a 3-picture gap with interpolated rows that lie between
  their neighbours, and drops a 2-picture track.

    python -I local/test_hand_tracks.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hand_tracks as ht  # noqa: E402

mr = ht.mr
K = mr.fov_k(1280, 720, 90.0)
rng = np.random.default_rng(7)
# A right hand in the canonical palm's frame: its six palm joints, the other fifteen off the palm plane.
shape = np.zeros((21, 3))
shape[ht.PALM] = mr.canon(False)
for j in range(21):
    if j not in ht.PALM:
        shape[j] = [0.02 * (j % 5) - 0.03, 0.10 + 0.01 * (j % 4), 0.01 + 0.004 * (j % 3)]
R = cv2.Rodrigues(np.array([0.3, -0.2, 0.1]))[0]


def hand(t, model_size=0.85, label="right"):
    """A detection of the hand with its wrist at t: 2D joints, and the "world" shape as a model of another size gives it."""
    cam = shape @ R.T + t
    uv = cam[:, :2] / cam[:, 2:] * [K[0, 0], K[1, 1]] + K[:2, 2]
    world = (shape @ R.T) * model_size + [0.01, -0.02, 0.0]
    if label == "left":
        world = world * [1.0, 1.0, -1.0]  # the other reading of the same outline
    return {"confidence": 0.9, "chirality": label, "world": world.tolist(),
            "joints": [{"name": n, "x": float(x), "y": float(y), "confidence": 0.9} for n, (x, y) in zip(mr.le.HAND_JOINTS, uv)]}


t = np.array([0.05, 0.10, 0.50])
fit = ht.place(hand(t), K, mirror=False)
assert fit["valid"] and np.linalg.norm(fit["t"] - t) < 0.002 and mr.rot_deg(fit["rot"], R) < 1.0, fit
assert abs(fit["shape_scale"] - 0.85) < 0.01 and not fit["relabelled"]
other = ht.place(hand(t, label="left"), K, mirror=False)
assert other["valid"] and other["relabelled"] and np.linalg.norm(other["t"] - t) < 0.002, other
print("ok place")

# 40 pictures at 30 a second, wrist range 0.50 -> 0.63 m with 1.5 cm noise; pictures 20-22 missing; a 2-picture stray track.
rows, truth = [], {}
for i in range(40):
    true = t / np.linalg.norm(t) * (0.5 + 0.1 * i / 30)
    truth[i] = true
    if 20 <= i <= 22:
        continue
    noisy = true * (1 + rng.normal(0, 0.015) / np.linalg.norm(true))
    rows.append({"frame_id": i, "t": i / 30, "track": 0, "wrist": noisy, "rot": R, "joints": shape @ R.T + noisy})
raw_error = np.mean([abs(np.linalg.norm(r["wrist"]) - np.linalg.norm(truth[r["frame_id"]])) for r in rows])
rows += [{"frame_id": 60 + i, "t": 2 + i / 30, "track": 1, "wrist": t, "rot": R, "joints": shape @ R.T + t} for i in range(2)]
kept, dropped = ht.smooth(rows, lambda f: f / 30)
assert dropped == {"under_3_pictures_in_a_row": 2}, dropped
assert [r["frame_id"] for r in kept] == list(range(40)), [r["frame_id"] for r in kept]
filled = [r for r in kept if r["kind"] == "interpolated"]
assert [r["frame_id"] for r in filled] == [20, 21, 22] and all(r["between"] == [19, 23] for r in filled)
error = np.mean([abs(np.linalg.norm(r["wrist"]) - np.linalg.norm(truth[r["frame_id"]])) for r in kept if r["kind"] == "tracked"])
assert error < 0.7 * raw_error, (error, raw_error)
ranges = [float(np.linalg.norm(r["wrist"])) for r in kept[19:24]]
assert ranges == sorted(ranges), ranges
assert all(r["joints"].shape == (21, 3) and np.allclose(r["joints"][0], r["wrist"], atol=1e-9) for r in kept)
print(f"ok smooth: range error {raw_error * 1000:.1f} -> {error * 1000:.1f} mm")

# predict: a hand that leaves at 1 m/s and comes back 1.4 s later near where it left is bridged, marked predicted, and
# not swung far past both ends (the tangent cap); past the bridge limit it only coasts, at most COAST_S each side.
def seen_at(fid, t, x):
    w = np.array([x, 0.0, 0.5])
    return {"frame_id": fid, "t": t, "wrist": w, "rot": np.eye(3), "joints": np.tile(w, (21, 1)), "track": 0}


fps = 30
seen = [seen_at(i, i / fps, i / fps) for i in range(4)]  # moving +x at 1 m/s
back = int(1.4 * fps) + 4
seen += [seen_at(back + i, (back + i) / fps, seen[-1]["wrist"][0] - i / fps) for i in range(4)]  # back near there, moving -x
frames = [(i, i / fps) for i in range(back + 4)]
got = ht.predict(seen, frames)
assert got and all(h["kind"] == "predicted" and h["how"] == "bridge" for h in got), got[:2]
overshoot = max(abs(h["wrist"][0] - seen[3]["wrist"][0]) for h in got)
assert overshoot < 0.12, overshoot
far = [seen_at(0, 0.0, 0.0), seen_at(1, 1 / fps, 0.0), seen_at(200, 200 / fps, 0.0)]
coast = ht.predict(far, [(i, i / fps) for i in range(201)])
assert all(h["how"] in ("coast_out", "coast_in") and h["predicted_s"] <= ht.COAST_S + 1e-9 for h in coast), coast[:2]
print(f"ok predict: bridge overshoot {overshoot * 100:.1f} cm, {len(coast)} coasted pictures")

# off_picture: a hand whose 2D wrist is beyond the picture's border, or within OFF_PICTURE_MARGIN_PX of it, or missing,
# is marked; one in the picture is not; palm_out counts its palm landmarks off it the same way.
size = (1280, 720)
uv = np.tile([640.0, 360.0], (21, 1))
assert ht.off_picture(uv, size) == (False, 0)
uv[0] = [1290.0, 700.0]
assert ht.off_picture(uv, size) == (True, 1)
uv[0] = [640.0, 720 - ht.OFF_PICTURE_MARGIN_PX / 2]
assert ht.off_picture(uv, size) == (True, 1)
uv[ht.PALM] = [-5.0, 100.0]
assert ht.off_picture(uv, size) == (True, len(ht.PALM))
uv[0] = np.nan
assert ht.off_picture(uv, size)[0]
print("ok off_picture")

# reappear_drops: the right hand seen again 0.3 s later 2 cm from where the left one was last (and 50 cm from its own
# last) is the left hand given the right side: its stretch is dropped. A left hand re-entering off the picture 60 cm
# from its last, 0.33 s later, loses its leading off-picture hands up to the first one on the picture.
def at(fid, t, x, off=False):
    w = np.array([x, 0.0, 0.5])
    return {"frame_id": fid, "t": t, "wrist": w, "kind": "tracked", "off_picture": off}


hands = {}
for i in range(10):
    hands[(i, "left")] = at(i, i / 30, 0.0)
    hands[(i, "right")] = at(i, i / 30, 0.5)
for i in range(19, 25):  # right again at t 0.63-0.8, on the left's spot
    hands[(i, "right")] = at(i, i / 30, 0.02)
for i in range(19, 25):  # left again at t 0.63, 60 cm away, off the picture for its first 3
    hands[(i, "left")] = at(i, i / 30, -0.6, off=i < 22)
got = sorted(ht.reappear_drops(hands))
assert got == sorted([(i, "right") for i in range(19, 25)] + [(i, "left") for i in range(19, 22)]), got
assert {hands[k]["_why"] for k in got} == {"side_swap_dropped", "reappear_off_picture_dropped"}

# Not a swap: the right hand back 8 cm from the left, the left tracked on the same pictures (two hands on one plate).
hands = {(i, sd): at(i, i / 30, x) for i in range(10) for sd, x in (("left", 0.0), ("right", 0.5))}
hands.update({(i, "left"): at(i, i / 30, 0.0) for i in range(19, 25)})
hands.update({(i, "right"): at(i, i / 30, 0.08) for i in range(19, 25)})
assert ht.reappear_drops(hands) == []
# A swap with the left unseen meanwhile: only its first SWAP_MAX_S is dropped.
hands = {(i, sd): at(i, i / 30, x) for i in range(10) for sd, x in (("left", 0.0), ("right", 0.5))}
hands.update({(i, "right"): at(i, i / 30, 0.02) for i in range(19, 80)})
got = ht.reappear_drops(hands)
assert sorted(got) == [(i, "right") for i in range(19, 80) if (i - 19) / 30 <= ht.SWAP_MAX_S], got
# The left hand back 10 cm on, first labelled right (a swap, dropped), then left: the real left hand stays.
hands = {(i, sd): at(i, i / 30, x) for i in range(10) for sd, x in (("left", 0.0), ("right", 0.5))}
hands.update({(i, "right"): at(i, i / 30, 0.10) for i in range(19, 25)})
hands.update({(i, "left"): at(i, i / 30, 0.10) for i in range(25, 61)})
got = ht.reappear_drops(hands)
assert sorted(got) == [(i, "right") for i in range(19, 25)], got
print("ok reappear_drops")

# A gap filled between two tracked hands, one of them off the picture, is not marked off_picture (a full target).
rows = [{"frame_id": i, "t": i / 30, "track": 0, "wrist": t, "rot": R, "joints": shape @ R.T + t, "off_picture": i >= 4}
        for i in (0, 1, 2, 3, 4, 5, 6) if i != 3]
kept, _ = ht.smooth(rows, lambda f: f / 30)
filled = [r for r in kept if r["kind"] == "interpolated"]
assert [r["frame_id"] for r in filled] == [3] and not filled[0].get("off_picture"), filled
print("ok interpolated not off_picture")
