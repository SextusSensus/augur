"""A Mentra glasses video alone (an exported MP4, no run folder) -> a video-only Mentra run zip that Augur's capture upload
(PUT /captures/<name>.zip) and worker twin accept. Real capture, fewer streams: no phone hand records, detections, poses
or BLE stills; the worker twin tracks the hands on the video itself (hand_tracks.py, EgoHand), as it does for full runs.

    python local/mentra_from_video.py <video.mp4> <out.zip> [--started 2026-11-14T03:43:47Z] [--session mentra-glasses-...]

The Sixthsense app's exports (<epoch ms>-mentra-glasses-<stamp>-720p.mp4) are the glasses' stream re-encoded at a constant
30 fps: a stream stall is filled with copies of its last picture (capture 898c7a9b's run: 5397 frames for the 4453 the
glasses sent, same 179.9 s). Those copies are dropped (ffmpeg mpdecimate), every kept picture keeps its own time, and the
rest is laid out as a Mentra run: video/001.mp4 (H.264, 1 ms time base, every kept picture), video.jsonl, frames/ +
frames.jsonl (stills at STILLS_PER_S from the same pictures, the sharpest of each slot), an empty hand_arm_poses.jsonl and a
manifest.json (source mentra-live, import.kind video_only, what was dropped and assumed). Times: the run's start from
--started, else the file name's stamp read as local time at UTC-5 (assumed; only times within the run matter here).
Needs ffmpeg/ffprobe and OpenCV (the container's /mnt/models/venv). Self-check: local/test_mentra_from_video.py.
"""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

STILLS_PER_S, STILL_QUALITY = 5, 70  # as the app keeps them: five a second, JPEG quality 0.7
UTC_OFFSET_H = -5  # the file name's stamp is the phone's local time (EST on the 2026-11-13 runs): assumed
CRF = 18  # re-encode of the kept pictures (the export is already lossy; this keeps it close)


def packet_times(mp4: Path) -> list[float]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0",
                          str(mp4)], capture_output=True, text=True, check=True).stdout
    return sorted(float(x.split(",")[0]) for x in out.split() if x.split(",")[0] not in ("", "N/A"))


def started_at(path: Path, given: str | None) -> tuple[datetime, str]:
    if given:
        return datetime.fromisoformat(given.replace("Z", "+00:00")), "given (--started)"
    m = re.search(r"(\d{8})-(\d{6})", path.name)
    if not m:
        raise SystemExit(f"{path.name}: no <yyyymmdd>-<hhmmss> stamp in the name; pass --started")
    local = datetime.strptime(m[1] + m[2], "%Y%m%d%H%M%S")
    return (local - timedelta(hours=UTC_OFFSET_H)).replace(tzinfo=timezone.utc), f"file name stamp, local time at UTC{UTC_OFFSET_H:+d} (assumed)"


