"""Self-check for mentra_from_video.py: a 30 fps export of a moving picture with a 2 s stall filled by copies of one
picture becomes a run whose video keeps every moving picture at its own time and the stall as one 2 s step, with stills,
video.jsonl, an empty hand_arm_poses.jsonl and a video-only manifest that mentra_import recognises.

    python -I local/test_mentra_from_video.py   (needs ffmpeg and OpenCV)
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mentra_from_video as mfv  # noqa: E402
import mentra_import  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    src = tmp / "1794627103268-mentra-glasses-20261113-224347-720p.mp4"
    w = cv2.VideoWriter(str(tmp / "raw.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 30, (320, 240))
    for i in range(150):  # 2 s moving, 2 s frozen (60 copies), 1 s moving
        k = i if i < 60 else 59 if i < 120 else i - 60
        img = np.zeros((240, 320, 3), np.uint8)
        cv2.rectangle(img, (10 + 3 * k, 60), (60 + 3 * k, 160), (255, 255, 255), -1)
        cv2.putText(img, str(k), (200, 220), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
        w.write(img)
    w.release()
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp / "raw.avi"), "-c:v", "libx264", "-r", "30", "-pix_fmt", "yuv420p", str(src)], check=True)
    out = mfv.convert(src, tmp / "run.zip")
    assert out["session"] == "mentra-glasses-20261113-224347-video", out
    assert 88 <= out["pictures"] <= 92 and out["stalls_over_0_5_s"] == 1, out  # 90 moving pictures; the 59 copies dropped
    zipfile.ZipFile(tmp / "run.zip").extractall(tmp / "x")
    run = tmp / "x" / out["session"]
    assert mentra_import.is_run(run)
    man = json.loads((run / "manifest.json").read_text())
    assert man["import"]["kind"] == "video_only" and man["video"]["frames"] == out["pictures"] and man["startedAt"] == "2026-11-14T03:43:47.000Z", man
    times = mfv.packet_times(run / "video" / "001.mp4")
    steps = np.diff(times)
    assert len(times) == out["pictures"] and 1.9 < steps.max() < 2.1 and np.median(steps) < 0.04, (len(times), steps.max())
    stills = [json.loads(x) for x in (run / "frames.jsonl").read_text().splitlines()]
    assert len(stills) == out["stills"] and all((run / s["file"]).is_file() for s in stills) and 15 <= len(stills) <= 20, len(stills)
    assert json.loads((run / "video.jsonl").read_text()) == {"file": "video/001.mp4", "frameId": 1, "frames": out["pictures"]}
    assert (run / "hand_arm_poses.jsonl").read_text() == ""
    print("ok", json.dumps(out))
