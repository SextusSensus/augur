"""Self-check for local/server.py and local/localgcs.py. Stdlib only: python local/test_server.py"""
import base64
import io
import json
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlparse

TMP = Path(tempfile.mkdtemp(prefix="xl-local-test-"))
os.environ.update(LOCAL_STORAGE_ROOT=str(TMP / "storage"), AUGUR_API_KEY="test-key", AUGUR_CANCEL_GRACE="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_import  # noqa: E402
import localgcs  # noqa: E402
import server  # noqa: E402

# Stand-in panorama worker with hy_pano_worker.py's storage layout and status format.
FAKE = TMP / "fake_worker.py"
FAKE.write_text('''
import json, os, sys, time
import localgcs as storage
bucket = storage.Client().bucket(os.environ["GCS_BUCKET"])
job = os.environ["JOB_ID"]
request = json.loads(bucket.blob(f"jobs/{job}/request.json").download_as_text())
print("fake worker", job, flush=True)
if request.get("fail"):
    sys.exit(3)
def emit(kind, progress, **extra):
    bucket.blob(f"jobs/{job}/status.json").upload_from_string(json.dumps({"type": kind, "progress": progress, **extra}))
emit("progress", 10, message="working")
time.sleep(request.get("sleep", 0))
bucket.blob(f"panoramas/{job}-panorama-native.png").upload_from_string(b"PNG-BYTES")
emit("complete", 100, image_url=f"/outputs/{job}-panorama-native.png")
''')
server.KINDS["panorama"].update(argv=[str(FAKE)], cwd=TMP)
server.KINDS["spatial"].update(argv=["-c", "pass"])  # exits 0 without writing any status
server.WORLDMODEL = TMP / "no-worldmodel"  # artifacts missing regardless of what the repo holds

httpd = server.make_server("127.0.0.1", 0)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{httpd.server_address[1]}"
FINISHED = {"complete", "error", "cancelled"}


def call(method, path, body=None, key="test-key"):
    data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, method=method, data=data)
    if key:
        request.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read(), response.headers.get("Content-Type")
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers.get("Content-Type")


def json_call(*args, **kwargs):
    code, data, _ = call(*args, **kwargs)
    return code, json.loads(data)


def wait_for(job_id, states, seconds=30):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        view = json_call("GET", f"/jobs/{job_id}")[1]
        if view["state"] in states:
            return view
        time.sleep(0.1)
    raise AssertionError(f"job {job_id} never reached {states}: {view}")


# Keyed mode: /health is open, everything else needs the bearer key.
code, health = json_call("GET", "/health", key=None)
assert code == 200 and health["auth"] is True and health["queue_length"] == 0 and health["running"] is None, health
assert call("GET", "/jobs/" + "0" * 32, key=None)[0] == 401
assert call("POST", "/jobs/panorama", {"request": {"prompt": "a quiet library"}}, key="wrong")[0] == 401
assert call("PUT", "/captures/run.zip", b"PK", key=None)[0] == 401
assert call("GET", "/captures", key="wrong")[0] == 401
# Keyless mode (AUGUR_API_KEY empty): every endpoint is open and /health says so.
server.API_KEY, saved_key = "", server.API_KEY
try:
    assert json_call("GET", "/health", key=None)[1]["auth"] is False
    assert json_call("GET", "/jobs", key=None)[0] == 200
    assert json_call("GET", "/captures", key="anything")[0] == 200
finally:
    server.API_KEY = saved_key

# Boundary validation.
assert call("POST", "/jobs/nope", {})[0] == 404
assert call("POST", "/jobs/object", {"request": {"mode": "image"}, "files": {"../x.png": "AAAA"}})[0] == 400
assert call("POST", "/jobs/spatial", {"request": {"image_urls": ["file:///etc/passwd"]}})[0] == 400
server.MAX_BODY, saved_limit = 64, server.MAX_BODY
assert call("POST", "/jobs/panorama", {"request": {"prompt": "y" * 200}})[0] == 413
server.MAX_BODY = saved_limit

