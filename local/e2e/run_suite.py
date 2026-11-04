#!/usr/bin/env python3
"""Ground-truth end-to-end suite: synthetic iOS capture -> running Augur server -> scored Gaussian world.

For each scenario: generate the capture (make_synthetic_capture.py; cached under --out), upload it
(PUT /captures/<name>), check the capture summary against ground truth, create the spatial job
(POST /captures/<id>/jobs/spatial), check the frames and cameras the importer chose, wait for the
job, then score it: held-out PSNR from reconstruction.json "evaluation", geometry of scene.ply
against the true scene in metres with no alignment of any kind (ARKit poses are metric and the
world must be ARKit's), plus camera centre, scale and up-axis errors. Prints a table, writes
<out>/report.json, exits 1 if any scenario misses a threshold.

    /mnt/models/venv/bin/python local/e2e/run_suite.py --scenario upright_small      (in the augur container)
    ... --scenario all | --summary-only (upload + summary check, no GPU job) | --base-url | --key
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_synthetic_capture as m  # noqa: E402

# Pass bars. "default" applies to every scenario; a scenario entry overrides single values.
# ponytail: set from reasoning about the synthetic scene, not yet from GPU runs; the first green
# run of the LiDAR pipeline is the baseline to tighten them against.
THRESHOLDS = {
    "default": {
        # Importer: no input may come from a frame whose ARKit pose is not trustworthy (limited,
        # relocalizing, drifted > 5 cm / 1 deg) or that the writer dropped.
        "bad_inputs_max": 0,
        # ... nor one smeared over 3 px by a hand shake during its 1/60 s exposure (at 640 px wide;
        # the same shake is ~20 px on the real 3840 px video). The sharpness picker should avoid them.
        "blurred_inputs_max": 0,
        # Each input image, projected through its own request.json camera, must show the true
        # albedo of ground-truth points: a correct camera scores ~3-8 (HEVC + JPEG), a camera
        # that is turned, transposed or a frame off scores 40+.
        "input_colour_err_max": 15.0,
        # Inputs must be upright (image down = world down). Sideways frames are what collapsed the
        # real capture's DA3 fit; the self-test shows the colour check above fails for a wrong turn.
        "inputs_upright_min": 1.0,
        # Held-out views (the job's own "evaluation"). The collapsed real capture scored 17 dB on view 0
        # and 5-12 dB elsewhere; an unlit, exactly-posed synthetic room must clear 20 dB on average,
        # and no single view may fall to the collapse level.
        "holdout_psnr_min": 20.0,
        "holdout_view_psnr_min": 15.0,
        # scene.ply against the true walls, metres, no alignment. LiDAR here is exact to 0.5 mm and
        # the worker voxels at 2 cm, so 3 cm median / 8 cm p90 leaves room for edges only.
        "acc_median_m_max": 0.03,
        "acc_p90_m_max": 0.08,
        # Share of true surface points (seen by fitted frames within 5 m, the LiDAR range the worker
        # keeps) that have a reconstructed point within 5 cm.
        "recall_5cm_min": 0.6,
        # Cameras in reconstruction.json against the true ones, no alignment: they are ARKit's poses
        # passed through, so anything beyond float noise and drift-free VIO means a frame bug.
        "cam_center_err_m_max": 0.05,
        "scale_err_max": 0.02,
        "up_err_deg_max": 2.0,
    },
    # Noisy, holey LiDAR (1 cm + 1% sigma): geometry may be a little looser.
    "depth_noise": {"acc_median_m_max": 0.04, "acc_p90_m_max": 0.12},
    # 21 m through two rooms, closest to the real 32 m walk that collapsed: a larger scene, fewer
    # views per wall.
    "corridor_walk": {"holdout_psnr_min": 18.0, "holdout_view_psnr_min": 14.0, "recall_5cm_min": 0.5},
}
# Spatial-job options per scenario (POST /captures/<id>/jobs/spatial body); geometry is left to the
# importer, which must pick "lidar" for these depth-carrying captures.
JOBS = {"upright_small": {"fit_frames": 40, "optimization_steps": 1000}}  # the smoke test: a few GPU minutes
EXPECTED_GEOMETRY = "lidar"
POLL_S = 15


class Server:
    def __init__(self, base: str, key: str | None):
        self.base, self.key = base.rstrip("/"), key

    def call(self, method: str, path: str, body=None, length: int | None = None, timeout: float = 600):
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        if length is not None:
            headers["Content-Length"] = str(length)  # the capture upload streams from a file
        request = urllib.request.Request(self.base + path, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = response.read()
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{method} {path}: HTTP {error.code} {error.read()[:400]!r}") from None
        return json.loads(data) if data[:1] in (b"{", b"[") else data


# ---- generation ---------------------------------------------------------------------------------

def capture_for(name: str, out: Path, regenerate: bool) -> tuple[Path, dict]:
    """The scenario's zip and ground truth, regenerated only when its knobs changed."""
    truth_path = out / name / "ground_truth.json"
    knobs = json.loads(json.dumps({**m.knobs_for(name), "path": [list(p) for p in m.knobs_for(name)["path"]]}))
    if truth_path.is_file() and not regenerate:
        truth = json.loads(truth_path.read_text())
        if truth["knobs"] == knobs and (out / name / truth["zip"]).is_file():
            return out / name / truth["zip"], truth
    for old in (out / name).glob("*.zip"):
        old.unlink()
    print(f"[{name}] generating the synthetic capture (CPU, a few minutes for the long ones)", flush=True)
    made = m.make_capture(name, out / name)
    return made["zip"], json.loads(made["ground_truth"].read_text())


