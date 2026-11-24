"""Self-check for twin_objects.py on a synthetic run, no GPU: a cup the left hand holds for 2 s (then lets go), a person
box over the hand, a bottle nobody touches, and a table-sized box. Primitive stand-ins replace
the 3D engine. Checks the selection, the best view, the scale from the hand, the MJCF, the settle test and
the job outputs (status file, manifest, sheet, last stdout line).

    /mnt/models/venv/bin/python -I local/test_twin_objects.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""  # as the server's job wrapper runs CPU tools: the engine child must not inherit it
import twin_objects as to  # noqa: E402

# Stands in for worldbuilder/service/object_worker.py: checks the env the engine gets, writes a GLB where the worker would.
ENGINE_STUB = """
import json, os, sys
from pathlib import Path
import trimesh
assert "CUDA_VISIBLE_DEVICES" not in os.environ and os.environ["HF_HUB_OFFLINE"] == "1", "engine env"
root, job = Path(os.environ["LOCAL_STORAGE_ROOT"]) / os.environ["GCS_BUCKET"], os.environ["JOB_ID"]
request = json.loads((root / "model-jobs" / job / "request.json").read_text())
assert request["mode"] == "image" and (root / "model-jobs" / job / "inputs" / request["inputs"][0]).is_file()
out = root / "model-delivery" / job / f"{job}-object.glb"
out.parent.mkdir(parents=True)
trimesh.creation.cylinder(radius=0.3, height=0.9).apply_transform(trimesh.transformations.rotation_matrix(-1.5708, [1, 0, 0])).export(out)
(root / "model-jobs" / job / "status.json").write_text(json.dumps({"type": "complete", "message": "ready"}))
print("[object 00:00:00] 100% ready (cuda peak 1.50 GiB)")
"""

F, CX, CY, W, H, N0, N = 300.0, 160.0, 90.0, 320, 180, 100, 40
CUP = [100, 60, 140, 120]  # 40 x 60 px: at the fingertips' 0.5 m, 60 px is 0.1 m


def joints(held: bool) -> tuple[list, list]:
    """21 joints of a left hand: fingertips on the cup's edges while held, at the picture's bottom left after."""
    dx, dy = (0, 0) if held else (-90, 60)
    pts = [(70, 150)] + [(80 + 5 * k, 140 - 10 * k) for k in range(3)] + [(102, 90)]  # wrist, thumb (tip on the left edge)
    for f, tip_y in enumerate((85, 95, 100, 105)):  # index..little: base knuckles, then tips on the right edge
        pts += [(100, 130 + 3 * f), (115, 115 + 2 * f), (128, 100 + 2 * f), (138, tip_y)]
    uv = [(u + dx, v + dy) for u, v in pts]
    return [[u, v, 0.9] for u, v in uv], [[(u - CX) * 0.5 / F, (v - CY) * 0.5 / F, 0.5] for u, v in uv]


def make_run(root: Path) -> tuple[Path, Path]:
    run = root / "run"
    (run / "video").mkdir(parents=True)
    rng = np.random.default_rng(0)
    texture = rng.integers(0, 255, (CUP[3] - CUP[1], CUP[2] - CUP[0], 3), dtype=np.uint8)
    video = cv2.VideoWriter(str(run / "video" / "001.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 10, (W, H))
    samples, records = [], []
    for i in range(N):
        picture = np.full((H, W, 3), 90, np.uint8)
        picture[CUP[1]:CUP[3], CUP[0]:CUP[2]] = texture
        video.write(picture)
        held = i < 20
        j2d, cam = joints(held)
        if i == 1:
            cam[6] = None  # the twin leaves a joint it could not place as None
        samples.append({"frame_id": N0 + i, "t": i / 10, "photo": {"frame_id": N0 + i, "t_s": i / 10},  # picture 0: the phone's hand
                        "left": {"joints_2d": j2d, "joints_cam": cam, "source": "phone" if i == 0 else "tracked", "reach_ok": True},
                        "right": None})
        box = lambda x0, y0, x1, y1: {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}  # noqa: E731
        records.append({"frameId": N0 + i, "tracks": [
            {"trackId": 1, "className": "cup", "confidence": 0.8, "state": "active", **box(*CUP)},
            {"trackId": 2, "className": "person", "confidence": 0.9, "state": "active", **box(60, 80, 150, 180)},
            {"trackId": 3, "className": "bottle", "confidence": 0.7, "state": "active", **box(250, 20, 290, 80)},
            {"trackId": 4, "className": "dining table", "confidence": 0.6, "state": "active", **box(0, 90, 320, 180)},
            {"trackId": 5, "className": "cup", "confidence": 0.5, "state": "lost", **box(*CUP)}]})
    video.release()
    (run / "video.jsonl").write_text(json.dumps({"file": "video/001.mp4", "frameId": N0, "frames": N}) + "\n")
    (run / "tracks.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    twin = root / "worker_twin.json"
    twin.write_text(json.dumps({"schema": "augur.worker-twin.v1", "source": {"capture_id": "test", "run": "run"},
                                "lens": {"kind": "assumed", "k": [[F, 0, CX], [0, F, CY], [0, 0, 1]], "image_size": [W, H]},
                                "summary": {"hand_scale": 1.0}, "samples": samples}))
    return twin, run


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        twin, run = make_run(root)
        out = root / "out"
        done = subprocess.run([sys.executable, str(HERE / "twin_objects.py"), str(twin), str(run), str(out), "--engine", "primitive",
                               "--status", str(root / "status.json")],
                              capture_output=True, text=True, timeout=900)
        assert done.returncode == 0, done.stderr[-3000:]
        summary = json.loads(done.stdout.strip().splitlines()[-1])
        assert summary["state"] == "complete" and summary["objects"] == 1, summary
        assert json.loads((root / "status.json").read_text())["state"] == "complete"
        m = json.loads((out / "manifest.json").read_text())
        assert m["synthetic"] is True and m["task"] is None and "AGPL" in m["detector"]["licence"]
        (cup,) = m["objects"]
        # Selection: the touched cup only (the person, the untouched bottle, the scenery-sized table and the lost box are not).
        assert cup["track"] == 1 and cup["class"] == "cup" and cup["synthetic"] and cup["touch"]["grasp_like"] == 20, cup["touch"]
        # Best view: after the hand let go (the held pictures have the cup half covered).
        assert cup["view"]["frame_id"] >= N0 + 20 and cup["view"]["hand_covered"] == 0, cup["view"]
        # Scale from the hand: 60 px at the fingertips' 0.5 m through f = 300 px.
        assert cup["scale"]["source"] == "hand" and abs(cup["scale"]["longest_m"] - 0.1) < 1e-3, cup["scale"]
        a = cup["asset"]
        assert a["engine"] == "primitive" and abs(a["dims_m"][0] - 0.1) < 2e-3, a["dims_m"]
        assert a["mass_kg"] > 0 and "prior" in a["mass_source"] and "convex hull" in a["collision"]
        assert a["sim"]["settle"]["pass"] and a["sim"]["settle"]["on_table"], a["sim"]["settle"]
        assert a["sim"]["grasp_size"]["pass"] and 0.1 < a["sim"]["grasp_size"]["wuji_thumb_index_span_m"] < 0.3
        # The MJCF: a free body with the given mass, sitting still where asset.xml says it rests.
        to.gl_ready()  # before mujoco is imported here: the in-process run below renders offscreen too
        import mujoco

        model = mujoco.MjModel.from_xml_path(str(out / cup["files"]["asset.xml"]))
        assert model.njnt == 1 and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE
        assert abs(model.body_mass[1] - a["mass_kg"]) < 1e-4
        assert abs(model.body_pos[1][2] - a["sim"]["settle"]["rest_height_m"]) < 1e-4  # asset.xml stands at its settled pose
        assert (out / "objects_sheet.png").is_file() and (out / cup["files"]["crop.png"]).is_file()

        # With a segments file: the segment names the cup's track; a segment with no handled track is reported missing.
        segments = {"schema": "augur.task-segments.v1", "task": "dishes",
                    "scene": {"objects": [{"name": "red mug"}, {"name": "glass jar"}, {"name": "dish rack"}], "static": ["sink basin"]},
                    "segments": [{"start_s": 0.0, "end_s": 1.8, "objects": ["red mug"], "grasp": "left hand, side grip", "confidence": "high"},
                                 {"start_s": 3.0, "end_s": 3.5, "objects": ["glass jar"], "confidence": "high"},
                                 {"start_s": 0.0, "end_s": 2.0, "objects": ["dish rack"], "confidence": "high"}]}  # static: never built
        (root / "segments.json").write_text(json.dumps(segments))
        m2 = to.run(twin, run, root / "out2", segments_path=root / "segments.json", engine_kind="primitive")
        (mug,) = m2["objects"]
        assert m2["task"] == "dishes" and mug["name"] == "red mug" and mug["prior_key"] == "mug" and mug["grasp"] == "left hand, side grip"
        assert [x["name"] for x in m2["missing"]] == ["glass jar"], m2["missing"]

        # The engine path: object_worker.py run as a child (here a stub) gets the GPU, its GLB becomes the asset, and a
        # second run reuses it without running the engine again.
        stub = root / "object_worker_stub.py"
        stub.write_text(ENGINE_STUB)
        to.OBJECT_PYTHON, to.OBJECT_WORKER = sys.executable, stub
        m3 = to.run(twin, run, root / "out3", engine_kind="trellis", slot_held=True)
        (obj,) = m3["objects"]
        assert obj["asset"]["engine"] == "object_worker" and obj["engine"]["exit_code"] == 0, obj["engine"]
        assert obj["engine"]["torch_peak_reserved_gib"] == 1.5 and m3["engine"] and "CC BY-NC" in m3["engine"]["licences"]
        assert abs(obj["asset"]["dims_m"][0] - 0.1) < 2e-3 and obj["asset"]["sim"]["settle"]["pass"], obj["asset"]
        stub.write_text("raise SystemExit('the engine ran again')")
        (again,) = to.run(twin, run, root / "out3", engine_kind="trellis", slot_held=True)["objects"]
        assert again["engine"].get("reused") and again["asset"]["engine"] == "object_worker", again["engine"]

    # Unit checks: prior lookup and segment-name matching.
    assert to.prior_key("cutlery: knife, fork, spoon, kitchen shears", "fork") == "fork"
    assert to.prior_key("stainless frying pan (two)", "bowl") == "pan" and to.prior_key(None, "dining table") is None
    names = ["cutlery: knife, fork", "cutlery basket", "white frosted cup (two)"]
    assert to.scene_name("cutlery", names) == "cutlery: knife, fork" and to.scene_name("white frosted cup", names) == names[2]
    print("test_twin_objects: ok")


if __name__ == "__main__":
    main()
