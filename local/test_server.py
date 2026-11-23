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
from urllib.parse import quote, urlparse

TMP = Path(tempfile.mkdtemp(prefix="xl-local-test-"))
os.environ.update(LOCAL_STORAGE_ROOT=str(TMP / "storage"), AUGUR_API_KEY="test-key", AUGUR_CANCEL_GRACE="1",
                  AUGUR_IMPORT_WORKERS="1")  # the capture-import ordering checks below rely on one import thread
for name in [n for n in os.environ if n.startswith(("AUGUR_PYTHON_", "AUGUR_PYTHONPATH_", "AUGUR_TIMEOUT_"))]:
    del os.environ[name]  # inside the container these point the fake workers at real engine venvs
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

# A run finished before a restart, written by an older server (no job.json): it must come back listed.
OLD_RUN = "ab" * 16
(TMP / "storage" / "local" / "spatial-jobs" / OLD_RUN).mkdir(parents=True, exist_ok=True)
(TMP / "storage" / "local" / "spatial-jobs" / OLD_RUN / "request.json").write_text(json.dumps({"image_urls": ["gs://local/x.jpg"]}))
(TMP / "storage" / "local" / "spatial-jobs" / OLD_RUN / "status.json").write_text(json.dumps({"job_id": OLD_RUN, "state": "complete"}))
UNFINISHED = "cd" * 16  # another server's running job: left alone
(TMP / "storage" / "local" / "spatial-jobs" / UNFINISHED).mkdir(parents=True, exist_ok=True)
(TMP / "storage" / "local" / "spatial-jobs" / UNFINISHED / "status.json").write_text(json.dumps({"job_id": UNFINISHED, "state": "running"}))
QUEUED = "ef" * 16  # this server's job, queued when it stopped: comes back queued
(TMP / "storage" / "local" / "spatial-jobs" / QUEUED).mkdir(parents=True, exist_ok=True)
(TMP / "storage" / "local" / "spatial-jobs" / QUEUED / "request.json").write_text(json.dumps({"image_urls": ["gs://local/x.jpg"]}))
(TMP / "storage" / "local" / "spatial-jobs" / QUEUED / "job.json").write_text(json.dumps({"kind": "spatial", "server": server.SERVER_ID, "submitted_at": 1.0}))
OTHERS = "fa" * 16  # the other server's queued job: left alone
(TMP / "storage" / "local" / "spatial-jobs" / OTHERS).mkdir(parents=True, exist_ok=True)
(TMP / "storage" / "local" / "spatial-jobs" / OTHERS / "request.json").write_text(json.dumps({"image_urls": ["gs://local/x.jpg"]}))
(TMP / "storage" / "local" / "spatial-jobs" / OTHERS / "job.json").write_text(json.dumps({"kind": "spatial", "server": "port-9999", "submitted_at": 1.0}))
CANCELLED = "ce" * 16  # cancelled: not listed any more
(TMP / "storage" / "local" / "spatial-jobs" / CANCELLED).mkdir(parents=True, exist_ok=True)
(TMP / "storage" / "local" / "spatial-jobs" / CANCELLED / "status.json").write_text(json.dumps({"job_id": CANCELLED, "state": "cancelled"}))
httpd = server.make_server("127.0.0.1", 0)
assert OLD_RUN in server.jobs and server.jobs[OLD_RUN]["kind"] == "spatial" and UNFINISHED not in server.jobs
assert QUEUED in server.jobs and OTHERS not in server.jobs and CANCELLED not in server.jobs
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

# The dashboard page and its static files are open without the key; /static serves only .js/.wasm under local/static.
with urllib.request.urlopen(BASE + "/", timeout=30) as response:
    page, csp = response.read(), response.headers["Content-Security-Policy"]
assert b'/static/app/main.js' in page and b'type="importmap"' in page, page[:200]
assert call("GET", "/static/app/main.js", key=None)[2] == "application/javascript"  # the page's modules, and its pages/
assert call("GET", "/static/app/pages/worlds.js", key=None)[0] == 200
assert "'wasm-unsafe-eval'" in csp and "worker-src blob:" in csp and "connect-src 'self' blob:" in csp, csp
three = "vendor/three/build/three.module.min.js"
assert call("GET", "/static/" + three, key=None) == (200, (server.STATIC / three).read_bytes(), "application/javascript")
assert call("GET", "/static/viewer.js", key=None)[2] == "application/javascript"
server.STATIC, saved_static = TMP / "static", server.STATIC
(TMP / "static").mkdir()
(TMP / "static" / "sorter.wasm").write_bytes(b"\0asm")
(TMP / "static" / "notes.txt").write_text("not served")
(TMP / "secret.js").write_text("secret")
assert call("GET", "/static/sorter.wasm", key=None) == (200, b"\0asm", "application/wasm")
for bad in ("../secret.js", "..%2Fsecret.js", "%2E%2E/secret.js", "..%5Csecret.js", "./../secret.js",
            quote((TMP / "secret.js").as_posix()), "notes.txt", "missing.js", "", "%00.js"):
    code, data, _ = call("GET", "/static/" + bad, key=None)
    assert code in (400, 404) and b"secret" not in data and b"not served" not in data, (bad, code, data)