# Submit -> poll -> complete -> artifact download, with a second job cancelled while queued.
code, a = json_call("POST", "/jobs/panorama", {"request": {"prompt": "a quiet library", "sleep": 1.5}})
assert code == 202 and a["kind"] == "panorama" and a["status_url"] == f"/jobs/{a['job_id']}", a
b = json_call("POST", "/jobs/panorama", {"request": {"prompt": "never runs"}})[1]
view = json_call("GET", f"/jobs/{b['job_id']}")[1]
assert view["state"] == "queued" and view["queue_position"] >= 0, view
assert json_call("POST", f"/jobs/{b['job_id']}/cancel")[1]["state"] == "cancelled"
done = wait_for(a["job_id"], FINISHED)
assert done["state"] == "complete" and done["status"]["type"] == "complete", done
urls = {item["name"]: item["url"] for item in done["artifacts"]}
image, log = f"panoramas/{a['job_id']}-panorama-native.png", f"jobs/{a['job_id']}/worker.log"
assert image in urls and log in urls, urls
assert call("GET", urls[image]) == (200, b"PNG-BYTES", "image/png")
assert b"fake worker" in call("GET", urls[log])[1]
view = wait_for(b["job_id"], {"cancelled"})
assert not any(item["name"].endswith("worker.log") for item in view["artifacts"]), "cancelled queued job ran"

# Cancel while running: the fake ignores the marker, so the server terminates it after the grace.
c = json_call("POST", "/jobs/panorama", {"request": {"prompt": "a long render", "sleep": 60}})[1]
wait_for(c["job_id"], {"running"})
assert json_call("GET", "/health", key=None)[1]["running"]["job_id"] == c["job_id"]
assert json_call("POST", f"/jobs/{c['job_id']}/cancel")[1]["state"] == "cancelling"
view = wait_for(c["job_id"], FINISHED)
assert view["state"] == "cancelled" and f"jobs/{c['job_id']}/cancel" in {i["name"] for i in view["artifacts"]}, view

# Non-zero exit without a status -> the server writes an error status in the worker's format.
d = json_call("POST", "/jobs/panorama", {"request": {"prompt": "broken", "fail": True}})[1]
view = wait_for(d["job_id"], FINISHED)
assert view["state"] == "error" and view["status"]["type"] == "error" and "code 3" in view["status"]["message"], view

# Spatial upload wiring: file -> inputs/ + gs:// URL the worker downloads through client.bucket(netloc).
s = json_call("POST", "/jobs/spatial", {"request": {"max_points": 20000},
                                        "files": {"a.jpg": base64.b64encode(b"JPEG").decode()}})[1]
stored = json.loads(localgcs.Client().bucket("local").blob(f"spatial-jobs/{s['job_id']}/request.json").download_as_text())
assert stored["max_points"] == 20000 and stored["optimize_gaussians"] is True, stored
source = urlparse(stored["image_urls"][0])
assert localgcs.Client().bucket(source.netloc).blob(source.path.lstrip("/")).download_as_bytes() == b"JPEG"
view = wait_for(s["job_id"], FINISHED)  # exits 0 without a status
assert view["state"] == "error" and view["status"]["state"] == "error", view
assert call("POST", "/jobs/cinematic", {"request": {"source_job_id": s["job_id"]}})[0] == 409  # source not complete

# localgcs: traversal rejected, NotFound on missing blobs, the rest of the worker API, atomic writes.
(TMP / "secret.txt").write_text("secret")
bucket = localgcs.Client().bucket("local")
for bad in ("../secret.txt", "../../secret.txt", "/etc/passwd", ""):
    try:
        bucket.blob(bad)
        raise AssertionError(f"blob name {bad!r} accepted")
    except ValueError:
        pass
