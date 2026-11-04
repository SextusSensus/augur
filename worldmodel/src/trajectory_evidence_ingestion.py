from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE = "6440e04d214ce3f28c0c1bc9dc58a898c55e55db45831b0b0e01267707ac7d6f"
POLICY_SHA256 = "7caff8e196bce57bb1e731260b1cedefc8c03817c8e72f502b0180152056ea4d"


class TrajectoryEvidenceIngestionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise TrajectoryEvidenceIngestionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise TrajectoryEvidenceIngestionError("JSON root differs")
    return value


def _verify_gate1(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round658.physical-law-identification-contract-evidence.v1"
        or value.get("round") != 658
        or value.get("gate") != 1
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE1_EVIDENCE
        or hashlib.sha256(canonical(unsigned)).hexdigest() != GATE1_EVIDENCE
    ):
        raise TrajectoryEvidenceIngestionError("Gate 1 evidence differs")
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise TrajectoryEvidenceIngestionError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.trajectory-evidence-ingestion-policy.v1":
        raise TrajectoryEvidenceIngestionError("policy schema differs")
    for name, count in (("allowed_split_roles", 2), ("required_state_quantities", 2), ("required_provenance_fields", 4), ("allowed_source_kinds", 4), ("mandatory_abstention", 12)):
        if len(value.get(name, [])) != count:
            raise TrajectoryEvidenceIngestionError("policy registry differs")
    if not all(value.get("continuity", {}).values()) or len(value["continuity"]) != 4:
        raise TrajectoryEvidenceIngestionError("continuity policy differs")
    if not all(value.get("uncertainty", {}).values()) or len(value["uncertainty"]) != 4:
        raise TrajectoryEvidenceIngestionError("uncertainty policy differs")
    if not all(value.get("split_integrity", {}).values()) or len(value["split_integrity"]) != 4:
        raise TrajectoryEvidenceIngestionError("split policy differs")
    if value.get("resource_bounds") != {"maximum_trajectories": 4096, "maximum_transitions": 1000000, "maximum_transitions_per_trajectory": 100000}:
        raise TrajectoryEvidenceIngestionError("resource bounds differ")
    return value


def _interval(value: Any, label: str) -> list[float]:
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
        raise TrajectoryEvidenceIngestionError(f"{label} interval differs")
    lower, upper = (float(value[0]), float(value[1]))
    if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
        raise TrajectoryEvidenceIngestionError(f"{label} interval invalid")
    return [lower, upper]