server.STATIC = saved_static

# GET /jobs/<id>/viewer.zip: the splat, its start camera and the offline viewer, behind the key.
zid = "f" * 32
splat_bytes = b"ply\nformat binary_little_endian 1.0\nend_header\n" + os.urandom(3 << 20)  # 3 MB: several stream chunks
viewer_camera = {"position": [0, 1.5, 0], "look_at": [0, 1.4, -5], "up": [0.1, 0.99, 0], "fov": 60}
localgcs.Client().bucket("local").blob(f"spatial-jobs/{zid}/scene-splat.ply").upload_from_string(splat_bytes)
localgcs.Client().bucket("local").blob(f"spatial-jobs/{zid}/reconstruction.json").upload_from_string(
    json.dumps({"viewer_camera": viewer_camera, "up": [0, 1, 0], "extrinsic": [[0]] * 100}))
assert call("GET", f"/jobs/{zid}/viewer.zip", key=None)[0] == 401
assert call("GET", f"/jobs/{zid}/viewer.zip", key="wrong")[0] == 401
assert call("GET", f"/jobs/{'0' * 32}/viewer.zip")[0] == 404
assert call("GET", "/jobs/..%2F..%2Fx/viewer.zip")[0] == 404
code, data, kind = call("GET", f"/jobs/{zid}/viewer.zip")
assert code == 200 and kind == "application/zip", (code, kind)
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    assert archive.testzip() is None
    top = f"augur-{zid[:8]}/"
    names = set(archive.namelist())
    expected = {"index.html", "serve.py", "README.txt", "scene.json", "scene-splat.ply", *server.VIEWER_FILES}
    assert names == {top + name for name in expected}, names ^ {top + name for name in expected}
    assert archive.read(top + "scene-splat.ply") == splat_bytes
    assert archive.read(top + "viewer.js") == (server.STATIC / "viewer.js").read_bytes()
    scene = json.loads(archive.read(top + "scene.json"))
    assert scene == {"splat": "scene-splat.ply", "format": "ply", "job_id": zid, "viewer_camera": viewer_camera, "up": [0, 1, 0],
                     "extrinsic": [[0]] * 100, "walk_path": None}, scene  # walk mode: cameras (no walk_path.json here)
    assert archive.read(top + "walk.js") == (server.STATIC / "walk.js").read_bytes()
    assert b"importmap" in archive.read(top + "index.html")

# Boundary validation.
assert call("POST", "/jobs/nope", {})[0] == 404
assert call("POST", "/jobs/object", {"request": {"mode": "image"}, "files": {"../x.png": "AAAA"}})[0] == 400
assert call("POST", "/jobs/spatial", {"request": {"image_urls": ["file:///etc/passwd"]}})[0] == 400
# Image caps: 100 for DA3 geometry, 1000 for LiDAR (it skips DA3). 150 is between them.
many = {"image_urls": [f"gs://local/x/{i}.jpg" for i in range(150)],
        "extrinsics": [[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]] * 150,
        "intrinsics": [[[500, 0, 320], [0, 500, 240], [0, 0, 1]]] * 150}
assert call("POST", "/jobs/spatial", {"request": many})[0] == 400
lidar_of = lambda n: {"geometry": "lidar", "depth_urls": [f"gs://local/x/{i}.depth" for i in range(n)],  # lidar needs depth (schema.py)
                      "depth_confidence_urls": [f"gs://local/x/{i}.conf" for i in range(n)],
                      "depth_intrinsics": [[[200, 0, 96], [0, 200, 128], [0, 0, 1]]] * n}
assert call("POST", "/jobs/spatial", {"request": {**many, **lidar_of(1001), "extrinsics": many["extrinsics"][:1] * 1001,
                                                      "intrinsics": many["intrinsics"][:1] * 1001,
                                                      "image_urls": [f"gs://local/x/{i}.jpg" for i in range(1001)]}})[0] == 400
code, lidar = json_call("POST", "/jobs/spatial", {"request": {**many, **lidar_of(150)}})
assert code == 202, lidar
wait_for(lidar["job_id"], FINISHED)  # the stub spatial worker exits at once; keep the queue clear for the tests below
server.MAX_BODY, saved_limit = 64, server.MAX_BODY
assert call("POST", "/jobs/panorama", {"request": {"prompt": "y" * 200}})[0] == 413
server.MAX_BODY = saved_limit