for bad in ("..", ".", "a/b"):
    try:
        localgcs.Client().bucket(bad)
        raise AssertionError(f"bucket name {bad!r} accepted")
    except ValueError:
        pass
try:
    bucket.blob("missing.json").download_as_text()
    raise AssertionError("missing blob did not raise")
except localgcs.NotFound as error:
    assert isinstance(error, FileNotFoundError)
(TMP / "src.bin").write_bytes(b"x" * 10)
bucket.blob("t/a.bin").upload_from_filename(TMP / "src.bin")
bucket.copy_blob(bucket.blob("t/a.bin"), bucket, "t/b.bin")
bucket.blob("t/b.bin").download_to_filename(TMP / "out.bin")
assert (TMP / "out.bin").read_bytes() == b"x" * 10 and bucket.blob("t/b.bin").exists()
bucket.blob("t/b.bin").delete()
assert not bucket.blob("t/b.bin").exists() and not list(bucket.path.glob("t/.tmp-*"))
assert call("GET", "/files/..%2F..%2Fsecret.txt")[0] == 400
assert call("GET", "/files/jobs/../../secret.txt")[0] == 400
assert call("GET", "/files/nope.png")[0] == 404

# /decide fails closed while the trained artifacts are absent.
code, body = json_call("POST", "/decide", {"state": [], "history": [], "candidate_actions": [], "goal": {}})
assert code == 503 and "evaluation-custody.json" in body["error"], body