def _contains_null(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, dict):
        return any(_contains_null(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_null(item) for item in value)
    return False


def ingest_trajectory_evidence(gate1_path: Path, policy_path: Path, dataset_path: Path) -> dict[str, Any]:
    gate1 = _verify_gate1(gate1_path)
    policy = _validate_policy(policy_path)
    dataset = _load(dataset_path)
    if dataset.get("schema") != policy["required_dataset_schema"] or not isinstance(dataset.get("dataset_id"), str) or not dataset["dataset_id"] or not isinstance(dataset.get("revision"), int) or dataset["revision"] < 1:
        raise TrajectoryEvidenceIngestionError("dataset identity differs")
    if _contains_null(dataset):
        raise TrajectoryEvidenceIngestionError("silent imputation forbidden")
    trajectories = dataset.get("trajectories")
    if not isinstance(trajectories, list) or not trajectories or len(trajectories) > policy["resource_bounds"]["maximum_trajectories"]:
        raise TrajectoryEvidenceIngestionError("trajectory resource differs")
    seen: set[str] = set()
    role_ids: dict[str, list[str]] = {role: [] for role in policy["allowed_split_roles"]}
    canonical_trajectories: list[dict[str, Any]] = []
    transition_count = 0
    for trajectory in trajectories:
        if not isinstance(trajectory, dict):
            raise TrajectoryEvidenceIngestionError("trajectory differs")
        trajectory_id = trajectory.get("trajectory_id")
        role = trajectory.get("split_role")
        if not isinstance(trajectory_id, str) or not trajectory_id or trajectory_id in seen or role not in role_ids:
            raise TrajectoryEvidenceIngestionError("trajectory split identity differs")
        seen.add(trajectory_id)
        role_ids[role].append(trajectory_id)
        provenance = trajectory.get("provenance")
        if not isinstance(provenance, dict) or set(provenance) != set(policy["required_provenance_fields"]) or provenance.get("source_kind") not in policy["allowed_source_kinds"] or any(not isinstance(provenance.get(name), str) or not provenance[name] for name in policy["required_provenance_fields"]):
            raise TrajectoryEvidenceIngestionError("provenance differs")
        transitions = trajectory.get("transitions")
        if not isinstance(transitions, list) or not transitions or len(transitions) > policy["resource_bounds"]["maximum_transitions_per_trajectory"]:
            raise TrajectoryEvidenceIngestionError("transition resource differs")
        ordered = sorted(transitions, key=lambda item: item.get("sequence_index", -1) if isinstance(item, dict) else -1)
        normalized: list[dict[str, Any]] = []
        prior_time: float | None = None
        prior_after: dict[str, list[float]] | None = None
        for expected_index, transition in enumerate(ordered):
            if not isinstance(transition, dict) or transition.get("sequence_index") != expected_index:
                raise TrajectoryEvidenceIngestionError("sequence gap")
            timestamp = _interval(transition.get("timestamp_interval"), "timestamp")
            if timestamp[0] != timestamp[1] or (prior_time is not None and timestamp[0] <= prior_time):
                raise TrajectoryEvidenceIngestionError("nonmonotonic time")
            before = transition.get("state_before")
            after = transition.get("state_after")
            if not isinstance(before, dict) or not isinstance(after, dict) or set(before) != set(policy["required_state_quantities"]) or set(after) != set(policy["required_state_quantities"]):
                raise TrajectoryEvidenceIngestionError("state quantities differ")
            normalized_before = {name: _interval(before[name], f"state_before.{name}") for name in policy["required_state_quantities"]}
            normalized_after = {name: _interval(after[name], f"state_after.{name}") for name in policy["required_state_quantities"]}
            if prior_after is not None and normalized_before != prior_after:
                raise TrajectoryEvidenceIngestionError("state discontinuity")
            dimensions = transition.get("quantity_dimensions")
            frames = transition.get("coordinate_frames")
            if dimensions != policy["required_dimensions"] or frames != policy["required_frames"]:
                raise TrajectoryEvidenceIngestionError("dimension or frame differs")
            normalized.append({"sequence_index": expected_index, "timestamp_interval": timestamp, "state_before": normalized_before, "action_interval": _interval(transition.get("action_interval"), "action"), "state_after": normalized_after, "quantity_dimensions": dimensions, "coordinate_frames": frames})
            prior_time = timestamp[0]
            prior_after = normalized_after
        transition_count += len(normalized)
        canonical_trajectories.append({"trajectory_id": trajectory_id, "split_role": role, "provenance": provenance, "transitions": normalized})
    if transition_count > policy["resource_bounds"]["maximum_transitions"] or len(role_ids["calibration"]) < policy["split_integrity"]["minimum_calibration_trajectories"] or len(role_ids["validation"]) < policy["split_integrity"]["minimum_validation_trajectories"]:
        raise TrajectoryEvidenceIngestionError("split or global resource differs")
    canonical_trajectories.sort(key=lambda item: item["trajectory_id"])
    normalized_dataset = {"schema": dataset["schema"], "dataset_id": dataset["dataset_id"], "revision": dataset["revision"], "trajectories": canonical_trajectories}
    trajectory_receipts = {item["trajectory_id"]: hashlib.sha256(canonical(item)).hexdigest() for item in canonical_trajectories}
    result: dict[str, Any] = {"schema": "worldmodel.round658.trajectory-evidence-ingestion-certificate.v1", "status": "accepted", "gate_1_evidence_identity": gate1["evidence_identity"], "dataset_id": dataset["dataset_id"], "dataset_revision": dataset["revision"], "dataset_content_sha256": hashlib.sha256(canonical(normalized_dataset)).hexdigest(), "trajectory_count": len(canonical_trajectories), "transition_count": transition_count, "calibration_trajectory_ids": sorted(role_ids["calibration"]), "validation_trajectory_ids": sorted(role_ids["validation"]), "trajectory_receipts": trajectory_receipts, "quantity_count": 3, "frame_count": 2, "source_kind_count": len({item["provenance"]["source_kind"] for item in canonical_trajectories}), "trajectory_ingestion_executed": True, "unit_frame_validation_executed": True, "temporal_continuity_validation_executed": True, "split_leakage_detected": False, "parameter_identification_executed": False, "calibrated_law_emitted": False, "repository_fixture_only": all(item["provenance"]["source_kind"] == "repository_fixture" for item in canonical_trajectories), "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["trajectory_evidence_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
