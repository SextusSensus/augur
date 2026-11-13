"""Self-check for spatial/service/robot_task.py, assets.py and robot_dataset.py on a flat floor (no scan, no video):
a generated-asset GLB (texture as WebP, as the object worker writes it) is fitted and placed at a table's size;
T2 picks a red box off one table, carries it to the asset table and sets it down, and the episode's goal check
finds it there; G1 refuses to pick (rigid upper body, no arm joints); the two episodes become one LeRobot dataset
with the prompts as tasks.
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_robot_task.py   (the container's models venv; ~3 min)
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
import robot_sim as rs  # noqa: E402

TABLES = [{"name": "table_a", "kind": "table", "fixed": True, "at": [1.3, 0, 0], "size": [0.6, 0.6, 0.75]},
          {"name": "table_b", "kind": "table", "fixed": True, "at": [0.2, 0, 1.8], "size": [0.6, 0.6, 0.75], "yaw": 0.3},
          {"name": "box", "on": "table_a", "at": [1.1, 0, 0], "size": [0.04, 0.04, 0.06], "mass": 0.2, "color": [0.8, 0.1, 0.1]}]


def table_glb(path: Path) -> Path:
    """A table as the object worker writes one: inside the unit cube, +Y up, its top surface at y = 0.30 over its
    whole footprint, legs down to y = -0.27, a red base-colour texture stored as WebP."""
    import trimesh
    from PIL import Image

    top = trimesh.creation.box([0.9, 0.06, 0.5])
    top.apply_translation([0, 0.27, 0])
    legs = [trimesh.creation.box([0.05, 0.54, 0.05]) for _ in range(4)]
    for leg, (x, z) in zip(legs, [(-0.4, -0.2), (-0.4, 0.2), (0.4, -0.2), (0.4, 0.2)]):
        leg.apply_translation([x, 0, z])
    mesh = trimesh.util.concatenate([top, *legs])
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.full((len(mesh.vertices), 2), 0.25),
                                                material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.new("RGB", (2, 2), (200, 30, 30))))
    mesh.export(path, extension_webp=True)
    return path


def stapler_glb(path: Path) -> Path:
    """A stapler-shaped block as the object worker writes one: 0.8 x 0.3 x 0.2 (long X, height Y, narrow Z)."""
    import trimesh
    from PIL import Image

    mesh = trimesh.creation.box([0.8, 0.3, 0.2])
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.full((len(mesh.vertices), 2), 0.25),
                                                material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.new("RGB", (2, 2), (30, 30, 30))))
    mesh.export(path, extension_webp=True)
    return path


def check_asset(glb: Path):
    import assets

    fit = assets.load(str(glb))
    assert abs(fit["top_y"] - 0.30) < 0.005 and fit["flat_top"] > 0.95 and abs(fit["lo"][1] + 0.27) < 1e-6, (fit["top_y"], fit["flat_top"])
    assert np.allclose(fit["colors"].mean(0), [200 / 255, 30 / 255, 30 / 255], atol=0.02), fit["colors"].mean(0)
    m = assets.matrix(fit, [0.6, 0.4, 0.75], [1.0, -1.2, 2.0], 0.5)
    top = m @ [0.45, 0.30, 0.25, 1]  # a corner of the top surface
    assert abs(top[1] - (-1.2 + 0.75)) < 1e-6, top  # the top surface lands at the asked height above the floor point
    assert abs(np.hypot(top[0] - 1.0, top[2] - 2.0) - np.hypot(0.3, 0.2)) < 1e-6, top  # the corner of a 0.6 x 0.4 footprint
    turned = m[:3, :3] @ [1, 0, 0]
    assert np.isclose(np.arctan2(-turned[2], turned[0]), 0.5), turned  # yaw about +Y: +X turns toward -Z, as MuJoCo's about +Z
    pen = {"lo": np.array([-0.05, -0.5, -0.04]), "hi": np.array([0.05, 0.5, 0.04])}  # generated standing: longest along Y (up)
    m, half = assets.body_fit(pen, 0.14, lie_flat=True)
    assert np.allclose(2 * half, [0.014, 0.14, 0.0112]) and np.linalg.det(m[:3, :3]) > 0, half  # laid down: long along body y
    assert np.allclose(2 * assets.body_fit(pen, 0.14)[1], [0.014, 0.0112, 0.14])  # without lie_flat it stands


def main():
    with tempfile.TemporaryDirectory() as tmp:
        glb = table_glb(Path(tmp) / "table.glb")
        check_asset(glb)
        if not (rs.ROBOTS_DIR / "booster_deploy").is_dir():
            print("assets ok; skip the robot episodes: no robot assets at", rs.ROBOTS_DIR)
            return
        import robot_dataset

        tables = [dict(t, asset=str(glb)) if t["name"] == "table_b" else t for t in TABLES]
        ds = Path(tmp) / "ds"
        move = {"robot": "t2", "job": None, "seconds": 90, "objects": tables, "goal": {"box": "table_b"},
                "steps": [{"pick": "box", "hand": "right"}, {"place": [0.2, 0, 1.6], "hand": "right"}]}
        r = robot_dataset.add(ds, "Move the box to the other table.", move, "test", video="none")
        assert r["success"], r
        pick, place = r["steps"]
        assert pick["gap_m"] < 0.02 and pick["lifted_m"] > 0.1 and pick["grasp"] == "pads" and pick["slip_m"] < 0.02, pick
        assert place["placed"]["resting"] and place["placed"]["off_target_m"] < 0.03, place
        outcome = json.loads((ds / "raw" / "000000" / "outcome.json").read_text())
        assert outcome["goal"] == {"box": {"want": "table_b", "on": "table_b", "ok": True}} and outcome["resting_on"] == {"box": "table_b"}, outcome["goal"]
        objects = {o["name"]: o for o in outcome["objects"]}
        assert objects["box"]["color"] == [0.8, 0.1, 0.1] and objects["table_b"]["asset"]["synthetic"], objects
        top = np.asarray(objects["table_b"]["asset"]["transform_augur"]) @ [0, 0.30, 0, 1]
        assert abs(top[1] - 0.75) < 1e-3 and abs(top[0] - 0.2) < 1e-3 and abs(top[2] - 1.8) < 1e-3, top  # the drawn top is the collided one

        # A generated stapler at its real size (assets.CATALOGUE: 16 cm long), turned on the table: the pads must
        # close across its 4 cm side. A keyboard-sized one is refused before the robot walks.
        robot_task = __import__("robot_task")
        sglb = stapler_glb(Path(tmp) / "stapler.glb")
        stapler = {"name": "stapler", "kind": "stapler", "asset": str(sglb), "on": "table_a", "at": [1.1, 0, 0], "yaw": 0.6}
        out = robot_task.run({"robot": "t2", "job": None, "seconds": 90, "objects": TABLES[:2] + [stapler], "goal": {"stapler": "table_b"},
                              "steps": [{"pick": "stapler", "hand": "right"}, {"place": [0.2, 0, 1.6], "hand": "right"}]}, Path(tmp) / "stapler")
        assert out["success"], out["steps"]
        made = {o["name"]: o for o in out["objects"]}["stapler"]
        assert np.allclose(made["size"], [0.16, 0.04, 0.06], atol=1e-3) and made["mass"] == 0.25 and made["asset"]["kind"] == "stapler", made
        wide = dict(stapler, name="kb", kind="keyboard", longest_m=0.6)  # 15 cm across: wider than the 8 or 12 cm gripper
        out = robot_task.run({"robot": "t2", "job": None, "seconds": 10, "objects": TABLES[:2] + [wide], "steps": [{"pick": "kb", "hand": "right"}]},
                             Path(tmp) / "kb")
        assert not out["success"] and "too wide" in out["steps"][0]["reason"] and out["steps"][0]["ended_s"] < 1, out["steps"]

        refuse = {"robot": "g1", "job": None, "seconds": 10, "objects": TABLES, "steps": [{"pick": "box", "hand": "right"}]}
        out = __import__("robot_task").run(refuse, Path(tmp) / "g1")
        assert not out["success"] and "cannot reach" in out["steps"][0]["reason"], out["steps"]
        try:
            __import__("robot_task").run({**refuse, "robot": "t2", "goal": {"box": "nowhere"}}, Path(tmp) / "bad")
            raise AssertionError("a goal naming no prop was accepted")
        except ValueError as error:
            assert "goal" in str(error), error

        drop = {"robot": "t2", "job": None, "seconds": 30, "objects": TABLES,
                "steps": [{"pick": "box", "hand": "right"}, {"release": "right"}]}
        robot_dataset.add(ds, "Pick up the box and drop it.", drop, "test", video="none")
        info = json.loads((ds / "lerobot" / "meta" / "info.json").read_text())
        assert info["total_episodes"] == 2 and info["total_tasks"] == 2 and info["fps"] == robot_dataset.FPS, info
        shapes = {k: v["shape"] for k, v in info["features"].items()}
        assert shapes["observation.state"] == [7 + 31 + 2] and shapes["action"] == [5] and shapes["action.joint_targets"] == [31], shapes
        assert "observation.images.head" not in shapes  # flat-floor episodes have no scan to render
        prov = json.loads((ds / "lerobot" / "meta" / "augur_provenance.json").read_text())
        assert prov["synthetic"] and [e["prompt"] for e in prov["episodes"]] == ["Move the box to the other table.", "Pick up the box and drop it."]
        # Frames pair the state before a tick with that tick's action: one command and one target per frame.
        r0 = json.loads((ds / "raw" / "000000" / "rollout.json").read_text())
        assert len(r0["frames"]) == len(r0["command"]) == len(r0["joints"]["target"]) == len(r0["gripper"]["arm_mode"]), "frame columns differ"
        assert "ik" in {m for modes in r0["gripper"]["arm_mode"] for m in modes} and r0["outcome"]["sim"]["aids"], r0["outcome"].get("sim")
        # A failed episode stays in raw/ but out of the dataset; nothing in the hand fails a place.
        heavy = {"robot": "t2", "job": None, "seconds": 20, "objects": TABLES[:2] + [dict(TABLES[2], mass=2.5)],  # T2 held 2 kg
                 "steps": [{"pick": "box", "hand": "right"}]}
        r = robot_dataset.add(ds, "Lift the heavy box.", heavy, "test", video="none")
        assert not r["success"] and "too heavy" in r["steps"][0]["reason"], r
        assert json.loads((ds / "lerobot" / "meta" / "info.json").read_text())["total_episodes"] == 2
        prov = json.loads((ds / "lerobot" / "meta" / "augur_provenance.json").read_text())
        assert [e["raw"] for e in prov["excluded_episodes"]] == ["000002"] and "too heavy" in prov["excluded_episodes"][0]["why"], prov["excluded_episodes"]
        empty = __import__("robot_task").run({"robot": "t2", "job": None, "seconds": 10, "objects": TABLES,
                                              "steps": [{"place": [0.2, 0, 1.6], "hand": "right"}]}, Path(tmp) / "empty")
        assert not empty["success"] and "nothing in the right hand" in empty["steps"][0]["reason"], empty["steps"]
    print("robot_task ok")


if __name__ == "__main__":
    main()
