from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round675_train_tensorization.json"
ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
MANIFEST_PATH = ROOT / "data" / "round675-development-train" / "tensorization-manifest.json"
NPZ_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
OUT_PATH = ROOT / "build-round675-source" / "round675-development-tensorization-verification.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_hash(array: np.ndarray) -> str:
    x = np.ascontiguousarray(array)
    header = json.dumps({"dtype": x.dtype.str, "shape": list(x.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + x.tobytes()).hexdigest()


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    expected_names = set(spec["output_arrays"])
    checks = {
        "npz_byte_commitment": hashlib.sha256(NPZ_PATH.read_bytes()).hexdigest() == manifest["npz_sha256"],
        "native_audit_bound": manifest["source_native_audit_evidence_id"] == spec["native_audit_evidence_id"],
        "role_commitment_bound": manifest["role_commitment_id"] == roles["role_commitment_id"],
        "exactly_60_groups": manifest["opened_group_count"] == 60,
        "zero_protected_opens": manifest["protected_group_open_count"] == 0,
        "no_normalization": manifest["normalization_applied"] is False,
        "no_training": manifest["training_started"] is False,
        "no_visual_or_outcomes": manifest["visual_or_outcome_fields_used"] is False,
    }
    with np.load(NPZ_PATH, allow_pickle=False) as bundle:
        checks["array_names_exact"] = set(bundle.files) == expected_names
        arrays = {name: bundle[name] for name in bundle.files}
    for name, shape in spec["output_arrays"].items():
        checks[f"{name}_shape"] = list(arrays[name].shape) == shape
        checks[f"{name}_commitment"] = array_hash(arrays[name]) == manifest["arrays"][name]["commitment"]
    checks["float_dtypes_exact"] = all(arrays[name].dtype == np.float32 for name in ["state", "next_state", "edge_features", "next_edge_features", "action"])
    checks["index_dtypes_exact"] = all(arrays[name].dtype == np.int32 for name in ["edge_index", "task_index", "episode_id", "step_index", "episode_offsets"])
    checks["bool_dtypes_exact"] = all(arrays[name].dtype == np.bool_ for name in ["node_feature_mask", "terminated", "truncated"])
    checks["finite_floats"] = all(np.isfinite(arrays[name]).all() for name in ["state", "next_state", "edge_features", "next_edge_features", "action"])
    checks["mask_contract"] = bool(arrays["node_feature_mask"][0].all() and arrays["node_feature_mask"][1:, :13].all() and not arrays["node_feature_mask"][1:, 13:].any())
    edge_pairs = [(s, t) for s in range(4) for t in range(4) if s != t]
    checks["edge_topology_exact"] = np.array_equal(arrays["edge_index"], np.asarray(edge_pairs, dtype=np.int32).T)
    edge_ok = True
    for edge, (source, target) in enumerate(edge_pairs):
        expected = np.concatenate((arrays["state"][:, source, :3] - arrays["state"][:, target, :3], arrays["state"][:, source, 7:10] - arrays["state"][:, target, 7:10]), axis=1)
        expected_next = np.concatenate((arrays["next_state"][:, source, :3] - arrays["next_state"][:, target, :3], arrays["next_state"][:, source, 7:10] - arrays["next_state"][:, target, 7:10]), axis=1)
        edge_ok = edge_ok and np.array_equal(arrays["edge_features"][:, edge], expected) and np.array_equal(arrays["next_edge_features"][:, edge], expected_next)
    checks["edge_features_exact"] = edge_ok
    offsets = arrays["episode_offsets"]
    checks["offsets_strict_and_complete"] = offsets[0] == 0 and offsets[-1] == 5907 and bool(np.all(np.diff(offsets) > 0))
    sequence_ok = True
    train_pairs = set()
    protected_pairs = set()
    for env_id, task_id in spec["task_index"].items():
        train_pairs.update((task_id, int(x["episode_id"])) for x in roles["assignments"][env_id]["development_train"])
        for role in ["development_calibration", "within_domain_test", "stress_test", "decision_test"]:
            protected_pairs.update((task_id, int(x["episode_id"])) for x in roles["assignments"][env_id][role])
    observed_pairs = set(zip(map(int, arrays["task_index"]), map(int, arrays["episode_id"])))
    checks["only_train_episode_pairs"] = observed_pairs == train_pairs
    checks["protected_episode_pairs_absent"] = observed_pairs.isdisjoint(protected_pairs)
    for start, end in zip(offsets[:-1], offsets[1:]):
        sequence_ok = sequence_ok and np.array_equal(arrays["step_index"][start:end], np.arange(end - start, dtype=np.int32)) and len(set(arrays["episode_id"][start:end])) == 1 and len(set(arrays["task_index"][start:end])) == 1
    checks["episode_sequences_exact"] = sequence_ok
    identity_payload = {k: v for k, v in manifest.items() if k != "tensorization_id"}
    checks["tensorization_identity"] = manifest["tensorization_id"] == canonical(identity_payload)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "development_train_tensorization",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "tensorization_id": manifest["tensorization_id"],
        "claim_boundary": "Structured train tensors are verified; normalization, model initialization, optimizer steps, protected access, and capability claims remain unauthorized."
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["passed", "checks_passed", "checks_total", "tensorization_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
