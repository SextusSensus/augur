from __future__ import annotations

import hashlib
import json
from pathlib import Path

import gymnasium as gym
import h5py
import mani_skill.envs  # noqa: F401
import numpy as np


ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "data/round678-development-geometry/episode-geometry.npz"
MANIFEST = ROOT / "data/round678-development-geometry/manifest.json"
OUT = ROOT / "build-round678-comparison/development-geometry-verification.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def array_hash(value: np.ndarray) -> str:
    x = np.ascontiguousarray(value)
    return hashlib.sha256(canonical({"dtype": x.dtype.str, "shape": list(x.shape)}) + b"\x00" + x.tobytes()).hexdigest()


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with np.load(ARTIFACT, allow_pickle=False) as source:
        arrays = {name: source[name].copy() for name in source.files}
    hashes_exact = all(array_hash(arrays[name]) == row["sha256"] and list(arrays[name].shape) == row["shape"] and str(arrays[name].dtype) == row["dtype"] for name, row in manifest["arrays"].items())
    roles = json.loads((ROOT / "build-round676-source/round676-fresh-role-commitment.json").read_text(encoding="utf-8"))
    expected = {(task_index, int(row["episode_id"])) for task_index, task in enumerate(("PickCube-v1", "PushCube-v1", "PegInsertionSide-v1")) for row in roles["assignments"][task]["development_train"]}
    actual = set(zip(arrays["task_index"].tolist(), arrays["episode_id"].tolist()))
    peg_rows = np.flatnonzero(arrays["task_index"] == 2)
    maximum_error = 0.0
    env = gym.make("PegInsertionSide-v1", obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
    h5_path = ROOT / "data/round675-maniskill/PegInsertionSide-v1/PegInsertionSide-v1/motionplanning/trajectory.h5"
    try:
        with h5py.File(h5_path, "r") as h5:
            for row in peg_rows:
                env.reset(seed=int(arrays["reset_seed"][row]))
                u = env.unwrapped
                half = u.peg_half_sizes.detach().cpu().numpy()[0]
                offset = u.box_hole_offsets.p.detach().cpu().numpy()[0]
                radius = float(u.box_hole_radii.detach().cpu().numpy()[0])
                reconstructed = np.array([half[0], half[1], offset[1], offset[2], radius, -0.015], np.float32)
                maximum_error = max(maximum_error, float(np.max(np.abs(reconstructed - arrays["task_geometry"][row]))))
                eid = int(arrays["episode_id"][row])
                peg = u.peg.pose.raw_pose.detach().cpu().numpy()[0]
                box = u.box.pose.raw_pose.detach().cpu().numpy()[0]
                maximum_error = max(maximum_error, float(np.max(np.abs(peg - h5[f"traj_{eid}/env_states/actors/peg"][0, :7]))), float(np.max(np.abs(box - h5[f"traj_{eid}/env_states/actors/box_with_hole"][0, :7]))))
    finally:
        env.close()
    checks_raw = [
        ("artifact_hash_exact", hashlib.sha256(ARTIFACT.read_bytes()).hexdigest() == manifest["artifact_sha256"]),
        ("array_hashes_shapes_dtypes_exact", hashes_exact),
        ("development_population_exact", actual == expected and len(actual) == 120),
        ("no_duplicate_task_episode", len(actual) == len(arrays["episode_id"])),
        ("per_task_counts_exact", all(int(np.sum(arrays["task_index"] == i)) == 40 for i in range(3))),
        ("peg_full_seed_replay_exact", len(peg_rows) == 40 and maximum_error == 0.0),
        ("constant_task_masks_exact", np.all(arrays["task_geometry_mask"][arrays["task_index"] < 2] == np.array([1, 1, 1, 0, 0, 0], bool))),
        ("peg_masks_exact", np.all(arrays["task_geometry_mask"][peg_rows])),
        ("no_outcomes_retained", manifest["outcome_fields_retained"] == []),
        ("no_calibration_or_protected_population", manifest["calibration_episode_count"] == 0 and manifest["protected_episode_count"] == 0),
        ("no_training_or_hardware", manifest["training_executed"] is False and manifest["hardware_dispatch_performed"] is False),
    ]
    checks = [{"name": name, "passed": bool(value)} for name, value in checks_raw]
    report = {"schema": "worldmodel.round678.development-geometry-verification.v1", "passed": all(x["passed"] for x in checks), "checks_passed": sum(x["passed"] for x in checks), "checks_total": len(checks), "peg_replay_maximum_abs_error": maximum_error, "checks": checks, "training_executed": False, "protected_artifacts_read": False, "hardware_dispatch_performed": False}
    report["evidence_id"] = hashlib.sha256(canonical(report)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
