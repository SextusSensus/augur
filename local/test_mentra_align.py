"""Self-check for mentra_align. Needs cv2 + numpy (in the container: /mnt/models/venv/bin/python).

1. Synthetic (always, when cv2 is present): two textured planes rendered from known cameras; a
   query with a different camera and unknown focal must come back within 5 cm / 1 deg, and an
   unrelated image must come back "no match".
2. Real held-out (when the corridor capture is present): MENTRA_ALIGN_HOLDOUT (default 20) frames of
   iPhone capture b55e9c11 are stripped of their poses, turned to 1280x720 and written as a
   Mentra-format run; they are aligned against keyframes at least MENTRA_ALIGN_GAP_S (default 0.5)
   away in time and scored against ARKit: success with a Wilson 95% interval, cm/deg errors, and
   false accepts ("ok" but over 25 cm or 2 deg off), which must be zero.
   Upper bound for real glasses: same camera, same path, no blur, lens and scene unchanged.
3. Real Mentra samples (when MENTRA_ALIGN_SAMPLES names a folder of unzipped runs): they show a
   different room, so every frame tried (MENTRA_ALIGN_SAMPLE_FRAMES per run, default 5, evenly
   spaced; 0 = all) must fail cleanly. Runs without manifest.json are not Mentra runs and are skipped.
Env: MENTRA_ALIGN_CAPTURE (capture bundle dir), MENTRA_ALIGN_OUT (output dir), plus the ones above.
Run: python -I -u local/test_mentra_align.py (about 15 min on CPU with the capture and samples)
"""
import json
import math
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import cv2
    import numpy as np
except ImportError:
    print("SKIP: cv2/numpy not installed (use /mnt/models/venv/bin/python in the container)")
    sys.exit(0)
import capture_import as ci  # noqa: E402
import mentra_align as ma  # noqa: E402

rng = np.random.default_rng(7)


