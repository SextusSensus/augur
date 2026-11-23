"""Objects a worker handles in a Mentra glasses run -> holdable MuJoCo assets. The meshes are SYNTHETIC (generated).

    python local/twin_objects.py <worker_twin.json> <run dir> <out dir> [--top 4] [--segments <task.json>]
        [--status <out>/objects_status.json] [--gpu-slot-held] [--engine primitive]

Writes <out>/manifest.json, <out>/<nn>_<name>/ per object (crop, source.glb, visual.obj + albedo.png, collision, asset.xml,
scene.xml, renders, sheet.png), <out>/objects_sheet.png (every object's crop beside its renders), and prints a one-line
JSON summary last. --status: {"state", "progress", "message", "stage"} rewritten at least every 30 s.

1. Objects the hands handle: the phone's YOLO11m tracks (tracks.jsonl; boxes of state active/new only, a lost track's box
   is a prediction) touched by the twin's tracked 2D hand joints (two fingertips on or near the box; thumb and a finger:
   grasp-like). People and classes without a holdable prior (furniture, appliances) are skipped. Without --segments: the
   task's classes first, then by touch. With --segments (augur.task-segments.v1, an annotated timeline): every segment
   that handles one of its scene.objects names the holdable track touched most inside it, in segment order.
2. Best view: sharp (Laplacian variance), not covered by a hand, not cut by the frame edge, large; the crop is saved.
3. Crop -> mesh: Augur's object engine (worldbuilder/service/object_worker.py, mode image: RMBG-2.0 cut-out, then TRELLIS.2,
   its 512 path on 8-16 GB cards) run directly in its venv with the env the server's "object" kind sets, against a store
   of its own under <out>/engine (localgcs), under the GPU slot: the exclusive flock on AUGUR_GPU_LOCK (else
   LOCAL_STORAGE_ROOT/.gpu.lock) that fits and renders take, waiting while the server runs a GPU job that skips the lock
   (robot_camera.exclusive_jobs). --gpu-slot-held: the caller holds it (the server's twin_objects job). A crop already
   built (same bytes) is reused. --engine primitive: a labelled box/cylinder STAND-IN, no GPU.
4. Asset: metric scale from the hand (the object's box at the depth of the fingertips touching it, median over the
   pictures it is held in; the twin's hand size is a canonical adult palm, not measured), else a class prior; decimated
   visual mesh; convex hull collision (no CoACD or V-HACD installed); mass = class bulk density x hull volume; friction
   prior; asset.xml at the pose it settled in. Only holdable objects are built: static scene parts (STATIC words, the
   segments file's scene.static) are not.
5. Renders: MuJoCo offscreen on Mesa llvmpipe (CPU; libEGL from AUGUR_GL_DIR), four views and the collision model.
6. Sim check: a holdable dropped 1 cm onto a table comes to rest on it and stays put; it fits the T2's Wuji hand when its
   smallest width is below the hand's thumb-index span (sampled on the MJCF).

Frames: boxes and joints_2d in the glasses picture's pixels (origin top left); joints_cam OpenCV optical (+X right, +Y down,
+Z forward), metres. Asset bodies: MuJoCo, metres, +Z up, origin at the collision hull's centre of mass; an engine GLB is
glTF +Y up in the unit cube, turned by assets.GLB_TO_BODY. CPU only itself (numpy, OpenCV, trimesh, open3d, MuJoCo: the
models venv). Self-check: local/test_twin_objects.py.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

# Before robot_camera's import sets its torch build variables. The job wrapper hides the GPU from CPU tools
# (CUDA_VISIBLE_DEVICES="") and caps their threads: the engine child gets neither.
BASE_ENV = {k: v for k, v in os.environ.items() if k not in ("CUDA_VISIBLE_DEVICES", "OMP_NUM_THREADS")}
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "spatial" / "service")]

SCHEMA = "augur.twin-objects.v1"
TIPS = [4, 8, 12, 16, 20]  # thumb, index, middle, ring, little tips in the twin's joint_order
WRIST, MIDDLE_MCP = 0, 9
# Holdable classes and name words (a COCO class, or a word of a --segments object name; the name is tried first).
# (longest side m, bulk density kg per m^3 of the convex hull, sliding friction, stand-in shape). Typical products, not
# measured: an empty ceramic mug ~0.35 kg in a ~0.7 L hull (its hollow and handle count), a 28 cm steel pan ~1.2 kg in
# ~4.6 L. Friction: dry, steel and glass 0.4, plastic and ceramic 0.5. ponytail: add a class when a run needs it.
PRIORS = {
    "mug": (0.12, 500, 0.5, "cylinder"), "tumbler": (0.20, 550, 0.4, "cylinder"), "jar": (0.14, 400, 0.4, "cylinder"),
    "pan": (0.45, 260, 0.4, "box"), "basket": (0.22, 70, 0.5, "box"), "shears": (0.21, 400, 0.4, "box"),
    "cup": (0.12, 250, 0.5, "cylinder"), "wine glass": (0.20, 350, 0.4, "cylinder"), "bottle": (0.25, 500, 0.5, "cylinder"),
    "bowl": (0.16, 250, 0.5, "cylinder"), "vase": (0.25, 300, 0.5, "cylinder"),
    "knife": (0.22, 600, 0.4, "box"), "fork": (0.19, 600, 0.4, "box"), "spoon": (0.18, 400, 0.4, "box"),
    "scissors": (0.20, 400, 0.4, "box"), "cell phone": (0.15, 2000, 0.6, "box"), "remote": (0.18, 450, 0.5, "box"),
    "mouse": (0.11, 400, 0.5, "box"), "book": (0.24, 500, 0.6, "box"), "keyboard": (0.44, 330, 0.5, "box"),
    "toothbrush": (0.19, 300, 0.5, "box"), "banana": (0.19, 900, 0.6, "box"), "apple": (0.08, 850, 0.6, "sphere"),
    "orange": (0.08, 850, 0.6, "sphere"),
}
TASKS = {"dishes": {"classes": ("mug", "cup", "tumbler", "wine glass", "jar", "bowl", "pan", "bottle", "knife", "fork",
                                "spoon", "scissors", "shears", "basket")}}
# Scene parts that are never built, whatever a segments file or a class says (also its scene.static entries).
STATIC = ("rack", "sink", "basin", "counter", "dishwasher", "towel", "table", "shelf", "cabinet", "drawer")
TOUCH_MARGIN = 0.15  # of the hand's wrist-to-middle-knuckle length: fingertips on an object sit at its box edge
# Pictures a track must be touched in to count as handled (~0.8 s at the phone's ~6 detections a second). At 3, run
# 20261113-230535 gave its tumbler segment the red mug re-tracked in the rack (4 touches) and its jar the rack.
MIN_TOUCH = 5
MIN_GRASP = 3  # of those, grasp-like (thumb and a finger on it): at 0 the tumbler segment got a cup track boxing knives
SEGMENT_PAD_S = 1.5  # a segments file's boundaries are good to about this
VIEW_PAD_S = 3.0  # views of a segment's object are looked for this much further out (it rests before the pick)
MAX_BOX_SHARE = 0.4  # boxes covering more of the picture are scenery (a counter called "dining table"), not handled
SCALE_RANGE = (0.4, 2.5)  # a hand-measured size outside this many times the class prior is not believed
VISUAL_FACES = 20000
TEXTURE_PX = 1024
TABLE_HALF = (0.6, 0.4, 0.02)  # the check table, its top at z = 0
QUALITY = "preview"  # object job quality: 250k faces, 2048 texture (the 512 geometry is the same as "high" on this card)
ENGINE_TIMEOUT_S = float(os.environ.get("AUGUR_TWIN_OBJECT_TIMEOUT_S", 5400))  # one object; 7-50 min measured on an RTX 5060
# All objects together: later ones become stand-ins once spent, so a server job ends inside its own limit (4 h).
ENGINE_BUDGET_S = float(os.environ.get("AUGUR_TWIN_OBJECTS_BUDGET_S", 12600))
GPU_WAIT_S = float(os.environ.get("AUGUR_TWIN_GPU_WAIT_S", 7200))  # outside a job: give up waiting for the slot
CHILD: list = []  # the running engine process, stopped by the SIGTERM handler
OBJECT_PYTHON = os.environ.get("AUGUR_PYTHON_OBJECT", "/mnt/object-models/venv/bin/python")
OBJECT_PATH = os.environ.get("AUGUR_PYTHONPATH_OBJECT", "/mnt/object-models/TRELLIS.2")
OBJECT_WORKER = HERE.parent / "worldbuilder" / "service" / "object_worker.py"
# server.py KINDS["object"] env; HF_HUB_OFFLINE: weights come from the cache only, nothing is downloaded.
OBJECT_ENV = {"ATTN_BACKEND": "xformers", "HF_HOME": "/mnt/object-models/huggingface",
              "TRITON_CACHE_DIR": "/mnt/object-models/triton-cache", "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"}
GL_DIR = os.environ.get("AUGUR_GL_DIR", "/mnt/models/hands-venv/gl")  # libEGL for headless MuJoCo (glvnd -> Mesa)
HAND_MJCF = "booster_assets_hands/robots/T2/T2_31dof_WujiHand/T2_31dof_WujiHand.xml"  # worker_twin.HAND_MJCF


class Status:
    """The --status file: {"state", "progress", "message", "stage", "updated_at"}; call with nothing new to refresh it."""

    def __init__(self, path: Path | None):
        self.path, self.now = path, {"state": "running", "progress": 0, "message": "starting", "stage": "start"}

    def __call__(self, **fields):
        self.now.update({k: v for k, v in fields.items() if v is not None})
        if self.path:
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps({**self.now, "updated_at": round(time.time(), 1)}))
            os.replace(tmp, self.path)


def word_in(key: str, text: str) -> bool:
    return re.search(rf"\b{re.escape(key)}s?\b", text.lower()) is not None


def prior_key(name: str | None, cls: str | None, table=PRIORS) -> str | None:
    """The PRIORS key of an object: a word of its name, else its detector class; a name naming several
    ("cutlery: knife, fork, ...") takes the class's key when it is one of them."""
    by_name = [key for key in table if name and word_in(key, name)]
    by_cls = next((key for key in table if cls and word_in(key, cls)), None)
    if len(by_name) > 1 and by_cls in by_name:
        return by_cls
    return by_name[0] if by_name else by_cls


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:40] or "object"