# Streamed photo uploads: one file per PUT, referenced by gs:// URL, so big photo sets skip the JSON body cap.
batch = "ab" * 16
code, up = json_call("PUT", f"/uploads/{batch}/0000-a.jpg", b"\xff\xd8jpeg-bytes")
assert code == 201 and up == {"url": f"gs://local/uploads/{batch}/0000-a.jpg", "bytes": 12}, up
assert localgcs.Client().bucket("local").blob(f"uploads/{batch}/0000-a.jpg").download_as_bytes() == b"\xff\xd8jpeg-bytes"
assert call("PUT", f"/uploads/{batch}/..%2Fx.jpg", b"x")[0] == 400
assert call("PUT", "/uploads/not-a-batch/a.jpg", b"x")[0] == 404
assert call("PUT", f"/uploads/{batch}/a.jpg", b"x", key="wrong")[0] == 401
server.MAX_UPLOAD, saved_upload = 4, server.MAX_UPLOAD
assert call("PUT", f"/uploads/{batch}/big.jpg", b"x" * 10)[0] == 413
server.MAX_UPLOAD = saved_upload
code, photos = json_call("POST", "/jobs/spatial", {"request": {"image_urls": [up["url"]]}})
assert code == 202, photos
wait_for(photos["job_id"], FINISHED)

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

# Stall guard: a worker that writes no log and no status for STALL_S is stopped, with what it was doing.
server.STALL_S = 2
hung = json_call("POST", "/jobs/panorama", {"request": {"prompt": "hangs", "sleep": 60}})[1]
view = wait_for(hung["job_id"], FINISHED)
server.STALL_S = 3600
assert view["state"] == "error" and "stalled" in view["status"]["message"] and "'working'" in view["status"]["message"], view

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
    assert code == 202 and job["kind"] == "spatial" and job["state"] == "preparing", job
    assert json_call("GET", f"/captures/{cid}")[1]["jobs"] == [job["job_id"]]
    view = wait_for(job["job_id"], FINISHED, seconds=120)  # imported, queued, then the stub worker writes no status
    assert "without a final status" in view["status"]["message"], view
    stored = json.loads(localgcs.Client().bucket("local").blob(f"spatial-jobs/{job['job_id']}/request.json").download_as_text())
    report = stored["capture_report"]  # the import's report is in request.json now that the POST returns at once
    assert report["poses"] is True, report
    assert len(stored["image_urls"]) == 6 and stored["max_points"] == 20000 and stored["optimize_gaussians"], stored
    for url in stored["image_urls"]:
        source = urlparse(url)
        assert localgcs.Client().bucket(source.netloc).blob(source.path.lstrip("/")).download_as_bytes()[:2] == b"\xff\xd8"
    ids = [frame["frame_id"] for frame in report["frames"]]
    assert ids == sorted(set(ids)) and ids[0] <= 8 and ids[-1] >= 2 * (FRAMES - 5), ids  # spread end to end
    for frame_id, w2c, k in zip(ids, stored["extrinsics"], stored["intrinsics"]):
        # Identity ARKit rotation -> OpenCV w2c rotation diag(1,-1,-1), translation -R^T t = (-tx, 0, 0).
        assert close(w2c, [[1, 0, 0, -0.1 * frame_id / 2], [0, -1, 0, 0], [0, 0, -1, 0], [0, 0, 0, 1]]), (frame_id, w2c)
        assert k == [[500, 0, 320], [0, 500, 240], [0, 0, 1]], k
    plain = json_call("POST", f"/captures/{cid}/jobs/spatial", {"frames": 6, "use_poses": False})[1]
    wait_for(plain["job_id"], FINISHED, seconds=120)
    stored = json.loads(localgcs.Client().bucket("local").blob(f"spatial-jobs/{plain['job_id']}/request.json").download_as_text())
    assert stored["capture_report"]["poses"] is False and "extrinsics" not in stored, stored
else:  # the real import fails on the import thread; the job keeps its code and message
    code, body = json_call("POST", f"/captures/{cid}/jobs/spatial", {})
    view = wait_for(body["job_id"], FINISHED)
    assert code == 202 and view["state"] == "error" and view["status"]["code"] == 503, view
    assert "ffmpeg" in view["status"]["message"], view
code, body = json_call("POST", f"/captures/{cid}/jobs/spatial", {"frames": 1})
view = wait_for(body["job_id"], FINISHED)
assert code == 202 and view["state"] == "error" and view["status"]["code"] == 400 and "frames" in view["status"]["message"], view
assert call("POST", "/captures/" + "0" * 32 + "/jobs/spatial", {})[0] == 404
assert call("GET", "/captures/" + "0" * 32)[0] == 404

