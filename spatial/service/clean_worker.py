"""The "clean" job kind: world_clean.py on a finished spatial job, run through the job queue so it never
shares the machine with a fit (one job at a time) and shows progress like any other job.

Request (clean-jobs/<id>/request.json): {"source_job_id": <32 hex>, "remove_floor_reflections": bool}.
The cleaner writes into <source>/clean-next; on success the old <source>/clean (if any) becomes
clean-prev-<stamp> and clean-next becomes clean, so the viewer never shows half-old, half-new files and
nothing is deleted. Status (clean-jobs/<id>/status.json): state running | complete | error, progress
from the cleaner's "[clean] <stage> done" lines, and on completion the cleaner's summary.

Runs on the CPU in the models venv (CUDA_VISIBLE_DEVICES empty), OMP_NUM_THREADS capped.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

STAGES = ("load", "carve_fog", "mesh", "distance_to_mesh", "surface_votes", "splat", "points", "wall_fill", "glb")
DONE = re.compile(r"^\[clean\] (\w+) done, ([\d.]+) s")
SERVICE = Path(__file__).resolve().parent


def storage() -> Path:
    return Path(os.environ["LOCAL_STORAGE_ROOT"]) / os.environ.get("GCS_BUCKET", "local")


def write(path: Path, **fields) -> None:
    tmp = path.with_name(f".tmp-{path.name}")
    tmp.write_text(json.dumps(fields))
    for attempt in range(100):  # Windows refuses to replace a file the server has open for a poll; Linux never does
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if attempt == 99:
                raise
            time.sleep(0.01)


def progress(done: set) -> int:
    """5..95 over the stages seen so far (carve_fog only runs when the fit skipped it)."""
    stages = [s for s in STAGES if s != "carve_fog" or "carve_fog" in done]
    return 5 + 90 * sum(s in done for s in stages) // len(stages)


def main() -> int:
    job_id = os.environ["JOB_ID"]
    root = storage()
    me = root / "clean-jobs" / job_id
    status = me / "status.json"
    request = json.loads((me / "request.json").read_text())
    source = root / "spatial-jobs" / request["source_job_id"]
    state = lambda st, pct, msg, **extra: write(status, job_id=job_id, state=st, progress=pct, message=msg,
                                                source_job_id=request["source_job_id"], **extra)
    nxt, cur = source / "clean-next", source / "clean"
    state("running", 2, "Starting the world cleaner")
    # This file is stdlib only (it runs under the server's python); the cleaner needs the models venv.
    python = os.environ.get("AUGUR_PYTHON_CLEAN_CHILD") or os.environ.get("AUGUR_PYTHON_SPATIAL") or sys.executable
    cleaner = os.environ.get("AUGUR_WORLD_CLEAN") or str(SERVICE / "world_clean.py")  # tests swap in a stand-in
    argv = [python, "-I", cleaner, str(source), "--out", str(nxt)]
    if request.get("remove_floor_reflections"):
        argv.append("--remove-floor-reflections")
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": os.environ.get("AUGUR_CLEAN_THREADS", "4"),
           "PYTHONUNBUFFERED": "1"}
    done: set = set()
    started = time.monotonic()
    proc = subprocess.Popen(argv, cwd=SERVICE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in proc.stdout:
        sys.stdout.write(line)  # into worker.log
        m = DONE.match(line)
        if m:
            done.add(m[1])
            state("running", progress(done), f"Cleaning: {m[1].replace('_', ' ')} done ({len(done)} steps, "
                                              f"{(time.monotonic() - started) / 60:.0f} min so far)")
    code = proc.wait()
    clean_status = {}
    try:
        clean_status = json.loads((nxt / "clean_status.json").read_text())
    except (OSError, ValueError):
        pass
    if code != 0 or clean_status.get("state") != "cleaned":
        reason = clean_status.get("error") or f"the cleaner exited with code {code}; see worker.log"
        if nxt.is_dir():  # a hard kill leaves "cleaning": say failed, so the dashboard never waits on it
            write(nxt / "clean_status.json", schema="augur.world-clean-status.v1", state="failed", error=reason[:500])
        state("error", 100, f"Cleaning failed: {reason}"[:600])
        return 1
    if cur.exists():
        cur.rename(source / f"clean-prev-{time.strftime('%Y%m%d-%H%M%S')}")
    nxt.rename(cur)
    state("complete", 100, "Cleaned: the clean files are in the world's clean/ folder",
          summary=clean_status.get("summary"), minutes=round((time.monotonic() - started) / 60, 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
