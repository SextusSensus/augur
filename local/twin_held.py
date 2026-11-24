"""Worker twin + its twin_objects job -> the dishes its T2 holds and when, for the dashboard's third-person view.
DISPLAY ONLY and SYNTHETIC (generated meshes, estimated poses): never training data, never ground truth.

    python local/twin_held.py <worker_twin.json> [--objects <twin_objects job dir>] (--out <dir> | --in-place)
        [--times "<object name>=<grasp t>:<release t>" ...]

Adds "held_objects" (augur.twin-held.v1) to the twin and writes each object's mesh as held/<slug>.glb beside the twin it
writes: --out <dir> writes <dir>/worker_twin.json (a copy with the block), --in-place rewrites the input. --objects
defaults to the newest twin_objects job of the same capture. --times overrides an object's automatic grasp and release
(twin t, seconds; recorded as chosen). Run it after twin_playback.py: it fits to the hand poses the viewer shows
(playback.t2 when the twin has it, else samples[].<side>.t2.bodies; provenance.pose_track says which). The last stdout
line is a one-line JSON summary. CPU only (numpy, scipy, trimesh, MuJoCo for the hand's meshes). Self-check:
local/test_twin_held.py.

Frames and units. Poses are [x, y, z, qx, qy, qz, qw] in the twin's robot frame, the dashboard's arm group: Augur axes
(+X forward, +Y up, +Z right), robot metres (the T2 at its own size, before robot.scale; worker_twin.T2Arms puts its
shoulder joints above the worker frame's origin and its feet on the floor, y 0). in_hand is the object's pose in its
hand link, samples[].<side>.t2.bodies[hand_link] (the Wuji hand's base, wrist_roll_link): object = link x in_hand.
Times are the twin's t (s). GLBs are metric, in the object's own frame: +Y up as the object engine generated it (glTF),
origin at its bounding-box centre; the viewer scales them by 1 / units_scale (= robot.scale) so they show at their true
size in the scaled arm group. props[].size_m is in robot metres like the poses (x robot.scale on screen).

Per object (provenance.objects[] says which numbers came from where):
1. Hand: the side whose 2D fingertips touch the object's detector boxes (its YOLO track, voted class only;
   twin_objects.touch: thumb and a finger on the box, grasp-like) most inside its segment +- SEGMENT_PAD_S; the
   manifest's annotated hand only when the touches tie. (On capture 898c7a9b the annotation says "right hand"; the
   video and the touches show the left.)
2. Grasp: the twin hand's slowest moment (palm speed of its own answers, samples[].<side>.t2, smoothed over SPEED_SAMPLES) in GRASP_WIN around the first
   grasp-like touch before the segment's middle (else the first fingertip within NEAR of a box), pulled toward it by
   TOUCH_PULL; the release likewise around the last one after the middle (RELEASE_WIN). Without such a contact within
   SEGMENT_PAD_S of the segment's boundary (the detector lost the object), twin_train.find_instances' rule: the
   slowest moment with the thumb-index grip at most its median, in the segment's first / second half. Unseen and
   filled-in hand samples are penalised (UNSEEN, UNTRACKED).
3. In hand: the object's pose in the hand link, fitted over the hold (FIT_FRAMES samples, Powell, YAW_STARTS starts):
   no hand or forearm point inside it (its convex hull as a k-DOP, beyond TOL_M), the thumb and the index or middle
   finger within GAP_M of it at the grasp, upright at the grasp (cups: +Y as generated; pans: their flat axis), its
   grip point (centre; a pan's handle end) near the middle of the thumb, index and middle tips and the palm. An
   object held by a handle (mug, pan) takes a power grip instead: its handle across the palm, POWER_PALMAR_M palmar
   and POWER_DISTAL_M distal of the index-to-little knuckles, fingers 2-5 left to twin_playback to close on it.
4. Rests: rest_before = link at the grasp x in_hand, rest_after = link at the release x in_hand: it never jumps.
5. Props: per pick and place a box (counter, sink or rack, from the annotated action), its top at the object's lowest
   point at rest, the object FRONT_M in from the box's edge nearest the robot; sizes assumed (PROP_SIZE_M).
Checks (provenance.objects[].checks): at every sample of the hold, the deepest hand or forearm vertex inside the object
and object vertex inside a hand link (convex hulls: exact depth), display metres; the gap of the thumb and fingers at
the grasp; the worker's thumb-index distance and the detector box nearest the grasp and the release; the object's step
at both and its largest step between samples while held. provenance.props_hit: how often a shown forearm or hand passes
through a prop over the whole run (props are always drawn).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

import numpy as np
from scipy.optimize import minimize
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "spatial" / "service")]
import twin_objects as to  # noqa: E402  load_tracks, vote, hands, touch, slug, PRIORS

SCHEMA = "augur.twin-held.v1"
SIDES = ("left", "right")
HAND_LINK, PALM_LINK = "wrist_roll_link", "finger3_link1"
REACH_FROM = "elbow_yaw_link"  # links from here on (forearm, wrist, hand) must stay out of the object
SEGMENT_PAD_S, MIN_GRASP, MIN_SEEN = to.SEGMENT_PAD_S, to.MIN_GRASP, 0.3  # twin_objects / twin_train's own
NEAR = 0.5  # touch prox: a fingertip within half a hand length of the box (a pan held by its handle never touches its box)
GRASP_WIN, RELEASE_WIN = (-0.8, 0.15), (-0.3, 1.0)  # s around the first / last touch (detections lag the hand)
TOUCH_PULL, UNSEEN, UNTRACKED, SPEED_SAMPLES = 0.5, 1e3, 10.0, 5  # cost: m/s per s off the touch; penalties in m/s
SHOW_PAD_S = 1.5
# The fit (robot metres). ponytail: weights tuned on capture 898c7a9b's four objects, not a grasp planner.
FIT_FRAMES, YAW_STARTS, FIT_POINTS, FIT_EVALS, KDOP = 12, 6, 60, 1500, 98
REFINE_ROUNDS, REFINE_FRAMES = 3, 4  # samples deeper than PEN_OK_M / 2 join the fit, re-solved from its answer
TOL_M, GAP_M = 0.001, 0.002
W_PEN, W_CONTACT, W_UP, W_REG = 1e6, 1e4, 2.0, 10.0  # 3 mm inside costs 18, a 1 cm gap 1, lying on its side 2
# (3e4 tried 2026-11-20: the pan and green cup went 7-8 mm inside the hand, the white cup kept its 2.5 cm gaps)
PEN_OK_M = 0.005  # display metres: a check passes at this or less
# Held by a handle (mug, pan): a power grip. The grip point goes POWER_PALMAR_M palmar and POWER_DISTAL_M distal of the
# index-to-little knuckle line (robot metres), the handle across the palm (W_AXIS x (1 - |cos|) to the knuckle line);
# fingers 2-5 (links 2-4) are left out of the fit and its check: twin_playback closes them on the mesh.
POWER_PALMAR_M, POWER_DISTAL_M, W_AXIS = 0.02, 0.02, 20.0
WRAP = [f"finger{f}_link{k}" for f in range(2, 6) for k in (2, 3, 4)]
# Props: (depth along +X, thickness, width along +Z) display metres; assumed. FRONT_M: object to the box's near edge.
# Small on purpose: the viewer shows every prop all the time, and the twin has no room (its frame turns with the worker),
# so a big slab where one dish was picked is where the arm reaches through at another time (checks.props_hit_share).
PROP_SIZE_M = {"counter": (0.35, 0.03, 0.35), "sink": (0.3, 0.015, 0.3), "rack": (0.3, 0.015, 0.3)}
FRONT_M = 0.08
PROP_CHECK_EVERY = 3  # samples between the props-hit checks


def pose4(p7) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3] = Rotation.from_quat(np.asarray(p7[3:], float)).as_matrix()
    m[:3, 3] = p7[:3]
    return m


def pose7(m) -> list:
    q = Rotation.from_matrix(m[:3, :3]).as_quat()
    q = q if q[3] >= 0 else -q
    return [round(float(x), 5) for x in m[:3, 3]] + [round(float(x), 6) for x in q]


def pose_track(twin: dict, side: str, playback: bool = True) -> tuple[list, str]:
    """(per sample the side's link poses (n_links x 7) or None, which track): what the viewer shows. playback.t2 when the
    twin has it for every sample (twin_playback.py), else samples[].<side>.t2.bodies, where an unseen sample keeps the
    last pose (the viewer's nodes do; it hides the arm meanwhile). playback=False: the twin's own answers."""
    n = len(twin["samples"])
    pb = ((twin.get("playback") or {}).get("t2") or {}).get(side) or {}
    if playback and len((twin.get("playback") or {}).get("t") or []) == n and isinstance(pb.get("bodies"), list) and len(pb["bodies"]) == n and all(b for b in pb["bodies"]):
        return pb["bodies"], "playback.t2"
    out, last = [], None
    for s in twin["samples"]:
        a = (s.get(side) or {}).get("t2")
        last = a["bodies"] if a and a.get("bodies") else last
        out.append(last)
    return out, "samples[].<side>.t2.bodies"


def hand_meshes(names: list[str]) -> dict:
    """Per side: per link index (into `names`, from REACH_FROM on) its visual meshes' vertices (robot metres, the body's
    frame, one array per geom), and per finger its tip in its link4 (worker_twin.T2Arms._palm: what the retarget used)."""
    import mujoco
    import robot_sim as rs
    import worker_twin as wt

    m = mujoco.MjModel.from_xml_path(str(rs.ROBOTS_DIR / wt.HAND_MJCF))
    tool = SimpleNamespace(mj=mujoco, hand=m, hand_d=mujoco.MjData(m))
    out = {}
    for side in SIDES:
        geoms = {}
        for k in range(names.index(REACH_FROM), len(names)):
            b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"{side}_{names[k]}")
            parts = []
            for g in range(m.ngeom):  # the visual meshes, as worker_twin.T2Arms.write_glb draws them
                if m.geom_bodyid[g] != b or m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or m.geom_contype[g] or m.geom_conaffinity[g]:
                    continue
                d, rot = m.geom_dataid[g], np.zeros(9)
                mujoco.mju_quat2Mat(rot, m.geom_quat[g])
                parts.append(m.mesh_vert[m.mesh_vertadr[d]:m.mesh_vertadr[d] + m.mesh_vertnum[d]] @ rot.reshape(3, 3).T + m.geom_pos[g])
            geoms[k] = parts
        palm = wt.T2Arms._palm(tool, side)
        out[side] = {"geoms": geoms, "tips": {f: (names.index(f"finger{f}_link4"), palm["fingers"][f]["tip"]) for f in range(1, 6)}}
    return out


def load_object(folder: Path, obj: dict) -> SimpleNamespace:
    """A twin_objects asset's visual.obj + albedo.png in its GLB frame (+Y up as generated: the inverse of
    assets.GLB_TO_BODY), metres, centred on its bounding box and scaled so its oriented box's longest side is the
    manifest's dims_m (the decimated mesh is within ~1 % of the hull it was measured on)."""
    import trimesh
    from PIL import Image

    m = trimesh.load(folder / obj["files"]["visual.obj"], force="mesh", process=False)
    v = np.asarray(m.vertices, float)[:, [0, 2, 1]] * [1.0, 1.0, -1.0]  # MuJoCo body (+Z up) -> glTF (+Y up)
    v -= (v.min(0) + v.max(0)) / 2
    box = trimesh.Trimesh(v, m.faces, process=False).bounding_box_oriented
    ext = np.asarray(box.primitive.extents, float)
    v *= obj["asset"]["dims_m"][0] / ext.max()
    axes = box.primitive.transform[:3, :3]  # columns: the oriented box's axes
    uv = getattr(m.visual, "uv", None)
    albedo = folder / obj["files"].get("albedo.png", "albedo.png")
    return SimpleNamespace(v=v, f=np.asarray(m.faces), uv=None if uv is None else np.asarray(uv, float),
                           image=Image.open(albedo).convert("RGB") if uv is not None and albedo.is_file() else None,
                           obb_axes=axes, obb_ext=ext * obj["asset"]["dims_m"][0] / ext.max())