def load_tracks(run: Path) -> dict[int, list[dict]]:
    """{track id: observations}: frame id, class, confidence, box [x0, y0, x1, y1] in pixels (tracks.jsonl's x, y are the
    top left). Only boxes matched to a detection in that picture (state active or new)."""
    tracks: dict[int, list[dict]] = {}
    with open(run / "tracks.jsonl", encoding="utf-8") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for t in rec.get("tracks") or []:
                if t.get("state") in ("active", "new"):
                    box = [t["x"], t["y"], t["x"] + t["width"], t["y"] + t["height"]]
                    tracks.setdefault(int(t["trackId"]), []).append(
                        {"frame_id": int(rec["frameId"]), "cls": t["className"], "conf": float(t["confidence"]), "box": box})
    return tracks


def hands(sample: dict | None) -> list[dict]:
    """The sample's tracked hands: side, joints_2d (21 x 3: u, v, score), joints_cam (21 x 3, metres) or None, and the
    twin's reach_ok (the wrist within the wearer's arm reach). Interpolated hands have no 2D joints and are left out."""
    out = []
    for side in ("left", "right"):
        h = (sample or {}).get(side)
        if h and h.get("joints_2d") and h.get("source", "tracked") in ("tracked", "phone"):
            j2d, cam = nan_joints(h["joints_2d"], 3), nan_joints(h["joints_cam"], 3) if h.get("joints_cam") else None
            if np.isfinite(j2d[[WRIST, MIDDLE_MCP] + TIPS, :2]).all():
                out.append({"side": side, "j2d": j2d, "cam": cam, "reach_ok": h.get("reach_ok", True) is not False})
    return out


def nan_joints(joints, width: int) -> np.ndarray:
    """21 x width floats; a joint the twin left None (or short) is NaN."""
    return np.array([(list(j) + [np.nan] * width)[:width] if j is not None else [np.nan] * width for j in joints], float)


def touch(box, hand: dict) -> dict:
    """How one hand meets one box: two tips on it or within TOUCH_MARGIN of it, grasp-like (the thumb and a finger),
    proximity (1 at the box, 0 a hand length away) and the touching tips' depth (metres, joints_cam z) when known and
    the hand is within the wearer's reach (a palm seen edge-on reads far too far away: 0.98 m on run 20261113-230535)."""
    uv = hand["j2d"][:, :2]
    length = float(np.linalg.norm(uv[MIDDLE_MCP] - uv[WRIST]))
    if length < 5:
        return {"touch": False, "grasp": False, "prox": 0.0, "z": None}
    x0, y0, x1, y1 = box
    tips = uv[TIPS]
    gap = np.hypot(np.maximum(np.maximum(x0 - tips[:, 0], tips[:, 0] - x1), 0),
                   np.maximum(np.maximum(y0 - tips[:, 1], tips[:, 1] - y1), 0))
    on = gap <= TOUCH_MARGIN * length
    tip_z = hand["cam"][np.array(TIPS)[on], 2] if hand["cam"] is not None else np.array([np.nan])
    z = float(np.nanmedian(tip_z)) if on.sum() >= 2 and hand["reach_ok"] and np.isfinite(tip_z).any() else None
    # The box against the palm in pixels, times the palm's metres: no depth needed, too big when the palm is foreshortened.
    palm_m = float(np.linalg.norm(hand["cam"][MIDDLE_MCP] - hand["cam"][WRIST])) if hand["cam"] is not None else math.nan
    ruler = max(x1 - x0, y1 - y0) / length * palm_m if on.sum() >= 2 and math.isfinite(palm_m) else None
    return {"touch": bool(on.sum() >= 2), "grasp": bool(on[0] and on[1:].any()), "prox": float(max(0.0, 1 - gap.min() / length)),
            "z": z, "ruler_m": ruler}


def vote(obs: list[dict]) -> tuple[str, dict]:
    """(class, {class: summed confidence}) of a track: the tracker keeps an id while the label flips."""
    votes: dict[str, float] = {}
    for o in obs:
        votes[o["cls"]] = votes.get(o["cls"], 0.0) + o["conf"]
    return max(votes, key=votes.get), {k: round(v, 2) for k, v in sorted(votes.items(), key=lambda kv: -kv[1])}


def picture_t(sample: dict) -> float:
    """A twin sample's picture time: video seconds in its file (the clock --segments uses), else the twin's t."""
    return float((sample.get("photo") or {}).get("t_s", sample.get("t", 0.0)))


def score_tracks(tracks: dict, by_frame: dict, size) -> dict[int, dict]:
    """Per track: its class vote, and per observation not labelled person and not scenery-sized, the hand that meets
    its box best (t: the picture's video seconds)."""
    out = {}
    for tid, obs in tracks.items():
        cls, votes = vote(obs)
        rows = []
        for o in obs:
            sample = by_frame.get(o["frame_id"])
            x0, y0, x1, y1 = o["box"]
            if sample is None or (x1 - x0) * (y1 - y0) > MAX_BOX_SHARE * size[0] * size[1] or o["cls"] == "person":
                continue
            best = {"touch": False, "grasp": False, "prox": 0.0, "z": None, "side": None}
            for h in hands(sample):
                t = touch(o["box"], h)
                if (t["grasp"], t["touch"], t["prox"]) > (best["grasp"], best["touch"], best["prox"]):
                    best = {**t, "side": h["side"]}
            rows.append({**o, **best, "t": picture_t(sample)})
        out[tid] = {"track": tid, "cls": cls, "votes": votes, "rows": rows,
                    "conf": round(float(np.mean([o["conf"] for o in obs if o["cls"] == cls])), 3)}
    return out


def score(rows) -> float:
    return sum(2.0 * r["grasp"] + 1.0 * r["touch"] + 0.25 * r["prox"] for r in rows)