# ---- checks -------------------------------------------------------------------------------------

def summary_problems(summary: dict, truth: dict) -> list[str]:
    """Every field of the server's capture summary that disagrees with the ground truth."""
    width, height = truth["size"]
    want = {"run_id": truth["run_id"], "duration_s": round(truth["run"]["endedAt"] - truth["run"]["startedAt"], 3),
            "streams": ["video", "depth", "imu", "audio", "mesh", "metadata"],
            "video": {"segments": truth["segments"], "frames": truth["video_frames"], "width": width,
                      "height": height, "rotation": truth["rotation"]},
            "poses": truth["poses"], "posed_frames": truth["video_frames"], "has_poses": True, "has_intrinsics": True,
            "has_depth": True, "depth_frames": truth["depth_frames"], "imu_samples": truth["imu_samples"],
            "has_mesh": True, "has_audio": True, "problems": []}
    return [f"summary.{k}: got {summary.get(k)!r}, want {v!r}" for k, v in want.items() if summary.get(k) != v]


def bad_input(frame: dict) -> str | None:
    if frame["segment"] is None or frame["dropped"]:
        return "not in any movie"
    if frame["tracking"] != "normal":
        return f"tracking {frame['tracking']}/{frame['reason']}"
    if frame["pose_error_m"] > 0.05 or frame["pose_error_deg"] > 1.0:
        return f"ARKit pose off by {frame['pose_error_m']:.2f} m / {frame['pose_error_deg']:.1f} deg (drift)"
    return None


def project_cv(points: np.ndarray, w2c: np.ndarray, K: np.ndarray):
    cam = points @ w2c[:3, :3].T + w2c[:3, 3]
    with np.errstate(divide="ignore", invalid="ignore"):
        return K[0, 0] * cam[:, 0] / cam[:, 2] + K[0, 2], K[1, 1] * cam[:, 1] / cam[:, 2] + K[1, 2], cam[:, 2]