# --primitive: clean stand-ins in place of the generated meshes (glTF frame, metres; ponytail: sizes are typical
# products, assumed, chosen for the 898c7a9b demo: (width, height) of the body; a pan's width is its diameter).
PRIMITIVE_M = {"mug": (0.08, 0.085), "cup": (0.07, 0.10), "tall cup": (0.07, 0.13), "pan": (0.25, 0.04)}
PAN_HANDLE_M = (0.18, 0.02, 0.012)  # length, width, thickness
CUP_GRIP_M = (0.05, 0.09)  # a cup stand-in is as wide as the worker's median thumb-index distance while holding, within these
COLOURS = {"red": (200, 30, 35), "white": (232, 234, 238), "green": (40, 170, 70), "teal": (40, 160, 160),
           "blue": (40, 80, 200), "stainless": (190, 192, 196), "glass": (200, 220, 225)}


def primitive_object(obj: dict, folder: Path, grip_m: float | None = None, aperture_m: float | None = None
                     ) -> tuple[SimpleNamespace, np.ndarray, bool, np.ndarray, str]:
    """(stand-in mesh, up, either way up, grip point, how): a mug (cylinder and a ring handle), cup (cylinder) or pan
    (disc and a straight handle, gripped near the handle's end), +Y up, centred on its bounding box, one colour (a colour
    word of its name, else the generated albedo's median)."""
    import trimesh

    name = obj["name"].lower()
    kind = "pan" if "pan" in name else "mug" if "mug" in name else "tall cup" if "tall" in name else "cup"
    w, h = PRIMITIVE_M[kind]
    if kind in ("cup", "tall cup") and grip_m is not None and math.isfinite(grip_m):
        w = float(np.clip(grip_m, *CUP_GRIP_M))  # measured: the worker's grip (a mug is held by its handle: not sized so)
    if kind in ("cup", "tall cup") and aperture_m is not None:
        w = float(np.clip(min(w, aperture_m), *CUP_GRIP_M))  # and no wider than the robot hand closes (it is drawn in it)
    body = trimesh.creation.cylinder(radius=w / 2, height=h, sections=48)
    body.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))  # axis Z -> Y
    parts, grip, handle_axis = [body], np.zeros(3), None
    if kind == "mug":
        ring = trimesh.creation.torus(major_radius=0.022, minor_radius=0.006)  # in the XY plane: upright beside the body
        ring.apply_translation([w / 2, 0.0, 0.0])
        parts.append(ring)
        grip, handle_axis = np.array([w / 2 + 0.022, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])  # the ring's outer bar, vertical
    elif kind == "pan":
        length, width, thick = PAN_HANDLE_M
        handle = trimesh.creation.box((length, thick, width))
        handle.apply_translation([w / 2 + length / 2 - 0.01, h / 2 - thick, 0.0])
        parts.append(handle)
        grip = np.array([w / 2 + length - 0.05, h / 2 - thick, 0.0])  # the hand on the handle's last 10 cm
        handle_axis = np.array([1.0, 0.0, 0.0])
    m = trimesh.util.concatenate(parts)
    v = np.asarray(m.vertices, float)
    centre = (v.min(0) + v.max(0)) / 2
    colour = next((c for word, c in COLOURS.items() if word in name), None)
    if colour is None and (folder / obj.get("files", {}).get("albedo.png", "-")).is_file():
        from PIL import Image

        px = np.asarray(Image.open(folder / obj["files"]["albedo.png"]).convert("RGB")).reshape(-1, 3)
        colour = tuple(int(x) for x in np.median(px[px.sum(1) > 60], axis=0))
    ob = SimpleNamespace(v=v - centre, f=np.asarray(m.faces), uv=None, image=None, colour=colour or (170, 170, 175),
                         obb_ext=np.ptp(v, axis=0), kind=kind, handle_axis=handle_axis)
    how = {"pan": "primitive stand-in: lying flat, its handle's end in a power grip across the palm",
           "mug": "primitive stand-in: held by its handle, in a power grip across the palm"}.get(kind, "primitive stand-in: upright, held at its body's centre")
    return ob, np.array([0.0, 1.0, 0.0]), False, grip - centre, how