def scene_name(name: str, names: list[str]) -> str | None:
    """The segments file's scene object a segment's object name means: the same, or its start ("cutlery" is
    "cutlery: knife, ...", never "cutlery basket")."""
    for n in names:
        rest = n[len(name):].lstrip() if n.startswith(name) else None
        if rest is not None and (rest == "" or rest[0] in "(,:"):
            return n
    return None


def hand_scale(rows, f_px: float) -> dict | None:
    """Longest side (m) from the hand: the box's longest side at the depth of the fingertips touching it (joints_cam z
    of a hand within reach), median over the pictures with such a touch. The twin's depth comes from a canonical palm
    through the same lens, so f cancels to first order: the hand is the ruler."""
    sizes = [max(r["box"][2] - r["box"][0], r["box"][3] - r["box"][1]) * r["z"] / f_px for r in rows if r.get("z")]
    if len(sizes) < MIN_TOUCH:
        return None
    return {"longest_m": round(float(np.median(sizes)), 4), "pictures": len(sizes),
            "p10_p90_m": [round(float(np.percentile(sizes, 10)), 4), round(float(np.percentile(sizes, 90)), 4)]}


def plausible(key: str, rows, f_px: float) -> bool:
    """A track's boxes fit the object: its hand-measured size (else the median of the box-to-palm pixel ruler, which
    reads high when the palm is foreshortened) within SCALE_RANGE of the prior, or no measurement at all. A "cutlery
    basket" track that boxed the whole sink measured 0.5-0.8 m on run 20261113-230535."""
    measured = hand_scale(rows, f_px)
    rulers = [r["ruler_m"] for r in rows if r.get("ruler_m")]
    size = measured["longest_m"] if measured else float(np.median(rulers)) if len(rulers) >= MIN_TOUCH else None
    return size is None or SCALE_RANGE[0] <= size / PRIORS[key][0] <= SCALE_RANGE[1]


def handled(rows) -> bool:
    return sum(r["touch"] for r in rows) >= MIN_TOUCH and sum(r["grasp"] for r in rows) >= MIN_GRASP


def select(scored: dict, top: int, f_px: float, segments: dict | None = None, task: str | None = None) -> tuple[list[dict], list[dict]]:
    """(picked objects best first, objects the segments name that no track matched). Holdable: a track whose voted
    class is not person and has a prior, and whose hand-measured size is plausible for it. Without segments: holdable
    tracks touched in MIN_TOUCH+ pictures (MIN_GRASP+ grasp-like), the task's classes first, then by touch score. With segments: per segment that
    handles exactly one of its scene.objects, the holdable track not taken yet that was touched most inside its
    boundaries +-SEGMENT_PAD_S, in segment order; objects handled only together with others are not attributed."""
    holdable = {tid: t for tid, t in scored.items() if t["cls"] != "person" and prior_key(None, t["cls"])}
    first = set(TASKS.get(task, {}).get("classes", ()))
    picked, missing = [], []
    if segments is None:
        for t in sorted(holdable.values(), key=lambda t: (-(prior_key(None, t["cls"]) in first), -score(t["rows"]))):
            if handled(t["rows"]) and plausible(prior_key(None, t["cls"]), t["rows"], f_px):
                picked.append({"name": t["cls"], "track": t["track"], "rows": t["rows"], "window_s": None})
        return picked[:top], missing
    scene = segments.get("scene") or {}
    static = [str(x) for x in scene.get("static", [])]
    names = [o["name"] for o in scene.get("objects", [])
             if not any(word_in(w, o["name"]) for w in STATIC) and not any(o["name"] in x for x in static)]
    for seg in segments.get("segments", []):
        objs = {scene_name(o, names) for o in seg.get("objects", [])} - {None}
        if len(objs) != 1:
            continue
        name = objs.pop()
        a, b = seg["start_s"] - SEGMENT_PAD_S, seg["end_s"] + SEGMENT_PAD_S
        best, best_score, taken = None, 0.0, {p["track"] for p in picked}
        for tid, t in holdable.items():
            rows = [r for r in t["rows"] if a <= r["t"] <= b]
            s = score(rows)
            if (tid not in taken and handled(rows) and s > best_score
                    and plausible(prior_key(name, t["cls"]), rows, f_px)):
                best, best_score = tid, s
        if best is None:
            missing.append({"name": name, "segment_s": [seg["start_s"], seg["end_s"]], "action": seg.get("action"),
                            "reason": f"no holdable track of a plausible size touched in {MIN_TOUCH}+ pictures ({MIN_GRASP}+ grasp-like) inside it"})
            continue
        same = sum(p["object"] == name for p in picked)
        picked.append({"name": name if not same else f"{name} {same + 1}", "object": name, "track": best,
                       "segment_s": [seg["start_s"], seg["end_s"]], "action": seg.get("action"), "grasp": seg.get("grasp"),
                       "segment_confidence": seg.get("confidence"), "window_s": [a, b],
                       "rows": [r for r in holdable[best]["rows"] if a <= r["t"] <= b]})
    return picked[:top], missing


def nearest_frame(by_t: list[tuple[float, int]], t: float) -> int:
    return min(by_t, key=lambda x: abs(x[0] - t))[1]


