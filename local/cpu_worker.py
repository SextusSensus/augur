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

import contextlib
import json
import os
import subprocess
import sys
import threading
import time
from collections import Counter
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


EGOHAND = Path(os.environ.get("AUGUR_EGOHAND_DIR", "/mnt/models/egohand"))


def sha256_of(path: Path) -> str:
    """sha256 of a file, cached beside it (the checkpoint is 3.5 GB)."""
    import hashlib

    cache = path.with_name(path.name + ".sha256")
    if cache.is_file() and cache.stat().st_mtime >= path.stat().st_mtime:
        return cache.read_text().strip()
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    cache.write_text(h.hexdigest())
    return h.hexdigest()


GPU_WAIT_S = float(os.environ.get("AUGUR_TWIN_GPU_WAIT_S", 1800))
EGOHAND_MAX_S = 3000  # one video's EgoHand limit: under the server's stall guard (STALL_S 3600 s without a status update)


EXCLUSIVE_KINDS = ("object", "panorama", "worldgen", "framecrafter", "viewcrafter")  # server.py KINDS that use the GPU without its lock


def exclusive_jobs(states=("running", "queued")) -> str:
    """The server jobs in those states that use the GPU without the GPU lock ("" when none). As
    spatial/service/robot_camera.exclusive_jobs (not imported: this worker runs under a Python without numpy)."""
    import urllib.request

    request = urllib.request.Request(os.environ.get("AUGUR_URL", "http://127.0.0.1:8787") + "/jobs",
                                     headers={"Authorization": f"Bearer {os.environ['AUGUR_API_KEY']}"} if os.environ.get("AUGUR_API_KEY") else {})
    try:
        jobs = json.load(urllib.request.urlopen(request, timeout=30))["jobs"]
    except Exception as error:  # noqa: BLE001  a server too busy to answer is not a free GPU
        return f"the server did not answer ({type(error).__name__})"
    return ", ".join(f"{j['kind']} {j['job_id'][:8]}" for j in jobs
                     if j.get("kind") in EXCLUSIVE_KINDS and j.get("state") in states)


def gpu_slot(state, why: str, queued: bool = True):
    """The GPU slot every fit takes (worker.gpu_slot's exclusive flock, as spatial/service/robot_camera.py takes it), held
    only while no lock-less GPU job (EXCLUSIVE_KINDS) is running or queued; asked for every 30 s with the status kept moving
    (the server's stall guard). None after GPU_WAIT_S without it. why: what the GPU is wanted for, for the status. queued:
    count queued ones too (a side-lane job: a queued fit may start beside it); a GPU-lane job's queued ones wait for it."""
    import fcntl

    path = os.environ.get("AUGUR_GPU_LOCK") or Path(os.environ.get("LOCAL_STORAGE_ROOT") or Path.home() / "xl-local-storage") / ".gpu.lock"
    handle, started = open(path, "a+"), time.monotonic()
    while True:
        held, busy = False, ""
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            held = True
            busy = exclusive_jobs(("running", "queued") if queued else ("running",))
            if not busy:
                return handle
            fcntl.flock(handle, fcntl.LOCK_UN)  # fits may use the card meanwhile; ask again later
        except BlockingIOError:
            pass
        waited = time.monotonic() - started
        if waited > GPU_WAIT_S:
            handle.close()
            return None
        state("running", 8, f"Waiting for the GPU to {why} ({busy + ' has it; ' if held and busy else ''}{waited / 60:.0f} min so far)")
        time.sleep(30)


