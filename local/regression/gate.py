"""Quality regression gate: re-run a fixed reference set of captures and fail when quality drops.

Each case in suite.json is a capture, the options to submit with, and a baseline snapshot (held-out
per-view scores, protocol, pose source, wall time) taken from a finished job. A candidate job is
compared with its baseline on the SAME held-out views only:

  refused  the scoring protocol (eval_max_side, eval_target, align_protocol, eval_pose_steps, ssim_window),
           the held-out view list, the held-out source frames or the capture differ: the numbers are
           not comparable, the gate says why and does not vouch for the job (exit 2)
  fail     job error / no evaluation; paired raw held-out PSNR drop measurable (95% Student-t CI upper
           bound < 0) and its mean below -0.1 dB (measurable_drop_min_db; 0 = literal CI rule); point drop in raw held-out PSNR > 0.3 dB; raw held-out SSIM drop > 0.01;
           SfM fell back to DA3 cameras where the baseline did not; wall time > baseline x 1.25 (exit 1)
  pass     none of the above (exit 0)
Thresholds live in suite.json "thresholds". Aligned and masked PSNR are reported, not gated.

Run (from the repo root, any Python 3.10+, stdlib only, no GPU):
  python -I local/regression/gate.py run quick|full [--port 8787] [--accept]
      submits each case's capture one job at a time (waits for an idle queue first, never cancels),
      polls every 60 s, then gates every case. --accept writes each completed job as the case's new
      baseline in suite.json, whatever the verdict - only pass it for an intended change.
  python -I local/regression/gate.py compare BASELINE CANDIDATE [--port 8787]
      offline / dry run, submits nothing. Each side is a 32-hex job id (read from the server's
      /files/ and, for wall time, `docker exec augur-augur-1 stat`), a job folder holding
      reconstruction.json (+ status.json, job.json), a reconstruction.json path, or (BASELINE only)
      a suite case name, which uses that case's stored baseline snapshot.
  python -I local/regression/gate.py accept CASE JOB_ID [--port 8787]
      write a finished job as CASE's baseline in suite.json (explicit, offline).
Reports: local/regression/reports/<UTC stamp>-<mode>/report.md and report.json (+ jobs.jsonl for run).
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITE = HERE / "suite.json"
CONTAINER = "augur-augur-1"
JOBS_DIR = "/data/local/spatial-jobs"
DONE = ("complete", "error", "cancelled")
POLL_S = 60
PROTOCOL = ("eval_max_side", "eval_target", "align_protocol", "eval_pose_steps", "ssim_window")
METRICS = ("holdout_psnr", "holdout_ssim", "holdout_psnr_aligned", "holdout_ssim_aligned", "holdout_psnr_masked",
           "holdout_psnr_ci95", "train_psnr")
VIEW_KEYS = ("psnr", "ssim", "psnr_aligned", "psnr_masked")
# measurable_drop_min_db: a CI-measurable drop fails only if its mean is also below -this. Re-running V7 on 163110
# with only cinematic options changed (6ddc5d4d vs f67481df) gave -0.023 dB, CI [-0.040, -0.006]: real, consistent, irrelevant.
# Set it to 0 for the literal "CI upper bound below 0" rule.
DEFAULT_THRESHOLDS = {"psnr_point_drop_db": 0.3, "measurable_drop_min_db": 0.1, "ssim_drop": 0.01, "wall_increase": 0.25}
# Two-sided 95% Student t, df 1..30; beyond, the Cornish-Fisher expansion compare_variants.py uses (good there).
T975 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131,
        2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042)
server = "http://localhost:8787"


def t95(df: int) -> float:
    if df <= len(T975):
        return T975[df - 1]
    z = 1.959964
    return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)


# ---------------------------------------------------------------- snapshots: what the gate keeps of a job

def frame_id(frame) -> str | None:
    """A capture frame's identity (iPhone: segment + frame id, Mentra: file), to prove two jobs held out the same photos."""
    if not isinstance(frame, dict):
        return None
    parts = [str(frame[key]) for key in ("segment", "file", "frame_id") if frame.get(key) is not None]
    return "/".join(parts) or None


