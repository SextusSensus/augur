from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.trajectory_evidence_ingestion import ingest_trajectory_evidence
from src.variable_scene_reasoning_contract import canonical

GATE2_EVIDENCE = "7d1b27281293161d20ee10874b32f6a8a1828b2c8d4cffd1be180637e5aa1461"
POLICY_SHA256 = "264a37109188b7c35c2d0f64aa99c5779d678a164048857548ec872f55759943"


class IntervalResidualConstructionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise IntervalResidualConstructionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise IntervalResidualConstructionError("JSON root differs")
    return value


def _verify_gate2(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round658.trajectory-evidence-ingestion-evidence.v1"
        or value.get("round") != 658
        or value.get("gate") != 2
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE2_EVIDENCE
        or hashlib.sha256(canonical(unsigned)).hexdigest() != GATE2_EVIDENCE
    ):
        raise IntervalResidualConstructionError("Gate 2 evidence differs")
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise IntervalResidualConstructionError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.interval-residual-construction-policy.v1" or value.get("law", {}).get("law_id") != "damped-driven-oscillator":
        raise IntervalResidualConstructionError("policy identity differs")
    if value.get("parameter_order") != ["mass", "damping", "stiffness"] or value.get("coefficient_order") != ["acceleration", "velocity", "position"]:
        raise IntervalResidualConstructionError("ordered algebra differs")
    if not all(value.get("interval_arithmetic", {}).values()) or len(value["interval_arithmetic"]) != 5 or not all(value.get("construction_invariants", {}).values()) or len(value["construction_invariants"]) != 6:
        raise IntervalResidualConstructionError("construction obligations differ")
    if value.get("resource_bounds") != {"maximum_constraints": 1000000, "maximum_parameters": 1024} or len(value.get("mandatory_abstention", [])) != 12:
        raise IntervalResidualConstructionError("bounds or abstentions differ")
    return value


def _interval(value: Any, label: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
        raise IntervalResidualConstructionError(f"{label} differs")
    lower, upper = float(value[0]), float(value[1])
    if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
        raise IntervalResidualConstructionError(f"{label} invalid")
    return lower, upper


def _down(value: float) -> float:
    return math.nextafter(value, -math.inf)


def _up(value: float) -> float:
    return math.nextafter(value, math.inf)


def _sub(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return _down(a[0] - b[1]), _up(a[1] - b[0])


def _add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return _down(a[0] + b[0]), _up(a[1] + b[1])


def _mul(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    products = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
    return _down(min(products)), _up(max(products))


def _div_positive(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    if b[0] <= 0.0:
        raise IntervalResidualConstructionError("nonpositive time step")
    return _down(a[0] / b[1]), _up(a[1] / b[0])


def construct_interval_residuals(gate1_path: Path, gate2_policy_path: Path, gate2_evidence_path: Path, policy_path: Path, request_path: Path) -> dict[str, Any]:
    gate2 = _verify_gate2(gate2_evidence_path)
    policy = _validate_policy(policy_path)
    request = _load(request_path)
    if request.get("schema") != "worldmodel.round658.interval-residual-request.v1" or request.get("law_id") != policy["law"]["law_id"] or not isinstance(request.get("request_id"), str) or not request["request_id"]:
        raise IntervalResidualConstructionError("request identity differs")
    dataset_file = request.get("dataset_file")
    if not isinstance(dataset_file, str) or not dataset_file:
        raise IntervalResidualConstructionError("dataset path differs")
    request_root = request_path.resolve().parent
    dataset_path = (request_root / dataset_file).resolve()
    try:
        dataset_path.relative_to(request_root)
    except ValueError as error:
        raise IntervalResidualConstructionError("dataset path escapes request directory") from error
    ingestion = ingest_trajectory_evidence(gate1_path, gate2_policy_path, dataset_path)
    if ingestion["trajectory_evidence_receipt_id"] != gate2.get("trajectory_evidence_receipt_id") or ingestion["dataset_content_sha256"] != gate2.get("dataset_content_sha256") or request.get("dataset_content_sha256") != ingestion["dataset_content_sha256"]:
        raise IntervalResidualConstructionError("dataset content mismatch")
    if request.get("parameter_probe_dimensions") != policy["parameter_dimensions"]:
        raise IntervalResidualConstructionError("probe dimensions differ")
    probe = request.get("parameter_probe")
    if not isinstance(probe, dict) or set(probe) != set(policy["parameter_order"]):
        raise IntervalResidualConstructionError("probe registry differs")
    probe_intervals = {name: _interval(probe[name], f"probe.{name}") for name in policy["parameter_order"]}
    dt = _interval(request.get("time_step_interval"), "time step")
    if dt[0] <= 0.0:
        raise IntervalResidualConstructionError("nonpositive time step")
    dataset = _load(dataset_path)
    constraints: list[dict[str, Any]] = []
    excluded_validation = 0
    for trajectory in sorted(dataset["trajectories"], key=lambda item: item["trajectory_id"]):
        if trajectory["split_role"] == "validation":
            excluded_validation += len(trajectory["transitions"])
            continue
        if trajectory["split_role"] != policy["required_split_role"]:
            raise IntervalResidualConstructionError("unexpected split role")
        for transition in sorted(trajectory["transitions"], key=lambda item: item["sequence_index"]):
            before_velocity = _interval(transition["state_before"]["velocity"], "velocity")
            after_velocity = _interval(transition["state_after"]["velocity"], "next velocity")
            acceleration = _div_positive(_sub(after_velocity, before_velocity), dt)
            velocity = before_velocity
            position = _interval(transition["state_before"]["position"], "position")
            force = _interval(transition["action_interval"], "force")
            coefficients = {"acceleration": list(acceleration), "velocity": list(velocity), "position": list(position)}
            residual = (0.0, 0.0)
            for coefficient_name, parameter_name in zip(policy["coefficient_order"], policy["parameter_order"]):
                residual = _add(residual, _mul(tuple(coefficients[coefficient_name]), probe_intervals[parameter_name]))
            residual = _sub(residual, force)
            if not all(math.isfinite(value) for value in residual):
                raise IntervalResidualConstructionError("nonfinite residual")
            constraint = {"transition_id": f"{trajectory['trajectory_id']}:{transition['sequence_index']}", "trajectory_id": trajectory["trajectory_id"], "sequence_index": transition["sequence_index"], "coefficient_intervals": coefficients, "force_interval": list(force), "probe_residual_interval": list(residual), "probe_zero_enclosed": residual[0] <= 0.0 <= residual[1], "residual_dimension": policy["residual_dimension"]}
            constraint["constraint_receipt"] = hashlib.sha256(canonical(constraint)).hexdigest()
            constraints.append(constraint)
    if not constraints or len(constraints) > policy["resource_bounds"]["maximum_constraints"]:
        raise IntervalResidualConstructionError("constraint resource differs")
    result: dict[str, Any] = {"schema": "worldmodel.round658.interval-residual-construction-certificate.v1", "status": "constraints_constructed", "gate_2_evidence_identity": gate2["evidence_identity"], "trajectory_evidence_receipt_id": ingestion["trajectory_evidence_receipt_id"], "request_id": request["request_id"], "law_id": request["law_id"], "parameter_order": policy["parameter_order"], "coefficient_order": policy["coefficient_order"], "constraint_count": len(constraints), "excluded_validation_transition_count": excluded_validation, "probe_zero_enclosed_count": sum(item["probe_zero_enclosed"] for item in constraints), "constraints": constraints, "interval_residual_construction_executed": True, "outward_rounding_executed": True, "validation_transitions_excluded": True, "parameter_identification_executed": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["interval_residual_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