# Capture jobs answer 202 "preparing" at once. Imports run on their own thread, one at a time here,
# and overlap the GPU job. The fake import blocks until the test releases it; the fake spatial
# worker stays "on the GPU" until GPU_GATE exists.
started, release = {}, {}


def fake_inputs(bucket_name, capture_id, options):
    tag = options["tag"]
    started[tag].set()
    if not release[tag].wait(30):
        raise AssertionError(f"import {tag} was never released")
    if options.get("fail") == "api":
        raise capture_import.ApiError(409, "the capture has fewer than 3 video frames")
    if options.get("fail") == "bug":
        raise KeyError("frameID")
    return {"max_points": 20000}, {f"capture-{tag}.jpg": b"JPEG"}, {"frames": []}


def capture_job(tag, **options):
    started[tag], release[tag] = threading.Event(), threading.Event()
    code, job = json_call("POST", f"/captures/{cid}/jobs/spatial", {"tag": tag, **options})
    assert code == 202 and job == {"job_id": job["job_id"], "kind": "spatial", "status_url": f"/jobs/{job['job_id']}",
                                   "capture_id": cid, "state": "preparing"}, job
    return job["job_id"]


GPU_GATE, FAKE_GPU = TMP / "gpu-gate", TMP / "fake_gpu_worker.py"
FAKE_GPU.write_text('''
import json, os, sys, time
import localgcs
job = os.environ["JOB_ID"]
status = localgcs.Client().bucket(os.environ["GCS_BUCKET"]).blob(f"spatial-jobs/{job}/status.json")
lock = os.environ.get("AUGUR_GPU_LOCK")  # set only when the server shares the GPU between spatial workers
if lock:  # worker.py gpu_slot's protocol; the holder directory proves no two jobs hold the GPU at once
    import fcntl
    handle = open(lock, "a")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        status.upload_from_string(json.dumps({"job_id": job, "state": "running", "progress": 20, "gpu_wait": True}))
        fcntl.flock(handle, fcntl.LOCK_EX)
    os.mkdir(lock + ".holder")
while not os.path.exists(sys.argv[1]):  # "on the GPU" until the test creates the gate file
    time.sleep(0.05)
if lock:
    os.rmdir(lock + ".holder")
status.upload_from_string(json.dumps({"job_id": job, "state": "complete", "progress": 100, "message": "done"}))
''')
real_inputs, capture_import.spatial_inputs = capture_import.spatial_inputs, fake_inputs
saved_argv = server.KINDS["spatial"]["argv"]
server.KINDS["spatial"]["argv"] = [str(FAKE_GPU), str(GPU_GATE)]
try:
    a = capture_job("a")  # answered while its import is still blocked
    assert started["a"].wait(10)
    # job.json keeps the import options with this server's env defaults resolved: a requeue after a
    # restart imports the job as submitted, whatever AUGUR_FRAME_PICK etc. say by then.
    kept = json.loads((TMP / "storage" / "local" / "spatial-jobs" / a / "job.json").read_text())["options"]
    assert kept == {"tag": "a", "frame_pick": capture_import.FRAME_PICK, "fit_fps": capture_import.FIT_FPS,
                    "seed_all_depth": True, "fit_frames": capture_import.TIME_FIT_CAP if capture_import.FRAME_PICK == "time"
                    else capture_import.DEFAULT_FIT_FRAMES}, kept
    listed = {job["job_id"]: job for job in json_call("GET", "/jobs")[1]["jobs"]}
    assert listed[a]["state"] == "preparing" and listed[a]["status"]["message"].startswith("Importing"), listed[a]
    b = capture_job("b")  # waits: the one import thread is busy with a
    view = json_call("GET", f"/jobs/{b}")[1]
    assert view["state"] == "preparing" and view["status"]["message"].startswith("Waiting"), view
    assert not started["b"].is_set()
    # a's import ends -> queued -> on the GPU; b's import then runs while a is on the GPU.
    release["a"].set()
    wait_for(a, {"running"})
    assert started["b"].wait(10)
    assert json_call("GET", f"/jobs/{a}")[1]["state"] == "running" and json_call("GET", f"/jobs/{b}")[1]["state"] == "preparing"
    release["b"].set()
    if server.GPU_SLOTS > 1:  # b starts beside a (its CPU stages) and waits for a to leave the GPU
        wait_for(b, {"running"})
        deadline = time.monotonic() + 10
        while not (json_call("GET", f"/jobs/{b}")[1]["status"] or {}).get("gpu_wait"):
            assert time.monotonic() < deadline, "b never waited for the GPU"
            time.sleep(0.05)
        assert json_call("GET", f"/jobs/{a}")[1]["state"] == "running"
    else:
        assert wait_for(b, {"queued"})["queue_position"] == 0 and json_call("GET", f"/jobs/{a}")[1]["state"] == "running"
    GPU_GATE.touch()  # a leaves the GPU and b takes it at once
    assert wait_for(a, FINISHED)["state"] == "complete"
    view = wait_for(b, FINISHED)
    assert view["state"] == "complete" and f"spatial-jobs/{b}/inputs/capture-b.jpg" in {i["name"] for i in view["artifacts"]}, view
    assert {a, b} <= set(json_call("GET", f"/captures/{cid}")[1]["jobs"])
    # Cancel while importing (c) and while waiting for the import thread (d): neither ever queues.
    c, d = capture_job("c"), capture_job("d")
    assert started["c"].wait(10)
    for job_id in (c, d):
        assert json_call("POST", f"/jobs/{job_id}/cancel")[1] == {"job_id": job_id, "state": "cancelled"}
        assert json_call("GET", f"/jobs/{job_id}")[1]["state"] == "cancelled"
    # A failed import ends its job in error with the import's code and message. e and f run after c
    # on the same thread, so once they have failed c's import has finished and been dropped.
    # f's KeyError stands in for a bug: the server prints its traceback, which is expected here.
    e, f = capture_job("e", fail="api"), capture_job("f", fail="bug")
    for tag in "cef":
        release[tag].set()
    view = wait_for(e, FINISHED)
    assert view["state"] == "error" and view["status"]["code"] == 409 and "fewer than 3" in view["status"]["message"], view
    view = wait_for(f, FINISHED)
    assert view["state"] == "error" and view["status"]["code"] == 500 and "KeyError" in view["status"]["message"], view
    for job_id in (c, d):
        view = json_call("GET", f"/jobs/{job_id}")[1]
        assert view["state"] == "cancelled" and [i["name"] for i in view["artifacts"]] == [f"spatial-jobs/{job_id}/status.json"], view
    assert not started["d"].is_set()