def read_frames(run: Path, wanted: set[int], status: Status):
    """(frame id, BGR picture) for every wanted frame id in the run's video, in order (worker_twin.load_video numbers
    the pictures: frameId = a segment's first frameId + picture index)."""
    import worker_twin

    stills = []
    if (run / "frames.jsonl").is_file():
        for line in (run / "frames.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                stills.append({**rec, "path": run / rec["file"]})
    beat = time.monotonic()
    for seg in worker_twin.load_video(run, stills):
        cap, n = cv2.VideoCapture(str(seg["path"])), 0
        while cap.grab():
            if seg["frame_id"] + n in wanted:
                ok, picture = cap.retrieve()
                if ok:
                    yield seg["frame_id"] + n, picture
            n += 1
            if time.monotonic() - beat > 20:
                status()
                beat = time.monotonic()
        cap.release()


def hand_mask(sample: dict | None, size) -> np.ndarray:
    """uint8 mask of the sample's tracked hands: the 21 joints' hull plus the finger chains drawn a quarter of the hand's
    length thick (ponytail: a drawn hand, not a segmentation; hands the twin dropped are not in it)."""
    mask = np.zeros((size[1], size[0]), np.uint8)
    for h in hands(sample):
        uv = h["j2d"][:, :2]
        width = max(2, int(0.25 * np.linalg.norm(uv[MIDDLE_MCP] - uv[WRIST])))
        cv2.fillConvexPoly(mask, cv2.convexHull(uv[np.isfinite(uv).all(1)].astype(np.int32)), 255)
        for chain in ([0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [0, 9, 10, 11, 12], [0, 13, 14, 15, 16], [0, 17, 18, 19, 20]):
            pts = uv[chain][np.isfinite(uv[chain]).all(1)]
            cv2.polylines(mask, [pts.astype(np.int32)], False, 255, width)
    return mask


def crop_box(box, size, pad: float = 0.15) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = box
    px, py = pad * (x1 - x0), pad * (y1 - y0)
    return int(max(0, x0 - px)), int(max(0, y0 - py)), int(min(size[0], x1 + px)), int(min(size[1], y1 + py))


def view_score(picture, box, mask, size) -> dict:
    """One view of a box: sharpness (Laplacian variance of the crop at 256 px), the share of the box a hand covers, cut
    (the box touches the picture's edge); score = sharp x (1 - covered)^2 x size up to 160 px, a cut view x 0.2.
    ponytail: a weighted product; the weights are the knobs."""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(size[0], x1), min(size[1], y1)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return {"score": 0.0}
    grey = cv2.cvtColor(picture[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    k = 256 / max(grey.shape)
    sharp = float(cv2.Laplacian(cv2.resize(grey, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.CV_64F).var())
    covered = float((mask[y0:y1, x0:x1] > 0).mean())
    cut = min(box[0], box[1]) <= 2 or box[2] >= size[0] - 3 or box[3] >= size[1] - 3
    side = math.sqrt((x1 - x0) * (y1 - y0))
    return {"score": sharp * (1 - covered) ** 2 * min(1.0, side / 160) * (0.2 if cut else 1.0),
            "sharpness": round(sharp, 1), "hand_covered": round(covered, 3), "cut_by_edge": bool(cut), "side_px": round(side)}


def best_views(objects: list[dict], run: Path, by_frame: dict, size, status: Status) -> None:
    """Sets each object's "view" (frame id, t, box, scores) and "picture" (its crop, BGR) from its candidate rows."""
    wanted = {r["frame_id"] for o in objects for r in o["candidates"]}
    for fid, picture in read_frames(run, wanted, status):
        mask = None
        for o in objects:
            for r in o["candidates"]:
                if r["frame_id"] != fid:
                    continue
                mask = hand_mask(by_frame.get(fid), size) if mask is None else mask
                v = view_score(picture, r["box"], mask, size)
                if v["score"] > o.get("view", {}).get("score", -1):
                    x0, y0, x1, y1 = crop_box(r["box"], size)
                    o["view"] = {**v, "frame_id": fid, "t_s": round(r["t"], 3), "box": [round(x, 1) for x in r["box"]],
                                 "crop": [x0, y0, x1, y1]}
                    o["picture"] = picture[y0:y1, x0:x1].copy()
                    small = cv2.resize(picture, (640, 360))
                    s = 640 / size[0]
                    cv2.rectangle(small, (int(r["box"][0] * s), int(r["box"][1] * s)), (int(r["box"][2] * s), int(r["box"][3] * s)), (0, 255, 255), 2)
                    o["frame_small"] = small


# --- the 3D engine ------------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def gpu_slot(status: Status):
    """The GPU slot fits and robot_camera renders take: the exclusive flock on AUGUR_GPU_LOCK (else
    LOCAL_STORAGE_ROOT/.gpu.lock), held while no server job that skips the lock (object, panorama, ...) runs or waits;
    retried every 30 s with the status kept fresh. Yields the seconds waited."""
    import fcntl

    import robot_camera

    path = os.environ.get("AUGUR_GPU_LOCK") or Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / ".gpu.lock"
    started = time.monotonic()
    with open(path, "a") as handle:  # closing it releases the lock
        while True:
            if time.monotonic() - started > GPU_WAIT_S:
                raise RuntimeError(f"the GPU stayed busy for {GPU_WAIT_S / 60:.0f} min")
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                status(message=f"waiting for the GPU slot ({path} is held), {time.monotonic() - started:.0f} s so far")
                time.sleep(30)
                continue
            busy = robot_camera.exclusive_jobs()
            if not busy:
                break
            fcntl.flock(handle, fcntl.LOCK_UN)
            status(message=f"waiting for the GPU: {busy}")
            time.sleep(30)
        yield time.monotonic() - started


def gpu_total_mib() -> int | None:
    with contextlib.suppress(OSError, ValueError, IndexError, subprocess.SubprocessError):
        return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                                  capture_output=True, text=True, timeout=10).stdout.split()[0])
    return None


def gpu_memory_mib() -> int | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout
        return int(out.split()[0])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def engine(crop_png: Path, store: Path, status: Status, slot_held: bool) -> tuple[Path | None, dict]:
    """(GLB, record) from Augur's object engine for one crop, run in its own venv against `store` (a localgcs root). The
    job id is the crop's SHA-256 (first 32 hex): a crop built before is reused without the GPU."""
    job = hashlib.sha256(crop_png.read_bytes()).hexdigest()[:32]
    bucket = store / "local"
    record_path, delivery = bucket / "model-jobs" / job / "engine.json", bucket / "model-delivery" / job
    if record_path.is_file() and sorted(delivery.glob("*.glb")):
        old = json.loads(record_path.read_text())
        if old.get("quality") == QUALITY and old.get("mode") == "image":
            return sorted(delivery.glob("*.glb"))[0], {**old, "reused": True}
    shutil.rmtree(delivery, ignore_errors=True)
    jobdir = bucket / "model-jobs" / job
    (jobdir / "inputs").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(crop_png, jobdir / "inputs" / "crop.png")
    (jobdir / "request.json").write_text(json.dumps({"mode": "image", "quality": QUALITY, "inputs": ["crop.png"], "job_id": job}))
    (jobdir / "status.json").unlink(missing_ok=True)
    env = {**BASE_ENV, **OBJECT_ENV, "JOB_ID": job, "GCS_BUCKET": "local", "LOCAL_STORAGE_ROOT": str(store),
           "OBJECT_WORK_ROOT": str(store / "work"), "PYTHONPATH": os.pathsep.join([str(HERE), OBJECT_PATH])}
    record = {"job_id": job, "worker": "worldbuilder/service/object_worker.py", "mode": "image", "quality": QUALITY,
              "python": OBJECT_PYTHON}
    with contextlib.ExitStack() as stack:
        record["gpu_wait_s"] = 0.0 if slot_held else round(stack.enter_context(gpu_slot(status)), 1)
        base, peak, started = gpu_memory_mib(), None, time.monotonic()
        with open(jobdir / "worker.log", "wb") as log:
            # Same process group as this script: a server cancel (killpg of the job) stops the engine with it.
            proc = subprocess.Popen([OBJECT_PYTHON, str(OBJECT_WORKER)], cwd=OBJECT_WORKER.parent, env=env,
                                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            CHILD[:] = [proc]
            while proc.poll() is None:
                time.sleep(10)
                used = gpu_memory_mib()
                peak = max(peak or 0, used) if used is not None else peak
                said = "starting"
                with contextlib.suppress(OSError, ValueError, KeyError):
                    said = json.loads((jobdir / "status.json").read_text())["message"]
                status(message=f"3D engine: {said} ({time.monotonic() - started:.0f} s)")
                if time.monotonic() - started > ENGINE_TIMEOUT_S:
                    record["timed_out"] = True
                    stop_child(proc)
            CHILD.clear()
        record["gpu_s"] = round(time.monotonic() - started, 1)
    text = (jobdir / "worker.log").read_text(errors="replace")
    torch_peaks = [float(x) for x in re.findall(r"cuda peak ([0-9.]+) GiB", text)]
    record.update({"exit_code": proc.returncode, "torch_peak_reserved_gib": max(torch_peaks) if torch_peaks else None,
                   "device_used_mib_before": base, "device_used_mib_peak": peak,
                   "note": "device_used: nvidia-smi memory.used every 10 s, the whole card (a Windows desktop holds ~1.5 GiB)"})
    with contextlib.suppress(OSError, ValueError):
        record["status"] = json.loads((jobdir / "status.json").read_text())
    shutil.rmtree(store / "work" / job, ignore_errors=True)  # the engine's scratch (model symlinks, a GLB copy)
    glbs = sorted(delivery.glob("*.glb"))
    if proc.returncode == 0 and glbs:
        record_path.write_text(json.dumps(record))
        return glbs[0], record
    record["error"] = (record.get("status") or {}).get("message") or (text.strip().splitlines() or ["no output"])[-1][-300:]
    return None, record


def stop_child(proc) -> None:
    """Stop the engine and wait until it is gone (its CUDA context with it) before the GPU slot is let go."""
    proc.terminate()
    try:
        proc.wait(60)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


# --- the asset ----------------------------------------------------------------------------------------------------------

def load_mesh(glb: Path | None, shape: str):
    """(vertices, faces, uv or None, texture image or None) in the GLB frame (+Y up). No GLB: a unit stand-in."""
    import trimesh

    if glb is None:
        if shape == "cylinder":
            m = trimesh.creation.cylinder(radius=0.35, height=1.0, sections=32)
            m.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))  # axis Z -> Y up
        elif shape == "sphere":
            m = trimesh.creation.icosphere(2, radius=0.5)
        else:
            m = trimesh.creation.box((1.0, 0.15, 0.35))  # lying flat
        return np.asarray(m.vertices, float), np.asarray(m.faces), None, None
    import assets

    m = trimesh.load(glb, force="mesh", process=False)
    uv = getattr(m.visual, "uv", None)
    v, f = np.asarray(m.vertices, float), np.asarray(m.faces)
    # Keep the largest connected piece (faces joined through shared positions; the GLB splits vertices at UV seams) and
    # only the vertices it uses: TRELLIS GLBs carry floaters and unused vertices (run 20261113-230535's red mug spanned
    # 0.92 m for a 12 cm mug), which the hull and the size would otherwise take in.
    _, same = trimesh.grouping.unique_rows(np.round(v, 6))
    labels = trimesh.graph.connected_component_labels(trimesh.graph.face_adjacency(same[f]), node_count=len(f))
    f = f[labels == np.bincount(labels).argmax()]
    used, f = np.unique(f, return_inverse=True)
    v, f, uv = v[used], f.reshape(-1, 3), None if uv is None else np.asarray(uv)[used]
    texture = None
    if uv is not None:
        texture = getattr(m.visual.material, "baseColorTexture", None)
        if texture is None:
            with contextlib.suppress(KeyError, IndexError, ValueError, OSError):
                texture = assets._webp_texture(glb)  # EXT_texture_webp, as assets.load reads it
    return v, f, uv, texture


def decimate(v, f, uv, faces: int = VISUAL_FACES):
    """(vertices, faces, per-corner uv (n, 3, 2) or None) with at most `faces` triangles (Open3D quadric decimation).
    Open3D drops UVs, so each corner takes the UV of the closest point of the full mesh, looked up 5 % in from the
    corner towards its face's centre (keeps a face's corners on one texture chart; seams can still smear a little)."""
    import open3d as o3d

    if len(f) <= faces:
        return v, f, None if uv is None else uv[f]
    small = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v), o3d.utility.Vector3iVector(f)).simplify_quadric_decimation(faces)
    vd, fd = np.asarray(small.vertices), np.asarray(small.triangles)
    if uv is None:
        return vd, fd, None
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.core.Tensor(v.astype(np.float32)), o3d.core.Tensor(f.astype(np.uint32)))
    corners = vd[fd]
    near = scene.compute_closest_points(o3d.core.Tensor((corners + 0.05 * (corners.mean(1, keepdims=True) - corners)).reshape(-1, 3).astype(np.float32)))
    tri = uv[f[near["primitive_ids"].numpy()]]
    b = near["primitive_uvs"].numpy()
    corner_uv = (1 - b[:, :1] - b[:, 1:]) * tri[:, 0] + b[:, :1] * tri[:, 1] + b[:, 1:] * tri[:, 2]
    return vd, fd, corner_uv.reshape(-1, 3, 2)


