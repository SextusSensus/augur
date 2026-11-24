"""Display copies of a worker twin's source videos that a browser can seek (display only, never training data).

The Mentra glasses' MP4s carry no keyframe table (no stss box), so every frame reads as a keyframe while only about
one in 56 is one (capture 898c7a9b: 79 IDR frames in 4453). A browser seeking such a file lands on the next real
keyframe, up to ~2.6 s (and across a recording gap ~5 s) past the time asked, so a paused first-person view drew the
robot over the wrong picture (measured in Chrome 2026-11-22). For each source.video segment without an stss box this
writes <twin dir>/display_video/<name>.mp4: the same frames, re-encoded (H.264, a keyframe every KEY_EVERY frames, no
B-frames, every frame's own timestamp kept), checked frame for frame against the source's timestamps, and records it as
source.video[].display_file (a /files URL) with a note. The capture's own file is never changed.

    python twin_video.py <worker_twin.json> [--in-place]
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

KEY_EVERY = 30  # frames between keyframes: a seek decodes at most this many frames (~1 s here) and still lands exactly
CQ = 23  # x264 CRF: about the source's size (capture 898c7a9b: 19 made it 2.6x)
TS_TOL_S = 0.0015  # the copy's frame times must match the source's within this (the MP4 time base here is 1 ms)


def has_keyframe_table(mp4: Path) -> bool:
    """True if the file's moov has an stss box (or the file is not an MP4 this can read: then leave it alone)."""
    with open(mp4, "rb") as f:
        size = mp4.stat().st_size
        pos = 0
        while pos + 8 <= size:
            f.seek(pos)
            head = f.read(16)
            n, kind = int.from_bytes(head[:4], "big"), head[4:8]
            if n == 1:
                n = int.from_bytes(head[8:16], "big")
            elif n == 0:
                n = size - pos
            if n < 8:
                return True
            if kind == b"moov":
                f.seek(pos)
                return b"stss" in f.read(n)
            pos += n
    return True


def frame_times(mp4: Path) -> list[float]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                          "-of", "csv=p=0", str(mp4)], capture_output=True, text=True, check=True).stdout
    vals = (x.split(",")[0].strip() for x in out.split())  # newer ffprobe builds may end each line with a comma
    return sorted(float(x) for x in vals if x not in ("", "N/A"))


def encode(src: Path, tmp: Path) -> None:
    """Re-encode src to tmp with libx264 (CPU, ~15 s for 3 min of 720p; ponytail: the containers' ffmpeg has no NVENC
    libraries, add h264_nvenc behind the GPU slot if that changes)."""
    tmp.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src), "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", str(CQ), "-vsync", "passthrough",  # -vsync: ffmpeg 4.x has no -fps_mode
                        "-enc_time_base", "-1", "-video_track_timescale", "1000",  # the source's 1 ms time base: frame times kept
                        "-g", str(KEY_EVERY), "-bf", "0", "-an", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-f", "mp4", str(tmp)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"twin_video: could not encode {src.name}: {r.stderr.strip()[-300:]}")


def url(path: Path) -> str:
    store = Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / "local"
    return "/files/" + quote(path.resolve().relative_to(store.resolve()).as_posix())


def run(twin_path: Path, twin: dict) -> tuple[list[dict], bool]:
    """(copies made, whether the twin changed)."""
    src_root = Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / "local" / (twin["source"].get("photo_root") or "")
    done, changed = [], False
    for seg in twin["source"].get("video") or []:
        src = src_root / seg["file"]
        if not src.is_file():
            continue  # nothing to check against: a copy made earlier stays as it is
        if has_keyframe_table(src):  # seekable as it is: no copy
            changed |= seg.pop("display_file", None) is not None
            seg.pop("display_note", None)
            continue
        dst = twin_path.parent / "display_video" / Path(seg["file"]).with_suffix(".mp4").name
        tmp = dst.with_name(f".{dst.stem}.tmp-{os.getpid()}.mp4")
        where = url(dst)  # before the encode: a twin outside the store fails here, with nothing written
        try:
            encode(src, tmp)
            a, b = frame_times(src), frame_times(tmp)
            worst = max((abs(x - y) for x, y in zip(a, b)), default=0.0)
            if len(a) != len(b) or worst > TS_TOL_S or not has_keyframe_table(tmp):
                raise SystemExit(f"twin_video: the copy of {src.name} does not match it frame for frame ({len(b)} vs {len(a)} "
                                 f"frames, worst time {worst * 1000:.1f} ms)")
            os.replace(tmp, dst)  # only a verified copy replaces one the twin may already point at
        finally:
            tmp.unlink(missing_ok=True)
        seg["display_file"] = where
        seg["display_note"] = (f"display only, never training data: the same {len(a)} frames re-encoded (libx264, a keyframe every "
                               f"{KEY_EVERY} frames, frame times kept within {worst * 1000:.1f} ms) because the source has no "
                               "keyframe table (stss) and browsers seek it to the next real keyframe")
        done.append({"file": seg["file"], "display_file": seg["display_file"], "frames": len(a)})
        changed = True
    return done, changed


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("twin", type=Path)
    p.add_argument("--in-place", action="store_true", help="record the copies in the twin (backed up first); without it only report")
    a = p.parse_args(argv)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("twin_video: no ffmpeg here; nothing done", flush=True)
        return
    raw = a.twin.read_bytes()
    twin = json.loads(raw)
    done, changed = run(a.twin, twin)
    print(json.dumps({"display_videos": done}), flush=True)
    if a.in_place and changed:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import twin_playback as tp
        from datetime import datetime, timezone

        with open(a.twin.with_name(f"{a.twin.name}.bak-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')}"), "xb") as f:
            f.write(raw)
        tp.write_json(a.twin, twin, expect_sha=hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
