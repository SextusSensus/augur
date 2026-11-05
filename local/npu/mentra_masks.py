"""Person masks + object boxes for every frame of a Mentra Live run, on the NPU (ryzen-ai python).

  python local/npu/mentra_masks.py <mentra-glasses-*.zip | run folder> [--out DIR]

Writes <out>/<run>/:
  masks/<frame>.png   0/255 at frame size, 255 = person (the wearer's hands and arms included)
  detections.jsonl    one line per frame, same keys as the phone's detections.jsonl, x/y = top-left
  summary.json        provenance, provider, timings and a measured check: how many of the phone's
                      Apple Vision hand joints (conf >= 0.3) land inside the mask
  overlay-*.png       three frames for a visual check (most hand joints, largest mask, worst joint recall)
--selftest runs the assert-based check of the joint-recall maths.
"""
import argparse
import io
import json
import sys
import time
import zipfile
from pathlib import Path, PurePosixPath

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from npu_service import Models, detector_label  # noqa: E402

DEFAULT_OUT = Path(__file__).resolve().parents[3] / "augur-robotics-out" / "npu"
JOINT_CONF = 0.3
TOLERANCE_PX = 8  # joints sit on the hand's skeleton; allow for the mask's soft 16 px-stride edge


class Run:
    """A Mentra run read in place from its zip or folder: files by path relative to the run root."""

    def __init__(self, source: Path):
        self.zip = zipfile.ZipFile(source) if source.suffix.lower() == ".zip" else None
        names = self.zip.namelist() if self.zip else [p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()]
        manifest = next(n for n in names if PurePosixPath(n).name == "manifest.json")
        self.prefix = manifest[: -len("manifest.json")]  # "" or "<run folder>/"
        self.source, self.names = source, set(names)

    def read(self, name: str) -> bytes | None:
        full = self.prefix + name
        if full not in self.names:
            return None
        return self.zip.read(full) if self.zip else (self.source / full).read_bytes()

    def lines(self, name: str) -> list[dict]:
        out = []
        for line in (self.read(name) or b"").decode("utf-8", "replace").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
        return out

    def frames(self) -> list[dict]:
        """Every frames/*.jpg, with frameId/timestamp from frames.jsonl where it has them, by frame id."""
        index = {r.get("file"): r for r in self.lines("frames.jsonl")}
        jpgs = sorted(n[len(self.prefix):] for n in self.names if n.startswith(self.prefix + "frames/") and n.lower().endswith(".jpg"))
        frames = [{"file": f, "frameId": index.get(f, {}).get("frameId"), "timestamp": index.get(f, {}).get("timestamp")} for f in jpgs]
        return sorted(frames, key=lambda f: (f["frameId"] is None, f["frameId"] or 0, f["file"]))


def hand_joints(run: Run) -> dict[int, list[tuple[float, float]]]:
    joints: dict[int, list] = {}
    for record in run.lines("hand_arm_poses.jsonl"):
        for hand in record.get("hands") or []:
            for joint in hand.get("joints") or []:
                if joint.get("confidence", 0) >= JOINT_CONF and isinstance(record.get("frameId"), int):
                    joints.setdefault(record["frameId"], []).append((joint["x"], joint["y"]))
    return joints


def joint_recall(mask: np.ndarray, points, tolerance: int = TOLERANCE_PX) -> tuple[int, int]:
    """(inside, usable): joints inside the mask, grown by `tolerance` px; joints off the frame are skipped."""
    grown = cv2.dilate(mask, np.ones((2 * tolerance + 1,) * 2, np.uint8)) if tolerance else mask
    h, w = mask.shape
    usable = [(int(x), int(y)) for x, y in points if 0 <= x < w and 0 <= y < h]
    return int(sum(grown[y, x] > 0 for x, y in usable)), len(usable)