# ---- iOS capture bundles -------------------------------------------------------------------
def zipped(entries):
    """entries: {name: bytes}, or {name: (bytes, unix_mode)} for a symlink or other special entry."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name)
            if isinstance(data, tuple):
                data, mode = data
                info.external_attr = mode << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def pose_line(frame_id, tx, fx=500.0, width=640):
    # A PoseRecord as PoseJSONLWriter writes it: ARKit camera-to-world, identity rotation here.
    t = {f"m{r}{c}": float(r == c) for r in range(4) for c in range(4)}
    t.update(m03=tx, translationX=tx, translationY=0.0, translationZ=0.0)
    fov = 2 * math.degrees(math.atan(width / (2 * fx)))
    return json.dumps({"frameID": frame_id, "rgbFrameTimestamp": 100 + frame_id / 30, "trackingState": "normal",
                       "transform": t, "intrinsics": {"fx": fx, "fy": fx, "cx": 320.0, "cy": 240.0,
                                                      "matrix": [fx, 0, 320.0, 0, fx, 240.0, 0, 0, 1]},
                       "optics": {"focalLengthX": fx, "focalLengthY": fx, "fieldOfViewDegreesHorizontal": fov}})


def close(a, b):
    return all(abs(x - y) < 1e-6 for row_a, row_b in zip(a, b) for x, y in zip(row_a, row_b))


SEG, RUN, FRAMES = "seg-0001", "6F1A2B3C-0000-4000-8000-000000000001", 40
bundle = {  # Documents/Runs/<runId>/ zipped the way the Files app's Compress does it: one top-level folder
    f"{RUN}/run.json": json.dumps({"id": RUN, "startedAt": 783000000.0, "endedAt": 783000004.5}).encode(),
    f"{RUN}/imu/capture_bundle/imu.jsonl": b'{"sampleID":0}\n{"sampleID":1}\n{"sampleID":2}\n',
    f"{RUN}/depth/capture_bundle/depth/frame_00000000.png": b"PNG",
    f"{RUN}/metadata/capture_bundle/pose.jsonl": "\n".join(pose_line(2 * i, 0.1 * i) for i in range(FRAMES)).encode(),
    # Video frame ids are the recorder's camera-frame ids (every other frame here); one write was dropped.
    f"{RUN}/metadata/capture_bundle/video/{SEG}_frames.ndjson": "\n".join(
        [json.dumps({"frameID": 2 * i, "sourceTimestampSeconds": 100 + i / 15, "segmentID": SEG, "dropped": False})
         for i in range(FRAMES)] + [json.dumps({"frameID": 81, "segmentID": SEG, "dropped": True})]).encode(),
}
has_ffmpeg = bool(capture_import.ffmpeg() and capture_import.ffprobe())
if has_ffmpeg:
    movie = TMP / f"{SEG}.mov"
    subprocess.run([capture_import.ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc=size=640x480:rate=30",
                    "-frames:v", str(FRAMES), "-pix_fmt", "yuv420p", str(movie)], check=True)
    bundle[f"{RUN}/video/capture_bundle/{SEG}.mov"] = movie.read_bytes()
else:
    print("SKIP: ffmpeg/ffprobe not on PATH, so the capture test runs without a video "
          "(no frame sampling, no pose hand-off); install ffmpeg to run that part")

code, record = json_call("PUT", "/captures/run.zip", zipped(bundle))
assert code == 201 and record["name"] == "run.zip", record
summary, cid = record["summary"], record["capture_id"]
assert summary["run_id"] == RUN and summary["duration_s"] == 4.5 and summary["poses"] == FRAMES, summary
assert summary["has_poses"] and summary["has_intrinsics"] and summary["has_depth"] and summary["imu_samples"] == 3, summary
assert summary["streams"] == ["video", "depth", "imu", "metadata"][0 if has_ffmpeg else 1:], summary
assert json_call("GET", f"/captures/{cid}")[1]["summary"] == summary
assert [c["capture_id"] for c in json_call("GET", "/captures")[1]["captures"]] == [cid]
assert any("no video" in problem for problem in summary["problems"]) != has_ffmpeg, summary["problems"]
if has_ffmpeg:
    assert summary["video"] == {"segments": 1, "frames": FRAMES, "width": 640, "height": 480, "rotation": 0}, summary
    assert summary["posed_frames"] == FRAMES and not summary["problems"], summary
    code, job = json_call("POST", f"/captures/{cid}/jobs/spatial", {"frames": 6, "max_points": 20000})
    assert code == 202 and job["kind"] == "spatial" and job["poses"] is True, job
    stored = json.loads(localgcs.Client().bucket("local").blob(f"spatial-jobs/{job['job_id']}/request.json").download_as_text())
    assert len(stored["image_urls"]) == 6 and stored["max_points"] == 20000 and stored["optimize_gaussians"], stored
    for url in stored["image_urls"]:
        source = urlparse(url)
        assert localgcs.Client().bucket(source.netloc).blob(source.path.lstrip("/")).download_as_bytes()[:2] == b"\xff\xd8"
    ids = [frame["frame_id"] for frame in job["frames"]]
    assert ids == sorted(set(ids)) and ids[0] <= 8 and ids[-1] >= 2 * (FRAMES - 5), ids  # spread end to end
    for frame_id, w2c, k in zip(ids, stored["extrinsics"], stored["intrinsics"]):
        # Identity ARKit rotation -> OpenCV w2c rotation diag(1,-1,-1), translation -R^T t = (-tx, 0, 0).
        assert close(w2c, [[1, 0, 0, -0.1 * frame_id / 2], [0, -1, 0, 0], [0, 0, -1, 0], [0, 0, 0, 1]]), (frame_id, w2c)
        assert k == [[500, 0, 320], [0, 500, 240], [0, 0, 1]], k
    assert json_call("GET", f"/captures/{cid}")[1]["jobs"] == [job["job_id"]]
    plain = json_call("POST", f"/captures/{cid}/jobs/spatial", {"frames": 6, "use_poses": False})[1]
    assert plain["poses"] is False and "extrinsics" not in json.loads(localgcs.Client().bucket("local").blob(
        f"spatial-jobs/{plain['job_id']}/request.json").download_as_text())
    assert call("POST", f"/captures/{cid}/jobs/spatial", {"frames": 1})[0] == 400
else:
    code, body = json_call("POST", f"/captures/{cid}/jobs/spatial", {})
    assert code == 503 and "ffmpeg" in body["error"], body
assert call("POST", "/captures/" + "0" * 32 + "/jobs/spatial", {})[0] == 404
assert call("GET", "/captures/" + "0" * 32)[0] == 404

# ARKit -> OpenCV with a real rotation: a camera at (1,2,3) turned 90 deg about +y looks down
# world -x, so the world point 2 m ahead of it must land at OpenCV camera coordinates (0, 0, 2).
turned = {"transform": {f"m{r}{c}": v for r, row in enumerate(
    [[0, 0, 1, 1], [0, 1, 0, 2], [-1, 0, 0, 3], [0, 0, 0, 1]]) for c, v in enumerate(row)}}
w2c = capture_import.opencv_w2c(turned)
point = [sum(w2c[r][c] * v for c, v in enumerate([-1, 2, 3, 1])) for r in range(3)]
assert close([point], [[0, 0, 2]]), point

# Upload safety: traversal, absolute and drive paths, symlinks, caps, non-zips, bad names.
def listing():
    return sorted(p.as_posix() for p in (TMP / "storage" / "local" / "captures").rglob("*"))  # jobs write elsewhere


before = listing()
for bad in ({"run/../../evil.txt": b"x"}, {"../evil.txt": b"x"}, {"/abs/evil.txt": b"x"}, {"C:/evil.txt": b"x"},
            {"run\\..\\evil.txt": b"x"}, {"ok.txt": b"x", "run/link": (b"/etc/passwd", stat.S_IFLNK | 0o777)}):
    code, body = json_call("PUT", "/captures/bad.zip", zipped(bad))
    assert code == 400 and "zip entry" in body["error"], (bad, code, body)
assert not list(TMP.rglob("evil.txt")) and listing() == before
assert call("PUT", "/captures/bad.zip", b"not a zip at all")[0] == 400
assert call("PUT", "/captures/..%2Fx.zip", zipped({"a": b"x"}))[0] == 400
capture_import.MAX_CAPTURE, saved_cap = 64, capture_import.MAX_CAPTURE
assert call("PUT", "/captures/big.zip", zipped({"a": b"x" * 1000}))[0] == 413  # the upload itself
capture_import.MAX_CAPTURE = 2000
assert call("PUT", "/captures/bomb.zip", zipped({"a": b"\0" * 100_000}))[0] == 413  # what it unpacks to
capture_import.MAX_CAPTURE = saved_cap
capture_import.MAX_ENTRIES, saved_entries = 2, capture_import.MAX_ENTRIES
assert call("PUT", "/captures/many.zip", zipped({f"f{i}": b"x" for i in range(3)}))[0] == 413
capture_import.MAX_ENTRIES = saved_entries
assert listing() == before, "a refused upload left files behind"
assert len(json_call("GET", "/captures")[1]["captures"]) == 1

# A zip of the whole Runs folder becomes one capture per run.
runs = {f"Runs/{run_id}/{name}": data for run_id in ("RUN-A", "RUN-B") for name, data in (
    ("run.json", json.dumps({"id": run_id, "startedAt": 783000000.0, "endedAt": 783000002.0}).encode()),
    ("imu/capture_bundle/imu.jsonl", b'{"t":0}\n'))}
code, record = json_call("PUT", "/captures/Runs.zip", zipped(runs))
assert code == 201 and len(record["also_imported"]) == 1, record
listed = {c["summary"]["run_id"]: c for c in json_call("GET", "/captures")[1]["captures"]}
assert {"RUN-A", "RUN-B"} <= set(listed) and len(listed) == 3, listed
assert listed["RUN-B"]["capture_id"] in record["also_imported"] and listed["RUN-B"]["summary"]["imu_samples"] == 1

httpd.shutdown()
shutil.rmtree(TMP, ignore_errors=True)
print("local server self-check passed")