def egohand(me: Path, run: Path, tracker: str, state) -> str | None:
    """NVIDIA EgoHand v1 (OpenMDW-1.1) on the run's video, from boxes around the tracked hands, under the GPU slot (it needs
    ~6 GB of the card); its hands merged into hand_detections_egohand.jsonl. None when done, else why not (the MediaPipe
    hands are used then)."""
    venv, ckpt, src = EGOHAND / "venv/bin/python", EGOHAND / "egohand_s060000_inference.ckpt", EGOHAND / "src/src/python/isaaccapture_egopost"
    if not (venv.is_file() and ckpt.is_file() and src.is_dir()):
        return "not installed"
    work = me / "egohand"
    work.mkdir(exist_ok=True)
    py = lambda *args, **kw: subprocess.run([tracker, str(HERE / "hand_tracks.py"), *args], cwd=HERE, stdin=subprocess.DEVNULL,  # noqa: E731
                                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **kw)
    done = py("boxes", str(me / "hand_detections.jsonl"), str(work / "bboxes"), timeout=600)
    if done.returncode != 0:
        return "boxes failed: " + (done.stdout.strip().splitlines() or ["no output"])[-1][:200]
    lens = last_json(done.stdout).get("lens")  # boxes also wrote bboxes/cam.json: the lens worker_twin uses
    (work / "boxes.yaml").write_text(f"detector_backend: saved_bboxes\nsaved_bbox_path: {work / 'bboxes'}\n")
    with open(me / "hand_detections.jsonl", encoding="utf-8") as f:
        videos = [seg["file"] for seg in json.loads(f.readline())["video"]]
    pictures = Counter()  # per video file (its index: the detections' "video"), for its time limit (~0.25 s a picture on an 8 GB card, plus the model load)
    with open(me / "hand_detections.jsonl", encoding="utf-8") as f:
        f.readline()
        for line in f:
            pictures[json.loads(line)["video"]] += 1
    slot = gpu_slot(state, "rebuild the hands in 3D (NVIDIA EgoHand)")
    if slot is None:
        return f"the GPU stayed busy for {GPU_WAIT_S / 60:.0f} min"
    ran, failed = 0, []
    try:
        for n, video in enumerate(videos):
            if not (work / "bboxes" / Path(video).stem).is_dir():  # no hand boxed in this file: nothing for EgoHand to do
                continue
            state("running", 10, f"Rebuilding the hands in 3D on the GPU (NVIDIA EgoHand), video {n + 1} of {len(videos)}")
            done = subprocess.run([str(venv), "inference/scripts/run_egohand_inference_pipeline.py", "--input", str(run / video),
                                   "--egohand_ckpt", str(ckpt), "--bbox_detector_config", str(work / "boxes.yaml"),
                                   "--soma_hand_assets", str(EGOHAND / "soma"), "--intrinsics_json", str(work / "bboxes" / "cam.json"),
                                   "--perspective_cropping", "--dtype", "bfloat16", "--batch_size", "8", "--frame_batch_size", "64",
                                   "--no_save_videos", "--output_dir", str(work / "out")],
                                  cwd=src, env={**os.environ, "PYTHONPATH": str(src), "PYOPENGL_PLATFORM": "egl",
                                                "LD_LIBRARY_PATH": ":".join(x for x in (str(Path(tracker).parent.parent / "gl"), os.environ.get("LD_LIBRARY_PATH")) if x)},
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  timeout=min(300 + 0.5 * pictures[n], EGOHAND_MAX_S))
            with open(work / "egohand.log", "a", encoding="utf-8") as log:
                log.write(f"== {video}\n{done.stdout[-20000:]}\n")
            if done.returncode == 0:
                ran += 1
            else:
                failed.append(f"{video}: " + (done.stdout.strip().splitlines() or ["no output"])[-1][:150])
    except subprocess.TimeoutExpired as error:
        failed.append(f"{Path(str(error.cmd[3])).name if len(error.cmd) > 3 else 'a video'}: over its time limit (later videos skipped)")
    finally:
        slot.close()  # releases the flock
    if not ran:
        return "EgoHand failed: " + "; ".join(failed)[:300] if failed else "no hand to rebuild"
    state("running", 12, "Checking the EgoHand checkpoint and merging its hands")  # the stall guard: hashing 3.5 GB takes a while
    note = {"name": "NVIDIA EgoHand v1", "licence": "OpenMDW-1.1 (model and code); SOMA-X hand assets Apache-2.0",
            "checkpoint": ckpt.name, "checkpoint_sha256": sha256_of(ckpt), "dtype": "bfloat16",
            "boxes": "MediaPipe tracks, 1.3 x their extent", "lens": lens, "videos_failed": failed or None,
            "smoothing": "EgoHand's own motion-adaptive smoothing (its default) before worker_twin's own"}
    done = py("merge", str(me / "hand_detections.jsonl"), str(work / "out"), str(me / "hand_detections_egohand.jsonl"), json.dumps(note), timeout=600)
    if done.returncode != 0:
        return "merge failed: " + (done.stdout.strip().splitlines() or ["no output"])[-1][:200]
    sys.stdout.write(f"EgoHand hands merged: {done.stdout.strip()[-300:]}\n")
    return None