def overlay(image: Image.Image, mask: np.ndarray, boxes: list[dict], points, title: str) -> np.ndarray:
    canvas = np.asarray(image.convert("RGB"))[:, :, ::-1].copy()
    tint = canvas.copy()
    tint[mask > 0] = (0, 0, 255)
    canvas = cv2.addWeighted(canvas, 0.55, tint, 0.45, 0)
    for box in boxes:
        x, y, w, h = (int(box[k]) for k in ("x", "y", "width", "height"))
        cv2.rectangle(canvas, (x, y), (x + w, y + h), (255, 200, 0), 2)
        cv2.putText(canvas, f"{box['className']} {box['confidence']:.2f}", (x + 2, max(14, y - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 200, 0), 1, cv2.LINE_AA)
    for x, y in points:
        inside = 0 <= int(y) < mask.shape[0] and 0 <= int(x) < mask.shape[1] and mask[int(y), int(x)] > 0
        cv2.circle(canvas, (int(x), int(y)), 4, (0, 255, 0) if inside else (0, 255, 255), -1)
    cv2.putText(canvas, title, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    return canvas


def process(source: Path, out_root: Path, seg: str | None = None, det: str | None = None) -> dict:
    """seg/det: "npu" or "cpu" placement; None = the service's environment defaults."""
    run = Run(source)
    manifest = json.loads(run.read("manifest.json") or b"{}")
    name = manifest.get("session") or source.stem
    out = out_root / name
    (out / "masks").mkdir(parents=True, exist_ok=True)
    models, joints = Models(seg, det), hand_joints(run)
    rows, start = [], time.perf_counter()
    with open(out / "detections.jsonl", "w", encoding="utf-8") as detections:
        for frame in run.frames():
            image = Image.open(io.BytesIO(run.read(frame["file"]))).convert("RGB")
            t0 = time.perf_counter()
            mask = models.segment(image)
            t1 = time.perf_counter()
            boxes = models.detect(image)
            t2 = time.perf_counter()
            stem = PurePosixPath(frame["file"]).stem
            Image.fromarray(mask, "L").save(out / "masks" / f"{stem}.png")
            detections.write(json.dumps({
                "frameId": frame["frameId"], "file": frame["file"], "timestamp": frame["timestamp"],
                "frameWidth": image.width, "frameHeight": image.height, "mask": f"masks/{stem}.png",
                "detector": detector_label(models.det),
                "provider": models.det["provider"], "inferenceMs": round((t2 - t1) * 1000, 1), "detections": boxes}) + "\n")
            points = joints.get(frame["frameId"], [])
            inside, usable = joint_recall(mask, points)
            rows.append({"frameId": frame["frameId"], "file": frame["file"], "mask_fraction": round(float((mask > 0).mean()), 4),
                         "segment_ms": round((t1 - t0) * 1000, 1), "detect_ms": round((t2 - t1) * 1000, 1),
                         "boxes": len(boxes), "hand_joints": usable, "hand_joints_in_mask": inside})
    hand_rows = [r for r in rows if r["hand_joints"]]
    still = [r for r in rows if not r["hand_joints"]]
    picks = {}
    if hand_rows:
        picks["most-hands"] = max(hand_rows, key=lambda r: r["hand_joints"])
        picks["worst-recall"] = min(hand_rows, key=lambda r: r["hand_joints_in_mask"] / r["hand_joints"])
    rest = [r for r in rows if r not in picks.values()] or rows  # three different frames when it can
    picks["largest-mask"] = max(rest, key=lambda r: r["mask_fraction"])
    for label, row in list(picks.items())[:3]:
        image = Image.open(io.BytesIO(run.read(row["file"]))).convert("RGB")
        mask = np.asarray(Image.open(out / "masks" / f"{PurePosixPath(row['file']).stem}.png"))
        boxes = next(json.loads(l)["detections"] for l in open(out / "detections.jsonl", encoding="utf-8")
                     if json.loads(l)["file"] == row["file"])
        title = f"{label} frame {row['frameId']}: mask {row['mask_fraction']:.1%}, joints {row['hand_joints_in_mask']}/{row['hand_joints']}"
        cv2.imwrite(str(out / f"overlay-{label}.png"), overlay(image, mask, boxes, joints.get(row["frameId"], []), title))
    summary = {
        "capture_id": name, "source": manifest.get("source"), "device": manifest.get("device"), "input": str(source),
        "models": {k: {kk: vv for kk, vv in v.items() if kk != "error"} | ({"error": v["error"]} if v["error"] else {})
                   for k, v in models.describe().items()},
        "licences": {"seg": "torchvision DeepLabV3-MobileNetV3-Large COCO_WITH_VOC_LABELS_V1, BSD-3-Clause",
                     "det": "YOLOX-S (Megvii), Apache-2.0"},
        "frames": len(rows), "seconds": round(time.perf_counter() - start, 1),
        "segment_ms_median": float(np.median([r["segment_ms"] for r in rows])) if rows else None,
        "detect_ms_median": float(np.median([r["detect_ms"] for r in rows])) if rows else None,
        "hand_check": {"joint_conf_min": JOINT_CONF, "tolerance_px": TOLERANCE_PX, "frames_with_hands": len(hand_rows),
                       "joints": sum(r["hand_joints"] for r in hand_rows),
                       "joints_in_mask": sum(r["hand_joints_in_mask"] for r in hand_rows),
                       "frames_with_any_joint_in_mask": sum(r["hand_joints_in_mask"] > 0 for r in hand_rows),
                       "mask_fraction_median_hand_frames": float(np.median([r["mask_fraction"] for r in hand_rows])) if hand_rows else None,
                       "mask_fraction_median_other_frames": float(np.median([r["mask_fraction"] for r in still])) if still else None},
        "overlays": {label: row["file"] for label, row in picks.items()},
        "per_frame": rows,
    }
    j = summary["hand_check"]
    j["joint_recall"] = round(j["joints_in_mask"] / j["joints"], 3) if j["joints"] else None
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def selftest() -> None:
    mask = np.zeros((100, 200), np.uint8)
    mask[40:60, 40:60] = 255
    assert joint_recall(mask, [(50, 50), (65, 50), (150, 50), (500, 50)], tolerance=8) == (2, 3)
    assert joint_recall(mask, [(65, 50)], tolerance=0) == (0, 1)
    print("mentra_masks selftest ok")


def main() -> None:
    if "--selftest" in sys.argv:
        return selftest()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seg", choices=("npu", "cpu"), help="segmenter placement (default: AUGUR_NPU_SEG_PROVIDER or cpu)")
    parser.add_argument("--det", choices=("npu", "cpu"), help="detector placement (default: AUGUR_NPU_DET_PROVIDER or npu)")
    args = parser.parse_args()
    for source in args.runs:
        summary = process(source, args.out, args.seg, args.det)
        print(json.dumps({k: v for k, v in summary.items() if k not in ("per_frame",)}, indent=1))


if __name__ == "__main__":
    main()
