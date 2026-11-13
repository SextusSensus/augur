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


def grey_png(rows: list[bytes], filters=(0,)) -> bytes:  # 8-bit grey PNG, row y PNG-filtered with filters[y % len]
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw, prev = b"", bytes(len(rows[0]))
    for y, row in enumerate(rows):
        kind = filters[y % len(filters)]
        guess = []
        for i in range(len(row)):
            a, b, c = (row[i - 1] if i else 0), prev[i], (prev[i - 1] if i else 0)
            p = a + b - c
            guess.append([0, a, b, (a + b) // 2, a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c)
                          else b if abs(p - b) <= abs(p - c) else c][kind])
        raw += bytes([kind]) + bytes((v - g) & 255 for v, g in zip(row, guess))
        prev = row
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def check_mask_boxes() -> None:
    import npu_annotate as na
    # The stdlib PNG reader undoes every filter type the service's encoder uses.
    rows = [bytes((x * 37 + y * 11) % 256 for x in range(20)) for y in range(10)]
    width, bits = na._mask_rows(grey_png(rows, filters=(0, 1, 2, 3, 4)))
    assert width == 20 and bits == [sum(1 << x for x in range(20) if row[x] > 127) for row in rows], bits
    # 160 x 90 frame, mask at the same size: the hand fills x 60-100, y 50-90 (the bottom edge).
    hand = [bytes(255 if 60 <= x < 100 and y >= 50 else 0 for x in range(160)) for y in range(90)]
    png = grey_png(hand, filters=(2,))
    det = lambda *boxes: {"frameWidth": 160, "frameHeight": 90, "detections": [  # noqa: E731
        {"className": c, "x": x, "y": y, "width": w, "height": h} for c, x, y, w, h in boxes]}
    person = ("person", 20, 30, 140, 60)  # touches the bottom; much wider than the hand
    standing = ("bottle", 130, 30, 15, 30)  # inside the person box, nowhere near the hand: room
    held = ("cup", 65, 55, 30, 20)  # all hand mask
    out = na.mask_boxes(det(person, standing, held), png)
    assert [0.4062, 0.6111, 0.1875, 0.2222] in out, out  # the held cup, whole
    assert not any(b[0] >= 0.8 for b in out), out  # the standing bottle is not masked
    area = sum(b[2] * b[3] for b in out if b != [0.4062, 0.6111, 0.1875, 0.2222])
    assert 0.1 < area < 0.6 * (140 * 60) / (160 * 90), area  # the person box only near the mask, not filled
    assert all(b[0] >= 20 / 160 - 1e-4 and b[0] + b[2] <= 1 + 1e-4 for b in out), out
    # A measured hand joint inside a held box marks it whatever the mask; no mask, no joint: nothing.
    assert na.mask_boxes(det(standing), png, joints=[(137 / 160, 40 / 90)]) == [[0.8125, 0.3333, 0.0938, 0.3333]]
    assert na.mask_boxes(det(standing, person), None) == []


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
    check_mask_boxes()
    import mentra_import
    with tempfile.TemporaryDirectory() as folder:  # no frames.jsonl: the id comes from the file name
        (Path(folder) / "frames").mkdir()
        for i in (187, 31, 1):
            (Path(folder) / "frames" / f"V{i:09d}.jpg").write_bytes(JPEG)
        assert [f["frameId"] for f in mentra_import._frames(Path(folder))] == [1, 31, 187]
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
    # Mask boxes (the fake mask is all person): the bottle in the hand, the hand at the bottom edge; not the chair.
    assert request["mask_boxes"][0] == [[0.1172, 0.7222, 0.0391, 0.1111], [0.0781, 0.6944, 0.2344, 0.3056]], request["mask_boxes"][0]
    assert "/npu/detections-" in report["npu"]["detections_url"], report["npu"]  # named by content, not shared by jobs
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