finally:
    capture_import.spatial_inputs = real_inputs
    server.KINDS["spatial"]["argv"] = saved_argv

# Admission (startable): spatial workers share the GPU slot-wise; any other kind runs alone; the head
# of the queue is never passed. Checked on stand-in queues, swapped in under cond so no runner sees them.
with server.cond:
    saved_state = server.jobs, server.pending, server.GPU_SLOTS
    try:
        def admits(running, head, slots=2, lane="gpu"):
            server.GPU_SLOTS = slots
            server.jobs = {f"r{n}": {"kind": kind, "phase": "running"} for n, kind in enumerate(running)}
            server.jobs["head"] = {"kind": head, "phase": "queued"}
            server.pending = server.deque(["head"])
            return server.startable(lane)
        assert admits([], "panorama") and admits([], "spatial") and admits(["spatial"], "spatial")
        assert not admits(["spatial"], "spatial", slots=1) and not admits(["spatial", "spatial"], "spatial")
        assert not admits(["spatial"], "panorama") and not admits(["panorama"], "spatial")
        assert not admits(["framecrafter"], "spatial")  # its own worker.py child runs without the lock
        # The side lane: a worker twin starts beside a fit or any GPU job, one at a time, and never blocks the GPU lane.
        assert admits(["spatial"], "worker_twin", lane="side") and admits(["object"], "worker_twin", slots=1, lane="side")
        assert not admits(["worker_twin"], "worker_twin", lane="side") and admits(["worker_twin"], "spatial", slots=1)
        assert not admits([], "worker_twin") and not admits([], "spatial", lane="side")  # each lane only takes its kinds
        server.jobs = {"a": {"kind": "spatial", "phase": "queued"}, "b": {"kind": "worker_twin", "phase": "queued"}}
        server.pending = server.deque(["a", "b"])
        assert server.startable("side") == "b" and server.startable("gpu") == "a"  # the twin does not wait behind the fit
    finally:
        server.jobs, server.pending, server.GPU_SLOTS = saved_state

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

# Robots: GET /robots serves only robots.json and <id>.glb from ROBOTS_DIR/web; robot_sim validates first.
server.ROBOTS_DIR = TMP / "robots"
assert call("GET", "/robots")[0] == 404 and call("GET", "/robots", key=None)[0] == 401
(TMP / "robots" / "web").mkdir(parents=True)
(TMP / "robots" / "web" / "robots.json").write_text('{"robots": []}')
(TMP / "robots" / "web" / "k1.glb").write_bytes(b"glTF")
(TMP / "robots" / "secret.txt").write_text("no")
assert json_call("GET", "/robots") == (200, {"robots": []})
code, data, kind = call("GET", "/robots/k1.glb")
assert code == 200 and data == b"glTF" and kind == "model/gltf-binary"
for bad in ("..%2Fsecret.txt", "robots.txt", "K1.glb", "x.glb"):
    assert call("GET", f"/robots/{bad}")[0] == 404, bad
