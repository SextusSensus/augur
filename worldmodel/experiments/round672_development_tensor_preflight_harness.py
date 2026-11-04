"""Independently verify Round 672 Gate 6 development tensor preflight evidence."""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round672_development_tensor_preflight import (
    Round672DevelopmentTensorPreflightError,
    materialize,
)
from src.variable_scene_reasoning_contract import canonical


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fails(root: Path, policy: dict, parent: Path) -> bool:
    parent.mkdir(parents=True, exist_ok=True)
    try:
        materialize(root, policy, parent / "forbidden-output")
    except Round672DevelopmentTensorPreflightError:
        return not (parent / "forbidden-output").exists()
    return False


def verify(root: Path) -> dict:
    policy_path = root / "specs/round672_gate6_development_tensor_preflight.json"
    policy = json.loads(policy_path.read_text())
    tensor_dir = root / policy["output_directory"]
    manifest_path = tensor_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    receipt = manifest.pop("development_tensor_preflight_receipt_id")
    checks: list[dict] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("policy_frozen", policy["status"] == "frozen-for-zero-step-development-tensor-preflight", policy["status"])
    check("manifest_receipt", receipt == hashlib.sha256(canonical(manifest)).hexdigest(), receipt)
    manifest["development_tensor_preflight_receipt_id"] = receipt
    check("gate5_lineage", manifest["gate5_evidence_identity"] == policy["predecessor"]["evidence_identity"], manifest["gate5_evidence_identity"])
    check("aggregate_cardinality", (manifest["task_count"], manifest["episode_count"], manifest["transition_count"]) == (3, 254, 36084), [manifest["task_count"], manifest["episode_count"], manifest["transition_count"]])
    check("artifact_cardinality", manifest["artifact_count"] == 75 == len(manifest["artifacts"]), manifest["artifact_count"])
    artifact_ok = True
    arrays_ok = True
    for name, expected in manifest["artifacts"].items():
        path = tensor_dir / name
        artifact_ok &= path.is_file() and _sha(path) == expected["sha256"]
        array = np.load(path, allow_pickle=False)
        arrays_ok &= list(array.shape) == expected["shape"] and str(array.dtype) == expected["dtype"]
        if np.issubdtype(array.dtype, np.number):
            arrays_ok &= bool(np.isfinite(array).all())
    check("all_artifact_hashes", artifact_ok, len(manifest["artifacts"]))
    check("all_shapes_dtypes_finite", arrays_ok, len(manifest["artifacts"]))

    horizon_ok = True
    terminal_ok = True
    carrier_ok = True
    descriptor_ok = True
    reconstruction_ok = True
    normalization_ok = True
    for task, source in zip(manifest["tasks"], policy["sources"], strict=True):
        prefix = source["prefix"]
        meta = np.load(tensor_dir / f"{prefix}-metadata.npy")
        carrier = np.load(tensor_dir / f"{prefix}-carrier.npy")
        valid = np.load(tensor_dir / f"{prefix}-valid_mask.npy")
        continuous = np.load(tensor_dir / f"{prefix}-continuous_target_mask.npy")
        contact = np.load(tensor_dir / f"{prefix}-contact_target_mask.npy")
        exact = np.load(tensor_dir / f"{prefix}-exact_copy_mask.npy")
        center = np.load(tensor_dir / f"{prefix}-normalization_center.npy")
        scale = np.load(tensor_dir / f"{prefix}-normalization_scale.npy")
        carrier_ok &= carrier.shape == (source["transitions"], 32)
        carrier_ok &= bool(np.all(carrier[:, ~valid] == 0.0))
        descriptor_ok &= int(valid.sum()) == source["state_dimension"] + source["action_dimension"]
        descriptor_ok &= not bool(np.any(continuous & contact)) and not bool(np.any(exact & contact))
        normalization_ok &= center.shape == (32,) and scale.shape == (32,) and bool(np.all(scale >= 1e-6))
        reconstruction_ok &= task["next_state_reconstruction_max_abs_error"] <= policy["preflight"]["next_state_reconstruction_tolerance"]
        for horizon in policy["horizons"]:
            pairs = np.load(tensor_dir / f"{prefix}-horizon-{horizon}-indices.npy")
            expected = policy["expected_horizon_counts"][source["task_id"]][str(horizon)]
            horizon_ok &= len(pairs) == expected == task["horizon_counts"][str(horizon)]
            terminal_ok &= bool(np.all(meta[pairs[:, 0], 0] == meta[pairs[:, 1], 0]))
            terminal_ok &= bool(np.all(meta[pairs[:, 1], 1] - meta[pairs[:, 0], 1] == horizon - 1))
    check("exact_horizon_counts", horizon_ok, policy["horizons"])
    check("terminal_safe_indices", terminal_ok, policy["horizons"])
    check("carrier_padding_and_shape", carrier_ok, 32)
    check("descriptor_masks", descriptor_ok, "valid/continuous/contact/exact")
    check("next_state_reconstruction", reconstruction_ok, [x["next_state_reconstruction_max_abs_error"] for x in manifest["tasks"]])
    check("development_only_normalization", normalization_ok and manifest["source_roles"] == ["development_train"], manifest["source_roles"])
    probe = manifest["preflight_probe"]
    check("finite_forward_backward", np.isfinite(probe["loss"]) and probe["finite_gradient_tensor_count"] > 0, probe["loss"])
    check("checkpoint_round_trip", probe["checkpoint_round_trip_exact"], probe["checkpoint_probe_sha256"])
    check("deterministic_order", probe["deterministic_sample_order"], probe["deterministic_sample_order"])
    check("zero_optimizer_steps", probe["optimizer_steps"] == manifest["optimizer_steps_completed"] == 0, manifest["optimizer_steps_completed"])
    check("protected_roles_absent", manifest["forbidden_roles_absent"] and set(manifest["source_roles"]).isdisjoint(policy["forbidden_roles"]), manifest["source_roles"])
    check("no_external_or_target_access", not any(manifest[k] for k in ("external_seed_committed", "targets_created", "targets_opened")), "closed")
    check("no_authority_escalation", not any(manifest[k] for k in ("hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")), "closed")

    with tempfile.TemporaryDirectory(prefix="round672-gate6-audit-") as td:
        temp = Path(td)
        replay = materialize(root, policy, temp / "replay")
        replay_receipt = replay["development_tensor_preflight_receipt_id"]
        check("deterministic_full_replay", replay_receipt == receipt, replay_receipt)
        bad_hash = copy.deepcopy(policy)
        bad_hash["sources"][0]["input_sha256"] = "0" * 64
        check("source_mutation_fails_closed", _fails(root, bad_hash, temp / "hash"), "rejected-before-output")
        bad_count = copy.deepcopy(policy)
        bad_count["expected_horizon_counts"]["panda-contact-push"]["25"] += 1
        check("count_mutation_fails_closed", _fails(root, bad_count, temp / "count"), "rejected-before-output")

    passed = sum(x["passed"] for x in checks)
    evidence = {
        "schema": "worldmodel.round672.development-tensor-preflight-evidence.v1",
        "round": 672,
        "gate": 6,
        "status": "pass" if passed == len(checks) else "fail",
        "policy_path": str(policy_path.relative_to(root)).replace("\\", "/"),
        "policy_sha256": _sha(policy_path),
        "manifest_path": str(manifest_path.relative_to(root)).replace("\\", "/"),
        "manifest_sha256": _sha(manifest_path),
        "manifest_receipt_id": receipt,
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "optimizer_steps_completed": 0,
        "training_executed": False,
        "progress_change_allowed": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    return evidence


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    result = verify(root)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "pass" else 1)
