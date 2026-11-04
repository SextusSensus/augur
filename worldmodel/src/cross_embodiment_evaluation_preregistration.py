from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.typed_token_dynamics import typed_token_dynamics_manifest
from src.variable_scene_reasoning_contract import canonical

GATE4_EVIDENCE = "9effec988c3141fab0ed7b0cb7fb3a2ea4e2f7f0cbc7cd36e70cc168ff304f35"
GATE4_RECEIPT = "5da999f7cdb017999d52eefc1b027df6058479d5bc8146f166031e186280a3d2"
POLICY_SHA256 = "9329d32ec0483a096ae3f02b101631fba40522c538fa8a55126c3d1718458239"


class CrossEmbodimentEvaluationPreregistrationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossEmbodimentEvaluationPreregistrationError("preregistration JSON input differs") from error
    if not isinstance(value, dict):
        raise CrossEmbodimentEvaluationPreregistrationError("preregistration JSON root differs")
    return value


def _verify(path: Path, schema: str, key: str, expected: str) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossEmbodimentEvaluationPreregistrationError("predecessor evidence differs")
    return value


def compile_cross_embodiment_evaluation_preregistration(
    gate4_evidence_path: Path,
    tensorization_certificate_path: Path,
    policy_path: Path,
    architecture_source_path: Path,
    bundle_root: Path,
) -> dict[str, Any]:
    gate4 = _verify(gate4_evidence_path, "worldmodel.round661.shared-typed-transition-tensorization-evidence.v1", "evidence_identity", GATE4_EVIDENCE)
    tensors = _verify(tensorization_certificate_path, "worldmodel.round661.shared-typed-transition-tensorization-certificate.v1", "shared_typed_tensorization_receipt_id", GATE4_RECEIPT)
    if gate4.get("shared_typed_tensorization_receipt_id") != tensors["shared_typed_tensorization_receipt_id"]:
        raise CrossEmbodimentEvaluationPreregistrationError("tensorization lineage differs")
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
        architecture_hash = hashlib.sha256(architecture_source_path.read_bytes()).hexdigest()
    except OSError as error:
        raise CrossEmbodimentEvaluationPreregistrationError("policy or architecture source unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise CrossEmbodimentEvaluationPreregistrationError("frozen evaluation policy bytes differ")
    policy = _load(policy_path)
    if not (
        policy.get("schema") == "worldmodel.round661.cross-embodiment-evaluation-policy.v1"
        and policy.get("status") == "frozen-before_model_initialization_inference_or_target_opening"
        and policy.get("gate4_evidence_identity") == gate4["evidence_identity"]
        and policy.get("shared_typed_tensorization_receipt_id") == tensors["shared_typed_tensorization_receipt_id"]
        and policy.get("architecture", {}).get("source_sha256") == architecture_hash
    ):
        raise CrossEmbodimentEvaluationPreregistrationError("evaluation policy differs")
    manifest = typed_token_dynamics_manifest()
    for key, value in manifest.items():
        if policy["architecture"].get(key) != value:
            raise CrossEmbodimentEvaluationPreregistrationError("architecture manifest differs")
    if max(manifest["conditioned_trainable_parameters"], manifest["state_only_trainable_parameters"]) > policy["resource_bounds"]["maximum_trainable_parameters_per_model"]:
        raise CrossEmbodimentEvaluationPreregistrationError("model parameter resource bound differs")

    artifact_rows = [row for rows in tensors["descriptor_artifacts"].values() for row in rows] + [row for rows in tensors["role_artifacts"].values() for row in rows]
    for row in artifact_rows:
        path = bundle_root / row["file"]
        try:
            matches = path.stat().st_size == row["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
        except OSError as error:
            raise CrossEmbodimentEvaluationPreregistrationError("tensor artifact unavailable") from error
        if not matches:
            raise CrossEmbodimentEvaluationPreregistrationError("tensor artifact differs")
    forbidden = set(policy.get("forbidden_outputs", [])) | {
        "droid-calibration-target-residual.npy",
        "droid-heldout-task-test-target-residual.npy",
        "droid-stress-target-residual.npy",
        "round661-source-conditioned.safetensors",
        "round661-source-state-only.safetensors",
        "round661-zero-shot-calibration.json",
    }
    if any((bundle_root / name).exists() for name in forbidden):
        raise CrossEmbodimentEvaluationPreregistrationError("target, metric, or model exists before preregistration")

    source = policy["source_training"]
    target = policy["conditional_target_training"]
    expected_source_steps = math.ceil(tensors["role_row_counts"]["aloha_source_train"] / source["optimizer"]["batch_size"]) * source["optimizer"]["epochs"]
    expected_target_steps = math.ceil(tensors["role_row_counts"]["droid_target_train"] / target["optimizer"]["batch_size"]) * target["optimizer"]["epochs"]
    if not (
        expected_source_steps == source["optimizer_steps_per_model"] == 550
        and source["total_optimizer_steps"] == 2 * expected_source_steps
        and expected_target_steps == target["optimizer_steps_per_model"] == 468
        and target["maximum_total_optimizer_steps"] == target["maximum_models"] * expected_target_steps == 1404
        and source["total_optimizer_steps"] + target["maximum_total_optimizer_steps"] == policy["resource_bounds"]["maximum_total_optimizer_steps"] == 2504
    ):
        raise CrossEmbodimentEvaluationPreregistrationError("optimizer resource accounting differs")
    calibration = policy["zero_shot_calibration"]
    conformal = calibration["whole_episode_conformal"]
    expected_rank = math.ceil((calibration["episode_count"] + 1) * (1.0 - conformal["miscoverage_alpha"]))
    if expected_rank != conformal["order_statistic_rank"] or expected_rank > calibration["episode_count"]:
        raise CrossEmbodimentEvaluationPreregistrationError("episode conformal rank differs")
    if not (
        target["trigger"] == "if_and_only_if_zero_shot_acceptance_is_false"
        and target["architecture_changes_forbidden"] is True
        and target["retry_forbidden"] is True
        and policy["heldout_evaluation"]["retuning_after_open_forbidden"] is True
        and policy["zero_shot_acceptance"]["failure_is_reported_not_hidden"] is True
        and policy["heldout_evaluation"]["negative_transfer"]["must_report"] is True
    ):
        raise CrossEmbodimentEvaluationPreregistrationError("failure or adaptation governance differs")

    result: dict[str, Any] = {
        "schema":"worldmodel.round661.cross-embodiment-evaluation-preregistration-certificate.v1",
        "status":"architecture_training_metrics_calibration_adaptation_and_failure_rules_frozen",
        "gate4_evidence_identity":gate4["evidence_identity"],
        "shared_typed_tensorization_receipt_id":tensors["shared_typed_tensorization_receipt_id"],
        "policy_sha256":policy_hash,
        "architecture_source_sha256":architecture_hash,
        "architecture":policy["architecture"],
        "normalization":policy["normalization"],
        "source_training":source,
        "zero_shot_calibration":calibration,
        "baselines":policy["baselines"],
        "metrics":policy["metrics"],
        "zero_shot_acceptance":policy["zero_shot_acceptance"],
        "conditional_target_training":target,
        "heldout_evaluation":policy["heldout_evaluation"],
        "resource_bounds":policy["resource_bounds"],
        "claim_boundary":policy["claim_boundary"],
        "artifact_count_verified":len(artifact_rows),
        "source_optimizer_steps_per_model":expected_source_steps,
        "target_optimizer_steps_per_model":expected_target_steps,
        "conformal_order_statistic_rank":expected_rank,
        "model_initialized":False,
        "calibration_targets_opened":False,
        "heldout_task_targets_opened":False,
        "stress_targets_opened":False,
        "metrics_computed":False,
        "inference_executed":False,
        "training_executed":False,
        "retuning_performed":False,
        "visual_processing_performed":False,
        "hardware_dispatch_performed":False,
        "deployment_approved":False,
        "physical_execution_authorized":False,
    }
    result["cross_embodiment_preregistration_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossEmbodimentEvaluationPreregistrationError", "compile_cross_embodiment_evaluation_preregistration"]
