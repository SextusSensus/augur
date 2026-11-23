"""Self-check for twin_video.has_keyframe_table on synthetic MP4 box layouts (no ffmpeg needed).

    python -I local/test_twin_video.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twin_video as tv  # noqa: E402


def box(kind: bytes, body: bytes, wide=False) -> bytes:
    if wide:  # 64-bit size: size field 1, then the real size after the type
        return (1).to_bytes(4, "big") + kind + (16 + len(body)).to_bytes(8, "big") + body
    return (8 + len(body)).to_bytes(4, "big") + kind + body


stbl = lambda keys: box(b"stbl", box(b"stts", b"\0" * 8) + (box(b"stss", b"\0" * 8) if keys else b""))  # noqa: E731
moov = lambda keys: box(b"moov", box(b"trak", box(b"mdia", box(b"minf", stbl(keys)))))  # noqa: E731
cases = {
    "moov last, no stss": (box(b"ftyp", b"isom") + box(b"mdat", b"\0" * 64) + moov(False), False),
    "moov last, stss": (box(b"ftyp", b"isom") + box(b"mdat", b"\0" * 64) + moov(True), True),
    "moov first (faststart), no stss": (box(b"ftyp", b"isom") + moov(False) + box(b"mdat", b"\0" * 64), False),
    "64-bit mdat, then moov without stss": (box(b"ftyp", b"isom") + box(b"mdat", b"\0" * 64, wide=True) + moov(False), False),
    "no moov (not an MP4 this reads): left alone": (box(b"ftyp", b"isom") + box(b"mdat", b"\0" * 8), True),
}
with tempfile.TemporaryDirectory() as d:
    for name, (data, want) in cases.items():
        f = Path(d) / "v.mp4"
        f.write_bytes(data)
        assert tv.has_keyframe_table(f) is want, name
print(f"ok has_keyframe_table: {len(cases)} layouts")