def check_inputs(server: Server, job: dict, request: dict, truth: dict) -> dict:
    """The importer's choices against the truth: which frames, and whether each image agrees with
    the camera it was sent with (a turned, transposed or off-by-one frame cannot)."""
    frames = {f["frame_id"]: f for f in truth["frames"]}
    points = np.array(truth["points"], dtype=np.float64)
    prefix = f"spatial-jobs/{job['job_id']}"
    names = [url.rsplit("/", 1)[1] for url in request["image_urls"]]
    bad, blurred, errors, upright = [], [], [], []
    for n, (chosen, name) in enumerate(zip(job["frames"], names)):
        truth_frame = frames.get(chosen["frame_id"])
        reason = "unknown frame id" if truth_frame is None else bad_input(truth_frame)
        if reason:
            bad.append(f"input {n} (frame {chosen['frame_id']}): {reason}")
            continue
        if truth_frame["blur_px"] > 3:
            blurred.append(f"input {n} (frame {chosen['frame_id']}): motion blur {truth_frame['blur_px']:.0f} px")
        if not request.get("extrinsics"):
            continue
        w2c, K = np.array(request["extrinsics"][n], dtype=np.float64), np.array(request["intrinsics"][n], dtype=np.float64)
        upright.append(w2c[1, 1] < -0.5)  # the camera's image-down axis points down the world's Y
        image = np.asarray(Image.open(io.BytesIO(server.call("GET", f"/files/{prefix}/inputs/{name}"))).convert("RGB"))
        mine = points[points[:, 6] == chosen["frame_id"]]
        u, v, z = project_cv(mine[:, :3], w2c, K)
        seen = m.sample(image, np.where(z > 0, u, -1), v)
        error = np.abs(seen - mine[:, 3:6]).mean(axis=1)
        errors.append(float(np.median(error[np.isfinite(error)])) if np.isfinite(error).sum() > len(mine) // 2 else 255.0)
    return {"inputs": len(names), "bad_inputs": len(bad), "bad_input_reasons": bad[:10],
            "blurred_inputs": len(blurred), "blurred_input_reasons": blurred[:10],
            "input_colour_err": round(max(errors), 1) if errors else None,
            "inputs_upright": round(float(np.mean(upright)), 3) if upright else None}


def read_ply(data: bytes) -> np.ndarray:
    """The vertex element of a binary little-endian PLY as a structured array."""
    end = data.index(b"end_header\n") + len(b"end_header\n")
    header = data[:end].decode("ascii").splitlines()
    types = {"float": "<f4", "float32": "<f4", "double": "<f8", "uchar": "u1", "uint8": "u1", "char": "i1",
             "short": "<i2", "ushort": "<u2", "int": "<i4", "int32": "<i4", "uint": "<u4"}
    count, fields, in_vertex = 0, [], False
    for line in header:
        parts = line.split()
        if parts[:1] == ["element"]:
            in_vertex = parts[1] == "vertex"
            count = int(parts[2]) if in_vertex else count
        elif parts[:1] == ["property"] and in_vertex:
            fields.append((parts[2], types[parts[1]]))
    return np.frombuffer(data, dtype=np.dtype(fields), count=count, offset=end)


def nearest(queries: np.ndarray, cloud: np.ndarray, chunk: int = 256) -> np.ndarray:
    """Distance from each query to its nearest cloud point (brute force, chunked BLAS)."""
    cloud = cloud.astype(np.float32)
    norms = (cloud ** 2).sum(1)
    out = np.empty(len(queries), np.float32)
    for s in range(0, len(queries), chunk):
        q = queries[s:s + chunk].astype(np.float32)
        d2 = (q ** 2).sum(1)[:, None] + norms[None, :] - 2 * q @ cloud.T
        out[s:s + chunk] = np.sqrt(np.maximum(d2.min(1), 0))
    return out


def geometry(cloud: np.ndarray, truth: dict, fit_ids: list[int], rng) -> dict:
    """scene.ply against the true scene, in the ARKit world as written: no alignment."""
    if len(cloud) > 200_000:
        cloud = cloud[rng.choice(len(cloud), 200_000, replace=False)]
    acc = m.surface_distance(cloud)
    frames = {f["frame_id"]: f for f in truth["frames"]}
    fitted = set(fit_ids)
    points = np.array([p for p in truth["points"] if p[6] in fitted], dtype=np.float64).reshape(-1, 7)
    if len(points):  # true surface the fitted frames saw within the 5 m LiDAR range (z-depth)
        c2w = np.array([frames[int(i)]["c2w"] for i in points[:, 6]])
        depth = -np.einsum("ni,ni->n", points[:, :3] - c2w[:, :3, 3], c2w[:, :3, 2])
        points = points[depth <= 5.0]
    sample = cloud[rng.choice(len(cloud), min(len(cloud), 100_000), replace=False)]
    recall = float((nearest(points[:, :3], sample) <= 0.05).mean()) if len(points) else None
    return {"points": int(len(cloud)), "acc_median_m": round(float(np.median(acc)), 4),
            "acc_p90_m": round(float(np.percentile(acc, 90)), 4), "precision_5cm": round(float((acc <= 0.05).mean()), 3),
            "recall_5cm": round(recall, 3) if recall is not None else None}


def cameras(recon: dict, truth: dict, fit_ids: list[int]) -> dict:
    """reconstruction.json "extrinsic" (OpenCV world-to-camera, the fitted views in input order)
    against the true cameras: centre error, scale of the camera spread, and tilt of the world."""
    extrinsic = recon.get("extrinsic") or []
    if len(extrinsic) != len(fit_ids) or len(fit_ids) < 3:
        return {"cameras_note": f"{len(extrinsic)} cameras in reconstruction.json for {len(fit_ids)} fitted inputs"}
    frames = {f["frame_id"]: f for f in truth["frames"]}
    w2c = np.array(extrinsic, dtype=np.float64)[:, :3, :4]
    centres = -np.einsum("nji,nj->ni", w2c[:, :, :3], w2c[:, :, 3])
    forward = w2c[:, 2, :3]  # OpenCV +z in world
    true = np.array([frames[i]["c2w"] for i in fit_ids])
    true_centres, true_forward = true[:, :3, 3], -true[:, :3, 2]  # ARKit looks down -z
    a, b = centres - centres.mean(0), true_centres - true_centres.mean(0)
    scale = math.sqrt((a ** 2).sum() / max((b ** 2).sum(), 1e-12))
    # World tilt: the rotation taking reconstructed to true directions (centre offsets and view
    # directions, both independent of how the image was turned), applied to +Y.
    src = np.vstack([a / max(np.sqrt((a ** 2).sum(1).mean()), 1e-9), forward])
    dst = np.vstack([b / max(np.sqrt((b ** 2).sum(1).mean()), 1e-9), true_forward])
    u, _, vt = np.linalg.svd(dst.T @ src)
    rotation = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    up = math.degrees(math.acos(min(1.0, max(-1.0, rotation[1, 1]))))
    return {"cam_center_err_m": round(float(np.median(np.linalg.norm(centres - true_centres, axis=1))), 4),
            "scale_err": round(abs(scale - 1), 4), "up_err_deg": round(up, 2)}


def holdout_psnr(recon: dict) -> dict:
    """Held-out PSNR from the job's own "evaluation" block (worker.py evaluate())."""
    block = recon.get("evaluation") or {}
    views = [row["psnr"] for row in block.get("per_view", []) if row.get("holdout") and row.get("psnr") is not None]
    return {"holdout_psnr": block.get("holdout_psnr"), "holdout_view_psnr": round(min(views), 2) if views else None,
            "train_psnr": block.get("train_psnr"), "quality": recon.get("quality"),
            "quality_reasons": recon.get("quality_reasons"), "psnr_source": "evaluation" if block else None}


def fallback_psnr(splat: bytes, truth: dict, inputs: set[int], work: Path) -> dict:
    """No evaluation block: render true images of 8 frames the job never saw and let the worker's
    own scorer (gaussian_refiner.evaluate_views, gsplat on CUDA) render the splat against them."""
    sys.path.insert(0, str(HERE.parent.parent / "spatial" / "service"))
    try:
        from gaussian_refiner import evaluate_views
    except Exception as error:  # no torch/gsplat in this Python
        return {"psnr_source": f"none (evaluation block missing; gsplat scorer unavailable: {error})"}
    clean = [f for f in truth["frames"] if f["index"] is not None and not bad_input(f) and f["blur_px"] <= 3
             and f["frame_id"] not in inputs]
    picks = [clean[i] for i in np.linspace(0, len(clean) - 1, min(8, len(clean))).round().astype(int)]
    size, turns = tuple(truth["size"]), truth["rotation"] // 90
    paths, w2cs, Ks = [], [], []
    for frame in picks:
        K, c2w, upright = m.turn(np.array(frame["K"]), np.array(frame["c2w"]), size, turns)
        path = work / f"truth-{frame['frame_id']}.png"
        Image.fromarray(m.render(c2w, K, upright)[0]).save(path)
        paths.append(path)
        w2cs.append(m.opencv_w2c(c2w)[:3, :4])
        Ks.append(K)
    (work / "splat.ply").write_bytes(splat)
    rows = evaluate_views(work / "splat.ply", paths, np.array(w2cs, np.float32), np.array(Ks, np.float32), None, max_side=640)
    psnr = [row["psnr"] for row in rows]
    return {"holdout_psnr": round(float(np.mean(psnr)), 3), "holdout_view_psnr": round(min(psnr), 2),
            "psnr_source": "ground-truth renders (gsplat)"}


def judge(name: str, result: dict) -> list[str]:
    bars = {**THRESHOLDS["default"], **THRESHOLDS.get(name, {})}
    failures = list(result.get("problems", []))
    for bar, limit in bars.items():
        key, kind = bar.rsplit("_", 1)
        if key not in result and result.get("state") != "complete":
            continue  # not reached (--summary-only, or the job failed, which `problems` already says)
        value = result.get(key)
        if value is None:
            failures.append(f"{key}: not measured")
        elif (kind == "max" and value > limit) or (kind == "min" and value < limit):
            failures.append(f"{key} {value} {'>' if kind == 'max' else '<'} {limit}")
    return failures


# ---- one scenario -------------------------------------------------------------------------------

def run(name: str, server: Server, out: Path, args) -> dict:
    zip_path, truth = capture_for(name, out, args.regenerate)
    result: dict = {"scenario": name, "problems": []}
    with open(zip_path, "rb") as stream:
        record = server.call("PUT", f"/captures/{zip_path.name}", stream, length=zip_path.stat().st_size)
    result["capture_id"] = record["capture_id"]
    result["problems"] += summary_problems(record["summary"], truth)
    print(f"[{name}] uploaded as capture {record['capture_id']}; summary "
          f"{'matches the ground truth' if not result['problems'] else 'MISMATCH'}", flush=True)
    if args.summary_only:
        return result
    job = server.call("POST", f"/captures/{record['capture_id']}/jobs/spatial", JOBS.get(name, {}))
    result["job_id"] = job["job_id"]
    prefix = f"/files/spatial-jobs/{job['job_id']}"
    deadline = time.monotonic() + args.timeout
    # Newer servers answer 202 {"state": "preparing"} and import in the background; older ones
    # answered after the import with the report inline. Wait out the import either way.
    state = job.get("state")
    while state == "preparing":
        time.sleep(2)
        view = server.call("GET", f"/jobs/{job['job_id']}")
        state = view["state"]
        if state in ("error", "cancelled"):
            status = view.get("status") or {}
            result["problems"].append(f"importer failed ({status.get('code')}): {status.get('message')}")
            return result
        if time.monotonic() > deadline:
            result["problems"].append(f"capture import still preparing after {args.timeout} s")
            return result
    request = server.call("GET", f"{prefix}/request.json")
    if "frames" not in job:  # asynchronous server: the import report sits in the job's request
        job = {**job, **request["capture_report"]}
    result.update(geometry=job.get("geometry"), vetting=job.get("vetting"))
    if job.get("geometry") != EXPECTED_GEOMETRY:
        result["problems"].append(f"geometry {job.get('geometry')!r}, want {EXPECTED_GEOMETRY!r} ({job.get('poses_note')})")
    if not job.get("poses"):
        result["problems"].append(f"ARKit poses not used: {job.get('poses_note')}")
    result.update(check_inputs(server, job, request, truth))
    print(f"[{name}] job {job['job_id']}: {result['inputs']} inputs, {result['bad_inputs']} bad; waiting", flush=True)
    while True:
        view = server.call("GET", f"/jobs/{job['job_id']}")
        if view["state"] in ("complete", "error", "cancelled"):
            break
        if time.monotonic() > deadline:
            result["problems"].append(f"job still {view['state']} after {args.timeout} s")
            return result
        time.sleep(POLL_S)
    result["state"] = view["state"]
    if view["state"] != "complete":
        result["problems"].append(f"job {view['state']}: {(view.get('status') or {}).get('message')}")
        return result
    recon = server.call("GET", f"{prefix}/reconstruction.json")
    holdout = set(request.get("holdout_views") or [])
    fit_ids = [f["frame_id"] for n, f in enumerate(job["frames"]) if n not in holdout]
    result.update(holdout_psnr(recon))
    if result["psnr_source"] is None:
        with tempfile.TemporaryDirectory(prefix="augur-e2e-psnr-") as work:
            result.update(fallback_psnr(server.call("GET", f"{prefix}/scene-splat.ply"), truth,
                                        {f["frame_id"] for f in job["frames"]}, Path(work)))
    ply = read_ply(server.call("GET", f"{prefix}/scene.ply"))
    cloud = np.column_stack([ply["x"], ply["y"], ply["z"]]).astype(np.float64)
    result.update(geometry(cloud[np.isfinite(cloud).all(1)], truth, fit_ids, np.random.default_rng(0)))
    result.update(cameras(recon, truth, fit_ids))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--scenario", default="upright_small", help=f"one of {', '.join(m.SCENARIOS)}, or all")
    parser.add_argument("--base-url", default=os.environ.get("AUGUR_URL", "http://127.0.0.1:8787"))
    parser.add_argument("--key", default=os.environ.get("AUGUR_API_KEY") or None, help="bearer key (default $AUGUR_API_KEY)")
    parser.add_argument("--out", type=Path, default=Path("/tmp/augur-e2e"), help="captures and report.json go here")
    parser.add_argument("--timeout", type=float, default=7200, help="seconds to wait for each job")
    parser.add_argument("--summary-only", action="store_true", help="upload and check the summary; no GPU job")
    parser.add_argument("--regenerate", action="store_true", help="rebuild cached captures")
    args = parser.parse_args()
    names = list(m.SCENARIOS) if args.scenario == "all" else args.scenario.split(",")
    unknown = [n for n in names if n not in m.SCENARIOS]
    if unknown:
        sys.exit(f"unknown scenario(s) {unknown}; pick from {', '.join(m.SCENARIOS)}")
    server = Server(args.base_url, args.key)
    try:  # a wrong key otherwise shows up as a broken pipe halfway through the first upload
        server.call("GET", "/captures", timeout=30)
    except (RuntimeError, OSError) as error:
        sys.exit(f"cannot use {args.base_url}: {error}")
    results = []
    for name in names:
        try:
            result = run(name, server, args.out, args)
        except Exception as error:  # one broken scenario must not hide the others
            result = {"scenario": name, "problems": [f"{type(error).__name__}: {error}"]}
        result["failures"] = judge(name, result)
        results.append(result)
        print(f"[{name}] {'PASS' if not result['failures'] else 'FAIL: ' + '; '.join(result['failures'])}", flush=True)

    columns = [("scenario", 20), ("inputs", 6), ("bad_inputs", 4), ("blurred_inputs", 4), ("input_colour_err", 6),
               ("inputs_upright", 6), ("holdout_psnr", 7), ("holdout_view_psnr", 7), ("acc_median_m", 7),
               ("acc_p90_m", 7), ("recall_5cm", 6), ("cam_center_err_m", 7), ("scale_err", 7), ("up_err_deg", 6)]
    labels = ["scenario", "inputs", "bad", "blur", "colour", "upright", "psnr", "psnrMin", "accMed", "accP90",
              "recall", "camErr", "scale", "up"]
    print("\n" + " ".join(label.ljust(width) for label, (_, width) in zip(labels, columns)) + " verdict")
    for result in results:
        cells = ["-" if result.get(key) is None else str(result[key]) for key, _ in columns]
        print(" ".join(cell[:width].ljust(width) for cell, (_, width) in zip(cells, columns)),
              "PASS" if not result["failures"] else "FAIL")
    args.out.mkdir(parents=True, exist_ok=True)
    report = args.out / "report.json"
    report.write_text(json.dumps({"base_url": args.base_url, "thresholds": THRESHOLDS, "results": results}, indent=2))
    print(f"\nreport: {report}")
    sys.exit(1 if any(result["failures"] for result in results) else 0)


if __name__ == "__main__":
    main()