sim = f"/jobs/{OLD_RUN}/robot_sim"
for bad in ({}, {"spawn": [0, 0]}, {"spawn": [0, 0, "x"]}, {"robot": "../k1", "spawn": [0, 0, 0]},
            {"spawn": [0, 0, 0], "seconds": 500}, {"spawn": [0, 0, 0], "cmd": {"vx": 9}}):
    code, body = json_call("POST", sim, bad)
    assert code == 400, (bad, code, body)
assert json_call("POST", f"/jobs/{done['job_id']}/robot_sim", {"spawn": [0, 0, 0]})[0] == 409  # a panorama, not spatial
assert json_call("POST", "/jobs/" + "f" * 32 + "/robot_sim", {"spawn": [0, 0, 0]})[0] == 404
# robot_task (clicked tasks) validates before it simulates: object job ids only for assets, dataset names, steps.
task = f"/jobs/{OLD_RUN}/robot_task"
good = {"robot": "t2", "steps": [{"wait": 1}]}
for bad in ({}, {"plan": {"steps": [{"wait": 1}]}}, {"plan": {"robot": "../t2", "steps": [{"wait": 1}]}}, {"plan": {"robot": "t2"}},
            {"plan": {**good, "objects": [{"name": "t", "asset": "/etc/passwd"}]}}, {"plan": {**good, "objects": ["x"]}},
            {"plan": good, "dataset": "../x", "prompt": "p"}, {"plan": good, "dataset": "ok"}):
    code, body = json_call("POST", task, bad)
    assert code == 400, (bad, code, body)
assert json_call("POST", f"/jobs/{done['job_id']}/robot_task", {"plan": good})[0] == 409
# GET /assets: finished object jobs' GLBs, with their prompts.
aid = "cd" * 16
(TMP / "storage" / "local" / "model-delivery" / aid).mkdir(parents=True)
(TMP / "storage" / "local" / "model-delivery" / aid / f"{aid}-object.glb").write_bytes(b"glTF")
(TMP / "storage" / "local" / "model-delivery" / "not-a-job").mkdir()
(TMP / "storage" / "local" / "model-delivery" / "not-a-job" / "x.glb").write_bytes(b"glTF")
(TMP / "storage" / "local" / "model-jobs" / aid).mkdir(parents=True)
(TMP / "storage" / "local" / "model-jobs" / aid / "request.json").write_text(json.dumps({"mode": "text", "prompt": "a table"}))
code, listed = json_call("GET", "/assets")
assert code == 200 and [(a["id"], a["prompt"], a["synthetic"]) for a in listed["assets"]] == [(aid, "a table", True)], listed
assert "kind" not in listed["assets"][0]  # no catalogue yet
(TMP / "storage" / "local" / "assets-catalogue.json").write_text(json.dumps({aid: {"kind": "stapler", "longest_m": 0.16, "mass_kg": 0.25, "pick": True, "x": 1}}))
listed = json_call("GET", "/assets")[1]
assert {k: listed["assets"][0][k] for k in ("kind", "longest_m", "mass_kg", "pick")} == {"kind": "stapler", "longest_m": 0.16, "mass_kg": 0.25, "pick": True}
assert "x" not in listed["assets"][0], listed
assert call("GET", listed["assets"][0]["glb"])[1] == b"glTF"
# robot_task's success paths, with stand-ins for spatial/service/robot_task.py and robot_dataset.py.
FAKE_SPATIAL = TMP / "fake_spatial"
FAKE_SPATIAL.mkdir()
(FAKE_SPATIAL / "robot_task.py").write_text('''
import json, sys
from pathlib import Path
plan, out = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[3])
(out / "rollout.json").write_text(json.dumps({"robot": plan["robot"], "frames": []}))
(out / "outcome.json").write_text(json.dumps({"success": True, "job": plan["job"], "asset": plan["objects"][0]["asset"]}))
''')
(FAKE_SPATIAL / "robot_dataset.py").write_text('''
import json, sys
from pathlib import Path
ep = Path(sys.argv[2]) / "raw" / "000000"
ep.mkdir(parents=True)
for name in ("rollout.json", "outcome.json"):
    (ep / name).write_text(json.dumps({"prompt": sys.argv[sys.argv.index("--prompt") + 1]}))
''')
real_spatial, server.SPATIAL = server.SPATIAL, FAKE_SPATIAL
code, ran = json_call("POST", task, {"plan": {**good, "job": "/etc", "objects": [{"name": "t", "fixed": True, "asset": aid}]}})
assert code == 200 and ran["dataset"] is None and ran["outcome"]["asset"] == aid, ran
assert Path(ran["outcome"]["job"]).name == OLD_RUN, ran  # always the job in the URL, never the client's "job"
assert json.loads(call("GET", ran["files"]["rollout.json"])[1]) == {"robot": "t2", "frames": []}
code, saved = json_call("POST", task, {"plan": good, "dataset": "ds-1", "prompt": "Sort the parts."})
assert code == 200 and saved["dataset"]["episode"] == "000000", saved
assert json.loads(call("GET", saved["files"]["outcome.json"])[1]) == {"prompt": "Sort the parts."}
server.SPATIAL = real_spatial

