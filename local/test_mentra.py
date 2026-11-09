"""Mentra Live glasses run: imports as a capture and becomes a pose-free DA3 spatial job.
Run: python -I local/test_mentra.py"""
import io
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

import struct
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["LOCAL_STORAGE_ROOT"] = tempfile.mkdtemp(prefix="augur-mentra-test-")


def tiny_png() -> bytes:  # 1x1 8-bit grey PNG, value 255
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff")) + chunk(b"IEND", b""))


class FakeNpu(BaseHTTPRequestHandler):  # what local/npu/npu_service.py answers
    def log_message(self, *args):
        pass

    def reply(self, body: bytes, kind: str):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(json.dumps({"ok": True, "fallback": False, "npu_device": "NPU Phoenix"}).encode(), "application/json")

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/segment":
            return self.reply(tiny_png(), "image/png")
        self.reply(json.dumps({"frameWidth": 1280, "frameHeight": 720, "detections": [
            {"className": "person", "confidence": 0.8, "x": 100, "y": 500, "width": 300, "height": 220},  # wearer's hand
            {"className": "bottle", "confidence": 0.9, "x": 150, "y": 520, "width": 50, "height": 80},  # held
            {"className": "chair", "confidence": 0.7, "x": 900, "y": 100, "width": 200, "height": 300},  # room
        ]}).encode(), "application/json")


npu = ThreadingHTTPServer(("127.0.0.1", 0), FakeNpu)
threading.Thread(target=npu.serve_forever, daemon=True).start()
os.environ["AUGUR_NPU_URL"] = f"http://127.0.0.1:{npu.server_address[1]}"
import capture_import  # noqa: E402
import localgcs  # noqa: E402

# Smallest JPEG header jpeg_size() reads: SOI + SOF0 with height 720, width 1280.
JPEG = b"\xff\xd8\xff\xc0\x00\x11\x08\x02\xd0\x05\x00\x03\x01\x22\x00\x02\x11\x01\x03\x11\x01\xff\xd9"


def mentra_zip(frames: int) -> bytes:
    run = "mentra-glasses-20261104-164142"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"{run}/manifest.json", json.dumps({
            "source": "mentra-live", "session": run, "device": "Mentra_Live_D995",
            "startedAt": "2026-11-04T21:41:42Z", "endedAt": "2026-11-04T21:42:35Z"}))
        ids = [10810 + 31 * n for n in range(frames)]
        z.writestr(f"{run}/frames.jsonl", "\n".join(  # written out of order, like the app
            json.dumps({"frameId": i, "file": f"frames/V{i:09d}.jpg"}) for i in reversed(ids)))
        for i in ids:
            z.writestr(f"{run}/frames/V{i:09d}.jpg", JPEG + bytes([i % 251]))
        z.writestr(f"{run}/poses.jsonl", json.dumps({"x": 0, "y": 1.6, "z": 0, "qw": 1, "qx": 0, "qy": 0, "qz": 0}))
    return buf.getvalue()


def main() -> None:
    data = mentra_zip(90)
    record = capture_import.receive("augur-local", "mentra.zip", io.BytesIO(data), len(data))
    summary = record["summary"]
    assert summary["source"] == "mentra-live" and summary["video"]["frames"] == 90, summary
    assert (summary["video"]["width"], summary["video"]["height"]) == (1280, 720), summary
    assert summary["duration_s"] == 53 and not summary["has_poses"], summary

    request, files, report = capture_import.spatial_inputs("augur-local", record["capture_id"], {"frames": 30})
    assert request["geometry"] == "da3" and "extrinsics" not in request, request
    assert request["pose_source"] == "sfm" and request["pose_refine"] is False and request["holdout_every"] == 8, request
    assert len(files) == 30 and report["vetting"] == {"available": 90, "picked": 30}, report
    ids = [frame["frame_id"] for frame in report["frames"]]
    assert ids == sorted(ids) and ids[0] == 10810 and ids[-1] == 10810 + 31 * 89, ids  # time order, ends kept

    for bad, code in (({"geometry": "lidar"}, 409), ({"frames": 2}, 400)):
        try:
            capture_import.spatial_inputs("augur-local", record["capture_id"], bad)
        except capture_import.ApiError as error:
            assert error.code == code, (bad, error.code)
        else:
            raise AssertionError(f"{bad} was accepted")
    # NPU on: every chosen frame gets a stored person mask (one URL per image) and the boxes are kept.
    request, files, report = capture_import.spatial_inputs("augur-local", record["capture_id"], {"frames": 5})
    assert len(request["mask_urls"]) == len(files) == 5 and report["npu"]["masked"] == 5, report["npu"]
    assert report["npu"]["boxes"] == 15 and report["npu"]["detections_url"].startswith("gs://augur-local/captures/")
    # Mask boxes: the hand touching the bottom edge and the bottle it holds, normalised; not the chair.
    assert request["mask_boxes"][0] == [[0.0781, 0.6944, 0.2344, 0.3056], [0.1172, 0.7222, 0.0391, 0.1111]], request["mask_boxes"][0]
    assert len(request["mask_boxes"]) == 5 and report["npu"]["boxed_frames"] == 5
    root = localgcs.Client().bucket("augur-local").path
    for url in request["mask_urls"]:
        assert (root / url[len("gs://augur-local/"):]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", url
    # NPU off (service stopped): the job is made exactly as before, with no masks.
    npu.shutdown()
    npu.server_close()
    request, _, report = capture_import.spatial_inputs("augur-local", record["capture_id"], {"frames": 5})
    assert "mask_urls" not in request and report["npu"] is None, report.get("npu")
    print("test_mentra: ok")


if __name__ == "__main__":
    main()
