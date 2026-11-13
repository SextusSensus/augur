"""The "export" and "align" job kinds: CPU tools run through the job queue (one job at a time, so they
never share the machine with a fit), with a status the dashboard can show. Stdlib only; the tools
themselves run in the models venv (AUGUR_PYTHON_SPATIAL).

export  lerobot_export.py: one recording becomes one LeRobot v3 episode under
        datasets/<name>/episodes/<job id>/ and a line in datasets/<name>/dataset.json. Each episode is a
        complete one-episode LeRobot dataset.
        ponytail: no merged multi-episode dataset here; merge episodes with LeRobot's own tool when training.
align   mentra_align.py: a Mentra glasses run localized in an iPhone LiDAR capture's world; writes
        mentra_poses.json into the job folder. A frame it cannot place gets pose null and a reason.
worker_twin  worker_twin.py: a Mentra glasses run on its own (no room): the wearer's head, arms and hands
        over time in their own body frame; writes worker_twin.json into worker-twins/<job id>/.

The server (prepare) validates the request and writes absolute paths into request.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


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


def last_json(text: str) -> dict:
    for line in reversed(text.strip().splitlines()):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return {}


def main() -> int:
    job_id = os.environ["JOB_ID"]
    root = Path(os.environ["LOCAL_STORAGE_ROOT"]) / os.environ.get("GCS_BUCKET", "local")
    me = next(folder for folder in (root / "export-jobs" / job_id, root / "align-jobs" / job_id, root / "worker-twins" / job_id)
              if (folder / "request.json").is_file())
    request = json.loads((me / "request.json").read_text())
    task = request["tool"]
    shown = {key: request[key] for key in ("capture_id", "dataset", "task", "iphone_capture_id", "mentra_capture_id") if request.get(key)}
    state = lambda st, pct, msg, **extra: write(me / "status.json", job_id=job_id, state=st, progress=pct, message=msg, **shown, **extra)
    python = os.environ.get("AUGUR_PYTHON_CPU_TOOLS") or os.environ.get("AUGUR_PYTHON_SPATIAL") or sys.executable
    if task == "export":
        out = Path(request["out"])
        argv = [python, str(HERE / "lerobot_export.py"), request["source"], str(out), "--task", request["task"]]
        if request.get("mentra_only"):
            argv.append("--mentra-only")
        if request.get("seconds"):
            argv += ["--seconds", str(request["seconds"])]
        if request.get("mentra_root"):
            argv += ["--mentra", request["mentra_root"]]
        doing = "Turning the recording into a LeRobot episode"
    elif task == "worker_twin":
        argv = [python, str(HERE / "worker_twin.py"), request["mentra_root"], str(me), "--capture-id", request["capture_id"],
                "--height", str(request["height_m"]), "--photo-root", request["photo_root"]]
        doing = "Lifting the wearer's hands and arms into 3D"
    else:
        out = me
        argv = [python, str(HERE / "mentra_align.py"), request["iphone_root"], request["mentra_root"], str(out)]
        doing = "Finding each glasses frame in the iPhone world"
    started = time.monotonic()
    state("running", 5, doing)
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": os.environ.get("AUGUR_CPU_TOOL_THREADS", "4"), "PYTHONUNBUFFERED": "1"}
    proc = subprocess.Popen(argv, cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    done = threading.Event()

    def beat():  # the tools print little: keep the status moving so the server's stall guard sees life
        while not done.wait(60):
            state("running", 50, f"{doing} ({(time.monotonic() - started) / 60:.0f} min so far)")
    threading.Thread(target=beat, daemon=True).start()
    text = proc.communicate()[0]
    done.set()
    sys.stdout.write(text)  # into worker.log
    summary = last_json(text)
    if proc.returncode != 0:
        tail = (text.strip().splitlines() or ["no output"])[-1][:400]
        hint = " (install pyarrow and pandas in the models venv)" if "pyarrow" in text or "pandas" in text else ""
        what = {"export": "Export", "worker_twin": "Worker twin"}.get(task, "Alignment")
        state("error", 100, f"{what} failed: {tail}{hint}")
        return 1
    if task == "export":
        index = Path(request["dataset_dir"]) / "dataset.json"
        data = json.loads(index.read_text()) if index.is_file() else {"schema": "augur.dataset.v1", "name": request["dataset"],
                                                                      "kind": request["kind"], "created_at": time.time(), "episodes": []}
        data["episodes"].append({"job_id": job_id, "capture_id": request["capture_id"], "task": request["task"], "device": request.get("device"),
                                 "frames": summary.get("frames"), "folder": f"episodes/{job_id}", "added_at": time.time()})
        write(index, **data)
        state("complete", 100, f"Added to dataset {request['dataset']} ({summary.get('frames', '?')} frames)", summary={k: summary.get(k) for k in ("frames", "size", "features")})
    elif task == "worker_twin":
        state("complete", 100, f"Twin ready: left hand placed in {summary.get('left_placed', '?')}, right in "
                               f"{summary.get('right_placed', '?')} of {summary.get('samples', '?')} samples", summary=summary)
    else:
        state("complete", 100, f"Placed {summary.get('ok', '?')} of {summary.get('frames', '?')} glasses frames in the world", summary=summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