# Clean jobs: world_clean.py through the queue (spatial/service/clean_worker.py with a stand-in cleaner).
FAKE_CLEAN = TMP / "fake_clean.py"
FAKE_CLEAN.write_text('''
import json, sys
from pathlib import Path
job, out = Path(sys.argv[1]), Path(sys.argv[sys.argv.index("--out") + 1])
out.mkdir(parents=True, exist_ok=True)
for stage in ("load", "mesh", "splat"):
    print(f"[clean] {stage} done, 0.1 s", flush=True)
if (job / "fail").exists():
    (out / "clean_status.json").write_text(json.dumps({"state": "failed", "error": "ValueError: no splat"}))
    sys.exit(2)
(out / "scene-clean.spz").write_bytes(b"SPZ")
(out / "clean_status.json").write_text(json.dumps({"state": "cleaned", "summary": {"gaussians_removed": 5}}))
''')
os.environ["AUGUR_WORLD_CLEAN"] = str(FAKE_CLEAN)
world = TMP / "storage" / "local" / "spatial-jobs" / OLD_RUN
assert json_call("POST", "/jobs/clean", {"request": {"source_job_id": OLD_RUN}})[0] == 409  # no detail mesh yet
(world / "scene-detail.ply").write_bytes(b"ply")
(world / "clean").mkdir(exist_ok=True)
(world / "clean" / "old.txt").write_text("previous clean")
assert json_call("POST", "/jobs/clean", {"request": {"source_job_id": UNFINISHED}})[0] == 409  # not finished
assert json_call("POST", "/jobs/clean", {"request": {"source_job_id": "x"}})[0] == 400
cj = json_call("POST", "/jobs/clean", {"request": {"source_job_id": OLD_RUN}})[1]
view = wait_for(cj["job_id"], FINISHED)
assert view["state"] == "complete" and view["status"]["summary"] == {"gaussians_removed": 5}, view
assert (world / "clean" / "scene-clean.spz").read_bytes() == b"SPZ" and not (world / "clean-next").exists()
assert list(world.glob("clean-prev-*/old.txt"))  # the previous clean is kept, not deleted
(world / "fail").write_text("x")
fj = json_call("POST", "/jobs/clean", {"request": {"source_job_id": OLD_RUN}})[1]
view = wait_for(fj["job_id"], FINISHED)
assert view["state"] == "error" and "no splat" in view["status"]["message"], view
assert (world / "clean" / "scene-clean.spz").exists()  # a failed re-clean leaves the good clean in place

# Labels, export and align jobs (local/cpu_worker.py with stand-in tools), GET /datasets.
caps = TMP / "storage" / "local" / "captures"
def fake_capture(cid, summary):
    (caps / cid / "bundle" / "run").mkdir(parents=True, exist_ok=True)
    (caps / cid / "bundle" / "run" / "run.json").write_text("{}")
    (caps / cid / "capture.json").write_text(json.dumps({"capture_id": cid, "name": cid[:4] + ".zip", "uploaded_at": 1.0, "bytes": 1, "jobs": [], "summary": summary}))
PHONE, GLASS, TESTCAP = "1a" * 16, "2b" * 16, "3c" * 16
fake_capture(PHONE, {"has_depth": True, "has_poses": True})
fake_capture(GLASS, {"source": "mentra-live"})
fake_capture(TESTCAP, {"has_depth": True, "synthetic": True})
assert json_call("POST", f"/captures/{PHONE}/label", {"task": "x" * 201})[0] == 400
code, rec = json_call("POST", f"/captures/{PHONE}/label", {"task": " carry the box ", "tags": ["warehouse"]})
assert code == 200 and rec["label"]["task"] == "carry the box" and rec["label"]["tags"] == ["warehouse"], rec
(TMP / "lerobot_export.py").write_text('import json, sys\nfrom pathlib import Path\nout = Path(sys.argv[2]); out.mkdir(parents=True)\n'
                                       '(out / "ok.txt").write_text(" ".join(sys.argv[1:]))\nprint(json.dumps({"frames": 7, "out": str(out)}))\n')
