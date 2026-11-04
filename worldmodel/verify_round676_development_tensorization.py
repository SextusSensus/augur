from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_train_tensorization.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
MANIFEST_PATH = ROOT / "data" / "round676-development-train" / "tensorization-manifest.json"
NPZ_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
OUT_PATH = ROOT / "build-round676-source" / "round676-development-tensorization-verification.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_hash(array: np.ndarray) -> str:
    value = np.ascontiguousarray(array)
    header = json.dumps({"dtype": value.dtype.str, "shape": list(value.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + value.tobytes()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 tensor verification is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    checks = {
        "npz_byte_commitment": hashlib.sha256(NPZ_PATH.read_bytes()).hexdigest() == manifest["npz_sha256"],
        "native_audit_bound": manifest["source_native_audit_evidence_id"] == spec["native_audit_evidence_id"],
        "role_commitment_bound": manifest["role_commitment_id"] == roles["role_commitment_id"],
        "exactly_120_groups": manifest["opened_group_count"] == 120,
        "zero_forbidden_opens": manifest["forbidden_group_open_count"] == 0,
        "native_commitments_rechecked": manifest["native_commitments_rechecked_before_copy"] is True,
        "no_normalization": manifest["normalization_applied"] is False,
        "no_negative_candidates": manifest["negative_candidates_constructed"] is False,
        "no_training": manifest["training_started"] is False,
        "no_visual_or_outcomes": manifest["visual_or_outcome_fields_used"] is False,
    }
    with np.load(NPZ_PATH, allow_pickle=False) as bundle:
        checks["array_names_exact"] = set(bundle.files) == set(spec["output_arrays"])
        arrays = {name: bundle[name] for name in bundle.files}
    for name, shape in spec["output_arrays"].items():
        checks[f"{name}_shape"] = list(arrays[name].shape) == shape
        checks[f"{name}_commitment"] = array_hash(arrays[name]) == manifest["arrays"][name]["commitment"]
    checks["float_dtypes_exact"] = all(arrays[name].dtype == np.float32 for name in ["state", "next_state", "edge_features", "next_edge_features", "action"])
    checks["index_dtypes_exact"] = all(arrays[name].dtype == np.int32 for name in ["edge_index", "task_index", "episode_id", "step_index", "episode_offsets"])
    checks["bool_dtypes_exact"] = all(arrays[name].dtype == np.bool_ for name in ["node_feature_mask", "terminated", "truncated"])
    checks["finite_floats"] = all(np.isfinite(arrays[name]).all() for name in ["state", "next_state", "edge_features", "next_edge_features", "action"])
    checks["mask_contract"] = bool(arrays["node_feature_mask"][0].all() and arrays["node_feature_mask"][1:, :13].all() and not arrays["node_feature_mask"][1:, 13:].any())
    edge_pairs = [(source, target) for source in range(4) for target in range(4) if source != target]
    checks["edge_topology_exact"] = np.array_equal(arrays["edge_index"], np.asarray(edge_pairs, dtype=np.int32).T)
    edge_ok = True
    for edge, (source, target) in enumerate(edge_pairs):
        expected = np.concatenate((arrays["state"][:, source, :3] - arrays["state"][:, target, :3], arrays["state"][:, source, 7:10] - arrays["state"][:, target, 7:10]), axis=1)
        expected_next = np.concatenate((arrays["next_state"][:, source, :3] - arrays["next_state"][:, target, :3], arrays["next_state"][:, source, 7:10] - arrays["next_state"][:, target, 7:10]), axis=1)
        edge_ok = edge_ok and np.array_equal(arrays["edge_features"][:, edge], expected) and np.array_equal(arrays["next_edge_features"][:, edge], expected_next)
    checks["edge_features_exact"] = edge_ok
    offsets = arrays["episode_offsets"]
    checks["offsets_strict_and_complete"] = offsets[0] == 0 and offsets[-1] == 11790 and bool(np.all(np.diff(offsets) > 0))
    train_pairs, protected_pairs = set(), set()
    for task, task_index in spec["task_index"].items():
        train_pairs.update((task_index, int(row["episode_id"])) for row in roles["assignments"][task]["development_train"])
        for role in ["development_calibration", "within_domain_test", "stress_test", "decision_test"]:
            protected_pairs.update((task_index, int(row["episode_id"])) for row in roles["assignments"][task][role])
    observed_pairs = set(zip(map(int, arrays["task_index"]), map(int, arrays["episode_id"])))
    checks["only_train_episode_pairs"] = observed_pairs == train_pairs
    checks["protected_episode_pairs_absent"] = observed_pairs.isdisjoint(protected_pairs)
    sequence_ok = True
    task_counts = {task: 0 for task in spec["task_index"]}
    reverse_task = {value: key for key, value in spec["task_index"].items()}
    for start, end in zip(offsets[:-1], offsets[1:]):
        sequence_ok = sequence_ok and np.array_equal(arrays["step_index"][start:end], np.arange(end - start, dtype=np.int32)) and len(set(arrays["episode_id"][start:end])) == 1 and len(set(arrays["task_index"][start:end])) == 1
        task_counts[reverse_task[int(arrays["task_index"][start])]] += int(end - start)
    checks["episode_sequences_exact"] = sequence_ok
    checks["per_task_transition_counts_exact"] = task_counts == spec["per_task_transition_count"]
    payload = {key: value for key, value in manifest.items() if key != "tensorization_id"}
    checks["tensorization_identity"] = manifest["tensorization_id"] == canonical(payload)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "development_train_tensorization_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "tensorization_id": manifest["tensorization_id"],
        "transitions": int(arrays["state"].shape[0]),
        "episodes": int(len(offsets) - 1),
        "protected_open_count": 0,
        "claim_boundary": "Fresh structured train tensors are verified; normalization, hard negatives, model initialization, optimizer steps, calibration, protected evaluation, capability, and product progress remain unauthorized.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "tensorization_id", "transitions", "episodes", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