def texture(w, h):
    img = sum(cv2.resize(rng.random((h // s, w // s), np.float32), (w, h), interpolation=cv2.INTER_CUBIC) / s ** 0.5
              for s in (4, 8, 16, 32))
    return cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)


def camera(x, y, z, yaw_deg):
    """OpenCV w2c of an ARKit-convention camera at (x, y, z) turned yaw_deg about +Y."""
    a = math.radians(yaw_deg)
    c2w = np.eye(4)
    c2w[:3, :3] = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
    c2w[:3, 3] = x, y, z
    return np.linalg.inv(c2w @ np.diag([1.0, -1, -1, 1]))


# Wall at Z=-4 (X -4..4, Y -1..4) and a panel at Z=-2.5 (X -1..1, Y 0.5..2.5), textures 100 px/m.
PLANES = [(-4.0, (-4, 4), (-1, 4), texture(800, 500)), (-2.5, (-1, 1), (0.5, 2.5), texture(200, 200))]


def render(k, w2c, size):
    w, h = size
    img, depth = np.zeros((h, w), np.uint8), np.zeros((h, w), np.float32)
    u, v = np.meshgrid(np.arange(w), np.arange(h))
    rays = np.stack([(u - k[0, 2]) / k[0, 0], (v - k[1, 2]) / k[1, 1], np.ones_like(u, float)], -1) @ w2c[:3, :3]
    centre = np.linalg.inv(w2c)[:3, 3]
    for z, (x0, x1), (y0, y1), tex in PLANES:  # back to front
        s = 0.01  # metres per texel; texel (a, b) is world (x0 + a s, y1 - b s, z)
        m = w2c[:3, :3] @ np.array([[s, 0, x0], [0, -s, y1], [0, 0, z]])
        m[:, 2] += w2c[:3, 3]
        hom = k @ m
        warped = cv2.warpPerspective(tex, hom, (w, h))
        mask = cv2.warpPerspective(np.full_like(tex, 255), hom, (w, h)) > 128
        img[mask] = warped[mask]
        t = (z - centre[2]) / rays[..., 2]  # camera z of the hit, since each ray has camera z = 1
        depth[mask] = t[mask]
    return img, depth


def wilson(k, n, z=1.96):
    """95% Wilson interval of a success rate k/n, as [low, high]."""
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    centre, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(centre - half, 3), round(centre + half, 3)]


def angle_deg(a, b):
    return math.degrees(math.acos(np.clip((np.trace(a[:3, :3].T @ b[:3, :3]) - 1) / 2, -1, 1)))


def synthetic():
    kk = ma.fov_k(640, 480, 60)
    keyframes = []
    for n, x in enumerate(np.linspace(-1.5, 1.5, 7)):
        w2c = camera(x, 1.5, 1.0, 10 * math.sin(n))
        img, depth = render(kk, w2c, (640, 480))
        keyframes.append(ma.keyframe(img, kk, w2c, depth, kk, {"frame_id": n, "timestamp": float(n)}))
    world = {"keyframes": keyframes}
    kq = ma.fov_k(1280, 720, 70)  # the "glasses": other size, other lens, higher, turned
    truth = camera(0.25, 1.7, 0.6, 8)
    img, _ = render(kq, truth, (1280, 720))
    found = ma.localize(img, world)
    assert found["status"] == "ok", found
    gt = ma.arkit_c2w(truth)
    terr, rerr = np.linalg.norm(found["c2w"][:3, 3] - gt[:3, 3]), angle_deg(found["c2w"], gt)
    ferr = abs(found["focal_px"] / kq[0, 0] - 1)
    print(f"synthetic: {terr * 100:.2f} cm, {rerr:.3f} deg, focal {ferr:.1%} off ({found['focal_source']}), "
          f"{found['inliers']} inliers, {found['reprojection_px']} px")
    assert terr < 0.05 and rerr < 1 and ferr < 0.03, found
    other = ma.localize(cv2.resize(texture(640, 360), (1280, 720)), world)
    assert other["status"] == "no match" and other["c2w"] is None, other
    print(f"synthetic unrelated image: no match ({other['reason']})")


def holdout(root: Path, out: Path):
    found = ci.scan(root)
    vetted, _ = ci.vet(found["frames"], found["poses"], ci.gyro_track(root))
    t0, t1 = vetted[0]["timestamp"] + 5, vetted[-1]["timestamp"] - 5
    pool = [f for f in vetted if t0 <= f["timestamp"] <= t1]
    n = int(os.environ.get("MENTRA_ALIGN_HOLDOUT", 20))  # 20 gives a +-20% interval on the success rate
    held = [pool[round(i * (len(pool) - 1) / (n - 1))] for i in range(n)]
    first = next(s for s in found["segments"] if s.get("width"))
    width, height, turns = first["width"], first["height"], round(first["rotation"] / 90) % 4
    run = out / "holdout-run"
    (run / "frames").mkdir(parents=True, exist_ok=True)
    started = found["run"]["startedAt"] + ci.APPLE_EPOCH
    lines, truth = [], {}
    with tempfile.TemporaryDirectory() as temp:
        upright = (720, 1280) if turns % 2 else (1280, 720)
        for movie in sorted({f["movie"] for f in held}):
            mine = [f for f in held if f["movie"] == movie]
            for f, path in zip(mine, ci._decode(movie, [f["index"] for f in mine], Path(temp), small=False, size=upright)):
                # Undo the display turn: the image is back in the sensor's 1280x720 landscape
                # layout, where the ARKit pose and K apply as recorded.
                img = np.rot90(cv2.imread(str(path)), turns)
                name = f"frames/V{f['frame_id']:09d}.jpg"
                cv2.imwrite(str(run / name), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
                stamp = started + f["timestamp"] - vetted[0]["timestamp"]
                lines.append(json.dumps({"frameId": f["frame_id"], "file": name, "timestamp":
                                         ma.datetime.fromtimestamp(int(stamp), ma.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}))
                truth[f["frame_id"]] = (np.array(ci._arkit_c2w(f["pose"])),
                                        np.array(ci.scale_k(ci.intrinsic(f["pose"]), 1280 / width, 720 / height)))
    (run / "frames.jsonl").write_text("\n".join(lines))
    (run / "manifest.json").write_text(json.dumps({
        "source": "mentra-live", "session": f"holdout-{found['run'].get('id')}", "device": "iPhone video (held out)",
        "synthetic": False, "note": "real iPhone frames posing as glasses frames; poses stripped, ground truth kept apart"}))
    gap = float(os.environ.get("MENTRA_ALIGN_GAP_S", 0.5))
    world = ma.build_map(root, exclude_times=[f["timestamp"] for f in held], exclude_gap_s=gap)
    report = {"capture": found["run"].get("id"), "held_out": len(held), "keyframes": len(world["keyframes"]),
              "exclude_gap_s": gap}
    k_true = np.median([k for _, k in truth.values()], axis=0)  # ARKit K barely moves between frames
    # The FOV grid has 75 deg, ~1 deg from this iPhone's true 74 deg, so "seed_90" also shows
    # what refinement alone recovers from a 16 deg wrong guess.
    configs = {"estimated_focal": {}, "seed_90": {"hfov_deg": 90.0},
               "true_focal": {"k": k_true}}  # ARKit fx, fy and principal point scaled to 1280x720
    for label, kwargs in configs.items():
        results = [r | {"_gt": truth[r["frame_id"]][0], "_f": truth[r["frame_id"]][1][0, 0]}
                   for r in ma.align(root, run, out / label, world=world, **kwargs)]
        ok = [r for r in results if r["status"] == "ok"]
        errors = {r["frame_id"]: (float(np.linalg.norm(np.array(r["c2w"])[:3, 3] - r["_gt"][:3, 3]) * 100),
                                  angle_deg(np.array(r["c2w"]), r["_gt"])) for r in ok}
        terr, rerr = [t for t, _ in errors.values()], [a for _, a in errors.values()]
        ferr = [abs(r["focal_px"] / r["_f"] - 1) * 100 for r in ok]
        pct = lambda xs, q: round(float(np.percentile(xs, q)), 2) if xs else None
        # Fixed before the run: an "ok" pose more than 25 cm or 2 deg off is a false accept, the
        # failure that matters (a confident wrong pose); "no match" is the honest miss.
        false = [fid for fid, (t, a) in errors.items() if t > 25 or a > 2]
        report[label] = {"success": f"{len(ok)}/{len(results)}", "success_wilson95": wilson(len(ok), len(results)),
                         "false_accepts": false, "min_inliers_ok": min((r["inliers"] for r in ok), default=None),
                         "trans_cm_median": pct(terr, 50), "trans_cm_p90": pct(terr, 90),
                         "rot_deg_median": pct(rerr, 50), "rot_deg_p90": pct(rerr, 90), "focal_err_pct_median": pct(ferr, 50),
                         "nearest_keyframe_m_median": pct([r["nearest_keyframe_m"] for r in ok], 50),
                         "focal": json.loads((out / label / "mentra_poses.json").read_text())["provenance"]["focal"],
                         "per_frame_cm_deg": {fid: [round(t, 1), round(a, 2)] for fid, (t, a) in errors.items()},
                         "failures": [r["reason"] for r in results if r["status"] != "ok"]}
        print(label, json.dumps(report[label]))
    (out / "holdout_report.json").write_text(json.dumps(report, indent=1))
    if "captures" in root.resolve().parts:  # README: provenance names the Augur capture id
        assert json.loads((out / "true_focal" / "mentra_poses.json").read_text())["provenance"]["iphone"]["capture_id"], report
    est = report["estimated_focal"]
    # Regression bar, not a target. Measured 2026-11-04: 11/20 in every config (the same frames),
    # 3.9 cm / 0.6 deg median with the estimated focal, 2.0 cm with the true ARKit K, no false accepts.
    # The misses are frames dominated by repeated carpet tiles and blank walls ("no match").
    assert int(est["success"].split("/")[0]) >= 8 and est["trans_cm_median"] < 10 and est["rot_deg_median"] < 1.5, report
    assert not any(report[label]["false_accepts"] for label in configs), report
    return world


def samples(world, folder: Path, out: Path):
    count = int(os.environ.get("MENTRA_ALIGN_SAMPLE_FRAMES", 5)) or None
    report = {}
    for manifest in sorted(folder.glob("**/manifest.json")):
        r = ma.align(None, manifest.parent, out / manifest.parent.name, world=world, max_frames=count)
        report[manifest.parent.name] = {"ok": sum(x["status"] == "ok" for x in r), "tried": len(r),
                                        "max_inliers": max((x.get("inliers") or 0 for x in r), default=0),
                                        "reasons": [x["reason"] for x in r]}
        print(manifest.parent.name, json.dumps(report[manifest.parent.name]))
    (out / "samples_report.json").write_text(json.dumps(report, indent=1))
    assert report and not any(v["ok"] for v in report.values()), report


if __name__ == "__main__":
    synthetic()
    root = Path(os.environ.get("MENTRA_ALIGN_CAPTURE", "/data/local/captures/b55e9c11a3d5420fae0d29720fb5176c/bundle"))
    if not root.is_dir() or not ci.ffmpeg():
        print(f"SKIP real held-out check: no capture at {root} or no ffmpeg")
        sys.exit(0)
    out = Path(os.environ.get("MENTRA_ALIGN_OUT") or tempfile.mkdtemp(prefix="mentra-align-out-"))
    world = holdout(ci.root_of(root), out)
    if os.environ.get("MENTRA_ALIGN_SAMPLES"):
        samples(world, Path(os.environ["MENTRA_ALIGN_SAMPLES"]), out / "mentra-samples")
    print("ok")
