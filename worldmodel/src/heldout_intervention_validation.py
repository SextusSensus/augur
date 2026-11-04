from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE6_EVIDENCE = "731e109b6d4193a6c9391074bf6ded43f98b640069604b8ae2b537075ddaa3a4"
POLICY_SHA256 = "45469e6906611b8b1cfc1ff85ca2fb03199b233b5f714a03ffac2ae3fdb93e80"


class HeldoutInterventionValidationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise HeldoutInterventionValidationError("JSON input differs") from error
    if not isinstance(value, dict):
        raise HeldoutInterventionValidationError("JSON root differs")
    return value


def _verify_identity(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or hashlib.sha256(canonical(unsigned)).hexdigest() != expected:
        raise HeldoutInterventionValidationError(f"{label} differs")


def _verify_gate6(path: Path) -> dict[str, Any]:
    value = _load(path)
    _verify_identity(value, "evidence_identity", GATE6_EVIDENCE, "worldmodel.round658.hybrid-contact-identification-evidence.v1", "Gate 6 evidence")
    if value.get("round") != 658 or value.get("gate") != 6 or value.get("status") != "pass" or value.get("checks_passed") != 16 or value.get("ambiguous_modes_preserved") is not True:
        raise HeldoutInterventionValidationError("Gate 6 acceptance differs")
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise HeldoutInterventionValidationError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.heldout-intervention-validation-policy.v1":
        raise HeldoutInterventionValidationError("policy identity differs")
    if len(value.get("split_invariants", {})) != 6 or not all(value["split_invariants"].values()) or len(value.get("comparison", {})) != 3 or not all(value["comparison"].values()) or value.get("resource_bounds") != {"maximum_smooth_cases": 1000000, "maximum_contact_cases": 1000000} or len(value.get("mandatory_abstention", [])) != 12:
        raise HeldoutInterventionValidationError("validation obligations differ")
    if value.get("smooth_validation", {}).get("maximum_prediction_width") != 0.05 or value.get("contact_validation", {}).get("maximum_prediction_width") != 0.05:
        raise HeldoutInterventionValidationError("validation width policy differs")
    return value


def _certificate(path: Path, key: str, schema: str, expected: str, label: str) -> dict[str, Any]:
    value = _load(path)
    _verify_identity(value, key, expected, schema, label)
    return value


def _interval(value: Any, label: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
        raise HeldoutInterventionValidationError(f"{label} differs")
    lower, upper = float(value[0]), float(value[1])
    if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
        raise HeldoutInterventionValidationError(f"{label} invalid")
    return lower, upper


def _down(value: float) -> float:
    return math.nextafter(value, -math.inf)


def _up(value: float) -> float:
    return math.nextafter(value, math.inf)


def _add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return _down(a[0] + b[0]), _up(a[1] + b[1])


def _sub(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return _down(a[0] - b[1]), _up(a[1] - b[0])


def _mul(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    products = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
    return _down(min(products)), _up(max(products))


def _div_positive(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    if b[0] <= 0.0:
        raise HeldoutInterventionValidationError("nonpositive denominator")
    products = (a[0] / b[0], a[0] / b[1], a[1] / b[0], a[1] / b[1])
    return _down(min(products)), _up(max(products))


def _subset(observed: tuple[float, float], predicted: tuple[float, float]) -> bool:
    return predicted[0] <= observed[0] and observed[1] <= predicted[1]


def _safe_relative(request_path: Path, name: Any) -> Path:
    if not isinstance(name, str) or not name:
        raise HeldoutInterventionValidationError("heldout path differs")
    root = request_path.resolve().parent
    target = (root / name).resolve()
    try:
        target.relative_to(root)
    except ValueError as error:
        raise HeldoutInterventionValidationError("heldout path escapes request directory") from error
    return target


def validate_heldout_interventions(gate6_evidence_path: Path, contact_certificate_path: Path, smooth_certificate_path: Path, residual_certificate_path: Path, policy_path: Path, request_path: Path) -> dict[str, Any]:
    gate6 = _verify_gate6(gate6_evidence_path)
    policy = _validate_policy(policy_path)
    contact = _certificate(contact_certificate_path, "hybrid_contact_identification_receipt_id", "worldmodel.round658.hybrid-contact-identification-certificate.v1", gate6.get("hybrid_contact_identification_receipt_id"), "contact certificate")
    smooth = _certificate(smooth_certificate_path, "feasible_parameter_contraction_receipt_id", "worldmodel.round658.feasible-parameter-contraction-certificate.v1", gate6.get("smooth_parameter_contraction_receipt_id"), "smooth certificate")
    residuals = _certificate(residual_certificate_path, "interval_residual_receipt_id", "worldmodel.round658.interval-residual-construction-certificate.v1", smooth.get("interval_residual_receipt_id"), "residual certificate")
    request = _load(request_path)
    if request.get("schema") != "worldmodel.round658.heldout-intervention-validation-request.v1" or not isinstance(request.get("request_id"), str) or not request["request_id"]:
        raise HeldoutInterventionValidationError("request differs")
    trajectory_path = _safe_relative(request_path, request.get("structured_trajectory_file"))
    trajectory_data = _load(trajectory_path)
    normalized_trajectory = dict(trajectory_data)
    normalized_trajectory["trajectories"] = sorted(trajectory_data.get("trajectories", []), key=lambda item: item.get("trajectory_id", ""))
    for trajectory in normalized_trajectory["trajectories"]:
        trajectory["transitions"] = sorted(trajectory.get("transitions", []), key=lambda item: item.get("sequence_index", -1))
    trajectory_hash = hashlib.sha256(canonical(normalized_trajectory)).hexdigest()
    if request.get("structured_trajectory_content_sha256") != trajectory_hash:
        raise HeldoutInterventionValidationError("structured heldout content mismatch")
    heldout_contact_path = _safe_relative(request_path, request.get("heldout_contact_file"))
    heldout_contact = _load(heldout_contact_path)
    normalized_contact = dict(heldout_contact)
    normalized_contact["cases"] = sorted(heldout_contact.get("cases", []), key=lambda item: item.get("case_id", ""))
    contact_hash = hashlib.sha256(canonical(normalized_contact)).hexdigest()
    if request.get("heldout_contact_content_sha256") != contact_hash:
        raise HeldoutInterventionValidationError("contact heldout content mismatch")
    calibration_ids = {item["trajectory_id"] for item in residuals["constraints"]}
    validation_trajectories = [item for item in normalized_trajectory["trajectories"] if item.get("split_role") == "validation"]
    if not validation_trajectories or any(item.get("trajectory_id") in calibration_ids for item in validation_trajectories):
        raise HeldoutInterventionValidationError("smooth split leakage")
    identified_contact_ids = {item["event_id"] for item in contact["event_certificates"]}
    heldout_cases = normalized_contact.get("cases")
    if not isinstance(heldout_cases, list) or not heldout_cases or any(item.get("case_id") in identified_contact_ids for item in heldout_cases):
        raise HeldoutInterventionValidationError("contact split leakage")
    if sum(len(item.get("transitions", [])) for item in validation_trajectories) > policy["resource_bounds"]["maximum_smooth_cases"] or len(heldout_cases) > policy["resource_bounds"]["maximum_contact_cases"]:
        raise HeldoutInterventionValidationError("validation resource exhausted")
    smooth_box = {name: tuple(value) for name, value in smooth["contracted_parameter_outer_intervals"].items()}
    smooth_prior = {name: _interval(value, f"smooth prior {name}") for name, value in request.get("smooth_prior_baseline", {}).items()}
    dt = tuple(policy["smooth_validation"]["time_step_interval"])
    smooth_cases = []
    for trajectory in validation_trajectories:
        for transition in trajectory["transitions"]:
            x = _interval(transition["state_before"]["position"], "heldout position")
            v = _interval(transition["state_before"]["velocity"], "heldout velocity")
            u = _interval(transition["action_interval"], "heldout force")
            observed = _interval(transition["state_after"]["velocity"], "heldout next velocity")
            def predict(box: dict[str, tuple[float, float]]) -> tuple[float, float]:
                force_net = _sub(_sub(u, _mul(box["damping"], v)), _mul(box["stiffness"], x))
                acceleration = _div_positive(force_net, box["mass"])
                return _add(v, _mul(dt, acceleration))
            predicted = predict(smooth_box)
            baseline = predict(smooth_prior)
            passed = _subset(observed, predicted) and predicted[1] - predicted[0] <= policy["smooth_validation"]["maximum_prediction_width"] and predicted[1] - predicted[0] <= baseline[1] - baseline[0]
            case = {"case_id": f"{trajectory['trajectory_id']}:{transition['sequence_index']}", "case_family": "smooth_next_velocity", "observed_interval": list(observed), "identified_prediction_interval": list(predicted), "prior_prediction_interval": list(baseline), "identified_width": predicted[1] - predicted[0], "prior_width": baseline[1] - baseline[0], "passed": passed}
            case["case_receipt"] = hashlib.sha256(canonical(case)).hexdigest()
            smooth_cases.append(case)
    friction = tuple(contact["contact_parameter_outer_intervals"]["coulomb_friction"])
    restitution = tuple(contact["contact_parameter_outer_intervals"]["normal_restitution"])
    contact_prior = {name: _interval(value, f"contact prior {name}") for name, value in request.get("contact_prior_baseline", {}).items()}
    expected_dimensions = {"velocity": [1, 0, -1, 0, 0, 0, 0], "impulse": [1, 1, -1, 0, 0, 0, 0]}
    expected_frames = {"normal_velocity": "contact_normal", "tangent_velocity": "contact_tangent", "normal_impulse": "contact_normal", "tangent_impulse": "contact_tangent"}
    contact_cases = []
    for item in heldout_cases:
        if item.get("dimensions") != expected_dimensions or item.get("frames") != expected_frames:
            raise HeldoutInterventionValidationError("heldout contact dimension or frame differs")
        case_type = item.get("case_type")
        normal_impulse = _interval(item.get("normal_impulse"), "heldout normal impulse")
        if normal_impulse[0] <= 0.0:
            raise HeldoutInterventionValidationError("heldout normal impulse nonpositive")
        if case_type == "normal_impact":
            pre = _interval(item.get("pre_normal_velocity"), "heldout pre normal velocity")
            observed = _interval(item.get("observed_post_normal_velocity"), "heldout post normal velocity")
            if pre[1] >= 0.0:
                raise HeldoutInterventionValidationError("heldout impact not closing")
            closing = (-pre[1], -pre[0])
            predicted = _mul(restitution, closing)
            baseline = _mul(contact_prior["normal_restitution"], closing)
            passed = _subset(observed, predicted)
        elif case_type == "tangential_slide":
            slip = _interval(item.get("pre_tangent_slip"), "heldout pre slip")
            observed_signed = _interval(item.get("observed_tangent_impulse"), "heldout tangent impulse")
            if slip[0] <= 0.0 <= slip[1]:
                raise HeldoutInterventionValidationError("heldout slide ambiguous")
            magnitude = _mul(friction, normal_impulse)
            baseline_magnitude = _mul(contact_prior["coulomb_friction"], normal_impulse)
            predicted = (-magnitude[1], -magnitude[0]) if slip[0] > 0.0 else magnitude
            baseline = (-baseline_magnitude[1], -baseline_magnitude[0]) if slip[0] > 0.0 else baseline_magnitude
            observed = observed_signed
            passed = _subset(observed, predicted)
        elif case_type == "tangential_stick":
            observed_signed = _interval(item.get("observed_tangent_impulse"), "heldout tangent impulse")
            observed_magnitude = (min(abs(observed_signed[0]), abs(observed_signed[1])), max(abs(observed_signed[0]), abs(observed_signed[1])))
            predicted = _mul(friction, normal_impulse)
            baseline = _mul(contact_prior["coulomb_friction"], normal_impulse)
            observed = observed_magnitude
            passed = observed_magnitude[1] <= predicted[0]
        else:
            raise HeldoutInterventionValidationError("unknown heldout contact case")
        identified_width = predicted[1] - predicted[0]
        prior_width = baseline[1] - baseline[0]
        passed = passed and identified_width <= policy["contact_validation"]["maximum_prediction_width"] and identified_width <= prior_width
        case = {"case_id": item["case_id"], "case_family": case_type, "observed_interval": list(observed), "identified_prediction_interval": list(predicted), "prior_prediction_interval": list(baseline), "identified_width": identified_width, "prior_width": prior_width, "passed": passed}
        case["case_receipt"] = hashlib.sha256(canonical(case)).hexdigest()
        contact_cases.append(case)
    all_cases = smooth_cases + contact_cases
    identified_width_sum = sum(item["identified_width"] for item in all_cases)
    prior_width_sum = sum(item["prior_width"] for item in all_cases)
    if not all(item["passed"] for item in all_cases) or not identified_width_sum < prior_width_sum:
        raise HeldoutInterventionValidationError("heldout validation failed")
    result: dict[str, Any] = {"schema": "worldmodel.round658.heldout-intervention-validation-certificate.v1", "status": "all_heldout_interventions_covered", "gate_6_evidence_identity": gate6["evidence_identity"], "hybrid_contact_identification_receipt_id": contact["hybrid_contact_identification_receipt_id"], "smooth_parameter_contraction_receipt_id": smooth["feasible_parameter_contraction_receipt_id"], "interval_residual_receipt_id": residuals["interval_residual_receipt_id"], "request_id": request["request_id"], "structured_trajectory_content_sha256": trajectory_hash, "heldout_contact_content_sha256": contact_hash, "calibration_trajectory_ids": sorted(calibration_ids), "heldout_trajectory_ids": sorted(item["trajectory_id"] for item in validation_trajectories), "identified_contact_event_ids": sorted(identified_contact_ids), "heldout_contact_case_ids": sorted(item["case_id"] for item in heldout_cases), "smooth_case_count": len(smooth_cases), "contact_case_count": len(contact_cases), "heldout_case_count": len(all_cases), "heldout_cases_passed": sum(item["passed"] for item in all_cases), "smooth_cases": smooth_cases, "contact_cases": contact_cases, "identified_prediction_width_sum": identified_width_sum, "prior_prediction_width_sum": prior_width_sum, "aggregate_width_ratio": identified_width_sum / prior_width_sum, "heldout_intervention_validation_executed": True, "identified_intervals_updated_from_heldout": False, "repository_fixture_only": True, "external_validation_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["heldout_intervention_validation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
