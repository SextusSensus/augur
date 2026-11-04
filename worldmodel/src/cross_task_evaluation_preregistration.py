from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE4_EVIDENCE = "22681391e9b699e200620300a0283c83a26346078db00861c383dce9039f57bb"
GATE4_RECEIPT = "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072"
GATE3_RECEIPT = "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa"
POLICY_SHA256 = "4380ae728947e72546a6d585cafd236ebb5b0045882c696c0976de81c556d385"


class CrossTaskEvaluationPreregistrationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossTaskEvaluationPreregistrationError("preregistration JSON input differs") from error
    if not isinstance(value, dict):
        raise CrossTaskEvaluationPreregistrationError("preregistration JSON root differs")
    return value


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossTaskEvaluationPreregistrationError(label + " differs")


def compile_cross_task_evaluation_preregistration(
    gate4_evidence_path: Path,
    tensorization_certificate_path: Path,
    role_certificate_path: Path,
    policy_path: Path,
    package_root: Path,
    state_only_checkpoint_path: Path,
    round659_objective_path: Path,
    bundle_root: Path,
) -> dict[str, Any]:
    gate4 = _load(gate4_evidence_path)
    _verify(gate4, "evidence_identity", GATE4_EVIDENCE, "worldmodel.round660.external-insertion-tensorization-evidence.v1", "Gate 4 evidence")
    tensors = _load(tensorization_certificate_path)
    _verify(tensors, "cross_task_tensorization_receipt_id", GATE4_RECEIPT, "worldmodel.round660.cross-task-tensorization-certificate.v1", "tensorization certificate")
    roles = _load(role_certificate_path)
    _verify(roles, "cross_task_role_commitment_receipt_id", GATE3_RECEIPT, "worldmodel.round660.cross-task-role-commitment-certificate.v1", "role certificate")
    if not (gate4.get("cross_task_tensorization_receipt_id") == tensors["cross_task_tensorization_receipt_id"] and tensors.get("cross_task_role_commitment_receipt_id") == roles["cross_task_role_commitment_receipt_id"]):
        raise CrossTaskEvaluationPreregistrationError("preregistration lineage differs")
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    except OSError as error:
        raise CrossTaskEvaluationPreregistrationError("evaluation policy unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise CrossTaskEvaluationPreregistrationError("frozen evaluation policy bytes differ")
    policy = _load(policy_path)
    if not (
        policy.get("schema") == "worldmodel.round660.cross-task-evaluation-adaptation-policy.v1"
        and policy.get("status") == "frozen-before-calibration-inference-or-test-target-opening"
        and policy.get("gate4_evidence_identity") == gate4["evidence_identity"]
        and policy.get("cross_task_tensorization_receipt_id") == tensors["cross_task_tensorization_receipt_id"]
    ):
        raise CrossTaskEvaluationPreregistrationError("evaluation policy differs")
    frozen = policy["frozen_zero_shot"]
    manifest = _load(package_root / "manifest.json")
    if not (
        manifest.get("package_receipt_id") == frozen["package_receipt_id"] == tensors["frozen_zero_shot_package_receipt_id"]
        and manifest.get("provider", {}).get("provider_id") == tensors["frozen_zero_shot_provider_id"]
        and hashlib.sha256((package_root / "model.safetensors").read_bytes()).hexdigest() == frozen["conditioned_checkpoint_sha256"]
        and hashlib.sha256(state_only_checkpoint_path.read_bytes()).hexdigest() == frozen["state_only_checkpoint_sha256"]
        and hashlib.sha256(round659_objective_path.read_bytes()).hexdigest() == frozen["round659_training_objective_certificate_sha256"]
    ):
        raise CrossTaskEvaluationPreregistrationError("frozen model or baseline artifact differs")
    objective = _load(round659_objective_path)
    gains = objective.get("baseline_certificate", {}).get("train_only_per_coordinate_servo_gains")
    if gains != policy["baselines"]["round659_train_only_servo"]["gains"] or len(gains or []) != 14:
        raise CrossTaskEvaluationPreregistrationError("frozen servo baseline differs")
    policy_roles = policy["roles"]
    for role, expected in policy_roles.items():
        committed = roles["role_certificates"].get(role, {})
        if committed.get("episode_ids") != expected["episode_ids"] or committed.get("transition_count") != expected["transitions"]:
            raise CrossTaskEvaluationPreregistrationError("frozen role assignment differs")
    artifact_rows = [row for rows in tensors["artifact_certificates"].values() for row in rows]
    for row in artifact_rows:
        path = bundle_root / row["file"]
        try:
            matches = path.stat().st_size == row["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
        except OSError as error:
            raise CrossTaskEvaluationPreregistrationError("tensor artifact unavailable") from error
        if not matches:
            raise CrossTaskEvaluationPreregistrationError("tensor artifact differs")
    forbidden = {"zero_shot_test-target.npy", "adapted_test-target.npy", "zero_shot_test-metrics.json", "adapted_test-metrics.json"}
    if any((bundle_root / name).exists() for name in forbidden):
        raise CrossTaskEvaluationPreregistrationError("test target or metric exists before preregistration")
    calibration = policy["independent_calibration"]
    expected_rank = math.ceil((calibration["episode_count"] + 1) * (1.0 - calibration["miscoverage_alpha"]))
    if not (expected_rank == calibration["coordinate_order_statistic_rank"] == calibration["simultaneous_order_statistic_rank"] == 10):
        raise CrossTaskEvaluationPreregistrationError("episode-block conformal rank differs")
    optimizer = policy["conditional_adaptation"]["optimizer"]
    optimizer_steps = math.ceil(policy_roles["adaptation_train"]["transitions"] / optimizer["batch_size"]) * optimizer["epochs"]
    if optimizer_steps > policy["resource_bounds"]["maximum_adaptation_optimizer_steps"]:
        raise CrossTaskEvaluationPreregistrationError("adaptation resource bound differs")
    if not (
        policy["conditional_adaptation"]["trigger"] == "if_and_only_if_zero_shot_acceptance_is_false"
        and policy["conditional_adaptation"]["architecture_changes_forbidden"] is True
        and policy["conditional_adaptation"]["hyperparameter_changes_after_zero_shot_open_forbidden"] is True
        and policy["opening"]["retuning_after_any_open_forbidden"] is True
    ):
        raise CrossTaskEvaluationPreregistrationError("conditional adaptation isolation differs")
    result: dict[str, Any] = {
        "schema": "worldmodel.round660.cross-task-evaluation-preregistration-certificate.v1",
        "status": "metrics_calibration_baselines_and_conditional_adaptation_frozen",
        "gate4_evidence_identity": gate4["evidence_identity"],
        "cross_task_tensorization_receipt_id": tensors["cross_task_tensorization_receipt_id"],
        "cross_task_role_commitment_receipt_id": roles["cross_task_role_commitment_receipt_id"],
        "policy_sha256": policy_hash,
        "frozen_zero_shot_package_receipt_id": frozen["package_receipt_id"],
        "frozen_conditioned_checkpoint_sha256": frozen["conditioned_checkpoint_sha256"],
        "frozen_state_only_checkpoint_sha256": frozen["state_only_checkpoint_sha256"],
        "role_certificates": policy_roles,
        "baseline_names": list(policy["baselines"].keys()),
        "one_step_metrics": policy["one_step"]["metrics"],
        "rollout_horizons": policy["rollout"]["horizons"],
        "subgroups": policy["one_step"]["subgroups"],
        "independent_calibration": calibration,
        "zero_shot_acceptance": policy["zero_shot_acceptance"],
        "negative_transfer": policy["negative_transfer"],
        "conditional_adaptation": policy["conditional_adaptation"],
        "adaptation_optimizer_steps_maximum": optimizer_steps,
        "opening": policy["opening"],
        "claim_boundary": policy["claim_boundary"],
        "calibration_targets_opened": False,
        "zero_shot_test_targets_opened": False,
        "adapted_test_targets_opened": False,
        "metrics_computed": False,
        "inference_executed": False,
        "training_executed": False,
        "retuning_performed": False,
        "visual_processing_performed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["evaluation_preregistration_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossTaskEvaluationPreregistrationError", "compile_cross_task_evaluation_preregistration"]
