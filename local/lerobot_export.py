"""Export an Augur iPhone capture (plus, optionally, a Mentra Live run) as a LeRobot v3.0 dataset.

    python lerobot_export.py <capture dir> <dataset dir> [--fps 10] [--task "..."] [--seconds 30]
                             [--mentra <unpacked mentra run>]

    python lerobot_export.py --mentra-only <mentra run dir or zip> <dataset dir> --recon <SfM job reconstruction.json>

One capture = one episode. --mentra-only: one Mentra Live run alone (export_mentra; first-person head
pose + claw/arm actions at the ~8 Hz hand rate, JPEGs sample-and-held with a freshness mask). Needs numpy, pyarrow and pandas (pandas only writes meta/tasks.parquet the
way LeRobot reads it back), OpenCV for any Mentra run (mentra_retarget), and the ffmpeg/ffprobe that capture_import uses.

Layout verified against lerobot 0.6.1 (PyPI, Nov 2026; CODEBASE_VERSION = "v3.0" in
lerobot/datasets/dataset_metadata.py) by building a reference dataset with LeRobotDataset.create()
/ add_frame() / save_episode() / finalize() and diffing its files:
  meta/info.json                        DatasetInfo fields (lerobot/datasets/utils.py); unknown keys
                                        only warn, so our provenance goes in meta/augur_provenance.json
  meta/tasks.parquet                    column task_index, pandas index "task" (io_utils.load_tasks)
  meta/episodes/chunk-000/file-000.parquet  episode_index, tasks, length, data/{chunk,file}_index,
                                        dataset_{from,to}_index, videos/<key>/{chunk_index,file_index,
                                        from_timestamp,to_timestamp}, stats/<key>/<stat>,
                                        meta/episodes/{chunk,file}_index
  meta/stats.json                       per feature min/max/mean/std/count/q01/q10/q50/q90/q99;
                                        images per channel, shape (3,1,1), in [0, 1]
  data/chunk-000/file-000.parquet       vectors as fixed_size_list<float>, timestamp float32,
                                        frame_index/episode_index/index/task_index int64
  videos/<key>/chunk-000/file-000.mp4   one mp4 per camera; LeRobot itself writes AV1, we write H.264
                                        (libx264, yuv420p, GOP 2), which its decoders read too.

Frames and units (README "humanoid robot training data"):
- World = the ARKit session world of the capture: right-handed, metres, +Y up (gravity). Nothing is
  rescaled or re-oriented.
- observation.state = ARKit camera-to-world pose [x, y, z, qx, qy, qz, qw]. The camera body axes are
  ARKit's (x right, y up, looking down -Z) on the *sensor* image; the exported video is that image
  turned clockwise by the movie's rotation tag to stand upright. K for the exported image is in the
  provenance sidecar.
- action = a proxy action: the motion of the phone camera (the wearer's head/body) to the next
  step, not robot joints. [dx, dy, dz] in world metres, then the relative rotation
  q_t^-1 * q_t+1 (camera frame) as a quaternion. The last step is the identity.
- timestamp = k / fps from the first video frame with a pose and normal ARKit tracking (the
  "limited / initializing" start, where translation is frozen, is cut off); third_dt_s is how far
  the video frame (and its pose) actually used sits from that time.
- action_valid = 1 when action[k] is a measured step: third_valid on rows k and k+1 and no tracking
  snap between them (faster than capture_import's AUGUR_POSE_JUMP_M_S / _DEG_S); 0 on the last row.
- third_valid = 1 when that frame's tracking is normal and it is within one output step of its
  time; 0 marks a later tracking dip or a filled gap, so a policy can mask the row.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_import as ci  # noqa: E402
import mentra_import as mi  # noqa: E402

FILE = "chunk-000/file-000"
GOP, CRF = 2, 23  # GOP 2 like LeRobot's own encoder: random access costs at most one extra decode
EGO_TOLERANCE_S = 0.6  # Mentra JPEGs arrive about once a second
HAND_TOLERANCE_S = 0.2  # hand poses arrive about 8 times a second
# Apple Vision hand joints, in the order hand_arm_poses.jsonl lists them.
HAND_JOINTS = ["wrist", "thumbCMC", "thumbMP", "thumbIP", "thumbTip", "indexMCP", "indexPIP", "indexDIP", "indexTip",
               "middleMCP", "middlePIP", "middleDIP", "middleTip", "ringMCP", "ringPIP", "ringDIP", "ringTip",
               "littleMCP", "littlePIP", "littleDIP", "littleTip"]
QUANTILES = (0.01, 0.10, 0.50, 0.90, 0.99)


# ---- poses ------------------------------------------------------------------------------------

def quat_xyzw(r: np.ndarray) -> np.ndarray:
    """Unit quaternion [x, y, z, w] of a 3x3 rotation matrix (Shepperd's method)."""
    t = np.trace(r)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, s / 4]
    elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
        s = math.sqrt(1 + r[0, 0] - r[1, 1] - r[2, 2]) * 2
        q = [s / 4, (r[0, 1] + r[1, 0]) / s, (r[0, 2] + r[2, 0]) / s, (r[2, 1] - r[1, 2]) / s]
    elif r[1, 1] > r[2, 2]:
        s = math.sqrt(1 + r[1, 1] - r[0, 0] - r[2, 2]) * 2
        q = [(r[0, 1] + r[1, 0]) / s, s / 4, (r[1, 2] + r[2, 1]) / s, (r[0, 2] - r[2, 0]) / s]
    else:
        s = math.sqrt(1 + r[2, 2] - r[0, 0] - r[1, 1]) * 2
        q = [(r[0, 2] + r[2, 0]) / s, (r[1, 2] + r[2, 1]) / s, s / 4, (r[1, 0] - r[0, 1]) / s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def qmul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def states(poses: list[dict]) -> np.ndarray:
    """N x 7 [x, y, z, qx, qy, qz, qw]; quaternion signs kept continuous so the series has no flips."""
    out = []
    for pose in poses:
        m = np.array(ci._arkit_c2w(pose))
        q = quat_xyzw(m[:3, :3])
        if out and np.dot(q, out[-1][3:]) < 0:
            q = -q
        out.append(np.concatenate([m[:3, 3], q]))
    return np.array(out)


def actions(state: np.ndarray) -> np.ndarray:
    act = np.zeros_like(state)
    act[:, 6] = 1.0
    for k in range(len(state) - 1):
        act[k, :3] = state[k + 1, :3] - state[k, :3]
        conj = state[k, 3:] * [-1, -1, -1, 1]
        dq = qmul(conj, state[k + 1, 3:])
        act[k, 3:] = dq if dq[3] >= 0 else -dq
    return act


def action_valid(action: np.ndarray, third_valid: np.ndarray, fps: float) -> np.ndarray:
    """1 where action[k] is a real step: rows k and k+1 valid and no tracking snap between them (faster
    than capture_import's JUMP_SPEED m/s or JUMP_TURN deg/s); 0 on the last row (no k+1)."""
    speed = np.linalg.norm(action[:, :3], axis=1) * fps
    turn = np.degrees(2 * np.arccos(np.clip(np.abs(action[:, 6]), 0.0, 1.0))) * fps
    out = np.zeros(len(action))
    out[:-1] = third_valid[:-1] * third_valid[1:]
    out[(speed > ci.JUMP_SPEED) | (turn > ci.JUMP_TURN)] = 0
    return out


# ---- video ------------------------------------------------------------------------------------

def even(value: float) -> int:
    return max(2, int(round(value / 2)) * 2)


class Encoder:
    """RGB frames in, H.264 mp4 out at a constant `fps`, with a pixel subsample kept for stats."""

    def __init__(self, path: Path, size: tuple[int, int], fps: int):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.size, self.count, self.sample, self.proc = size, 0, [], None
        if not ci.ffmpeg():  # ponytail: PyAV (pip av, bundles libx264) when there is no ffmpeg CLI, same settings
            import av
            self.box = av.open(str(path), "w")
            self.stream = self.box.add_stream("libx264", rate=fps, options={"crf": str(CRF), "preset": "veryfast"})
            self.stream.width, self.stream.height, self.stream.pix_fmt, self.stream.gop_size = *size, "yuv420p", GOP
            return
        self.proc = subprocess.Popen(
            [ci.ffmpeg(), "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", str(GOP), "-crf", str(CRF),
             "-preset", "veryfast", "-threads", "4", str(path)], stdin=subprocess.PIPE)

    def write(self, frame: np.ndarray) -> None:
        if self.proc:
            self.proc.stdin.write(frame.tobytes())
        else:
            import av
            for packet in self.stream.encode(av.VideoFrame.from_ndarray(np.ascontiguousarray(frame), format="rgb24")):
                self.box.mux(packet)
        self.sample.append(frame[::8, ::8])  # ponytail: stats on every 8th pixel, a few MB for a long episode
        self.count += 1

    def close(self) -> dict:
        if self.proc:
            self.proc.stdin.close()
            if self.proc.wait():
                raise RuntimeError("ffmpeg could not encode the episode video")
        else:
            for packet in self.stream.encode():
                self.box.mux(packet)
            self.box.close()
        pixels = np.stack(self.sample).reshape(-1, 3).astype(np.float64) / 255
        self.sample = []
        out = stats(pixels, image=True)
        out["count"] = [self.count]  # frames, as LeRobot counts them (aggregate_stats weights episodes by it)
        return out


def decode(movie: Path, indices: list[int], size: tuple[int, int]):
    """Yield the upright RGB frames at `indices` (sorted, unique, 0-based decode order) of `movie`."""
    select = "select=" + "+".join(f"eq(n\\,{index})" for index in indices)  # same frame numbering as capture_import._decode
    proc = subprocess.Popen([ci.ffmpeg(), "-v", "error", "-nostdin", "-i", str(movie), "-vf",
                             f"{select},scale={size[0]}:{size[1]}:flags=area", "-vsync", "0", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    frame_bytes = size[0] * size[1] * 3
    got = 0
    while got < len(indices):
        data = proc.stdout.read(frame_bytes)
        if len(data) < frame_bytes:
            break
        got += 1
        yield np.frombuffer(data, np.uint8).reshape(size[1], size[0], 3)
    proc.stdout.close()
    proc.wait()
    if got != len(indices):
        raise RuntimeError(f"ffmpeg returned {got} of {len(indices)} frames from {movie.name}")


def picture(path: Path, size: tuple[int, int]) -> np.ndarray:
    return next(decode(path, [0], size))


# ---- stats ------------------------------------------------------------------------------------

def stats(values: np.ndarray, image: bool = False) -> dict:
    """LeRobot's per-feature stats; NaN (a missing hand) is left out rather than poisoning them."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN columns: a hand never seen
        out = {"min": np.nanmin(values, 0), "max": np.nanmax(values, 0), "mean": np.nanmean(values, 0),
               "std": np.nanstd(values, 0), **{f"q{round(q * 100):02d}": np.nanquantile(values, q, 0) for q in QUANTILES}}
    # A column never seen gets zeros, not NaN, so normalisation stays defined.
    out = {key: np.nan_to_num(value.reshape(3, 1, 1) if image else value).tolist() for key, value in out.items()}
    out["count"] = [int(len(values))]
    return out


# ---- Mentra -----------------------------------------------------------------------------------

def clock(records: list[dict]) -> None:
    """Set an epoch time `t` on every record from its frameId and whole-second stamp: mentra_retarget.clock,
    the one Mentra clock for every export. (This module's own interpolated between per-second marks, which
    piled every frame before a stream stall onto one instant at the end of its second.)"""
    import mentra_retarget  # here: mentra_retarget imports this module

    mentra_retarget.clock(records)


def mentra_clock(root: Path) -> tuple[list[dict], list[dict]]:
    """(JPEG frames, hand records) of an unpacked Mentra run, each with an epoch time `t`, sorted by it."""
    frames = [f for f in mi._frames(root) if mi._epoch(f.get("timestamp")) is not None]
    if not frames:
        raise SystemExit(f"{root}: no timestamped Mentra frames")
    hands = []
    path = root / "hand_arm_poses.jsonl"
    if path.is_file():
        hands = [r for r in ci._jsonl(path) if isinstance(r.get("frameId"), int)]
    clock(frames + hands)
    return sorted(frames, key=lambda r: r["t"]), sorted(hands, key=lambda r: r["t"])


def sides(record: dict) -> tuple[dict[int, dict], bool]:
    """({0: left hand, 1: right hand}, ambiguous). A side claimed by two hands in one record is
    ambiguous (one of them is mislabelled) and is left out rather than letting the last one win."""
    found: dict[int, list] = {}
    for hand in record.get("hands") or []:
        side = {"left": 0, "right": 1}.get(hand.get("chirality"))
        if side is not None:
            found.setdefault(side, []).append(hand)
    return {side: h[0] for side, h in found.items() if len(h) == 1}, any(len(h) > 1 for h in found.values())


def hand_vector(record: dict) -> np.ndarray:
    """84 values: left then right hand, 21 joints, (x, y) in the Mentra frame's pixels; NaN = not seen."""
    out = np.full((2, 21, 2), np.nan)
    for side, hand in sides(record)[0].items():
        joints = {j.get("name"): j for j in hand.get("joints") or []}
        for n, name in enumerate(HAND_JOINTS):
            if name in joints:
                out[side, n] = [joints[name]["x"], joints[name]["y"]]
    return out.reshape(-1)


def nearest(items: list[dict], times: list[float], t: float, tolerance: float):
    if not items:
        return None
    item, dt = ci._nearest(times, items, t)
    return item if dt <= tolerance else None


# ---- export -----------------------------------------------------------------------------------

def feature(dtype: str, names: list[str]) -> dict:
    return {"dtype": dtype, "shape": [len(names)], "names": names}


def video_feature(size: tuple[int, int], fps: int) -> dict:
    return {"dtype": "video", "shape": [size[1], size[0], 3], "names": ["height", "width", "channels"],
            "info": {"video.height": size[1], "video.width": size[0], "video.codec": "h264", "video.pix_fmt": "yuv420p",
                     "video.fps": fps, "video.channels": 3, "has_audio": False, "video.g": GOP, "video.crf": CRF,
                     "is_depth_map": False}}


def column(pa, values: np.ndarray, dtype):
    if values.ndim == 1:
        return pa.array(values, dtype)
    return pa.FixedSizeListArray.from_arrays(pa.array(values.reshape(-1), dtype), values.shape[1])


def tracking_ok(pose: dict) -> bool:
    """capture_import.vet()'s tracking test: normal tracking, not relocalizing."""
    return pose.get("trackingState", "normal") == "normal" and pose.get("relocalizationState", "stable") == "stable"


def write_dataset(out: Path, fps: int, task: str, features: dict, columns: dict, image_stats: dict, keys: list[str],
                  n: int, robot_type: str = "human_capture") -> Path:
    """One-episode data parquet, meta/ (stats, tasks, episodes, info) for already-encoded videos; returns meta/."""
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    columns.update({"timestamp": np.arange(n) / fps, "frame_index": np.arange(n), "episode_index": np.zeros(n, int),
                    "index": np.arange(n), "task_index": np.zeros(n, int)})
    for key in ("timestamp",):
        features[key] = {"dtype": "float32", "shape": [1], "names": None}
    for key in ("frame_index", "episode_index", "index", "task_index"):
        features[key] = {"dtype": "int64", "shape": [1], "names": None}
    table = pa.table({key: column(pa, np.asarray(columns[key], float if features[key]["dtype"] == "float32" else np.int64),
                                  pa.float32() if features[key]["dtype"] == "float32" else pa.int64())
                      for key in features if features[key]["dtype"] != "video"})
    (out / "data" / "chunk-000").mkdir(parents=True)
    pq.write_table(table, out / "data" / f"{FILE}.parquet")

    all_stats = {**image_stats, **{key: stats(np.asarray(columns[key], float).reshape(n, -1))
                                   for key in features if features[key]["dtype"] != "video"}}
    meta = out / "meta"
    (meta / "episodes" / "chunk-000").mkdir(parents=True)
    (meta / "stats.json").write_text(json.dumps(all_stats, indent=2))
    pd.DataFrame({"task_index": [0]}, index=pd.Index([task], name="task")).to_parquet(meta / "tasks.parquet")
    episode = {"episode_index": [0], "tasks": [[task]], "length": [n], "data/chunk_index": [0], "data/file_index": [0],
               "dataset_from_index": [0], "dataset_to_index": [n]}
    for key in keys:
        episode.update({f"videos/{key}/chunk_index": [0], f"videos/{key}/file_index": [0],
                        f"videos/{key}/from_timestamp": [0.0], f"videos/{key}/to_timestamp": [n / fps]})
    for key, values in all_stats.items():
        episode.update({f"stats/{key}/{name}": [value] for name, value in values.items()})
    episode.update({"meta/episodes/chunk_index": [0], "meta/episodes/file_index": [0]})
    pq.write_table(pa.table(episode), meta / "episodes" / f"{FILE}.parquet")
    info = {"codebase_version": "v3.0", "fps": fps, "features": features, "total_episodes": 1, "total_frames": n,
            "total_tasks": 1, "chunks_size": 1000, "data_files_size_in_mb": 100, "video_files_size_in_mb": 200,
            "data_path": "data/chunk-{chunk_index:03d}/file-{file_index:03d}.parquet",
            "video_path": "videos/{video_key}/chunk-{chunk_index:03d}/file-{file_index:03d}.mp4",
            "robot_type": robot_type, "splits": {"train": "0:1"}}
    (meta / "info.json").write_text(json.dumps(info, indent=4))
    return meta


def export(capture: Path, out: Path, fps: int = 10, task: str = "unlabeled", long_side: int = 640,
           seconds: float | None = None, mentra: Path | None = None, clock_offset_s: float | None = None) -> dict:
    """clock_offset_s: Mentra epoch time plus it is iPhone epoch time; None = the clocks are taken to agree."""
    capture_id = capture.name
    root = ci.root_of(capture / "bundle" if (capture / "bundle").is_dir() else capture)
    found = ci.scan(root)
    posed = [f for f in found["frames"] if f["pose"] and isinstance(f["timestamp"], (int, float))]
    start = next((i for i, f in enumerate(posed) if tracking_ok(f["pose"])), len(posed))
    cut, posed = posed[:start], posed[start:]
    if len(posed) < 2:
        raise SystemExit(f"{root}: fewer than 2 video frames with a matched pose; problems: {found['problems']}")
    times = [f["timestamp"] for f in posed]
    end = times[-1] if seconds is None else min(times[-1], times[0] + seconds)
    count = int(math.floor((end - times[0]) * fps + 1e-9)) + 1
    targets = [times[0] + k / fps for k in range(count)]
    picks = [ci._nearest(times, list(range(len(posed))), t)[0] for t in targets]
    frames = [posed[p] for p in picks]
    third_dt = np.array([f["timestamp"] - t for f, t in zip(frames, targets)])
    third_valid = np.array([tracking_ok(f["pose"]) and abs(dt) <= 1 / fps for f, dt in zip(frames, third_dt)], float)
    if not third_valid.all():
        print(f"warning: {int((third_valid == 0).sum())} of {count} rows have limited tracking or fill a gap "
              f"(largest {np.abs(third_dt).max():.2f} s); third_valid = 0 marks them", file=sys.stderr)

    segment = next(s for s in found["segments"] if s.get("width"))
    rotation = segment.get("rotation") or 0
    sensor = (segment["width"], segment["height"])
    upright = sensor[::-1] if rotation % 180 == 90 else sensor
    scale = long_side / max(upright)
    size = (even(upright[0] * scale), even(upright[1] * scale))

    out.mkdir(parents=True, exist_ok=True)
    for stale in ("data", "videos", "meta"):
        shutil.rmtree(out / stale, ignore_errors=True)
    keys = ["observation.images.third"]
    features = {"observation.images.third": video_feature(size, fps)}
    enc = Encoder(out / "videos" / keys[0] / f"{FILE}.mp4", size, fps)
    for movie in dict.fromkeys(f["movie"] for f in frames):  # capture order; picks never go backwards
        wanted = [f["index"] for f in frames if f["movie"] == movie]
        repeats = {index: wanted.count(index) for index in wanted}
        for index, image in zip(sorted(repeats), decode(movie, sorted(repeats), size)):
            for _ in range(repeats[index]):
                enc.write(image)
    image_stats = {keys[0]: enc.close()}

    state = states([f["pose"] for f in frames])
    action = actions(state)
    columns = {"observation.state": state, "action": action, "action_valid": action_valid(action, third_valid, fps),
               "third_dt_s": third_dt, "third_valid": third_valid}  # shape [1] = a plain scalar column, as LeRobot reads it
    features["observation.state"] = feature("float32", ["x", "y", "z", "qx", "qy", "qz", "qw"])
    features["action"] = feature("float32", ["dx", "dy", "dz", "dqx", "dqy", "dqz", "dqw"])
    features["third_dt_s"] = feature("float32", ["dt_s"])
    features["third_valid"] = feature("float32", ["valid"])
    features["action_valid"] = feature("float32", ["valid"])

    run = found["run"]
    started = run.get("startedAt")
    wall0 = started + ci.APPLE_EPOCH if isinstance(started, (int, float)) else None
    first_stamp = next((f["timestamp"] for f in found["frames"] if isinstance(f["timestamp"], (int, float))), times[0])
    ego_report = None
    if mentra is not None:
        if wall0 is None:
            raise SystemExit("the capture's run.json has no startedAt: cannot line it up with the Mentra run")
        mentra_root = ci.root_of(mentra)
        jpegs, hands = mentra_clock(mentra_root)
        offset = clock_offset_s or 0.0
        # ponytail: iPhone wall time = run.startedAt + (frame time - first frame time); startedAt is set a few
        # ms before the first frame, an error well under one Mentra JPEG interval. mentra_align.py can refine it.
        wall = [wall0 + (f["timestamp"] - first_stamp) - offset for f in frames]  # on the Mentra clock
        jpeg_times, hand_times = [f["t"] for f in jpegs], [h["t"] for h in hands]
        ego_size = (even(1280 * long_side / 1280), even(720 * long_side / 1280))
        features["observation.images.ego"] = video_feature(ego_size, fps)
        keys.append("observation.images.ego")
        enc = Encoder(out / "videos" / keys[1] / f"{FILE}.mp4", ego_size, fps)
        cache, valid, hand_rows = {}, [], []
        black = np.zeros((ego_size[1], ego_size[0], 3), np.uint8)
        for t in wall:
            jpeg = nearest(jpegs, jpeg_times, t, EGO_TOLERANCE_S)
            if jpeg and jpeg["frameId"] not in cache:
                cache.clear()  # frames come in time order: only the latest JPEG is ever reused
                cache[jpeg["frameId"]] = picture(jpeg["path"], ego_size)
            enc.write(cache[jpeg["frameId"]] if jpeg else black)
            record = nearest(hands, hand_times, t, HAND_TOLERANCE_S)
            vector = hand_vector(record) if record else np.full(84, np.nan)
            hand_rows.append(vector)
            valid.append([jpeg is not None, not np.isnan(vector[:42]).all(), not np.isnan(vector[42:]).all()])
        image_stats[keys[1]] = enc.close()
        columns["observation.hands.ego_2d"] = np.array(hand_rows)
        columns["ego_valid"] = np.array(valid, float)
        features["observation.hands.ego_2d"] = feature(
            "float32", [f"{side}.{joint}.{axis}" for side in ("left", "right") for joint in HAND_JOINTS for axis in "xy"])
        features["ego_valid"] = feature("float32", ["image", "left_hand", "right_hand"])
        ego_report = {"run": mentra_root.name, "device": json.loads((mentra_root / "manifest.json").read_text()).get("device")
                      if (mentra_root / "manifest.json").is_file() else None,
                      "clock_offset_s": offset, "clock_offset_source": "assumed 0" if clock_offset_s is None else "given",
                      "clock": "mentra_retarget.clock: frameId after its second's first frameId at that second's rate "
                               "(the run's median rate before a stall); stamps taken as truncated whole seconds",
                      "ambiguous_hand_records": sum(sides(h)[1] for h in hands),
                      "image_tolerance_s": EGO_TOLERANCE_S,
                      "hand_tolerance_s": HAND_TOLERANCE_S, "frames_with_image": int(sum(v[0] for v in valid)),
                      "frames_with_hand": int(sum(v[1] or v[2] for v in valid)),
                      "hands_units": "pixels of the 1280x720 Mentra frame, origin top left",
                      "poses": "Mentra poses.jsonl is a placeholder and is not exported"}

    n = count
    meta = write_dataset(out, fps, task, features, columns, image_stats, keys, n)

    pose = frames[0]["pose"]
    coded = size[::-1] if rotation % 180 == 90 else size  # the video's size before the upright turn
    k = ci.turn_camera(ci.scale_k(ci.intrinsic(pose), coded[0] / sensor[0], coded[1] / sensor[1]),
                       ci.opencv_w2c(pose), coded, rotation // 90)[0] if isinstance(pose.get("intrinsics"), dict) else None
    provenance = {
        "synthetic": False, "capture_id": capture_id, "run_id": run.get("id"), "device": ci._device(root),
        "source_app": "capture-app-ios", "world_frame": "ARKit session world of this capture (one per session)",
        "handedness": "right", "up": [0, 1, 0], "up_source": "arkit_gravity", "units": "metres",
        "state": "ARKit camera-to-world [x,y,z,qx,qy,qz,qw]; camera x right, y up, looks down -Z on the sensor image",
        "action": "proxy action: camera (head/body) motion to the next step, [dx,dy,dz] world metres + "
                  "q_t^-1*q_t+1 camera-frame quaternion; not robot joints",
        "third_camera": {"sensor_size": list(sensor), "rotation_cw_deg": rotation, "video_size": list(size),
                         "K_video_first_frame": k, "K_note": "pixels of the exported upright video, pixel centres at integers"},
        "time": {"fps": fps, "t0_device_uptime_s": times[0], "t0_wall_epoch_s": wall0 and wall0 + times[0] - first_stamp,
                 "max_abs_third_dt_s": float(np.abs(third_dt).max()), "seconds_exported": n / fps,
                 "cut_at_start_tracking_not_normal": {"frames": len(cut), "seconds": times[0] - cut[0]["timestamp"] if cut else 0.0},
                 "rows_third_invalid": np.flatnonzero(third_valid == 0).tolist(),
                 "rows_action_invalid": np.flatnonzero(columns["action_valid"] == 0).tolist(),
                 "seconds_available": times[-1] - times[0]},
        "source_frames": [{"movie": f["movie"].name, "index": f["index"], "frame_id": f["frame_id"]} for f in frames],
        "capture_problems": found["problems"], "ego": ego_report,
        "exporter": "augur local/lerobot_export.py, layout checked against lerobot 0.6.1 (codebase v3.0)",
    }
    (meta / "augur_provenance.json").write_text(json.dumps(provenance, indent=1))
    return {"frames": n, "size": size, "features": list(features), "out": str(out)}


STALL_S = 1.5  # whole-second stamps: up to ~1 s of disagreement is rounding, not a stall
MENTRA_FPS = 8  # the hand estimator's rate: hand_arm_poses frameId steps have median 3-4 stream frames (~8 Hz)
HAND_NAMES = ["x", "y", "z", "qx", "qy", "qz", "qw", "open"]
ARM_NAMES = ["shoulder_azimuth", "shoulder_elevation", "elbow_flexion", "swivel", "elbow_x", "elbow_y", "elbow_z"]


def export_mentra(run: Path, out: Path, recon: Path | None, fps: int = MENTRA_FPS, task: str = "unlabeled",
                  long_side: int = 640, hand_scale: float = 1.0, hand_scale_source: str = "canonical adult hand (1.0)",
                  evaluation: dict | None = None) -> dict:
    """One Mentra Live run (no iPhone) -> one LeRobot episode at `fps` rows on the stream clock
    (frameId / STREAM_FPS), from the first to the last JPEG. Per row: the latest real JPEG (sample-and-hold,
    ego_image_fresh = 1 on the one row nearest each JPEG), the head pose interpolated between the SfM job's
    posed JPEGs, and the nearest hand sample within half a row per side (never interpolated).

    observation.state = head_link pose in the job world [x,y,z,qx,qy,qz,qw] (REP-103 axes at the camera
    centre) + per hand the measured claw [x,y,z (head frame, REP-103), qx,qy,qz,qw, open 0-1].
    action[k] = per hand the claw target of row k+1 [same 8 + grasp] + arm chain of row k+1 (4 human arm
    angles, rad, + elbow in the head frame). NaN where not measured; the *_valid columns are the masks."""
    import tempfile

    import cv2
    import mentra_arm as ma
    import mentra_retarget as mr

    out.mkdir(parents=True, exist_ok=True)
    for stale in ("data", "videos", "meta"):
        shutil.rmtree(out / stale, ignore_errors=True)
    with tempfile.TemporaryDirectory(prefix="mentra-vla-") as temp:
        root = mr.find_root(run, Path(temp) / "run")
        claw = mr.process(root, Path(temp) / "claw", hand_scale=hand_scale, recon=recon, lens=True)
        arm = ma.process(root, Path(temp) / "arm", recon=recon, hand_scale=hand_scale, hand_scale_source=hand_scale_source, lens=True)
        claws = [json.loads(line) for line in (Path(temp) / "claw" / "claw_actions.jsonl").read_text().splitlines()]
        arms = {(r["frame_id"], r["hand"]): r for r in map(json.loads, (Path(temp) / "arm" / "arm_chain.jsonl").read_text().splitlines())}
        ids, c2ws, world = mr.load_sfm(recon, root) if recon else ([], [], {"no_poses": "no SfM job given"})
        jpegs = sorted((f for f in mi._frames(root) if Path(f["path"]).is_file()), key=lambda f: f["frameId"])
        if len(jpegs) < 2:
            raise SystemExit(f"{root}: fewer than 2 JPEGs")
        manifest = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").is_file() else {}
        detections = root / "detections.jsonl"
        if detections.is_file():  # kept by the user's choice: the phone app's YOLO11m boxes, as recorded
            (out / "meta").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(detections, out / "meta" / "detections.jsonl")

        step = mr.STREAM_FPS / fps  # stream frames per row
        f0 = jpegs[0]["frameId"]
        n = int(round((jpegs[-1]["frameId"] - f0) / step)) + 1  # the last JPEG gets its own row
        fk = f0 + step * np.arange(n)
        jpeg_ids = [f["frameId"] for f in jpegs]
        ego_size = (even(long_side), even(long_side * 720 / 1280))
        enc = Encoder(out / "videos" / "observation.images.ego" / f"{FILE}.mp4", ego_size, fps)
        latest = [bisect.bisect_right(jpeg_ids, f + step / 2) - 1 for f in fk]
        fresh_row = {j: int(round((jpeg_ids[j] - f0) / step)) for j in range(len(jpegs))}
        cache = {}
        for j in latest:
            if j not in cache:  # cv2, not ffmpeg: JPEG decode + area resize
                cache = {j: cv2.resize(cv2.imread(str(jpegs[j]["path"]))[:, :, ::-1], ego_size, interpolation=cv2.INTER_AREA)}
            enc.write(cache[j])
        image_stats = {"observation.images.ego": enc.close()}
        fresh = np.array([fresh_row[j] == k for k, j in enumerate(latest)], float)
        age = np.array([(f - jpeg_ids[j]) / mr.STREAM_FPS for f, j in zip(fk, latest)])

        # Stream stalls: the frameId clock stops while the phone's whole-second stamps go on. A gap the stamps
        # say is > STALL_S longer than its frameIds is a stall where the stream resumes (frameId f2).
        stamped = sorted((r["frameId"], mi._epoch(r.get("timestamp"))) for r in jpegs + list(ci._jsonl(root / "hand_arm_poses.jsonl"))
                         if isinstance(r.get("frameId"), int) and mi._epoch(r.get("timestamp")) is not None)
        stalls = [(f2, round(s2 - s1 - (f2 - f1) / mr.STREAM_FPS, 1)) for (f1, s1), (f2, s2) in zip(stamped, stamped[1:])
                  if s2 - s1 - (f2 - f1) / mr.STREAM_FPS > STALL_S]
        stall_after = np.array([any(f < g <= f + step for g, _ in stalls) for f in fk], float)  # row k+1 is not the next moment

        head = np.full((n, 7), np.nan)
        head_valid = np.zeros((n, 3))  # valid, interpolated, far (> ~0.5 s from a posed JPEG)
        head_near = np.full(n, np.nan)
        for k, f in enumerate(fk):
            h = mr.head_at(ids, c2ws, f) if ids else None
            if h:
                q = quat_xyzw(h["c2w"][:3, :3] @ mr.CAM_TO_ROS.T)  # head_link (REP-103 axes) in the world
                if k and not np.isnan(head[k - 1, 3]) and q @ head[k - 1, 3:] < 0:
                    q = -q
                head[k] = [*h["c2w"][:3, 3], *q]
                across = any(h["between"][0] < g <= h["between"][1] for g, _ in stalls)  # pose bracket spans a stall
                head_valid[k] = [1, h["interpolated"] and h["near"] > step / 2, h["far"] or across]
                head_near[k] = h["near"] / mr.STREAM_FPS

        by_side = {"left": [], "right": []}
        for r in claws:
            if r["hand"] in by_side:
                by_side[r["hand"]].append(r)
        hand = np.full((n, 2, 8), np.nan)
        act = np.full((n, 2, 16), np.nan)  # next row's claw (8) + grasp + arm (7)
        here = np.full((n, 2, 16), np.nan)
        valid = np.zeros((n, 4))  # left claw, right claw, left arm, right arm (this row's sample)
        dt = np.full((n, 2), np.nan)
        used = 0
        for s, side in enumerate(("left", "right")):
            rows = by_side[side]
            fids = np.array([r["frame_id"] for r in rows], float)
            for k, f in enumerate(fk):
                if not len(fids):
                    break
                i = int(np.argmin(np.abs(fids - f)))
                if abs(fids[i] - f) > step / 2:
                    continue
                r, a = rows[i], arms.get((rows[i]["frame_id"], side)) or {}
                used += 1
                dt[k, s] = (fids[i] - f) / mr.STREAM_FPS
                if r["valid"]:
                    hand[k, s] = [*r["pos_ros"], *r["quat_ros"], r["gripper_open_0_1"]]
                    here[k, s, :9] = [*hand[k, s], float(r["grasp"])]
                    valid[k, s] = 1
                if a.get("valid") and a.get("reach_ok"):
                    ang = a["angles"]
                    here[k, s, 9:] = [*(ang[key]["rad"] if ang[key]["valid"] else np.nan for key in ARM_NAMES[:4]),
                                      *a["joints"]["elbow"]["ros"]]
                    valid[k, 2 + s] = 1
        act[:-1] = here[1:]
        action_valid = np.zeros((n, 4))
        action_valid[:-1] = valid[1:]
        action_valid[stall_after == 1] = 0

    features = {"observation.images.ego": video_feature(ego_size, fps)}
    columns = {"observation.state": np.concatenate([head, hand.reshape(n, -1)], 1), "action": act.reshape(n, -1),
               "head_pose_valid": head_valid, "head_pose_near_s": head_near, "hand_valid": valid, "action_valid": action_valid,
               "hand_dt_s": dt, "ego_image_fresh": fresh, "ego_image_age_s": age, "stream_stall_after": stall_after}
    names = {"observation.state": ["head.x", "head.y", "head.z", "head.qx", "head.qy", "head.qz", "head.qw"]
                                  + [f"{side}.{x}" for side in ("left", "right") for x in HAND_NAMES],
             "action": [f"{side}.{x}" for side in ("left", "right") for x in HAND_NAMES + ["grasp"] + ARM_NAMES],
             "head_pose_valid": ["valid", "interpolated", "far"], "head_pose_near_s": ["s"],
             "hand_valid": ["left_claw", "right_claw", "left_arm", "right_arm"],
             "action_valid": ["left_claw", "right_claw", "left_arm", "right_arm"], "hand_dt_s": ["left", "right"],
             "ego_image_fresh": ["fresh"], "ego_image_age_s": ["s"], "stream_stall_after": ["stall"]}
    features.update({key: feature("float32", names[key]) for key in columns})
    meta = write_dataset(out, fps, task, features, columns, image_stats, ["observation.images.ego"], n, robot_type="human_mentra_ego")

    posed = head_valid[:, 0] == 1
    hand_any = valid[:, :2].any(1)
    gaps = np.diff(ids) / mr.STREAM_FPS if len(ids) > 1 else np.array([np.nan])
    run_gaps = np.diff(np.flatnonzero(hand_any)) / fps if hand_any.sum() > 1 else np.array([np.nan])
    summary = {"rows": n, "seconds": round(n / fps, 2), "jpegs": len(jpegs), "hand_samples": len(claws), "hand_samples_used": used,
               "claw_valid_fraction": [round(float(valid[:, s].mean()), 3) for s in (0, 1)],
               "rows_with_a_valid_claw": round(float(hand_any.mean()), 3),
               "arm_valid_fraction": [round(float(valid[:, 2 + s].mean()), 3) for s in (0, 1)],
               "head_valid_fraction": round(float(posed.mean()), 3),
               "head_interpolated_fraction": round(float(head_valid[posed, 1].mean()), 3) if posed.any() else None,
               "head_far_fraction": round(float(head_valid[posed, 2].mean()), 3) if posed.any() else None,
               "max_posed_jpeg_gap_s": round(float(np.nanmax(gaps)), 2) if len(ids) > 1 else None,
               "max_gap_between_valid_claw_rows_s": round(float(np.nanmax(run_gaps)), 2),
               "stream_stalls": len(stalls), "stall_seconds_lost": round(sum(x for _, x in stalls), 1),
               "action_valid_fraction": [round(float(action_valid[:, s].mean()), 3) for s in range(4)]}
    # Stream clock vs the JPEGs' whole-second phone stamps: the frameId clock pauses when the stream stalls.
    stamps = [(f["frameId"], mi._epoch(f.get("timestamp"))) for f in jpegs if mi._epoch(f.get("timestamp")) is not None]
    drift = [(fid - stamps[0][0]) / mr.STREAM_FPS - (t - stamps[0][1]) for fid, t in stamps]
    provenance = {
        "synthetic": False, "mentra_only": True,
        "what": "First-person Mentra Live capture of a worker: head pose in a world frame plus per-hand 2-finger claw targets "
                "and human arm-chain estimates, for humanoid VLA training. No iPhone data is fused in.",
        "run_id": manifest.get("session") or root.name, "device": manifest.get("device"), "source_app": manifest.get("source", "mentra-live"),
        "phone": manifest.get("phone"), "hand_estimator": claw["provenance"].get("estimator"),
        "world_frame": world.get("world") or world.get("no_poses"), "handedness": "right", "up": [0, 1, 0],
        "up_source": world.get("up_source"), "units": "metres (world scale: see scale), radians, seconds",
        "scale": "DA3 metric-depth ESTIMATE (scale_source da3_estimate), not metric ground truth: no measured length checked it; "
                 "earlier Mentra jobs measured ~30% short against counter and eye height. World positions scale with it; "
                 "head-frame hand targets do not (their depth comes from the hand-size prior).",
        "gravity": f"world +Y up from the job's level_rotation, source '{world.get('up_source')}' (floor_plane: RANSAC floor normal; "
                   "camera_roll: perpendicular to every camera x axis). Not an IMU.",
        "sfm_job": {k: world.get(k) for k in ("job_id", "pose_source", "quality", "holdout_psnr", "sfm_fallback", "frame_mapping",
                                             "sfm_reprojection_px", "interpolation_check", "no_poses")},
        "frames": {"fitted_posed_jpeg_frame_ids": world.get("fitted_frame_ids"), "holdout_jpeg_frame_ids": world.get("holdout_frame_ids"),
                   "sfm_unposed_jpeg_frame_ids": world.get("unposed_frame_ids"),
                   "note": "only fitted views have a published camera: held-out, unposed and never-picked JPEGs get an interpolated "
                           "head pose like any other row. Held-out frames were never fitted by the splat; their images are in "
                           "this episode's video like every other JPEG."},
        "time": {"clock": f"row k is stream frame {f0} + k x {round(step, 4)} (frameId / {mr.STREAM_FPS} fps); timestamp = k / {fps}",
                 "fps": fps, "fps_choice": f"{fps} Hz = the hand estimator's rate (median frameId step 3-4 at {mr.STREAM_FPS} fps); "
                                           "state/action are measured at that rate, the JPEGs at ~1 Hz",
                 "first_frame_id": int(f0), "t0_epoch_s": stamps[0][1] if stamps else None,
                 "stream_clock_minus_phone_stamps_s": [round(min(drift), 2), round(max(drift), 2)] if drift else None,
                 "stream_note": "frameId stops while the glasses stream stalls, so stream time runs behind wall time by the "
                                "range above; phone stamps are whole seconds",
                 "stalls": {"rule": f"stamps say > {STALL_S} s more than the frameIds between two records", "count": len(stalls),
                            "seconds_lost": round(sum(x for _, x in stalls), 1),
                            "resume_frame_id_and_seconds": stalls,
                            "masking": "stream_stall_after = 1 on the row before a stall; its action_valid is 0 (row k+1 is not "
                                       "the next moment) and head poses interpolated across a stall are flagged far"}},
        "images": {"key": "observation.images.ego", "source": "the run's own JPEGs (1280x720, resized), ~1 per second",
                   "sample_and_hold": "LeRobot decodes one video frame per row, so a row without a new JPEG repeats the latest one: "
                                      "repeated, never synthesised. ego_image_fresh = 1 on the one row nearest each JPEG; "
                                      "ego_image_age_s = row time minus that JPEG's stream time (>= -half a row)",
                   "fresh_rows": int(fresh.sum()), "lens": mr.LENS,
                   "lens_note": "video frames are the raw (distorted) images; hand geometry used the undistorted joints"},
        "state": {"head": "head_link = REP-103 axes (x forward, y left, z up) at the camera centre, pose in the world frame; "
                          "slerp/lerp between the two posed JPEGs around the row (frameId clock), at most "
                          f"{mr.HEAD_MAX_SPAN_FRAMES} stream frames apart, else NaN",
                  "hand": "measured claw of the hand sample nearest the row (within half a row): position and gripper axes in "
                          "head_link (REP-103), open 0-1 = thumb-index aperture / 0.10 m. Gripper frame: origin between thumb and "
                          "index tips, +Y closing, +Z approach"},
        "action": {"definition": "per hand the measured claw target and arm chain of the NEXT row (k+1), each in that row's head_link "
                                 "frame; compose with the head poses in observation.state to change frames",
                   "claw": "x y z qx qy qz qw open grasp (grasp = hysteresis on open: closed below 0.3, open above 0.45)",
                   "arm": "shoulder_azimuth/elevation, elbow_flexion, swivel (rad, torso frame, mentra_arm.py) + elbow xyz in "
                          "head_link: a HUMAN arm estimate from a canonical 1.70 m body, shoulders never seen; elbow from the "
                          "elbow-down prior when Vision gives no 2D elbow. Retarget onto a robot with its own IK",
                   "rows_with_arm_beyond_reach": "arm values are NaN (arm mask 0) when the wrist lies beyond the canonical arm"},
        "masks": {"hand_valid": "this row's claw / arm sample passed every gate", "action_valid": "hand_valid of row k+1",
                  "head_pose_valid": "valid, interpolated (more than half a row from a posed JPEG), far (> ~0.5 s from one, "
                                     "or interpolated across a stream stall)",
                  "stream_stall_after": "1 = the stream stalled between this row and the next",
                  "head_pose_near_s": "stream seconds to the nearest posed JPEG", "hand_dt_s": "hand sample time minus row time"},
        "hand_depth": {"method": f"PnP of 6 palm joints against the canonical adult palm (ANSUR II / Buryanov & Kotiuk) times "
                                 f"hand scale {hand_scale}: {hand_scale_source}",
                       "error": "depth and head-frame position scale with the wearer's true hand size. With the canonical hand "
                                "that is ~10-15% (adult hand-size spread); a MediaPipe-derived scale is itself a learned "
                                "monocular prior, so the residual size error is unknown, not zero. Plus the palm fit's own "
                                "noise (still-hand jitter below); the solved lens removes the focal-length error"},
        "smoothing": claw.get("smoothing"),
        "hand_samples_head_interpolated_rows": np.flatnonzero(hand_any & (head_valid[:, 1] == 1)).tolist(),
        "hand_samples_head_far_rows": np.flatnonzero(hand_any & (head_valid[:, 2] == 1)).tolist(),
        "claw_summary": {k: claw["summary"].get(k) for k in ("valid_fraction", "rejections", "still_hand_jitter",
                                                              "still_hand_jitter_smoothed", "quality_p50_p90")},
        "arm_summary": {k: arm["summary"].get(k) for k in ("valid_fraction", "rejections", "reach_failures", "elbow_source", "gravity_source")},
        "detections": {"file": "meta/detections.jsonl" if detections.is_file() else None,
                       "what": "the run's detections.jsonl as recorded: object boxes in the decoded frame's pixels, one line "
                               "per frame named on the line; not used for any state or action",
                       "detector": "Ultralytics YOLO11m (Core ML), run by the phone app", "license": "AGPL-3.0"},
        "not_included": "the placeholder poses.jsonl",
        "summary": summary, "label_evaluation": evaluation,
        "exporter": "augur local/lerobot_export.py --mentra-only (mentra_retarget.py + mentra_arm.py), lerobot v3.0 layout",
    }
    (meta / "augur_provenance.json").write_text(json.dumps(provenance, indent=1))
    return {"out": str(out), **summary}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("capture", type=Path, help="capture dir (/data/local/captures/<id>) or an unpacked run folder; "
                        "with --mentra-only, the Mentra run (folder or zip)")
    parser.add_argument("out", type=Path)
    parser.add_argument("--fps", type=int, help=f"rows per second (default 10; {MENTRA_FPS} with --mentra-only)")
    parser.add_argument("--mentra-only", action="store_true", help="export a Mentra run alone (no iPhone capture)")
    parser.add_argument("--hand-scale", type=float, default=1.0, help="with --mentra-only: wearer's hand / canonical adult hand")
    parser.add_argument("--evaluation", type=Path, help="with --mentra-only: JSON of measured label quality, kept in the provenance")
    parser.add_argument("--hand-scale-source", default="canonical adult hand (1.0)", help="where --hand-scale came from (provenance)")
    parser.add_argument("--recon", type=Path, help="with --mentra-only: the run's Augur SfM job reconstruction.json "
                        "(request.json + inputs/ beside it) for head poses")
    parser.add_argument("--task", default="unlabeled")
    parser.add_argument("--long-side", type=int, default=640)
    parser.add_argument("--seconds", type=float, help="export only the first N seconds")
    parser.add_argument("--mentra", type=Path, help="unpacked Mentra Live run recorded at the same time")
    parser.add_argument("--mentra-clock-offset", type=float, help="seconds to add to Mentra epoch time to get iPhone epoch time")
    args = parser.parse_args()
    if args.mentra_only:
        print(json.dumps(export_mentra(args.capture, args.out, args.recon, args.fps or MENTRA_FPS, args.task, args.long_side,
                                       args.hand_scale, args.hand_scale_source,
                                       json.loads(args.evaluation.read_text()) if args.evaluation else None)))
        return
    args.fps = args.fps or 10
    print(json.dumps(export(args.capture, args.out, args.fps, args.task, args.long_side, args.seconds, args.mentra,
                            args.mentra_clock_offset)))


if __name__ == "__main__":
    main()