def write_obj(path: Path, v, f, corner_uv=None) -> None:
    lines = [f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in v]
    if corner_uv is None:
        lines += [f"f {a + 1} {b + 1} {c + 1}" for a, b, c in f]
    else:
        lines += [f"vt {s:.6f} {t:.6f}" for s, t in corner_uv.reshape(-1, 2)]
        lines += [f"f {a + 1}/{3 * i + 1} {b + 1}/{3 * i + 2} {c + 1}/{3 * i + 3}" for i, (a, b, c) in enumerate(f)]
    path.write_text("\n".join(lines) + "\n")


def fmt(values, digits=6) -> str:
    return " ".join(f"{float(x):.{digits}g}" for x in values)


def asset_xml(name: str, textured: bool, pos, quat, mass, inertia, friction, rgba=None) -> str:
    """The asset's MJCF: meshes beside it; a holdable has a free joint, explicit inertia (the hull's), a visual geom
    (group 2, no contact) and the hull (group 3)."""
    s = slug(name)
    tex = (f'    <texture name="{s}_tex" type="2d" file="albedo.png"/>\n    <material name="{s}_mat" texture="{s}_tex"/>\n'
           if textured else f'    <material name="{s}_mat" rgba="{fmt(rgba or (0.6, 0.6, 0.62, 1), 3)}"/>\n')
    lines = [f'<mujoco model="{s}">',
             f"  <!-- SYNTHETIC holdable: generated from one picture of a real capture; see manifest.json for provenance. Checked "
             'with <flag multiccd="enable"/> (scene.xml): flat faces then rest on several contact points. -->',
             "  <asset>", tex.rstrip("\n"), f'    <mesh name="{s}_visual" file="visual.obj" inertia="shell"/>']
    lines.append(f'    <mesh name="{s}_collision" file="collision.obj"/>')
    lines += ["  </asset>", "  <worldbody>", f'    <body name="{s}" pos="{fmt(pos)}" quat="{fmt(quat)}">']
    ixx, iyy, izz, ixy, ixz, iyz = inertia[0, 0], inertia[1, 1], inertia[2, 2], inertia[0, 1], inertia[0, 2], inertia[1, 2]
    lines += [f'      <freejoint name="{s}_free"/>',
              f'      <inertial pos="0 0 0" mass="{mass:.6g}" fullinertia="{fmt([ixx, iyy, izz, ixy, ixz, iyz])}"/>']
    lines.append(f'      <geom name="{s}_visual" type="mesh" mesh="{s}_visual" material="{s}_mat" contype="0" conaffinity="0" group="2"/>')
    lines.append(f'      <geom name="{s}_collision" type="mesh" mesh="{s}_collision" friction="{friction:.3g} 0.005 0.0001" '
                 'group="3" rgba="0.9 0.4 0.1 0.35"/>')
    lines += ["    </body>", "  </worldbody>", "</mujoco>", ""]
    return "\n".join(lines)


def scene_xml(name: str) -> str:
    """A check scene beside asset.xml: a table whose top is z = 0, lights and the asset."""
    # multiccd: several contact points between convex meshes; without it a flat bottom rocks on one point (MuJoCo 3).
    return (f'<mujoco model="{slug(name)} check scene">\n  <option timestep="0.002"><flag multiccd="enable"/></option>\n'
            '  <visual><global offwidth="640" offheight="640"/><headlight ambient="0.45 0.45 0.45" diffuse="0.5 0.5 0.5"/></visual>\n'
            '  <worldbody>\n    <light pos="0.5 -0.5 2" dir="-0.25 0.25 -1" directional="true" diffuse="0.5 0.5 0.5"/>\n'
            f'    <geom name="table" type="box" size="{fmt(TABLE_HALF)}" pos="0 0 {-TABLE_HALF[2]}" friction="0.1 0.005 0.0001" rgba="0.55 0.53 0.5 1"/>\n'
            '  </worldbody>\n  <include file="asset.xml"/>\n</mujoco>\n')


def free_motion(model_path: Path, body: str, seconds: float):
    """Simulate a scene; (start qpos, end qpos, max linear and angular speed over the last 0.5 s) of `body`'s free joint."""
    import mujoco

    m = mujoco.MjModel.from_xml_path(str(model_path))
    d = mujoco.MjData(m)
    j = m.body_jntadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, body)]
    qa, va = m.jnt_qposadr[j], m.jnt_dofadr[j]
    start = d.qpos[qa:qa + 7].copy()
    steps, tail, v_max, w_max = int(seconds / m.opt.timestep), int(0.5 / m.opt.timestep), 0.0, 0.0
    for i in range(steps):
        mujoco.mj_step(m, d)
        if i >= steps - tail:
            v_max = max(v_max, float(np.linalg.norm(d.qvel[va:va + 3])))
            w_max = max(w_max, float(np.linalg.norm(d.qvel[va + 3:va + 6])))
    return start, d.qpos[qa:qa + 7].copy(), v_max, w_max


def angle_deg(q0, q1) -> float:
    return math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(q0, q1)) / (np.linalg.norm(q0) * np.linalg.norm(q1))))))