def snapshot(recon: dict, status: dict | None = None, wall_s: float | None = None, capture_id: str | None = None) -> dict:
    """The compact, self-contained record the gate compares (and stores as a baseline, so a baseline survives
    its job folder being deleted)."""
    status = status or {}
    evaluation = recon.get("evaluation") or {}
    held = sorted(evaluation.get("holdout_views") or [])
    frames = (recon.get("capture") or {}).get("frames") if isinstance(recon.get("capture"), dict) else None
    holdout_frames = [frame_id(frames[view]) for view in held] if frames and held and max(held) < len(frames) else None
    sfm = recon.get("sfm") or {}
    return {
        "job_id": recon.get("job_id") or status.get("job_id"),
        "capture_id": capture_id,
        "state": status.get("state") or ("complete" if evaluation else None),
        "message": status.get("message"),
        "wall_s": round(wall_s) if wall_s else None,
        "pose_source": recon.get("pose_source"),
        "sfm_fallback": sfm.get("fallback"),
        "quality": recon.get("quality") or status.get("quality"),
        "metrics": {key: evaluation.get(key) for key in METRICS},
        "protocol": {**{key: evaluation.get(key) for key in PROTOCOL},
                     # A held-out score with a predicted exposure gain applied is a different metric.
                     "exposure_gain": "exposure gain" in (evaluation.get("gate_metric") or ""),
                     # Held-out cameras moved by interpolated pose corrections: a different camera, so a different score.
                     "pose_interp": "pose corrections interpolated" in (evaluation.get("gate_metric") or "")},
        "holdout_views": held,
        "holdout_frames": holdout_frames if holdout_frames and None not in holdout_frames else None,
        "per_view": {str(row["view"]): {key: row.get(key) for key in VIEW_KEYS}
                     for row in evaluation.get("per_view") or [] if row.get("holdout")},
    }