def main() -> int:
    job_id = os.environ["JOB_ID"]
    root = Path(os.environ["LOCAL_STORAGE_ROOT"]) / os.environ.get("GCS_BUCKET", "local")
    me = next(folder for folder in (root / "export-jobs" / job_id, root / "align-jobs" / job_id, root / "worker-twins" / job_id,
                                    root / "twin-train" / job_id, root / "twin-objects" / job_id)
              if (folder / "request.json").is_file())
    request = json.loads((me / "request.json").read_text())
    task = request["tool"]
    shown = {key: request[key] for key in ("capture_id", "dataset", "task", "iphone_capture_id", "mentra_capture_id", "twin_job_id")
             if request.get(key)}
    state = lambda st, pct, msg, **extra: write(me / "status.json", job_id=job_id, state=st, progress=pct, message=msg, **shown, **extra)
    python = os.environ.get("AUGUR_PYTHON_CPU_TOOLS") or os.environ.get("AUGUR_PYTHON_SPATIAL") or sys.executable
    if task == "export":
        out = Path(request["out"])
        argv = [python, str(HERE / "lerobot_export.py"), request["source"], str(out), f"--task={request['task']}"]
        if request.get("mentra_only"):
            argv.append("--mentra-only")
        if request.get("seconds"):
            argv += ["--seconds", str(request["seconds"])]
        if request.get("mentra_root"):
            argv += ["--mentra", request["mentra_root"]]
        doing = "Turning the recording into a LeRobot episode"
    elif task == "twin_train":
        argv = [python, str(HERE.parent / "spatial" / "service" / "twin_train.py"), request["twin_json"], str(me),
                "--stage", request.get("stage", "both"), "--minutes", str(request.get("minutes", 20)),
                "--status", str(me / "train_status.json"), f"--task={request.get('task') or 'unlabeled'}"]
        if request.get("objects"):
            argv += ["--objects", request["objects"]]
        if request.get("segments"):
            argv += ["--segments", request["segments"]]
        parent = Path(request["resume"]) if request.get("resume") else None  # the newest finished run on this twin
        with contextlib.suppress(OSError, ValueError):
            if parent and json.loads((parent / "status.json").read_text()).get("state") != "complete":
                parent = None  # an errored or cancelled run is not carried on from
        if parent and request.get("stage", "both") != "bc":  # bc alone always starts fresh
            argv += ["--resume", str(parent)]
        train_slot = gpu_slot(state, "train the robot", queued=False)  # the GPU stays free of EgoHand and robot renders meanwhile
        device = "cuda" if train_slot is not None else "cpu"  # the GPU stayed busy: train on the CPU, and say so
        argv += ["--device", device] + (["--gpu-slot-held"] if train_slot is not None else [])
        shown["device"] = device
        doing = ("Training the robot on the twin (imitation, then reinforcement learning in simulation"
                 + ("" if train_slot is not None else f"; on the CPU: the GPU stayed busy for {GPU_WAIT_S / 60:.0f} min") + ")")
    elif task == "twin_objects":
        argv = [python, str(HERE / "twin_objects.py"), request["twin_json"], request["mentra_root"], str(me),
                "--status", str(me / "objects_status.json"), "--top", str(request.get("top", 6)), "--gpu-slot-held"]
        if request.get("segments"):
            argv += ["--segments", request["segments"]]
        doing = "Rebuilding the objects the worker handles as 3D simulation assets"
        objects_slot = gpu_slot(state, "build the 3D objects", queued=False)  # the object engine needs the whole card
        if objects_slot is None:
            state("error", 100, f"The GPU stayed busy for {GPU_WAIT_S / 60:.0f} min: try again when it is free")
            return 1
    elif task == "worker_twin":
        argv = [python, str(HERE / "worker_twin.py"), request["mentra_root"], str(me), "--capture-id", request["capture_id"],
                "--height", str(request["height_m"]), "--photo-root", request["photo_root"],
                # the robot arms solved on the GPU (local/t2_arm_gpu.py; it takes the GPU slot itself and falls back to the CPU)
                "--arm-solver", os.environ.get("AUGUR_ARM_SOLVER", "gpu")]
        hands_argv, hands_note, egohand_note = [], None, None  # --hands <detections>; why the phone's records / not EgoHand
        doing = "Lifting the wearer's hands and arms into 3D"
        # Hands tracked on every picture of the saved video (hand_tracks.py), when the run has one and the hand model
        # and a Python with mediapipe are here; else, or if that step fails, the phone's own hand records as before.
        model = Path(os.environ.get("AUGUR_HAND_MODEL", "/mnt/models/mediapipe/hand_landmarker.task"))
        tracker = os.environ.get("AUGUR_PYTHON_HANDS", "/mnt/models/hands-venv/bin/python")
        run = Path(request["mentra_root"])
        if model.is_file() and Path(tracker).is_file() and ((run / "video.jsonl").is_file() or (run / "videos.jsonl").is_file()):
            state("running", 5, "Tracking the hands on every picture of the video")
            try:  # ~20 ms a picture on the CPU; past 15 min the phone's hands are used rather than losing the whole job
                found = subprocess.run([tracker, str(HERE / "hand_tracks.py"), str(run), str(model), str(me / "hand_detections.jsonl")],
                                       cwd=HERE, env={**os.environ, "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": os.environ.get("AUGUR_CPU_TOOL_THREADS", "4"),
                                                      # mediapipe loads libGLESv2 even on the CPU; the image has none, so they sit beside the venv (gl/)
                                                      "LD_LIBRARY_PATH": ":".join(x for x in (str(Path(tracker).parent.parent / "gl"), os.environ.get("LD_LIBRARY_PATH")) if x)},
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
                sys.stdout.write(found.stdout[-4000:])
                hands_note = None if found.returncode == 0 else "the video hand tracker failed: " + (found.stdout.strip().splitlines() or ["no output"])[-1][:200]
            except subprocess.TimeoutExpired:
                hands_note = "the video hand tracker took over 15 minutes"
            if hands_note is None:
                hands_argv = ["--hands", str(me / "hand_detections.jsonl")]
                try:  # 3D hands from NVIDIA EgoHand on the GPU, where installed; any failure leaves the MediaPipe hands
                    egohand_note = egohand(me, run, tracker, state)
                except Exception as error:  # noqa: BLE001
                    egohand_note = f"{type(error).__name__}: {error}"[:200]
                if egohand_note is None:
                    hands_argv = ["--hands", str(me / "hand_detections_egohand.jsonl")]
                else:
                    sys.stdout.write(f"EgoHand not used: {egohand_note}\n")
    else:
        out = me
        argv = [python, str(HERE / "mentra_align.py"), request["iphone_root"], request["mentra_root"], str(out)]
        doing = "Finding each glasses frame in the iPhone world"
    started = time.monotonic()
    state("running", 5, doing)
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": os.environ.get("AUGUR_CPU_TOOL_THREADS", "4"), "PYTHONUNBUFFERED": "1"}
    if task == "twin_train" and shown.get("device") == "cuda":  # it holds the GPU slot: let it see the card
        env.pop("CUDA_VISIBLE_DEVICES")
    if task == "worker_twin" and "gpu" in argv[argv.index("--arm-solver") + 1:argv.index("--arm-solver") + 2]:
        env.pop("CUDA_VISIBLE_DEVICES")  # the GPU arm solve takes the GPU slot itself (t2_arm_gpu); MuJoCo stays on the CPU
    extra = hands_argv if task == "worker_twin" else []
    proc = subprocess.Popen(argv + extra, cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    done = threading.Event()

    def beat():  # the tools print little: keep the status moving so the server's stall guard sees life
        while not done.wait(30 if task in ("twin_train", "twin_objects") else 60):
            minutes = f"{(time.monotonic() - started) / 60:.0f} min so far"
            if task in ("twin_train", "twin_objects"):  # relay the tool's own progress
                try:
                    st = json.loads((me / ("train_status.json" if task == "twin_train" else "objects_status.json")).read_text())
                    state("running", int(st.get("progress", 50)), f"{st.get('message', doing)} ({minutes})", stage=st.get("stage"))
                    continue
                except (OSError, ValueError):
                    pass
            state("running", 50, f"{doing} ({minutes})")
    threading.Thread(target=beat, daemon=True).start()
    text = proc.communicate()[0]
    if proc.returncode != 0 and extra and extra[-1].endswith("_egohand.jsonl"):  # EgoHand's hands broke it: MediaPipe's alone
        egohand_note = "the twin failed on EgoHand's hands: " + (text.strip().splitlines() or ["no output"])[-1][:200]
        sys.stdout.write(text)
        extra = ["--hands", str(me / "hand_detections.jsonl")]
        proc = subprocess.Popen(argv + extra, cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        text = proc.communicate()[0]
    if proc.returncode != 0 and extra:  # the tracked hands broke the twin: build it from the phone's hand records instead
        hands_note = "the twin failed on the video's tracked hands: " + (text.strip().splitlines() or ["no output"])[-1][:200]
        sys.stdout.write(text)
        proc = subprocess.Popen(argv, cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        text = proc.communicate()[0]
    done.set()
    sys.stdout.write(text)  # into worker.log
    summary = last_json(text)
    if proc.returncode != 0:
        tail = (text.strip().splitlines() or ["no output"])[-1][:400]
        hint = " (install pyarrow and pandas in the models venv)" if "pyarrow" in text or "pandas" in text else ""
        what = {"export": "Export", "worker_twin": "Worker twin", "twin_train": "Training", "twin_objects": "Building objects"}.get(task, "Alignment")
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
    elif task == "twin_train":
        state("complete", 100, summary.get("message") or "Training finished", summary=summary)
    elif task == "twin_objects":
        state("complete", 100, summary.get("message") or "Objects built", summary=summary)
    elif task == "worker_twin":
        twin_json = me / "worker_twin.json"
        if (HERE / "twin_playback.py").is_file() and twin_json.is_file():  # the smooth display track (never training data)
            state("running", 95, "Smoothing the robot's arms for playback")
            try:
                # playback, then the held dishes fitted to its hands (stand-ins, when this capture has built objects),
                # then playback again so the fingers close on them
                steps = [["twin_playback.py"]]
                if (HERE / "twin_held.py").is_file():
                    steps += [["twin_held.py", "--primitive"], ["twin_playback.py"]]
                if (HERE / "twin_video.py").is_file():  # last, run whatever came before: a seekable display copy of the video
                    steps.append(["twin_video.py"])
                stopped = False
                for step in steps:
                    video = step[0] == "twin_video.py"
                    if stopped and not video:
                        continue
                    pb = subprocess.run([python, str(HERE / step[0]), str(twin_json), "--in-place", *step[1:]], cwd=HERE,
                                        env={**env, "CUDA_VISIBLE_DEVICES": ""}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, timeout=1800)
                    sys.stdout.write(pb.stdout)
                    if pb.returncode != 0:
                        last = f"{step[0]} failed: " + (pb.stdout.strip().splitlines() or ["no output"])[-1][:200]
                        if video:
                            summary["display_video_note"] = last
                        elif "no twin_objects job found" not in pb.stdout:  # no built objects for this capture: no dishes, not a failure
                            summary["playback_note"] = last
                        stopped = True
            except subprocess.TimeoutExpired:
                summary["playback_note"] = f"{step[0]} took over 30 min (earlier passes kept)"
            except OSError as error:
                summary["playback_note"] = f"no smooth playback: {error}"[:240]
        state("complete", 100, f"Twin ready: left hand placed in {summary.get('left_placed', '?')}, right in "
                               f"{summary.get('right_placed', '?')} of {summary.get('samples', '?')} samples"
                               + (f". Hands from the phone's records: {hands_note}" if hands_note else "")
                               + (f". 3D hands from MediaPipe, not EgoHand: {egohand_note}" if egohand_note and not hands_note else ""),
              summary=summary, hands_note=hands_note, egohand_note=egohand_note)
    else:
        state("complete", 100, f"Placed {summary.get('ok', '?')} of {summary.get('frames', '?')} glasses frames in the world", summary=summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