def settle(folder: Path, name: str, write_asset, hull_z_min: float) -> dict:
    """Drop the holdable 1 cm onto the table (upright as generated), let it settle 4 s, rewrite asset.xml at the pose it
    came to rest in (on a surface at z = 0), then hold that pose 2 s. Passes when it came to rest (last 0.5 s under
    2 cm/s and 0.3 rad/s: soft contacts let a flat bottom rock a while) on the table and then, held, moved under 2 mm and 2 deg."""
    write_asset((0.0, 0.0, -hull_z_min + 0.01), (1.0, 0.0, 0.0, 0.0))
    (folder / "scene.xml").write_text(scene_xml(name))
    q0, q1, v, w = free_motion(folder / "scene.xml", slug(name), 4.0)
    rested = v < 0.02 and w < 0.3
    on_table = abs(q1[0]) < TABLE_HALF[0] and abs(q1[1]) < TABLE_HALF[1] and q1[2] > 0
    write_asset((0.0, 0.0, q1[2]), q1[3:])
    r0, r1, _, _ = free_motion(folder / "scene.xml", slug(name), 2.0)
    drift_mm, turn_deg = float(np.linalg.norm(r1[:3] - r0[:3]) * 1000), angle_deg(r0[3:], r1[3:])
    ok = bool(rested and on_table and drift_mm < 2 and turn_deg < 2)
    return {"pass": ok, "came_to_rest": bool(rested), "on_table": bool(on_table), "tipped_deg": round(angle_deg(q0[3:], q1[3:]), 1),
            "rest_height_m": round(float(q1[2]), 4), "rest_quat_wxyz": [round(float(x), 5) for x in q1[3:]],
            "last_0_5s_max_speed": [round(v, 5), round(w, 4)], "hold_2s_drift_mm": round(drift_mm, 2), "hold_2s_turn_deg": round(turn_deg, 2),
            "test": "dropped 1 cm onto a table as generated, 4 s; then held at its rest pose 2 s (timestep 2 ms, multiccd; table friction 0.1, so the object's prior governs)"}


@contextlib.contextmanager
def no_stdout():
    """Keep a library's prints (Open3D, trimesh) off stdout: the last stdout line is the summary."""
    sys.stdout.flush()
    saved = os.dup(1)
    os.dup2(2, 1)
    try:
        yield
    finally:
        sys.stdout.flush()
        os.dup2(saved, 1)
        os.close(saved)


def build(obj: dict, glb: Path | None, folder: Path, task: str | None) -> dict:
    """Make one object's MuJoCo asset in `folder`; returns its manifest fields (scale, mass, files, sim check)."""
    import trimesh

    key = obj["prior_key"]
    shape = PRIORS[key][3]
    v, f, uv, texture = load_mesh(glb, shape)
    v = v @ np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]).T  # assets.GLB_TO_BODY: glTF +Y up -> MuJoCo +Z up
    longest = obj["scale"]["longest_m"]
    with no_stdout():
        extents = trimesh.Trimesh(v, f, process=False).bounding_box_oriented.primitive.extents
    v = v * (longest / float(extents.max()))
    hull = trimesh.Trimesh(v, f, process=False).convex_hull
    v = v - hull.center_mass
    hull.apply_translation(-hull.center_mass)
    with no_stdout():
        vd, fd, corner_uv = decimate(v, f, uv)
    textured = corner_uv is not None and texture is not None
    write_obj(folder / "visual.obj", vd, fd, corner_uv if textured else None)
    if textured:
        texture.convert("RGB").resize((TEXTURE_PX, TEXTURE_PX)).save(folder / "albedo.png")
    dims = sorted((float(x) for x in hull.bounding_box_oriented.primitive.extents), reverse=True)
    out = {"dims_m": [round(x, 4) for x in dims], "visual_faces": int(len(fd)), "source_faces": int(len(f)), "textured": bool(textured)}
    density, friction = PRIORS[key][1], PRIORS[key][2]
    mass = density * float(hull.volume)
    inertia = np.asarray(hull.moment_inertia) * density  # trimesh: about the centre of mass, at density 1
    write_obj(folder / "collision.obj", hull.vertices, hull.faces)
    write = lambda pos, quat: (folder / "asset.xml").write_text(  # noqa: E731
        asset_xml(obj["name"], textured, pos, quat, mass, inertia, friction))
    hand = wuji_span()
    out.update({"mass_kg": round(mass, 4), "mass_source": f"class prior '{key}': bulk density {density} kg/m^3 x convex hull volume "
                                                          f"{hull.volume * 1e6:.0f} cm^3 (typical product, not measured)",
                "friction": [friction, 0.005, 0.0001], "friction_source": f"class prior '{key}' (dry; not measured)",
                "collision": f"convex hull, {len(hull.vertices)} vertices (no CoACD or V-HACD installed: one hull)",
                "sim": {"settle": settle(folder, obj["name"], write, float(hull.vertices[:, 2].min())),
                        "grasp_size": {"pass": bool(0.002 <= dims[2] <= hand["thumb_index_span_m"] - 0.01),
                                       "smallest_width_m": round(dims[2], 4), "wuji_thumb_index_span_m": hand["thumb_index_span_m"],
                                       "mass_kg": round(mass, 4),
                                       "test": "size only: the object's smallest width (oriented box of its hull) is at least 2 mm "
                                               "and 1 cm under the Wuji hand's widest thumb-index tip span (a splayed hand, not an opposed "
                                               "grasp aperture; self-collision ignored); no grasp simulated, "
                                               "payload not checked"}}})
    return out


# --- renders ------------------------------------------------------------------------------------------------------------

def gl_ready() -> str | None:
    """Make MuJoCo render offscreen on Mesa's llvmpipe (CPU): libEGL loaded from GL_DIR before mujoco is imported.
    Returns why not, or None."""
    import ctypes

    os.environ.update(MUJOCO_GL="egl", PYOPENGL_PLATFORM="egl", GALLIUM_DRIVER="llvmpipe", LIBGL_ALWAYS_SOFTWARE="1")
    try:
        ctypes.CDLL(str(Path(GL_DIR) / "libEGL.so.1"), mode=ctypes.RTLD_GLOBAL)
    except OSError:
        try:
            ctypes.CDLL("libEGL.so.1", mode=ctypes.RTLD_GLOBAL)
        except OSError as error:
            return f"no libEGL: {error}"
    return None


def render(folder: Path, name: str, size: int = 320) -> tuple[list[np.ndarray], str]:
    """Four views of the asset at rest on the table (visual geoms) and one of its collision model (BGR), and the GL
    renderer's name."""
    import mujoco
    from OpenGL import GL

    m = mujoco.MjModel.from_xml_path(str(folder / "scene.xml"))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, slug(name))
    ids = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b]
    lo = np.min([d.geom_xpos[g] - m.geom_rbound[g] for g in ids], axis=0)
    hi = np.max([d.geom_xpos[g] + m.geom_rbound[g] for g in ids], axis=0)
    renderer = mujoco.Renderer(m, size, size)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = (lo + hi) / 2
    cam.distance = 1.3 * float(np.linalg.norm(hi - lo))
    views = []
    try:
        gl = GL.glGetString(GL.GL_RENDERER).decode()
        for az, groups in ((30, (0, 2)), (120, (0, 2)), (210, (0, 2)), (300, (0, 2)), (30, (0, 3))):
            opt = mujoco.MjvOption()
            opt.geomgroup[:] = [g in groups for g in range(6)]
            cam.azimuth, cam.elevation = az, -30
            renderer.update_scene(d, cam, opt)
            views.append(cv2.cvtColor(renderer.render(), cv2.COLOR_RGB2BGR))
    finally:
        renderer.close()
    return views, gl