def write_glb(path: Path, ob: SimpleNamespace) -> None:
    import trimesh

    if ob.image is not None:
        mat = trimesh.visual.material.PBRMaterial(baseColorTexture=ob.image, metallicFactor=0.0, roughnessFactor=0.8, doubleSided=True)
        visual = trimesh.visual.TextureVisuals(uv=ob.uv, material=mat)
    else:
        rgb = getattr(ob, "colour", None) or (170, 170, 175)
        visual = trimesh.visual.ColorVisuals(vertex_colors=np.tile([*rgb, 255], (len(ob.v), 1)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(trimesh.Trimesh(ob.v, ob.f, visual=visual, process=False).export(file_type="glb"))


def up_and_grip(ob: SimpleNamespace, obj: dict) -> tuple[np.ndarray | None, bool, np.ndarray, str]:
    """(the object's up axis in its frame or None, either way up, the grip point, how): cups and other cylinders stand
    on +Y as generated; a box-like object (a pan) lies on its thinnest axis and is held at its thinner end along its
    longest axis (the handle); spheres have no up."""
    shape = to.PRIORS.get(obj.get("prior_key") or "", (0, 0, 0, "cylinder"))[3]
    if shape == "sphere":
        return None, False, np.zeros(3), "sphere: no up, held at its centre"
    if shape != "box":
        return np.array([0.0, 1.0, 0.0]), False, np.zeros(3), "upright on +Y as generated, held at its centre"
    a, flat = ob.obb_axes[:, np.argmax(ob.obb_ext)], ob.obb_axes[:, np.argmin(ob.obb_ext)]
    ob.handle_axis = a  # held at its handle: across the palm
    s = ob.v @ a
    lo, hi = np.percentile(s, [10, 90])
    width = lambda sel: np.ptp(ob.v[sel] - np.outer(ob.v[sel] @ a, a), axis=0).max()  # noqa: E731
    sign = 1.0 if width(s >= hi) <= width(s <= lo) else -1.0
    end = ob.v[s * sign >= np.percentile(s * sign, 85)].mean(axis=0)
    return flat, True, end, "lying on its thinnest axis, held at the thinner end of its longest axis (the handle)"


def kdop(points: np.ndarray, n: int = KDOP) -> tuple[np.ndarray, np.ndarray]:
    """(directions (n, 3), support heights (n,)) of a k-DOP around `points`: max over directions of d . x - h is <= 0
    inside, and minus it is the depth inside (a convex hull's own planes would be exact; this is the fast stand-in)."""
    i = np.arange(n) + 0.5
    phi, z = np.pi * (1 + 5 ** 0.5) * i, 1 - 2 * i / n
    d = np.c_[np.sqrt(1 - z * z) * np.cos(phi), np.sqrt(1 - z * z) * np.sin(phi), z]
    return d, (points @ d.T).max(axis=0)


def hull_planes(points: np.ndarray) -> np.ndarray:
    """(k, 4) unique facet planes [n, c] of the convex hull: n . x + c <= 0 inside, n unit."""
    return np.unique(np.round(ConvexHull(points).equations, 7), axis=0)


def depth_in(planes: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Depth (>= 0) of each point inside the convex hull with these planes (exact: its distance to the nearest facet)."""
    return np.maximum(-(q @ planes[:, :3].T + planes[:, 3]).max(axis=-1), 0.0)


# --- when ----------------------------------------------------------------------------------------------------------
def touches(obs: list[dict], by_frame: dict, side: str, t0: float, t1: float) -> list[dict]:
    """`side`'s touch of each box of a detector track between t0 and t1 (twin t): the track's voted class only."""
    if not obs:
        return []
    cls, _ = to.vote(obs)
    out = []
    for o in obs:
        s = by_frame.get(o["frame_id"])
        if s is None or o["cls"] != cls or not t0 <= s["t"] <= t1:
            continue
        h = next((h for h in to.hands(s) if h["side"] == side), None)
        if h:
            r = to.touch(o["box"], h)
            out.append({"t": s["t"], "grasp": r["grasp"], "prox": r["prox"], "box": [round(x) for x in o["box"]], "cls": o["cls"],
                        "conf": round(o["conf"], 2), "frame_id": o["frame_id"]})
    return out


def hand_series(twin: dict, side: str, track: list, names: list[str]) -> SimpleNamespace:
    """Per sample of `side`: t, seen (a T2 answer), tracked (observed, not interpolated or predicted), the palm point's
    speed (robot m/s along `track`, smoothed) and the worker's thumb-index tip distance (worker metres; NaN without)."""
    samples = twin["samples"]
    t = np.array([s["t"] for s in samples], float)
    seen = np.array([bool((s.get(side) or {}).get("t2")) for s in samples])
    tracked = np.array([(s.get(side) or {}).get("source", "tracked") in ("tracked", "phone") for s in samples]) & seen
    palm = np.array([b[names.index(PALM_LINK)][:3] if b else [np.nan] * 3 for b in track], float)
    step = np.linalg.norm(np.diff(palm, axis=0), axis=1) / np.maximum(np.diff(t), 1e-3)
    raw = np.pad(np.nan_to_num(np.r_[step[:1], step], nan=10.0), SPEED_SAMPLES // 2, mode="edge")
    speed = np.convolve(raw, np.ones(SPEED_SAMPLES) / SPEED_SAMPLES, mode="valid")
    grip = np.full(len(t), np.nan)
    for i, s in enumerate(samples):
        j = (s.get(side) or {}).get("joints") or []
        if len(j) > 8 and j[4] and j[8]:
            grip[i] = float(np.linalg.norm(np.subtract(j[4], j[8])))
    return SimpleNamespace(t=t, seen=seen, tracked=tracked, speed=speed, grip=grip)


def pick_times(h: SimpleNamespace, seg: tuple[float, float], contact: list[dict]) -> tuple[int, int, dict]:
    """(grasp sample, release sample, how): near the first contact before the segment's middle and the last after it
    (a grasp-like touch, else a fingertip within NEAR of the box: a pan held by its handle never touches its box), else
    twin_train.find_instances' rule."""
    a, b = seg
    mid = (a + b) / 2
    base = h.speed + UNSEEN * ~h.seen + UNTRACKED * ~h.tracked

    def best(lo, hi, cost):
        m = (h.t >= lo) & (h.t <= hi)
        return int(np.flatnonzero(m)[np.argmin(cost[m])]) if m.any() else None

    how = {}
    for key, win in (("grasp", GRASP_WIN), ("release", RELEASE_WIN)):
        side_of = (lambda c: c["t"] < mid) if key == "grasp" else (lambda c: c["t"] > mid)
        kinds = (("grasp-like touch", [c for c in contact if c["grasp"] and side_of(c)]),
                 ("fingertip near the box", [c for c in contact if c["prox"] >= NEAR and side_of(c)]))
        what, found = next(((w, f) for w, f in kinds if f), (None, None))
        at = None if not found else min(c["t"] for c in found) if key == "grasp" else max(c["t"] for c in found)
        # a contact further than the segment's own tolerance inside its boundary: the detector lost the object there
        # (898c7a9b's pan: its track moved onto the rack once the pan was in it, 3 s before the release)
        if at is not None and abs(at - (a if key == "grasp" else b)) <= SEGMENT_PAD_S:
            how[key] = {"rule": f"slowest near the {'first' if key == 'grasp' else 'last'} {what} at {at:.2f} s",
                        "i": best(at + win[0], at + win[1], base + TOUCH_PULL * np.abs(h.t - at))}
        else:  # twin_train.find_instances: slowest with the grip at most its median, first / second half of the segment
            lo, hi = (a + 0.15 * (b - a), mid) if key == "grasp" else (mid, a + 0.95 * (b - a))
            m = (h.t >= lo) & (h.t <= hi)
            med = np.nanmedian(h.grip[m]) if np.isfinite(h.grip[m]).any() else np.inf
            how[key] = {"rule": "twin_train.find_instances: slowest with the thumb-index grip at most its median, "
                                f"{'first' if key == 'grasp' else 'second'} half of the segment ("
                                + ("no contact with the detector boxes" if at is None else
                                   f"the {'first' if key == 'grasp' else 'last'} contact, at {at:.2f} s, is over {SEGMENT_PAD_S} s inside the segment")
                                + ")",
                        "i": best(lo, hi, base + 100.0 * (np.nan_to_num(h.grip, nan=np.inf) > med))}
    return how["grasp"].pop("i"), how["release"].pop("i"), how


# --- where in the hand ---------------------------------------------------------------------------------------------
def hand_points(track: list, hm: dict, i: int, hand: int, stride: dict | None) -> tuple[np.ndarray, dict]:
    """The forearm and hand's mesh vertices at sample i in the hand link's frame (every `stride[k]`-th of link k's; all
    when None), and per link k the slice of the result it fills."""
    poses = track[i]
    inv = np.linalg.inv(pose4(poses[hand]))
    pts, where, n = [], {}, 0
    for k, parts in hm["geoms"].items():
        rel = inv @ pose4(poses[k])
        v = np.vstack(parts)
        v = v[::stride[k]] if stride else v
        pts.append(v @ rel[:3, :3].T + rel[:3, 3])
        where[k] = slice(n, n + len(v))
        n += len(v)
    return np.vstack(pts), where


def tips_at(track: list, hm: dict, i: int, hand: int) -> dict:
    inv = np.linalg.inv(pose4(track[i][hand]))
    return {f: (inv @ pose4(track[i][k]) @ np.r_[tip, 1.0])[:3] for f, (k, tip) in hm["tips"].items()}


def power_grip(track: list, hm: dict, hand: int, i: int, names) -> tuple[np.ndarray, np.ndarray]:
    """(centre, across) of a power grip at sample i in the hand link's frame: POWER_PALMAR_M palmar (the thumb's side of
    the palm) and POWER_DISTAL_M distal of the mean of the index to little knuckles (link1), and the knuckle line."""
    inv = np.linalg.inv(pose4(track[i][hand]))
    k = [(inv @ np.r_[track[i][names.index(f"finger{f}_link1")][:3], 1.0])[:3] for f in range(2, 6)]
    mcp, across = np.mean(k, axis=0), k[0] - k[3]
    across /= np.linalg.norm(across)
    distal = mcp - (mcp @ across) * across  # from the wrist link's origin
    distal /= np.linalg.norm(distal)
    palmar = np.cross(across, distal)
    if (tips_at(track, hm, i, hand)[1] - mcp) @ palmar < 0:
        palmar = -palmar
    return mcp + POWER_PALMAR_M * palmar + POWER_DISTAL_M * distal, across


def fit_in_hand(track: list, hm: dict, hand: int, frames: list[int], v_obj: np.ndarray, up, either_way: bool, grip_pt, names,
                start=None, handle=None) -> dict:
    """The object's pose in the hand link (4x4, robot metres) over the hold `frames` (frames[0]: the grasp): Powell from
    YAW_STARTS turns about the vertical (or from `start`, a previous answer's (x, r0)), the least of W_PEN x (mean and
    worst per-frame depth of hand points inside the object, beyond TOL_M)^2 + W_CONTACT x (thumb and index-or-middle
    gaps beyond GAP_M at the grasp)^2 + W_UP x tilt + W_REG x (grip point off the grasp centre)^2. handle (the
    object's handle axis, its frame): a power grip instead: the grasp centre is power_grip's, + W_AXIS x (1 - |cos|) of
    the handle to the knuckle line, no contact term, and fingers 2-5 (WRAP links) out of the depth term."""
    stride = {k: max(1, len(np.vstack(p)) // FIT_POINTS) for k, p in hm["geoms"].items()}
    P, where = zip(*(hand_points(track, hm, i, hand, stride) for i in frames))
    P, where = np.stack(P), where[0]
    group = lambda f: np.r_[tuple(np.arange(where[names.index(f"finger{f}_link{k}")].start, where[names.index(f"finger{f}_link{k}")].stop)  # noqa: E731
                                  for k in (2, 3, 4))]
    thumb, fingers = group(1), np.r_[group(2), group(3)]
    tips = tips_at(track, hm, frames[0], hand)
    palm_at = (np.linalg.inv(pose4(track[frames[0]][hand])) @ np.r_[track[frames[0]][names.index(PALM_LINK)][:3], 1.0])[:3]
    c0 = np.mean([tips[1], tips[2], tips[3], palm_at], axis=0)
    across = None
    if handle is not None:
        c0, across = power_grip(track, hm, hand, frames[0], names)
    hand_rot = pose4(track[frames[0]][hand])[:3, :3]
    dirs, h = kdop(v_obj)
    radius = np.linalg.norm(v_obj - grip_pt, axis=1).max()  # the object hangs off its grip point
    keep = (np.linalg.norm(P - c0, axis=2) < radius + 0.05).any(axis=0)  # points the object can reach
    keep[thumb] = keep[fingers] = True
    if handle is not None:
        keep[np.r_[tuple(np.arange(where[names.index(n)].start, where[names.index(n)].stop) for n in WRAP)]] = False
        fingers = thumb  # no finger contact term (index of a kept point; its gap term is zeroed below)
    idx = np.flatnonzero(keep)
    P = P[:, idx]
    thumb, fingers = np.searchsorted(idx, thumb), np.searchsorted(idx, fingers)

    def unpack(x, r0):
        rot = r0 @ Rotation.from_rotvec(x[:3]).as_matrix()
        return rot, x[3:] - rot @ grip_pt

    def cost(x, r0):
        rot, p = unpack(x, r0)
        s = ((P - p) @ rot @ dirs.T - h).max(axis=-1)
        d = np.maximum(-s - TOL_M, 0.0).max(axis=1)
        gap = 0.0 if handle is not None else np.maximum(s[0, thumb].min() - GAP_M, 0.0) ** 2 + np.maximum(s[0, fingers].min() - GAP_M, 0.0) ** 2
        tilt = 0.0 if up is None else 1.0 - (abs if either_way else float)((hand_rot @ rot @ up)[1])
        axis = 0.0 if handle is None else W_AXIS * (1.0 - abs(float(across @ rot @ handle)))
        return W_PEN * (np.mean(d * d) + d.max() ** 2) + W_CONTACT * gap + W_UP * tilt + W_REG * np.sum((x[3:] - c0) ** 2) + axis

    align = np.eye(3) if up is None else Rotation.align_vectors([[0.0, 1.0, 0.0]], [up])[0].as_matrix()
    best = None
    starts = [start] if start else [(np.r_[0.0, 0.0, 0.0, c0], hand_rot.T @ Rotation.from_euler("y", yaw).as_matrix() @ align)
                                    for yaw in np.arange(YAW_STARTS) * 2 * math.pi / YAW_STARTS]
    for x0, r0 in starts:
        res = minimize(cost, x0, args=(r0,), method="Powell", options={"maxfev": FIT_EVALS, "xtol": 1e-4, "ftol": 1e-7})
        if best is None or res.fun < best[0]:
            best = (float(res.fun), res.x, r0)
    rot, p = unpack(best[1], best[2])
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = rot, p
    return {"in_hand": m, "cost": round(best[0], 4), "grasp_centre": c0, "starts": len(starts), "start": (best[1], best[2])}


def check_hold(track: list, hm: dict, hand: int, idx: list[int], in_hand, v_obj: np.ndarray, names, scale: float, skip=()) -> dict:
    """in_hand: one 4x4, or one per sample of idx (a cup's track). At every sample of the hold: the deepest forearm or hand vertex inside the object's hull and object hull vertex
    inside a hand link's (per geom) hull; display metres (x scale). skip: link names left out (a power grip's WRAP)."""
    planes = hull_planes(v_obj)
    corners = v_obj[ConvexHull(v_obj).vertices]
    dirs, h = kdop(v_obj)  # contains the hull: only points inside it get the exact test
    skip_k = {names.index(n) for n in skip}
    geoms = {k: [(hull_planes(g), g.mean(axis=0), np.linalg.norm(g - g.mean(axis=0), axis=1).max()) for g in parts]
             for k, parts in hm["geoms"].items() if k not in skip_k}
    worst, at = [], []
    for n, i in enumerate(idx):
        ih = in_hand[n] if isinstance(in_hand, list) else in_hand
        pts, where = hand_points(track, hm, i, hand, None)
        q = (pts - ih[:3, 3]) @ ih[:3, :3]
        near = (q @ dirs.T - h).max(axis=1) < 0
        for k in skip_k:
            near[where[k]] = False
        d_fwd = depth_in(planes, q[near]) if near.any() else np.zeros(1)
        k_fwd = next((k for k, sl in where.items() if np.flatnonzero(near)[np.argmax(d_fwd)] in range(sl.start, sl.stop)), None) if near.any() else None
        obj_w = pose4(track[i][hand]) @ ih  # the object in the robot frame
        cw = corners @ obj_w[:3, :3].T + obj_w[:3, 3]
        d_rev, k_rev = 0.0, None
        for k, parts in geoms.items():
            b = pose4(track[i][k])
            local = (cw - b[:3, 3]) @ b[:3, :3]
            for pl, c, r in parts:
                close = np.linalg.norm(local - c, axis=1) < r
                if close.any():
                    d = float(depth_in(pl, local[close]).max())
                    if d > d_rev:
                        d_rev, k_rev = d, k
        d = max(float(d_fwd.max()), d_rev)
        worst.append(d)
        at.append(names[k_fwd if d_fwd.max() >= d_rev else k_rev] if d > 0 else None)
    w = np.array(worst) * scale
    j = int(np.argmax(w))
    return {"samples": len(idx), "max_m": round(float(w.max()), 4), "p95_m": round(float(np.percentile(w, 95)), 4),
            "over_ok_share": round(float((w > PEN_OK_M).mean()), 3), "worst_sample": idx[j], "worst_link": at[j],
            "pass": bool(w.max() <= PEN_OK_M), "_deepest": [idx[i] for i in np.argsort(-w)[:REFINE_FRAMES] if w[i] > PEN_OK_M / 2]}


# Cups follow the hand sample by sample (a rigid in_hand leaves a cup floating or tipped where the twin's palm turns
# away from the worker's): CUP_UP_BLEND of the way from the grip's own axis to straight up, Gaussian CUP_SMOOTH_SAMPLES,
# moved the least that clears the hand (within CUP_CLEAR_M, searched up to CUP_SEARCH_M), its step in the hand's frame
# capped at CUP_STEP_M a sample (all display metres): it rides the hand, also through the arm's own jumps. held_block
# keeps only its grasp pose, rigid in the hand (the fingers close on that pose once).
CUP_UP_BLEND, CUP_SMOOTH_SAMPLES, CUP_STEP_M, CUP_CLEAR_M, CUP_SEARCH_M = 0.7, 2.0, 0.01, 0.001, 0.12


def cup_track(track: list, hm: dict, hand: int, ig: int, ir: int, v_obj: np.ndarray, names, scale: float) -> list:
    """Per sample ig..ir the cup's pose in the robot frame (4x4): centred between the thumb tip and the middle of the
    index and middle tips (FK on the shown bodies), +Y its axis (CUP_UP_BLEND of the way from the line across the
    knuckles, little -> index base, turned upward, to straight up), +X from the thumb toward the fingers; smoothed in
    time; where the hand is inside it (k-DOP), moved the least distance that clears it along one of six directions
    (away from or toward the palm, across, up, down), bisected; the positions blended a little; the step in the hand's frame capped."""
    from scipy.ndimage import gaussian_filter1d

    idx = range(ig, ir + 1)
    index_base, little_base = names.index("finger2_link1"), names.index("finger5_link1")
    cen, ax, xd = [], [], []
    for i in idx:
        tips = {f: (pose4(track[i][k]) @ np.r_[tip, 1.0])[:3] for f, (k, tip) in hm["tips"].items()}
        fingers = (tips[2] + tips[3]) / 2
        across = np.subtract(track[i][index_base][:3], track[i][little_base][:3])
        across = across / max(np.linalg.norm(across), 1e-9) * (1.0 if across[1] >= 0 else -1.0)
        cen.append((tips[1] + fingers) / 2)
        ax.append(CUP_UP_BLEND * np.array([0.0, 1.0, 0.0]) + (1 - CUP_UP_BLEND) * across)
        xd.append(fingers - tips[1])
    smooth = lambda x: gaussian_filter1d(np.array(x, float), CUP_SMOOTH_SAMPLES, axis=0, mode="nearest")  # noqa: E731
    cen, ax, xd = smooth(cen), smooth(ax), smooth(xd)
    dirs, h = kdop(v_obj)
    radius, tol = float(np.linalg.norm(v_obj, axis=1).max()), CUP_CLEAR_M / scale
    rots, pos = [], []
    for n, i in enumerate(idx):
        y = ax[n] / np.linalg.norm(ax[n])
        x = xd[n] - (xd[n] @ y) * y
        if np.linalg.norm(x) < 1e-6:
            x = np.cross(y, [0.0, 0.0, 1.0])
        x = x / np.linalg.norm(x)
        rot = np.column_stack([x, y, np.cross(x, y)])
        pts, _ = hand_points(track, hm, i, hand, None)
        hp = pose4(track[i][hand])
        pts = pts @ hp[:3, :3].T + hp[:3, 3]
        pts = pts[np.linalg.norm(pts - cen[n], axis=1) < radius + CUP_SEARCH_M / scale]
        deep = lambda c: float(np.maximum(-((pts - c) @ rot @ dirs.T - h).max(axis=1), 0).max(initial=0.0))  # noqa: E731
        best = cen[n]
        if deep(best) > tol:  # the least move that clears the hand, by bisection along a few directions
            palm = np.asarray(track[i][names.index("finger3_link1")][:3]) - cen[n]
            cands = []
            for d in (-palm, palm, x, -x, [0.0, 1.0, 0.0], [0.0, -1.0, 0.0]):
                d = np.asarray(d, float) / max(np.linalg.norm(d), 1e-9)
                lo, hi = 0.0, CUP_SEARCH_M / scale
                if deep(cen[n] + hi * d) > tol:
                    continue
                for _ in range(10):
                    lo, hi = (lo, (lo + hi) / 2) if deep(cen[n] + (lo + hi) / 2 * d) <= tol else ((lo + hi) / 2, hi)
                cands.append((hi, cen[n] + hi * d))
            best = min(cands, key=lambda c: c[0])[1] if cands else best
        rots.append(rot)
        pos.append(best)
    pos = gaussian_filter1d(np.array(pos), 1.0, axis=0, mode="nearest")  # the moves are per sample: blend them a little
    out, lim, last = [], CUP_STEP_M / scale, None
    for i, rot, p in zip(idx, rots, pos):  # the step capped in the hand's frame: it rides the hand, shifts in the grip slowly
        hp = pose4(track[i][hand])
        q = hp[:3, :3].T @ (p - hp[:3, 3])
        if last is not None:
            d = q - last
            q = last + d * min(1.0, lim / max(np.linalg.norm(d), 1e-12))
        last = q
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = rot, hp[:3, :3] @ q + hp[:3, 3]
        out.append(m)
    return out


# --- the block -----------------------------------------------------------------------------------------------------
def place_kinds(action: str) -> tuple[str, str]:
    """(where it is picked from, where it is placed): counter, sink or rack, from an annotated action such as "pick red
    mug from counter, place upside-down in upper rack" (a drying towel or "beside the sink" is the counter)."""
    text = (action or "").lower()
    pick, _, put = text.partition("place")
    src = pick.partition(" from ")[2] or pick
    where = lambda s, default: ("counter" if any(w in s for w in ("counter", "towel", "beside")) else "sink" if "sink" in s  # noqa: E731
                                else "rack" if "rack" in s else default)
    return where(src, "counter"), where(put, "rack")


def prop_under(kind: str, rest: np.ndarray, v_obj: np.ndarray, scale: float) -> dict:
    """A box of `kind` (PROP_SIZE_M, display metres) under an object at rest (4x4, robot frame): its top at the object's
    lowest point, the object FRONT_M in from its edge nearest the robot (-X); robot metres."""
    w = v_obj @ rest[:3, :3].T + rest[:3, 3]
    depth, thick, width = (x / scale for x in PROP_SIZE_M[kind])
    x = rest[0, 3] + depth / 2 - FRONT_M / scale if kind == "counter" else rest[0, 3]
    return {"kind": kind, "size_m": [round(depth, 4), round(thick, 4), round(width, 4)],
            "pose": [round(float(x), 5), round(float(w[:, 1].min() - thick / 2), 5), round(float(rest[2, 3]), 5), 0.0, 0.0, 0.0, 1.0]}


def props_hit(tracks_by_side: dict, meshes: dict, props: list) -> dict:
    """How often the shown forearms and hands pass through a prop (every PROP_CHECK_EVERY-th sample, every 40th vertex):
    the props are always drawn, the dishes only while shown."""
    boxes = [(np.array(p["pose"][:3]), np.array(p["size_m"]) / 2) for p in props]
    n = len(next(iter(tracks_by_side.values()))[0])
    idx, hit = range(0, n, PROP_CHECK_EVERY), set()
    for side, (track, _) in tracks_by_side.items():
        for i in idx:
            if track[i] is None or i in hit:
                continue
            for k, parts in meshes[side]["geoms"].items():
                b = pose4(track[i][k])
                v = np.vstack(parts)[::40] @ b[:3, :3].T + b[:3, 3]
                if any((np.abs(v - c) < half).all(axis=1).any() for c, half in boxes):
                    hit.add(i)
                    break
    return {"samples_checked": len(idx), "share": round(len(hit) / max(len(idx), 1), 3),
            "note": "share of checked samples where a shown forearm or hand vertex is inside a prop box"}


def glb_url(path: Path) -> str:
    store = Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / "local"
    return "/files/" + quote(path.resolve().relative_to(store.resolve()).as_posix())


def find_objects(twin_path: Path, twin: dict) -> Path | None:
    """The newest twin_objects job (manifest.json) of the twin's capture, beside the twin's job folder."""
    cid = (twin.get("source") or {}).get("capture_id")
    found = []
    for m in (twin_path.resolve().parents[1].parent / "twin-objects").glob("*/manifest.json"):
        try:
            if json.loads(m.read_text()).get("source", {}).get("capture_id") == cid:
                found.append(m)
        except (OSError, ValueError):
            continue
    return max(found, key=lambda m: m.stat().st_mtime).parent if found else None


def held_block(twin: dict, twin_path: Path, objects_dir: Path, held_dir: Path, overrides: dict | None = None,
               primitive: bool = False) -> dict:
    """The held_objects block; writes the GLBs into held_dir."""
    manifest = json.loads((objects_dir / "manifest.json").read_text())
    names = twin["robot"]["bodies"]
    scale = float(twin["robot"]["scale"])
    hand = names.index(HAND_LINK)
    samples = twin["samples"]
    t = np.array([s["t"] for s in samples], float)
    # segment_s are seconds of the run's first video file (twin_train.load_twin's clock); without video, the twin's t
    video_s = np.array([(s.get("photo") or {}).get("t_s", np.nan) if (s.get("photo") or {}).get("video", 0) == 0 else np.nan
                        for s in samples], float)
    clock = (video_s[np.isfinite(video_s)], t[np.isfinite(video_s)]) if np.isfinite(video_s).sum() > 1 else (t, t)
    by_frame = {s["frame_id"]: s for s in samples}
    run_dir = Path((manifest.get("source") or {}).get("run_dir") or "")
    tracks = to.load_tracks(run_dir) if (run_dir / "tracks.jsonl").is_file() else {}
    meshes = hand_meshes(names)
    tracks_by_side = {side: pose_track(twin, side) for side in SIDES}
    # when: the twin's own answers (a display smoothing moves the slow moments); where: the track the viewer shows
    series = {side: hand_series(twin, side, pose_track(twin, side, playback=False)[0], names) for side in SIDES}
    objects, props, notes, skipped = [], [], [], []
    for obj in (o for o in manifest.get("objects", []) if o.get("kind") == "holdable" and o.get("segment_s")):
        name = obj["name"]
        seg = tuple(float(x) for x in np.interp(obj["segment_s"], *clock))
        obs = tracks.get(obj.get("track"), [])
        contact = {side: touches(obs, by_frame, side, seg[0] - SEGMENT_PAD_S, seg[1] + SEGMENT_PAD_S) for side in SIDES}
        n_grasp = {side: sum(c["grasp"] for c in contact[side]) for side in SIDES}
        annotated = next((s for s in SIDES if f"{s} hand" in (obj.get("grasp") or "").lower()), None)
        if n_grasp["left"] != n_grasp["right"]:
            side, side_from = max(n_grasp, key=n_grasp.get), "the side whose fingertips touch the detector boxes most (grasp-like)"
        elif annotated:
            side, side_from = annotated, "the manifest's annotated hand (no touch evidence either way)"
        else:
            m = (t >= seg[0]) & (t <= seg[1])
            side = max(SIDES, key=lambda s: series[s].seen[m].mean())
            side_from = "the side seen more in the segment (no touches, no annotation)"
        h, (track, track_name), hm = series[side], tracks_by_side[side], meshes[side]
        if name in (overrides or {}):
            g_t, r_t = overrides[name]
            ig, ir = int(np.argmin(np.abs(t - g_t))), int(np.argmin(np.abs(t - r_t)))
            how = {"grasp": {"rule": f"chosen (--times {g_t}:{r_t})"}, "release": {"rule": "chosen (--times)"}}
        else:
            ig, ir, how = pick_times(h, seg, contact[side])
        if ig is None or ir is None or ir <= ig or track[ig] is None or track[ir] is None:
            skipped.append({"name": name, "reason": f"no {side} hand pose at a grasp and a later release inside the segment"})
            continue
        if primitive:
            held_grip = h.grip[ig:ir + 1][h.tracked[ig:ir + 1]]
            grip_m = float(np.nanmedian(held_grip)) if np.isfinite(held_grip).any() else None
            aperture_m = None
            if "cup" in name.lower() and "mug" not in name.lower():  # the robot hand's own thumb to index/middle tips
                tips = [tips_at(track, hm, i, hand) for i in range(ig, ir + 1)]
                aperture_m = float(np.median([np.linalg.norm(x[1] - (x[2] + x[3]) / 2) for x in tips])) * scale
            ob, up, either, grip_pt, grip_how = primitive_object(obj, objects_dir, grip_m, aperture_m)
            grip_how += (f"; width {ob.obb_ext[2]:.3f} m" + (f" (worker's median thumb-index while holding {grip_m:.3f} m" if grip_m else " (")
                         + (f"; robot hand's median thumb to index/middle tips {aperture_m:.3f} m)" if aperture_m else ")"))
        else:
            ob = load_object(objects_dir, obj)
            up, either, grip_pt, grip_how = up_and_grip(ob, obj)
        v_obj = ob.v / scale  # robot metres
        hold = list(range(ig, ir + 1))
        poses = None
        if "cup" in name.lower() and "mug" not in name.lower():  # rigid in the hand from its grasp pose (cup_track at the grasp)
            poses = cup_track(track, hm, hand, ig, ir, v_obj, names, scale)
            # Then rigid in the hand from its pose at the grasp (2026-11-23): twin_playback closes the fingers once, on
            # in_hand, so a cup that slid in the grip left the thumb 1-1.5 cm inside it and the index 2-3.5 cm off it
            # (dishes twin 1cda6d04). A held cup turns with the hand, as a gripped one does.
            first = np.linalg.inv(pose4(track[ig][hand])) @ poses[0]
            poses = [pose4(track[i][hand]) @ first for i in hold]
            per = [first] * len(hold)
            pen = check_hold(track, hm, hand, hold, per, v_obj, names, scale)
            pen.pop("_deepest")
            fit, frames, rounds = {"in_hand": per[0], "cost": None, "grasp_centre": per[0][:3, 3], "starts": 0}, [], 0
            in_hand = per[0]
        else:
            frames = sorted(set(np.linspace(ig, ir, FIT_FRAMES).round().astype(int)))
            handle = getattr(ob, "handle_axis", None)
            skip = WRAP if handle is not None else ()
            fit = fit_in_hand(track, hm, hand, frames, v_obj, up, either, grip_pt / scale, names, handle=handle)
            pen = check_hold(track, hm, hand, hold, fit["in_hand"], v_obj, names, scale, skip)
            rounds = 0
            for _ in range(REFINE_ROUNDS):  # the deepest samples join the fit, from its answer; kept only when better
                if not pen["_deepest"]:
                    break
                more = sorted(set(frames) | set(pen["_deepest"]))
                again = fit_in_hand(track, hm, hand, more, v_obj, up, either, grip_pt / scale, names, start=fit["start"], handle=handle)
                pen_again = check_hold(track, hm, hand, hold, again["in_hand"], v_obj, names, scale, skip)
                if pen_again["max_m"] >= pen["max_m"]:
                    break
                fit, pen, frames, rounds = again, pen_again, more, rounds + 1
            pen.pop("_deepest")
            in_hand = fit["in_hand"]
        rest_before, rest_after = (poses[0], poses[-1]) if poses else (pose4(track[ig][hand]) @ in_hand, pose4(track[ir][hand]) @ in_hand)
        # gaps at the grasp: the thumb's and the closest of index and middle's nearest vertex to the object's hull
        pts, where = hand_points(track, hm, ig, hand, None)
        q = (pts - in_hand[:3, 3]) @ in_hand[:3, :3]
        planes = hull_planes(v_obj)
        signed = lambda sl: float((q[sl] @ planes[:, :3].T + planes[:, 3]).max(axis=-1).min())  # noqa: E731  > 0 outside (a lower bound)
        finger = lambda f: min(signed(where[names.index(f"finger{f}_link{k}")]) for k in (2, 3, 4))  # noqa: E731
        # the object's centre at each sample from just before the grasp to just after the release, as the viewer shows it
        centre = lambda i: (rest_before if i < ig else rest_after if i > ir else poses[i - ig] if poses  # noqa: E731
                            else pose4(track[i][hand]) @ in_hand)[:3, 3]
        steps = {i: float(np.linalg.norm(centre(i) - centre(i - 1))) * scale for i in range(max(ig - 1, 1), min(ir + 2, len(t)))}
        near = lambda i0, i1: max((steps[i] for i in range(i0, i1 + 1) if i in steps), default=0.0)  # noqa: E731
        span = lambda i: (int(np.searchsorted(t, t[i] - 0.5)), int(np.searchsorted(t, t[i] + 0.5)))  # noqa: E731

        def evidence(i):
            c = min(contact[side], key=lambda c: abs(c["t"] - t[i]), default=None)
            m = (t >= t[i] - 0.5) & (t <= t[i] + 0.5)
            return {"t": round(float(t[i]), 3), "video_s": None if math.isnan(video_s[i]) else round(float(video_s[i]), 3),
                    "hand_source": (samples[i].get(side) or {}).get("source"),
                    "worker_thumb_index_m": None if math.isnan(h.grip[i]) else round(float(h.grip[i]), 4),
                    "worker_thumb_index_m_window_0_5s": ([round(float(x), 4) for x in np.nanpercentile(h.grip[m], [0, 50, 100])]
                                                         if np.isfinite(h.grip[m]).any() else None),
                    "palm_speed_m_s": round(float(h.speed[i]) * scale, 3),
                    "detector_box_nearest": None if c is None else {**c, "dt_s": round(c["t"] - float(t[i]), 3)}}

        pick_kind, put_kind = place_kinds(obj.get("action"))
        props += [prop_under(pick_kind, rest_before, v_obj, scale), prop_under(put_kind, rest_after, v_obj, scale)]
        out = held_dir / f"{to.slug(name)}.glb"
        write_glb(out, ob)
        show = [max(float(t[0]), min(seg[0] - SHOW_PAD_S, float(t[ig]) - 1.0)), min(float(t[-1]), max(seg[1] + SHOW_PAD_S, float(t[ir]) + 1.0))]
        objects.append({"name": name, "glb": glb_url(out), "side": side, "hand_link": hand, "grasp_s": round(float(t[ig]), 3),
                        "release_s": round(float(t[ir]), 3), "show_s": [round(x, 3) for x in show],
                        "rest_before": pose7(rest_before), "rest_after": pose7(rest_after), "in_hand": pose7(in_hand),
                        **({"track": {"start_index": ig, "poses": [pose7(m) for m in poses]}} if poses else {})})
        notes.append({
            "name": name, "manifest_track": obj.get("track"), "segment_s_video": obj["segment_s"], "segment_s_twin": [round(x, 3) for x in seg],
            "action": obj.get("action"), "annotated_grasp": obj.get("grasp"),
            "side": {"value": side, "from": side_from, "grasp_like_touches": n_grasp, "kind": "estimated (2D detector boxes and hand landmarks)"},
            "grasp": {**how["grasp"], "kind": "chosen" if name in (overrides or {}) else "estimated"},
            "release": {**how["release"], "kind": "chosen" if name in (overrides or {}) else "estimated"},
            "in_hand": {"kind": ("rigid in the hand (objects[].track: from samples[start_index], robot frame, hand link x in_hand): "
                                 "at the grasp centred between the thumb and index/middle tips, axis blended toward up, "
                                 "pushed out of the hand; twin_playback closes the fingers on it" if poses else
                                 "fitted (chosen by optimisation on the twin's hand and the mesh)"), "grip": grip_how,
                        "power_grip": None if poses or getattr(ob, "handle_axis", None) is None else (
                            "handle across the palm (power_grip: knuckle line, palmar and distal offsets, W_AXIS); fingers 2-5 not fitted or checked here: twin_playback closes them on this mesh"),
                        "fit_cost": fit["cost"], "fit_frames": len(frames), "starts": fit["starts"], "refine_rounds": rounds,
                        "grasp_centre": [round(float(x), 4) for x in fit["grasp_centre"]]},
            "mesh": {"glb": out.name, "dims_m_manifest": obj["asset"]["dims_m"], "dims_m_glb": [round(float(x), 4) for x in sorted(ob.obb_ext, reverse=True)],
                     "kind": ("primitive stand-in (shape and size assumed: PRIMITIVE_M; colour from the name or the generated albedo)"
                              if primitive else "synthetic (generated from one picture by the object engine; metric size estimated from the hand)"),
                     "scale_source": obj["asset"].get("scale_source"), "textured": ob.image is not None},
            "props": {"pick": pick_kind, "place": put_kind, "kind": "kind from the annotated action (an AI model's, not checked); height at "
                                                                  "the object's lowest point at rest (from the twin's hand: estimated); size assumed"},
            "checks": {"penetration": pen,
                       "grasp_gaps_m": {"thumb": round(finger(1) * scale, 4), "index_or_middle": round(min(finger(2), finger(3)) * scale, 4),
                                        "note": "nearest vertex of the finger's links 2-4 to the object's convex hull, display metres; < 0 inside"},
                       "at_grasp": evidence(ig), "at_release": evidence(ir),
                       "first_last_touch_s": [contact[side][0]["t"], contact[side][-1]["t"]] if contact[side] else None,
                       "continuity": {"step_at_grasp_m": round(steps.get(ig, 0.0), 4), "step_at_release_m": round(steps.get(ir + 1, 0.0), 4),
                                      "max_step_within_0_5s_of_grasp_m": round(near(*span(ig)), 4),
                                      "max_step_within_0_5s_of_release_m": round(near(*span(ir)), 4),
                                      "max_step_while_held_m": round(max((steps[i] for i in range(ig + 1, ir + 1) if i in steps), default=0.0), 4),
                                      "note": "the object's centre between consecutive samples as the viewer poses it (display metres); "
                                              "steps while held are the arm's own (IK jumps in the twin show the same on the hand)"}}})
    order = np.argsort([o["grasp_s"] for o in objects])
    src = twin.get("source") or {}
    return {
        "schema": SCHEMA, "display_only": True, "synthetic": True,
        "note": (("PRIMITIVE STAND-INS (cylinders, a disc with a handle) in place of the generated meshes. " if primitive else "")
                 + "SYNTHETIC, display only: dish meshes posed in the T2's hand and on assumed counter, sink and rack boxes for "
                 "the third-person view. Not measured; never training data or ground truth. Poses [x, y, z, qx, qy, qz, qw] in the "
                 "arm group's frame (Augur axes +X forward, +Y up, +Z right) in robot metres (before robot.scale); GLBs in metres, "
                 "shown at 1 / units_scale in that group; props size_m in robot metres too. Times: the twin's t."),
        "units_scale": round(scale, 6),
        "provenance": {
            "tool": "local/twin_held.py", "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "twin": {"path": str(twin_path), "schema": twin.get("schema"), "capture_id": src.get("capture_id"), "run": src.get("run"),
                     "device": src.get("device"), "created_at": src.get("created_at")},
            "pose_track": {side: tracks_by_side[side][1] for side in SIDES},
            "objects_job": {"path": str(objects_dir), "schema": manifest.get("schema"), "synthetic": manifest.get("synthetic"),
                            "engine": (manifest.get("engine") or {}).get("models"), "limits": manifest.get("limits")},
            "segments": manifest.get("segments"),
            "detector": {"licence": (manifest.get("detector") or {}).get("licence"), "tracks": str(run_dir / "tracks.jsonl") if tracks else None},
            "hand_model": twin["robot"].get("licence"),
            "frames": {"poses": "the twin's robot frame (robot.frame): Augur +X forward, +Y up, +Z right, robot metres",
                       "in_hand": f"the object in samples[].<side>.t2.bodies[{hand}] ({HAND_LINK}): object = link x in_hand",
                       "glb": "metres, the object's own frame (+Y up as generated, glTF), origin at its bounding-box centre",
                       "props": "size_m and pose in robot metres; boxes axis-aligned in the robot frame"},
            "rules": __doc__.split("Per object", 1)[1].split("Checks", 1)[0].strip(),
            "params": {"segment_pad_s": SEGMENT_PAD_S, "near_prox": NEAR, "grasp_window_s": GRASP_WIN, "release_window_s": RELEASE_WIN,
                       "touch_pull": TOUCH_PULL, "fit_frames": FIT_FRAMES, "yaw_starts": YAW_STARTS, "tol_m": TOL_M, "gap_m": GAP_M,
                       "weights": {"pen": W_PEN, "contact": W_CONTACT, "up": W_UP, "reg": W_REG, "axis": W_AXIS}, "pen_ok_m": PEN_OK_M,
                       "power_grip_m": {"palmar": POWER_PALMAR_M, "distal": POWER_DISTAL_M},
                       "prop_size_m": PROP_SIZE_M, "front_m": FRONT_M, "show_pad_s": SHOW_PAD_S},
            "props_hit": props_hit(tracks_by_side, meshes, props) if props else None,
            "objects": [notes[i] for i in order], "skipped": skipped},
        "objects": [objects[i] for i in order], "props": [props[2 * i + k] for i in order for k in (0, 1)]}


def main(argv=None) -> dict:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("twin", type=Path)
    p.add_argument("--objects", type=Path, help="twin_objects job folder (default: the newest for this capture)")
    p.add_argument("--out", type=Path, help="write <out>/worker_twin.json (a copy with the block) and <out>/held/")
    p.add_argument("--in-place", action="store_true", help="rewrite the twin itself, its GLBs in held/ beside it")
    p.add_argument("--primitive", action="store_true", help="clean stand-in shapes (PRIMITIVE_M) instead of the generated meshes")
    p.add_argument("--times", action="append", default=[], metavar="NAME=G:R", help="an object's grasp and release, twin t (s)")
    a = p.parse_args(argv)
    if a.in_place == bool(a.out):
        p.error("give exactly one of --out and --in-place")
    twin = json.loads(a.twin.read_text())
    objects_dir = a.objects or find_objects(a.twin, twin)
    if objects_dir is None or not (objects_dir / "manifest.json").is_file():
        p.error("no twin_objects job found for this capture: give --objects")
    overrides = {}
    for x in a.times:
        name, _, gr = x.rpartition("=")
        overrides[name] = tuple(float(v) for v in gr.split(":"))
    dest = a.twin if a.in_place else a.out / "worker_twin.json"
    glb_url(dest.parent / "held" / "x.glb")  # the GLBs must be under the server's storage: fail before any fitting
    unknown = set(overrides) - {o.get("name") for o in json.loads((objects_dir / "manifest.json").read_text()).get("objects", [])}
    if unknown:
        p.error(f"--times: no object named {sorted(unknown)}")
    block = held_block(twin, a.twin, objects_dir, dest.parent / "held", overrides, a.primitive)
    twin["held_objects"] = block
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_text(json.dumps(twin, separators=(",", ":"), allow_nan=False))
    os.replace(tmp, dest)
    summary = {"out": str(dest), "objects": [{k: o[k] for k in ("name", "side", "grasp_s", "release_s")} for o in block["objects"]],
               "penetration_max_m": [n["checks"]["penetration"]["max_m"] for n in block["provenance"]["objects"]],
               "skipped": block["provenance"]["skipped"], "pose_track": block["provenance"]["pose_track"]}
    print(json.dumps(summary))
    return summary


if __name__ == "__main__":
    main()
