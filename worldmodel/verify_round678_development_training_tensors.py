from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_task_utility import prospective_task_utility


ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "specs/round678_development_training_tensorization.json"
ARTIFACT = ROOT / "data/round678-development-training/training-tensors.npz"
MANIFEST = ROOT / "data/round678-development-training/manifest.json"
OUT = ROOT / "build-round678-comparison/development-training-tensor-verification.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def array_hash(value: np.ndarray) -> str:
    x = np.ascontiguousarray(value)
    return hashlib.sha256(canonical({"dtype": x.dtype.str, "shape": list(x.shape)}) + b"\x00" + x.tobytes()).hexdigest()


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8")); manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with np.load(ARTIFACT, allow_pickle=False) as z: arrays = {name: z[name].copy() for name in z.files}
    with np.load(ROOT / spec["source_transition_artifact"], allow_pickle=False) as z: source = {name: z[name].copy() for name in z.files}
    with np.load(ROOT / spec["source_geometry_artifact"], allow_pickle=False) as z: geometry = {name: z[name].copy() for name in z.files}
    hashes = all(name in arrays and array_hash(arrays[name]) == row["sha256"] and list(arrays[name].shape) == row["shape"] and str(arrays[name].dtype) == row["dtype"] for name, row in manifest["arrays"].items())
    previous_error = 0.0; next_previous_error = float(np.max(np.abs(arrays["next_observation"][:, 332:340] - arrays["native_action"])))
    start_zero = True
    for start, stop in zip(source["episode_offsets"][:-1], source["episode_offsets"][1:]):
        start_zero &= bool(np.all(arrays["observation"][start, 332:340] == 0))
        if stop - start > 1: previous_error = max(previous_error, float(np.max(np.abs(arrays["observation"][start+1:stop, 332:340] - arrays["native_action"][start:stop-1]))))
    reconstructed = arrays["normalized_action"] * arrays["action_half_range"][arrays["task_index"]] + arrays["action_center"][arrays["task_index"]]
    action_roundtrip_error = float(np.max(np.abs(reconstructed - arrays["native_action"])))
    normalization_error = 0.0
    for task in range(3):
        rows = arrays["task_index"] == task
        expected = (arrays["observation"][rows] - arrays["observation_mean"][task]) / arrays["observation_scale"][task]
        normalization_error = max(normalization_error, float(np.max(np.abs(expected - arrays["normalized_observation"][rows]))))
    lookup = {(int(t), int(e)): (g, m) for t, e, g, m in zip(geometry["task_index"], geometry["episode_id"], geometry["task_geometry"], geometry["task_geometry_mask"])}
    utility_max_error = 0.0
    for i in range(len(source["action"])):
        task = int(source["task_index"][i]); g, gm = lookup[(task, int(source["episode_id"][i]))]
        request = ComparisonRequest(source["state"][i], source["node_feature_mask"], source["edge_index"], source["edge_features"][i], TASKS[task], 0, arrays["observation"][i, 332:340], np.repeat(source["action"][i:i+1], 8, axis=0), g, gm)
        successor = np.repeat(source["next_state"][i][None, None], 8, axis=1)
        recomputed = float(prospective_task_utility(successor, request)[0, 0])
        utility_max_error = max(utility_max_error, abs(recomputed - float(arrays["utility_target"][i, 0])))
    checks_raw = [
        ("artifact_and_array_identity", hashlib.sha256(ARTIFACT.read_bytes()).hexdigest() == manifest["artifact_sha256"] and hashes),
        ("source_identities_exact", hashlib.sha256((ROOT/spec["source_transition_artifact"]).read_bytes()).hexdigest() == spec["source_transition_sha256"] and hashlib.sha256((ROOT/spec["source_geometry_artifact"]).read_bytes()).hexdigest() == spec["source_geometry_sha256"]),
        ("shapes_exact", all(list(arrays[name].shape) == shape for name, shape in spec["output_arrays"].items())),
        ("lineage_exact", np.array_equal(arrays["task_index"], source["task_index"]) and np.array_equal(arrays["episode_id"], source["episode_id"]) and np.array_equal(arrays["step_index"], source["step_index"])),
        ("episode_start_previous_action_zero", start_zero and manifest["episode_start_previous_action_zero_count"] == 120),
        ("previous_action_no_cross_episode", previous_error == 0.0),
        ("next_previous_action_is_current", next_previous_error == 0.0),
        ("action_transform_roundtrip", action_roundtrip_error <= 3e-7),
        ("normalized_action_bounded", float(np.max(np.abs(arrays["normalized_action"]))) <= 1.000001),
        ("push_fixed_gripper_explicit", arrays["variable_action_mask"][1, 7] == 0 and arrays["action_center"][1, 7] == -1 and np.all(arrays["normalized_action"][arrays["task_index"] == 1, 7] == 0)),
        ("normalization_recomputes", normalization_error == 0.0),
        ("mask_and_embodiment_blocks_unchanged", np.array_equal(arrays["normalized_observation"][:, 124:248], arrays["observation"][:, 124:248]) and np.array_equal(arrays["normalized_observation"][:, 326:332], arrays["observation"][:, 326:332]) and np.array_equal(arrays["normalized_observation"][:, 340], arrays["observation"][:, 340])),
        ("utility_recomputes", utility_max_error <= 2e-6),
        ("no_nonfinite", all(np.isfinite(value).all() for value in arrays.values())),
        ("no_training_protected_or_hardware", manifest["training_executed"] is False and manifest["optimizer_created"] is False and manifest["calibration_or_protected_access"] is False and manifest["hardware_dispatch_performed"] is False),
    ]
    checks = [{"name": name, "passed": bool(value)} for name, value in checks_raw]
    report = {"schema": "worldmodel.round678.development-training-tensor-verification.v1", "passed": all(x["passed"] for x in checks), "checks_passed": sum(x["passed"] for x in checks), "checks_total": len(checks), "action_roundtrip_max_abs_error": action_roundtrip_error, "utility_recompute_max_abs_error": utility_max_error, "checks": checks, "training_executed": False, "protected_artifacts_read": False, "hardware_dispatch_performed": False}
    report["evidence_id"] = hashlib.sha256(canonical(report)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2)); return 0 if report["passed"] else 1


if __name__ == "__main__": raise SystemExit(main())