def http_json(path: str) -> dict | None:
    try:
        with urllib.request.urlopen(server + path, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def container_wall(job_id: str, job: dict | None) -> float | None:
    """Submit -> final status.json write, from the container's file times (the server keeps job times only in
    memory). Start is job.json submitted_at, else request.json's mtime (written after the import, so a bit short)."""
    try:
        out = subprocess.run(["docker", "exec", CONTAINER, "stat", "-c", "%Y",
                              f"{JOBS_DIR}/{job_id}/status.json", f"{JOBS_DIR}/{job_id}/request.json"],
                             capture_output=True, text=True, timeout=30, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
        ends = [int(line) for line in out.stdout.split()]
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if len(ends) != 2:
        return None
    start = (job or {}).get("submitted_at") or ends[1]
    return ends[0] - start


def fetch(source: str, wall_s: float | None = None) -> dict:
    """A snapshot from a job id (server + container), a job folder, or a reconstruction.json path."""
    path = Path(source)
    if path.is_dir() or path.is_file():
        folder = path if path.is_dir() else path.parent
        recon_path = path / "reconstruction.json" if path.is_dir() else path
        recon = json.loads(recon_path.read_text(encoding="utf-8")) if recon_path.exists() else {}
        read = lambda name: json.loads((folder / name).read_text(encoding="utf-8")) if (folder / name).exists() else None
        status, job = (read("status.json"), read("job.json")) if path.is_dir() else (None, None)
        return snapshot(recon, status, wall_s, (job or {}).get("capture_id"))
    if not re.fullmatch(r"[0-9a-f]{32}", source):
        raise SystemExit(f"{source!r} is neither a 32-hex job id nor an existing path")
    files = f"/files/spatial-jobs/{source}/"
    recon, status, job = (http_json(files + name) for name in ("reconstruction.json", "status.json", "job.json"))
    if recon is None and status is None:
        raise SystemExit(f"job {source}: no reconstruction.json or status.json at {server}{files}")
    snap = snapshot(recon or {}, status, wall_s or container_wall(source, job), (job or {}).get("capture_id"))
    snap["job_id"] = source
    return snap


# ---------------------------------------------------------------- the comparison

def paired(base: dict, cand: dict, key: str) -> dict | None:
    """Mean per-view difference (candidate - baseline) over shared held-out views with a 95% Student-t CI."""
    views = sorted((v for v in base if v in cand and base[v].get(key) is not None and cand[v].get(key) is not None), key=int)
    if len(views) < 3:
        return None
    diff = [cand[v][key] - base[v][key] for v in views]
    mean = sum(diff) / len(diff)
    sd = math.sqrt(sum((d - mean) ** 2 for d in diff) / (len(diff) - 1))
    half = t95(len(diff) - 1) * sd / math.sqrt(len(diff))
    low, high = mean - half, mean + half
    return {"views": len(views), "mean": round(mean, 4), "ci95": [round(low, 4), round(high, 4)],
            "verdict": "better" if low > 0 else "worse" if high < 0 else "no measurable difference"}


def delta(base: dict, cand: dict, key: str):
    b, c = base["metrics"].get(key), cand["metrics"].get(key)
    return None if b is None or c is None else round(c - b, 4)


def fell_back(snap: dict) -> bool:
    return bool(snap.get("sfm_fallback")) or snap.get("pose_source") == "da3"


def compare(base: dict, cand: dict, thresholds: dict | None = None) -> dict:
    th = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    out = {"baseline": base.get("job_id"), "candidate": cand.get("job_id"), "verdict": "pass", "failures": [],
           "refused": None, "notes": [], "deltas": {key: delta(base, cand, key) for key in ("holdout_psnr", "holdout_ssim",
           "holdout_psnr_aligned", "holdout_psnr_masked")}, "paired": {},
           "baseline_psnr": base["metrics"].get("holdout_psnr"), "candidate_psnr": cand["metrics"].get("holdout_psnr"),
           "baseline_wall_s": base.get("wall_s"), "candidate_wall_s": cand.get("wall_s")}
    if cand.get("state") != "complete" or not cand["per_view"] or cand["metrics"].get("holdout_psnr") is None:
        out["verdict"] = "fail"
        out["failures"].append(f"job error: state {cand.get('state')!r}, no held-out evaluation"
                               + (f" ({cand['message']})" if cand.get("message") else ""))
        return out
    why = []
    if base.get("state") != "complete" or not base["per_view"]:
        why.append("the baseline has no completed held-out evaluation")
    if base.get("capture_id") and cand.get("capture_id") and base["capture_id"] != cand["capture_id"]:
        why.append(f"different captures ({base['capture_id']} vs {cand['capture_id']})")
    if bool(base["protocol"].get("pose_interp")) != bool(cand["protocol"].get("pose_interp")):
        why.append("held-out cameras differ: one side applies interpolated pose corrections (gate_metric differs);"
                   " compare holdout_psnr_capture_camera or the aligned score instead")
    if bool(base["protocol"].get("exposure_gain")) != bool(cand["protocol"].get("exposure_gain")):
        why.append("one side scores held-out views with a predicted exposure gain (gate_metric differs);"
                   " compare holdout_psnr_reference_exposure or the colour-fit score instead")
    for key in PROTOCOL:
        if base["protocol"].get(key) != cand["protocol"].get(key):
            b, c = base["protocol"].get(key), cand["protocol"].get(key)
            if isinstance(b, str) and isinstance(c, str):  # long descriptions: show where they part ways
                cut = next((i for i, (x, y) in enumerate(zip(b, c)) if x != y), min(len(b), len(c)))
                b, c = ("..." if cut > 20 else "") + b[max(0, cut - 20):], ("..." if cut > 20 else "") + c[max(0, cut - 20):]
            why.append(f"{key} differs: baseline {str(b)[:120]!r} vs candidate {str(c)[:120]!r}"
                       + (" (missing on one side: scored before that field existed)" if b is None or c is None else ""))
    if base["holdout_views"] != cand["holdout_views"]:
        why.append(f"held-out views differ ({len(base['holdout_views'])} vs {len(cand['holdout_views'])} views,"
                   f" first {base['holdout_views'][:4]} vs {cand['holdout_views'][:4]})")
    elif base.get("holdout_frames") and cand.get("holdout_frames"):
        if base["holdout_frames"] != cand["holdout_frames"]:
            moved = sum(a != b for a, b in zip(base["holdout_frames"], cand["holdout_frames"]))
            why.append(f"same held-out view numbers but {moved} of them are different source frames (another capture"
                       f" or a different frame pick), e.g. {base['holdout_frames'][0]} vs {cand['holdout_frames'][0]}")
    else:
        out["notes"].append("held-out source frames not checked (no capture.frames on one side)")
    if why:
        out["verdict"], out["refused"] = "refused", "; ".join(why)
        out["notes"].append("deltas above are point numbers under different conditions: informational, not gated")
        return out

    out["paired"] = {key: paired(base["per_view"], cand["per_view"], key) for key in VIEW_KEYS}
    raw = out["paired"]["psnr"]
    if raw is None:
        out["notes"].append("fewer than 3 shared held-out views with raw PSNR: no paired test")
    elif raw["ci95"][1] < 0 and raw["mean"] < -th["measurable_drop_min_db"]:
        out["failures"].append(f"measurable raw held-out PSNR drop: mean {raw['mean']:+.3f} dB over {raw['views']} views,"
                               f" 95% CI [{raw['ci95'][0]:+.3f}, {raw['ci95'][1]:+.3f}]")
    elif raw["ci95"][1] < 0:
        out["notes"].append(f"measurable but small raw PSNR drop {raw['mean']:+.3f} dB (CI {raw['ci95']}),"
                            f" under the {th['measurable_drop_min_db']} dB floor")
    if raw and raw["views"] < 6:
        out["notes"].append(f"paired test on only {raw['views']} views: small-sample CI (t at df {raw['views'] - 1}), read it with care")
    if (d := out["deltas"]["holdout_psnr"]) is not None and d < -th["psnr_point_drop_db"]:
        out["failures"].append(f"raw held-out PSNR fell {d:+.3f} dB (limit -{th['psnr_point_drop_db']} dB)")
    if (d := out["deltas"]["holdout_ssim"]) is not None and d < -th["ssim_drop"]:
        out["failures"].append(f"raw held-out SSIM fell {d:+.4f} (limit -{th['ssim_drop']})")
    if fell_back(cand) and not fell_back(base):
        out["failures"].append(f"SfM fell back to DA3 cameras (pose_source {cand.get('pose_source')!r}"
                               f"{', ' + str(cand['sfm_fallback'])[:120] if cand.get('sfm_fallback') else ''});"
                               f" the baseline used {base.get('pose_source')!r}")
    bw, cw = base.get("wall_s"), cand.get("wall_s")
    if bw and cw:
        if cw > bw * (1 + th["wall_increase"]):
            out["failures"].append(f"wall time {cw / 60:.1f} min vs baseline {bw / 60:.1f} min"
                                   f" (+{(cw / bw - 1) * 100:.0f}%, limit +{th['wall_increase'] * 100:.0f}%)")
    else:
        out["notes"].append("wall time not checked (unknown on one side)")
    if out["failures"]:
        out["verdict"] = "fail"
    return out


# ---------------------------------------------------------------- reports

def fmt(value, spec="+.2f"):
    return "-" if value is None else format(value, spec)


def markdown(title: str, rows: list[dict]) -> str:
    lines = [f"# {title}", "", f"Overall: **{overall(rows)}**", "",
             "| case | baseline | candidate | verdict | raw PSNR base -> cand | paired raw dPSNR [95% CI] (views) "
             "| dSSIM | d aligned | d masked | wall min base -> cand |", "|" + "---|" * 10]
    for r in rows:
        p = (r.get("paired") or {}).get("psnr")
        pair = f"{p['mean']:+.2f} [{p['ci95'][0]:+.2f}, {p['ci95'][1]:+.2f}] ({p['views']})" if p else "-"
        wall = f"{fmt(r['baseline_wall_s'] and r['baseline_wall_s'] / 60, '.1f')} -> {fmt(r['candidate_wall_s'] and r['candidate_wall_s'] / 60, '.1f')}"
        d = r["deltas"]
        lines.append(f"| {r.get('case', '-')} | {str(r['baseline'])[:8]} | {str(r['candidate'])[:8]} | **{r['verdict']}** "
                     f"| {fmt(r['baseline_psnr'], '.2f')} -> {fmt(r['candidate_psnr'], '.2f')} | {pair} | {fmt(d['holdout_ssim'], '+.3f')} "
                     f"| {fmt(d['holdout_psnr_aligned'])} | {fmt(d['holdout_psnr_masked'])} | {wall} |")
    for r in rows:
        lines += ["", f"## {r.get('case', '-')}: {r['verdict']}"]
        lines += [f"- REFUSED: {r['refused']}"] if r["refused"] else []
        lines += [f"- FAIL: {text}" for text in r["failures"]]
        lines += [f"- note: {text}" for text in r["notes"]]
    return "\n".join(lines) + "\n"


def overall(rows: list[dict]) -> str:
    verdicts = {r["verdict"] for r in rows}
    return "fail" if "fail" in verdicts else "refused" if "refused" in verdicts else "pass"


def write_report(mode: str, title: str, rows: list[dict], folder: Path | None = None) -> Path:
    folder = folder or HERE / "reports" / f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{mode}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "report.json").write_text(json.dumps({"overall": overall(rows), "rows": rows}, indent=1), encoding="utf-8")
    (folder / "report.md").write_text(markdown(title, rows), encoding="utf-8")
    return folder


EXIT = {"pass": 0, "fail": 1, "refused": 2}


# ---------------------------------------------------------------- suite + online run (run_variants.py's loop)

def load_suite(path: Path = SUITE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def accept(suite: dict, case: str, snap: dict, path: Path = SUITE) -> None:
    if snap.get("state") != "complete" or not snap["per_view"]:
        raise SystemExit(f"refusing to accept job {snap.get('job_id')} as {case}'s baseline: it has no completed evaluation")
    entry = suite["cases"][case]
    if snap.get("capture_id") not in (None, entry["capture"]):
        raise SystemExit(f"refusing: job {snap['job_id']} is capture {snap['capture_id']}, case {case} is {entry['capture']}")
    previous = (entry.get("baseline") or {}).get("job_id")
    # ponytail: older job.json has no capture_id; the case's capture is stamped on trust (accept is a deliberate act)
    entry["baseline"] = {**snap, "capture_id": entry["capture"], "accepted_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "replaced": previous}
    path.write_text(json.dumps(suite, indent=1) + "\n", encoding="utf-8")
    print(f"{case}: baseline {previous} -> {snap['job_id']} written to {path}")


def call(method: str, path: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(server + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def submit_and_wait(name: str, case: dict, log) -> tuple[str, float]:
    """Wait for an idle queue, submit, poll until finished. Never cancels, never resubmits on a poll error."""
    while busy := [j["job_id"] for j in call("GET", "/jobs")["jobs"] if j["state"] not in DONE]:
        log(event="waiting_for_idle_queue", active=busy)
        time.sleep(POLL_S)
    started = time.time()
    job_id = call("POST", f"/captures/{case['capture']}/jobs/spatial", case["options"])["job_id"]
    log(event="submitted", case=name, capture=case["capture"], options=case["options"], job_id=job_id)
    last = None
    while True:
        try:
            job = call("GET", f"/jobs/{job_id}")
        except OSError as error:
            log(event="poll_failed", case=name, job_id=job_id, error=str(error))
            time.sleep(POLL_S)
            continue
        status = job.get("status") or {}
        phase = (job.get("state"), status.get("progress"), status.get("message"))
        if phase != last:
            log(event="phase", case=name, job_id=job_id, state=phase[0], progress=phase[1], message=phase[2],
                elapsed_s=round(time.time() - started))
            last = phase
        if job.get("state") in DONE:
            wall = time.time() - started
            log(event="finished", case=name, job_id=job_id, state=job["state"], wall_s=round(wall))
            return job_id, wall
        time.sleep(POLL_S)


def run(tier: str, do_accept: bool) -> int:
    suite = load_suite()
    if tier not in suite["tiers"]:
        raise SystemExit(f"unknown tier {tier!r}; suite.json has {sorted(suite['tiers'])}")
    names = suite["tiers"][tier]
    folder = HERE / "reports" / f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-run-{tier}"
    folder.mkdir(parents=True, exist_ok=True)

    def log(**row):
        row["at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        with (folder / "jobs.jsonl").open("a", encoding="utf-8") as out:
            out.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)

    rows = []
    for name in names:
        case = suite["cases"][name]
        job_id, wall = submit_and_wait(name, case, log)
        snap = fetch(job_id, wall_s=wall)
        row = {"case": name, **compare(case["baseline"], snap, suite.get("thresholds"))}
        rows.append(row)
        write_report(f"run-{tier}", f"Regression gate, tier {tier}", rows, folder)  # partial report after every case
        if do_accept and snap.get("state") == "complete":
            accept(suite, name, snap)
    print(markdown(f"Regression gate, tier {tier}", rows))
    print(f"report: {folder / 'report.md'}")
    return EXIT[overall(rows)]


def main(argv: list[str]) -> int:
    global server
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--host", default="localhost")
    sub = parser.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("run")
    r.add_argument("tier")
    r.add_argument("--accept", action="store_true", help="write each completed job as its case's new baseline")
    c = sub.add_parser("compare")
    c.add_argument("baseline")
    c.add_argument("candidate")
    c.add_argument("--case", help="label for the report (default: BASELINE if it is a suite case)")
    a = sub.add_parser("accept")
    a.add_argument("case")
    a.add_argument("job")
    args = parser.parse_args(argv)
    server = f"http://{args.host}:{args.port}"
    if args.mode == "run":
        return run(args.tier, args.accept)
    suite = load_suite()
    if args.mode == "accept":
        accept(suite, args.case, fetch(args.job))
        return 0
    case = suite["cases"].get(args.baseline)
    base = case["baseline"] if case else fetch(args.baseline)
    row = {"case": args.case or (args.baseline if case else "-"), **compare(base, fetch(args.candidate), suite.get("thresholds"))}
    folder = write_report("compare", f"Regression gate, offline compare {str(row['baseline'])[:8]} -> {str(row['candidate'])[:8]}", [row])
    print(markdown("Offline compare", [row]))
    print(f"report: {folder / 'report.md'}")
    return EXIT[row["verdict"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