def label(image, lines, color=(255, 255, 255)):
    for n, text in enumerate(lines):
        cv2.putText(image, text, (6, 18 + 18 * n), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(image, text, (6, 18 + 18 * n), cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA)
    return image


def sheet_row(obj: dict, views: list[np.ndarray], size: int = 320) -> np.ndarray:
    """The source crop (letterboxed) and the renders side by side, labelled."""
    crop = obj["picture"]
    k = size / max(crop.shape[:2])
    small = cv2.resize(crop, (max(1, int(crop.shape[1] * k)), max(1, int(crop.shape[0] * k))))
    tile = np.full((size, size, 3), 40, np.uint8)
    tile[(size - small.shape[0]) // 2:(size - small.shape[0]) // 2 + small.shape[0], (size - small.shape[1]) // 2:(size - small.shape[1]) // 2 + small.shape[1]] = small
    a = obj["asset"]
    sim = a.get("sim", {})
    check = f"settle {'PASS' if sim['settle']['pass'] else 'FAIL'}, under hand span {'yes' if sim['grasp_size']['pass'] else 'NO'}"
    label(tile, [f"{obj['name'][:34]}", f"picture {obj['view']['frame_id']} ({obj['view']['t_s']:.1f} s)"])
    tiles = [tile] + [v.copy() for v in views] if views else [tile]
    dims = " x ".join(f"{x * 100:.0f}" for x in a["dims_m"])
    label(tiles[-1] if views else tile, [] if not views else ["collision"], (255, 200, 120))
    head = (f"{'STAND-IN primitive' if a['engine'] == 'primitive' else 'SYNTHETIC mesh (TRELLIS.2)'} | {dims} cm | "
            + f"{a['mass_kg']:.3f} kg | scale: {a['scale_source']} | {check}")
    row = np.hstack(tiles)
    bar = np.full((24, row.shape[1], 3), 20, np.uint8)
    label(bar, [head], (120, 255, 255) if a["engine"] != "primitive" else (120, 160, 255))
    return np.vstack([bar, row])


# --- the hand -----------------------------------------------------------------------------------------------------------

_SPAN: dict = {}


def wuji_span(samples: int = 4000) -> dict:
    """The T2 Wuji hand's widest thumb-index tip span (m): the largest distance between the right thumb's and index
    finger's tip geoms over `samples` random joint settings of those two fingers within their limits (seed 0)."""
    if _SPAN:
        return _SPAN
    import mujoco
    import robot_sim

    m = mujoco.MjModel.from_xml_path(str(robot_sim.ROBOTS_DIR / HAND_MJCF))
    d = mujoco.MjData(m)
    tip = {k: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"right_finger{k}_link4_collision_1") for k in (1, 2)}
    joints = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f"right_finger{k}_joint{n}") for k in (1, 2) for n in range(1, 5)]
    if min(list(tip.values()) + joints) < 0:
        raise ValueError(f"{HAND_MJCF}: the right thumb/index tip geoms or joints were renamed")
    rng, best = np.random.default_rng(0), 0.0
    corners = np.array(np.meshgrid(*[[0, 1]] * len(joints))).reshape(len(joints), -1).T  # every joint at a limit, then random
    for u in np.vstack([corners, rng.uniform(size=(samples, len(joints)))]):
        for j, x in zip(joints, u):
            d.qpos[m.jnt_qposadr[j]] = m.jnt_range[j][0] + x * (m.jnt_range[j][1] - m.jnt_range[j][0])
        mujoco.mj_kinematics(m, d)
        best = max(best, float(np.linalg.norm(d.geom_xpos[tip[1]] - d.geom_xpos[tip[2]])))
    _SPAN.update({"thumb_index_span_m": round(best, 4), "mjcf": HAND_MJCF, "licence": "BSD-3-Clause (Booster Robotics booster_assets)",
                  "method": f"max right thumb-index tip-geom distance over the {2 ** len(joints)} joint-limit corners and {samples} random "
                            "settings of those two fingers"})
    return _SPAN


# --- the run ------------------------------------------------------------------------------------------------------------

def run(twin_path: Path, run_dir: Path, out: Path, top: int = 4, segments_path: Path | None = None,
        engine_kind: str = "trellis", status: Status | None = None, slot_held: bool = False) -> dict:
    status = status or Status(None)
    out.mkdir(parents=True, exist_ok=True)
    status(stage="select", progress=2, message="reading the twin and the phone's tracks")
    twin = json.loads(twin_path.read_text())
    segments = json.loads(segments_path.read_text()) if segments_path else None
    task = (segments or {}).get("task")
    by_frame = {s["frame_id"]: s for s in twin["samples"]}
    by_t = sorted((picture_t(s), fid) for fid, s in by_frame.items() if (s.get("photo") or {}).get("t_s") is not None)
    k = np.asarray(twin["lens"]["k"], float)
    f_px = float(k[0, 0] + k[1, 1]) / 2
    size = tuple(twin["lens"].get("image_size") or (1280, 720))
    tracks = load_tracks(run_dir)
    scored = score_tracks(tracks, by_frame, size)
    picked, missing = select(scored, top, f_px, segments, task)
    objects = []
    for p in picked:
        t = scored[p["track"]]
        a, b = p["window_s"] or (-math.inf, math.inf)
        rows = [r for r in t["rows"] if r["cls"] == t["cls"] and a - VIEW_PAD_S <= r["t"] <= b + VIEW_PAD_S]
        objects.append({**p, "kind": "holdable", "cls": t["cls"], "class_votes": t["votes"], "candidates": rows or t["rows"],
                        "prior_key": prior_key(p.get("object") or p["name"], t["cls"]),
                        "touch": {"pictures": len(p["rows"]), "touched": sum(r["touch"] for r in p["rows"]),
                                  "grasp_like": sum(r["grasp"] for r in p["rows"]), "score": round(score(p["rows"]), 1)},
                        "confidence": {"detector_mean": t["conf"], "class_share": round(t["votes"][t["cls"]] / sum(t["votes"].values()), 3),
                                       "segment": p.get("segment_confidence")}})
    del twin, scored, tracks
    status(stage="views", progress=8, message=f"choosing the best view of {len(objects)} objects in the video")
    best_views(objects, run_dir, by_frame, size, status)
    missing += [{"name": o["name"], "track": o.get("track"), "reason": "no picture of it in the video"} for o in objects if "view" not in o]
    objects = [o for o in objects if "view" in o]
    for n, o in enumerate(objects):
        o["folder"] = out / f"{n:02d}_{slug(o['name'])}"
        o["folder"].mkdir(exist_ok=True)
        cv2.imwrite(str(o["folder"] / "crop.png"), o["picture"])
        cv2.imwrite(str(o["folder"] / "view.jpg"), o["frame_small"])
        prior = PRIORS[o["prior_key"]][0]
        measured = hand_scale(o["rows"], f_px)
        ok = measured and SCALE_RANGE[0] * prior <= measured["longest_m"] <= SCALE_RANGE[1] * prior
        o["scale"] = ({"longest_m": measured["longest_m"], "source": "hand", "hand": measured} if ok else
                      {"longest_m": prior, "source": "class prior", "prior_key": o["prior_key"], "hand": measured,
                       "why": "no hand measurement" if not measured else f"hand said {measured['longest_m']} m, outside "
                              f"{SCALE_RANGE[0]}-{SCALE_RANGE[1]}x the prior {prior} m"})
    by_frame.clear()

    for n, o in enumerate(objects):
        status(stage="meshes", progress=10 + int(60 * n / max(1, len(objects))), message=f"3D engine: {o['name']} ({n + 1} of {len(objects)})")
        glb, record = None, {"engine": "primitive"}
        spent = sum(x["engine"].get("gpu_s", 0) for x in objects[:n] if not x["engine"].get("reused"))
        if engine_kind != "primitive" and spent > ENGINE_BUDGET_S:
            record["skipped"] = f"engine budget spent ({spent:.0f} of {ENGINE_BUDGET_S:.0f} s): a stand-in"
        elif engine_kind != "primitive":
            glb, record = engine(o["folder"] / "crop.png", out / "engine", status, slot_held)
            record["engine"] = "object_worker"
        if glb is not None:
            shutil.copyfile(glb, o["folder"] / "source.glb")
        o["engine"] = record
        o["glb"] = glb

    gl_error = gl_ready()
    gl_name = None
    rows = []
    for n, o in enumerate(objects):
        status(stage="assets", progress=72 + int(25 * n / max(1, len(objects))), message=f"asset, sim check and renders: {o['name']}")
        o["asset"] = {**build(o, o["glb"], o["folder"], task), "engine": "primitive" if o["glb"] is None else "object_worker",
                      "scale_source": o["scale"]["source"]}
        status(message=f"rendering {o['name']}")
        views = []
        if not gl_error:
            try:
                views, gl_name = render(o["folder"], o["name"])
                for i, v in enumerate(views):
                    cv2.imwrite(str(o["folder"] / (f"render_{i}.png" if i < 4 else "render_collision.png")), v)
            except Exception as error:  # a render must not lose the asset
                o["asset"]["render_error"] = f"{type(error).__name__}: {error}"
        row = sheet_row(o, views)
        cv2.imwrite(str(o["folder"] / "sheet.png"), row)
        rows.append(row)
    if not rows:
        rows = [label(np.full((60, 640, 3), 30, np.uint8), ["no objects: see manifest.json missing"])]
    if rows:
        width = max(r.shape[1] for r in rows)
        cv2.imwrite(str(out / "objects_sheet.png"), np.vstack([np.pad(r, ((0, 0), (0, width - r.shape[1]), (0, 0))) for r in rows]))

    manifest = make_manifest(objects, missing, twin_path, run_dir, out, segments_path, segments, task, engine_kind, gl_name, gl_error)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    status(state="complete", stage="done", progress=100, message=manifest["summary"]["message"])
    return manifest