def iso(t: datetime) -> str:
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def convert(src: Path, out_zip: Path, started: str | None = None, session: str | None = None) -> dict:
    import cv2

    start, start_how = started_at(src, started)
    m = re.search(r"mentra-glasses-\d{8}-\d{6}", src.name)
    session = session or ((m[0] if m else src.stem) + "-video")  # not the phone run's own id, should both be uploaded
    src_frames = len(packet_times(src))
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp) / session
        (run / "video").mkdir(parents=True)
        (run / "frames").mkdir()
        video = run / "video" / "001.mp4"
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src), "-vf", "mpdecimate", "-vsync", "vfr",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF), "-bf", "0", "-pix_fmt", "yuv420p",
                            "-enc_time_base", "-1", "-video_track_timescale", "1000", "-an", "-movflags", "+faststart", str(video)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"mentra_from_video: ffmpeg failed: {r.stderr.strip()[-300:]}")
        times = packet_times(video)
        cap = cv2.VideoCapture(str(video))
        n, best, size = 0, {}, None  # still slot -> (sharpness, frame index)
        while True:
            ok, img = cap.read()
            if not ok:
                break
            size = size or (img.shape[1], img.shape[0])
            slot = int(times[min(n, len(times) - 1)] * STILLS_PER_S)
            sharp = float(cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
            if slot not in best or sharp > best[slot][0]:
                best[slot] = (sharp, n)
            n += 1
        cap.release()
        if n != len(times) or n == 0:
            raise SystemExit(f"mentra_from_video: decoded {n} pictures, the file has {len(times)} timestamps")
        first_id = 1  # frameIds number the kept pictures; the glasses' own ids are not in the export
        keep, stills = {i for _, i in best.values()}, []
        cap, i = cv2.VideoCapture(str(video)), 0
        while keep:  # a second pass writes the chosen stills (holding them all would take GBs)
            ok, img = cap.read()
            if not ok:
                break
            if i not in keep:
                i += 1
                continue
            keep.discard(i)
            name = f"frames/V{first_id + i:09d}.jpg"
            cv2.imwrite(str(run / name), img, [cv2.IMWRITE_JPEG_QUALITY, STILL_QUALITY])
            ms = int(round(times[i] * 1000))
            stills.append({"frameId": first_id + i, "file": name, "bytes": (run / name).stat().st_size, "streamMs": ms,
                           "monotonicMs": ms, "timestamp": iso(start + timedelta(milliseconds=ms))})
            i += 1
        cap.release()
        if keep:
            raise SystemExit(f"mentra_from_video: the second read ended {len(keep)} stills short")
        (run / "frames.jsonl").write_text("".join(json.dumps(s) + "\n" for s in stills))
        (run / "video.jsonl").write_text(json.dumps({"file": "video/001.mp4", "frameId": first_id, "frames": n}) + "\n")
        (run / "hand_arm_poses.jsonl").write_text("")
        steps = [b - a for a, b in zip(times, times[1:])]
        gaps = [s for s in steps if s > 0.5]
        manifest = {
            "source": "mentra-live", "session": session, "device": None, "frames": len(stills), "hands": 0, "poses": 0,
            "startedAt": iso(start), "endedAt": iso(start + timedelta(seconds=times[-1])),
            "video": {"frames": n, "parts": 1, "dropped": 0, "durationMs": int(round(times[-1] * 1000))},
            "files": ["video/", "video.jsonl", "frames/", "frames.jsonl", "hand_arm_poses.jsonl"],
            "import": {"kind": "video_only", "tool": "local/mentra_from_video.py", "from": src.name, "from_frames": src_frames,
                       "pictures_dropped": src_frames - n, "size": list(size), "stream_stalls_over_0_5_s": len(gaps),
                       "longest_stall_s": round(max(gaps), 3) if gaps else 0.0, "started_at": start_how,
                       "rule": "the export's constant-rate copies of a stalled picture dropped, with any near-identical real picture "
                       "(ffmpeg mpdecimate), every kept "
                               "picture at its own time; stills the sharpest of each 1/5 s from the same pictures",
                       "missing": "the phone's hand and arm records, YOLO detections and tracks, BLE stills, poses, the glasses' "
                                  "own frameIds and device name (lens: Augur's Mentra Live calibration, assumed for this pair)"},
            "notes": "Imported from an exported glasses video, not the phone's run folder. Hands come from the video (worker twin)."}
        (run / "manifest.json").write_text(json.dumps(manifest, indent=1))
        out_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_STORED) as z:  # the video and JPEGs are compressed already
            for p in sorted(run.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(run.parent).as_posix())
    return {"zip": str(out_zip), "session": session, "pictures": n, "pictures_dropped": src_frames - n, "stills": len(stills),
            "duration_s": round(times[-1], 3), "stalls_over_0_5_s": len(gaps)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("video", type=Path)
    p.add_argument("out", type=Path, help="the run zip to write")
    p.add_argument("--started", help="the run's start (ISO 8601 UTC); else the file name's stamp")
    p.add_argument("--session", help="the run's name; else mentra-glasses-<stamp> from the file name")
    a = p.parse_args(argv)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("mentra_from_video: needs ffmpeg and ffprobe")
    print(json.dumps(convert(a.video, a.out, a.started, a.session)), flush=True)


if __name__ == "__main__":
    main()