(TMP / "mentra_align.py").write_text('import json, sys\nfrom pathlib import Path\n(Path(sys.argv[3]) / "mentra_poses.json").write_text("{}")\n'
                                     'print(json.dumps({"frames": 9, "ok": 6}))\n')
shutil.copy(Path(server.__file__).parent / "cpu_worker.py", TMP / "cpu_worker.py")  # next to the stand-in tools
for kind in ("export", "align"):
    server.KINDS[kind].update(argv=[str(TMP / "cpu_worker.py")], cwd=TMP)
assert json_call("POST", "/jobs/export", {"request": {"capture_id": GLASS, "dataset": "demo"}})[0] == 400  # no task, no label
assert json_call("POST", "/jobs/export", {"request": {"capture_id": PHONE, "dataset": "../x"}})[0] == 400
ej = json_call("POST", "/jobs/export", {"request": {"capture_id": PHONE, "dataset": "demo"}})[1]  # the task comes from the label
view = wait_for(ej["job_id"], FINISHED)
assert view["state"] == "complete" and view["status"]["summary"]["frames"] == 7 and view["status"]["task"] == "carry the box", view
code, listed = json_call("GET", "/datasets")
assert code == 200 and listed["datasets"][0]["name"] == "demo" and listed["datasets"][0]["kind"] == "real", listed
assert listed["datasets"][0]["episodes"][0]["capture_id"] == PHONE and listed["datasets"][0]["episodes"][0]["frames"] == 7
assert "--task=carry the box" in (TMP / "storage" / "local" / "datasets" / "demo" / "episodes" / ej["job_id"] / "ok.txt").read_text()
assert json_call("POST", "/jobs/export", {"request": {"capture_id": TESTCAP, "dataset": "demo", "task": "t"}})[0] == 409  # synthetic into real
assert json_call("POST", "/jobs/align", {"request": {"iphone_capture_id": GLASS, "mentra_capture_id": GLASS}})[0] == 409
assert json_call("POST", "/jobs/align", {"request": {"iphone_capture_id": PHONE, "mentra_capture_id": PHONE}})[0] == 409
aj = json_call("POST", "/jobs/align", {"request": {"iphone_capture_id": PHONE, "mentra_capture_id": GLASS}})[1]
view = wait_for(aj["job_id"], FINISHED)
assert view["state"] == "complete" and view["status"]["summary"] == {"frames": 9, "ok": 6} and view["status"]["mentra_capture_id"] == GLASS, view
assert any(a["name"].endswith("/mentra_poses.json") for a in view["artifacts"]), view["artifacts"]
# Worker twin (a Mentra run on its own path): glasses only, validated height, its own folder.
(TMP / "worker_twin.py").write_text('import json, sys\nfrom pathlib import Path\n(Path(sys.argv[2]) / "worker_twin.json").write_text(json.dumps(sys.argv[1:]))\n'
                                    'print(json.dumps({"samples": 4, "left_placed": 2, "right_placed": 1}))\n')
server.KINDS["worker_twin"].update(argv=[str(TMP / "cpu_worker.py")], cwd=TMP)
assert json_call("POST", "/jobs/worker_twin", {"request": {"capture_id": PHONE}})[0] == 409  # not a glasses run
assert json_call("POST", "/jobs/worker_twin", {"request": {"capture_id": GLASS, "height_m": 9}})[0] == 400
assert json_call("POST", "/jobs/worker_twin", {"request": {"capture_id": "../x"}})[0] == 400
wj = json_call("POST", "/jobs/worker_twin", {"request": {"capture_id": GLASS, "height_m": 1.8}})[1]
view = wait_for(wj["job_id"], FINISHED)
assert view["state"] == "complete" and view["status"]["summary"]["left_placed"] == 2 and view["status"]["capture_id"] == GLASS, view
made = json.loads((TMP / "storage" / "local" / "worker-twins" / wj["job_id"] / "worker_twin.json").read_text())
assert made[made.index("--height") + 1] == "1.8" and made[made.index("--photo-root") + 1] == f"captures/{GLASS}/bundle/run", made
assert any(a["name"].endswith("/worker_twin.json") for a in view["artifacts"]), view["artifacts"]
code, body = json_call("POST", sim, {"follow": True, "seconds": 500})
assert code == 400, body

httpd.shutdown()
shutil.rmtree(TMP, ignore_errors=True)
print("local server self-check passed")