def make_manifest(objects, missing, twin_path, run_dir, out, segments_path, segments, task, engine_kind, gl_name, gl_error) -> dict:
    manifest_run = json.loads((run_dir / "manifest.json").read_text()) if (run_dir / "manifest.json").is_file() else {}
    twin = json.loads(twin_path.read_text())  # ponytail: read again for its header; the samples went before the GPU stage
    rows = []
    for o in objects:
        a = o["asset"]
        rel = lambda p: str(Path(p).relative_to(out)) if p else None  # noqa: E731
        files = {n: rel(o["folder"] / n) for n in ("crop.png", "view.jpg", "source.glb", "visual.obj", "albedo.png", "collision.obj",
                                                   "asset.xml", "scene.xml", "scene_probe.xml", "sheet.png", "render_0.png",
                                                   "render_1.png", "render_2.png", "render_3.png", "render_collision.png")
                 if (o["folder"] / n).is_file()}
        rows.append({"name": o["name"], "kind": o["kind"], "synthetic": True, "class": o["cls"], "class_votes": o.get("class_votes"),
                     "track": o["track"], "box_source": o.get("box_source", "detector track"), "prior_key": o["prior_key"],
                     "segment_s": o.get("segment_s"), "action": o.get("action"), "grasp": o.get("grasp"),
                     "touch": o.get("touch"), "confidence": o.get("confidence"), "view": o["view"],
                     "scale": o["scale"], "engine": o["engine"], "asset": a, "files": files})
    holdables = [r for r in rows if r["kind"] == "holdable"]
    gpu_s = sum(r["engine"].get("gpu_s", 0) for r in rows if not r["engine"].get("reused"))
    peaks = [r["engine"].get("device_used_mib_peak") for r in rows if r["engine"].get("device_used_mib_peak")]
    summary = {"objects": len(holdables),
               "meshes_from_engine": sum(r["asset"]["engine"] == "object_worker" for r in rows),
               "stand_ins": sum(r["asset"]["engine"] == "primitive" for r in rows),
               "settle_pass": sum(r["asset"]["sim"]["settle"]["pass"] for r in holdables),
               "under_wuji_tip_span": sum(r["asset"]["sim"]["grasp_size"]["pass"] for r in holdables),
               "scale_from_hand": sum(r["scale"]["source"] == "hand" for r in holdables),
               "engine_gpu_s": round(gpu_s, 1), "device_used_mib_peak": max(peaks) if peaks else None, "missing": len(missing)}
    summary["message"] = (f"{summary['objects']} objects, {summary['meshes_from_engine']} meshes from TRELLIS.2"
                          + (f", {summary['stand_ins']} STAND-INS" if summary["stand_ins"] else "")
                          + f"; {summary['settle_pass']}/{summary['objects']} settle, {summary['under_wuji_tip_span']}/{summary['objects']} narrower than the Wuji hand's tip span")
    import assets

    return {
        "schema": SCHEMA, "synthetic": True, "task": task, "summary": summary,
        "what": "Objects the worker's hands handle in one Mentra run, each rebuilt from one cropped picture by a generative 3D model "
                "(or a primitive STAND-IN) and made a MuJoCo asset at an estimated metric size. Shape, size, mass and friction are "
                "estimates; never mix these assets into real-capture ground truth.",
        "source": {"capture_id": (twin.get("source") or {}).get("capture_id"), "run": (twin.get("source") or {}).get("run") or run_dir.name,
                   "device": manifest_run.get("device"), "source_app": manifest_run.get("source"), "worker_twin": str(twin_path), "run_dir": str(run_dir),
                   "video": (twin.get("source") or {}).get("video")},
        "detector": {"name": manifest_run.get("detector", "YOLO11m on Core ML"), "model": manifest_run.get("detectorModel"),
                     "licence": "AGPL-3.0 (Ultralytics YOLO11m): the boxes that picked the objects and their views",
                     "file": "tracks.jsonl (state active/new boxes)"},
        "hands": {"model": (twin.get("source") or {}).get("hands"), "hand_scale": (twin.get("summary") or {}).get("hand_scale"),
                  "hand_scale_source": (twin.get("summary") or {}).get("hand_scale_source"), "lens": {k: twin.get("lens", {}).get(k) for k in ("kind", "source", "k")}},
        "segments": None if segments is None else {"file": str(segments_path), "schema": segments.get("schema"), "how": segments.get("how")},
        "engine": None if not summary["meshes_from_engine"] else {
            "kind": "Augur object engine (worldbuilder/service/object_worker.py), mode image", "quality": QUALITY,
            "pipeline": "TRELLIS.2 512 on cards under OBJECT_LOW_VRAM_GIB (20 GiB) total, else 1024_cascade (object_worker.py)",
            "card_total_mib": gpu_total_mib(), "models": assets.MODELS["image"],
            "weights": "microsoft/TRELLIS.2-4B, microsoft/TRELLIS-image-large (sparse-structure decoder), camenduru/RMBG-2.0 and "
                       "camenduru/dinov3-vitl16-pretrain-lvd1689m (public mirrors of Bria's and Meta's weights), HF cache, offline",
            "licences": "read 2026-11-19 in /mnt/object-models: TRELLIS.2 code LICENSE MIT; TRELLIS.2-4B model card MIT; RMBG-2.0 card "
                        "bria-rmbg-2.0 = CC BY-NC 4.0 (non-commercial); DINOv3 LICENSE.md: Meta DINOv3 License",
            "note": "the object engine sees only the crop: it invents the hidden sides"},
        "hand_model": wuji_span() if holdables else None,
        "renders": {"gl_renderer": gl_name, "skipped": gl_error},
        "frames": {"pixels": "glasses picture, origin top left", "asset": "MuJoCo body: metres, +Z up, origin at the collision hull's centre of "
                   "mass; asset.xml's pose is the one it settled in on a surface at z = 0"},
        "objects": rows, "missing": missing,
        "limits": "One picture per object: hidden sides are generated. Scale from the hand assumes a canonical adult palm and the box's "
                  "longest side at the fingertips' depth; else a class prior. Mass and friction are class priors. Collision is one convex "
                  "hull per holdable (a mug's opening is closed). The same object re-tracked under a new id can appear twice without "
                  "--segments. The grasp check is size only.",
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("twin", type=Path, help="worker_twin.json")
    p.add_argument("run", type=Path, help="the Mentra run folder (tracks.jsonl, video/, frames.jsonl)")
    p.add_argument("out", type=Path)
    p.add_argument("--top", type=int, default=4, help="holdable objects to keep (default 4)")
    p.add_argument("--segments", type=Path, help="task timeline (augur.task-segments.v1)")
    p.add_argument("--engine", choices=("trellis", "primitive"), default="trellis",
                   help="trellis: Augur's object engine on the GPU (default); primitive: labelled stand-ins, no GPU")
    p.add_argument("--status", type=Path, help="status JSON to keep fresh (a server job's)")
    p.add_argument("--gpu-slot-held", action="store_true", help="the caller holds the GPU slot (the server's twin_objects job)")
    a = p.parse_args(argv)
    status = Status(a.status)

    def stopped(signum, frame):  # a server cancel: the engine goes first, so the GPU slot is never left to a live TRELLIS
        for proc in CHILD:
            stop_child(proc)
        status(state="error", message="stopped (SIGTERM)")
        sys.exit(143)

    signal.signal(signal.SIGTERM, stopped)
    try:
        manifest = run(a.twin, a.run, a.out, a.top, a.segments, a.engine, status, a.gpu_slot_held)
    except Exception as error:
        status(state="error", message=f"{type(error).__name__}: {error}")
        raise
    print(json.dumps({"state": "complete", "out": str(a.out), **manifest["summary"]}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
