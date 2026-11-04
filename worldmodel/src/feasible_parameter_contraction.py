from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE4_EVIDENCE = "fe9a0666ebf241397af1419fd594e0306c64c9bf765fd21d5dcad3c671067961"
POLICY_SHA256 = "e611b64b0a6813f533739e4ad6dcfb4cd5f921259ab869eeed4e586220f20982"


class FeasibleParameterContractionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise FeasibleParameterContractionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise FeasibleParameterContractionError("JSON root differs")
    return value


def _verify_signed(value: dict[str, Any], identity_key: str, expected: str, schema: str, label: str) -> dict[str, Any]:
    unsigned = dict(value)
    stored = unsigned.pop(identity_key, None)
    if value.get("schema") != schema or stored != expected or hashlib.sha256(canonical(unsigned)).hexdigest() != expected:
        raise FeasibleParameterContractionError(f"{label} differs")
    return value


def _verify_gate4(path: Path) -> dict[str, Any]:
    value = _load(path)
    _verify_signed(value, "evidence_identity", GATE4_EVIDENCE, "worldmodel.round658.identifiability-analysis-evidence.v1", "Gate 4 evidence")
    if value.get("round") != 658 or value.get("gate") != 4 or value.get("status") != "pass" or value.get("checks_passed") != 16 or value.get("full_identifiability_certified") is not True:
        raise FeasibleParameterContractionError("Gate 4 acceptance differs")
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise FeasibleParameterContractionError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.feasible-parameter-contraction-policy.v1" or value.get("parameter_order") != ["mass", "damping", "stiffness"] or value.get("contractor") != "outward_interval_gauss_seidel":
        raise FeasibleParameterContractionError("policy identity differs")
    if value.get("iteration") != {"maximum_sweeps": 256, "endpoint_change_tolerance": 1e-12, "canonical_constraint_order": "transition_id", "canonical_parameter_order": "policy_order"}:
        raise FeasibleParameterContractionError("iteration policy differs")
    if value.get("parameter_domains") != {"mass": "strictly_positive", "damping": "nonnegative", "stiffness": "nonnegative"}:
        raise FeasibleParameterContractionError("parameter domains differ")
    if len(value.get("contraction_invariants", {})) != 8 or not all(value["contraction_invariants"].values()) or value.get("resource_bounds") != {"maximum_constraints": 1000000, "maximum_parameters": 1024, "maximum_witnesses": 1000000} or len(value.get("mandatory_abstention", [])) != 12:
        raise FeasibleParameterContractionError("obligations differ")
    return value


def _interval(value: Any, label: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
        raise FeasibleParameterContractionError(f"{label} differs")
    lower, upper = float(value[0]), float(value[1])
    if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
        raise FeasibleParameterContractionError(f"{label} invalid")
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


def _div_nonzero(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float] | None:
    if b[0] <= 0.0 <= b[1]:
        return None
    quotients = (a[0] / b[0], a[0] / b[1], a[1] / b[0], a[1] / b[1])
    return _down(min(quotients)), _up(max(quotients))


def _intersect(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    result = max(a[0], b[0]), min(a[1], b[1])
    if result[0] > result[1]:
        raise FeasibleParameterContractionError("empty feasible set")
    return result


def _verify_certificate(value: dict[str, Any], receipt_key: str, schema: str, expected: str, label: str) -> dict[str, Any]:
    unsigned = dict(value)
    stored = unsigned.pop(receipt_key, None)
    if value.get("schema") != schema or stored != expected or hashlib.sha256(canonical(unsigned)).hexdigest() != expected:
        raise FeasibleParameterContractionError(f"{label} differs")
    return value


def contract_feasible_parameters(gate4_evidence_path: Path, identifiability_certificate_path: Path, residual_certificate_path: Path, policy_path: Path, request_path: Path) -> dict[str, Any]:
    gate4 = _verify_gate4(gate4_evidence_path)
    policy = _validate_policy(policy_path)
    identifiability = _load(identifiability_certificate_path)
    _verify_certificate(identifiability, "identifiability_analysis_receipt_id", "worldmodel.round658.identifiability-analysis-certificate.v1", gate4.get("identifiability_analysis_receipt_id"), "identifiability certificate")
    if identifiability.get("full_identifiability_certified") is not True or identifiability.get("certified_rank") != 3:
        raise FeasibleParameterContractionError("full rank not certified")
    residuals = _load(residual_certificate_path)
    _verify_certificate(residuals, "interval_residual_receipt_id", "worldmodel.round658.interval-residual-construction-certificate.v1", gate4.get("interval_residual_receipt_id"), "residual certificate")
    if residuals.get("parameter_order") != policy["parameter_order"] or residuals.get("constraint_count") != len(residuals.get("constraints", [])):
        raise FeasibleParameterContractionError("residual registry differs")
    request = _load(request_path)
    if request.get("schema") != "worldmodel.round658.feasible-parameter-contraction-request.v1" or not isinstance(request.get("request_id"), str) or not request["request_id"] or request.get("parameter_dimensions") != policy["parameter_dimensions"]:
        raise FeasibleParameterContractionError("request differs")
    priors = request.get("prior_parameter_intervals")
    probe = request.get("feasibility_probe")
    if not isinstance(priors, dict) or set(priors) != set(policy["parameter_order"]) or not isinstance(probe, dict) or set(probe) != set(policy["parameter_order"]):
        raise FeasibleParameterContractionError("parameter registry differs")
    prior_box = [_interval(priors[name], f"prior.{name}") for name in policy["parameter_order"]]
    if prior_box[0][0] <= 0.0 or prior_box[1][0] < 0.0 or prior_box[2][0] < 0.0 or any(interval[0] == interval[1] for interval in prior_box):
        raise FeasibleParameterContractionError("invalid physical prior interval")
    box = prior_box[:]
    probe_box = [_interval(probe[name], f"probe.{name}") for name in policy["parameter_order"]]
    constraints = sorted(residuals["constraints"], key=lambda item: item["transition_id"])
    witnesses: list[dict[str, Any]] = []
    tolerance = policy["iteration"]["endpoint_change_tolerance"]
    maximum_sweeps = policy["iteration"]["maximum_sweeps"]
    converged = False
    sweeps = 0
    for sweep in range(1, maximum_sweeps + 1):
        sweep_start = box[:]
        for constraint in constraints:
            coefficients = [tuple(constraint["coefficient_intervals"][name]) for name in residuals["coefficient_order"]]
            force = tuple(constraint["force_interval"])
            for parameter_index, parameter_name in enumerate(policy["parameter_order"]):
                remainder = force
                for other_index in range(3):
                    if other_index != parameter_index:
                        remainder = _sub(remainder, _mul(coefficients[other_index], box[other_index]))
                quotient = _div_nonzero(remainder, coefficients[parameter_index])
                if quotient is None:
                    continue
                previous = box[parameter_index]
                contracted = _intersect(previous, quotient)
                if contracted != previous:
                    witness = {"sweep": sweep, "transition_id": constraint["transition_id"], "constraint_receipt": constraint["constraint_receipt"], "parameter": parameter_name, "previous_interval": list(previous), "derived_interval": list(quotient), "contracted_interval": list(contracted)}
                    witness["witness_receipt"] = hashlib.sha256(canonical(witness)).hexdigest()
                    witnesses.append(witness)
                    box[parameter_index] = contracted
                    if len(witnesses) > policy["resource_bounds"]["maximum_witnesses"]:
                        raise FeasibleParameterContractionError("witness resource exhausted")
        sweeps = sweep
        change = max(abs(box[index][endpoint] - sweep_start[index][endpoint]) for index in range(3) for endpoint in range(2))
        if change <= tolerance:
            converged = True
            break
    if not converged:
        raise FeasibleParameterContractionError("iteration budget exhausted")
    probe_pass = []
    for constraint in constraints:
        residual = (0.0, 0.0)
        for index, name in enumerate(residuals["coefficient_order"]):
            residual = _add(residual, _mul(tuple(constraint["coefficient_intervals"][name]), probe_box[index]))
        residual = _sub(residual, tuple(constraint["force_interval"]))
        probe_pass.append(residual[0] <= 0.0 <= residual[1])
    if not all(probe_pass):
        raise FeasibleParameterContractionError("probe infeasible")
    widths_before = [interval[1] - interval[0] for interval in prior_box]
    widths_after = [interval[1] - interval[0] for interval in box]
    volume_ratio = math.prod(widths_after) / math.prod(widths_before)
    output_intervals = {name: list(box[index]) for index, name in enumerate(policy["parameter_order"])}
    result: dict[str, Any] = {"schema": "worldmodel.round658.feasible-parameter-contraction-certificate.v1", "status": "outer_parameter_box_contracted", "gate_4_evidence_identity": gate4["evidence_identity"], "identifiability_analysis_receipt_id": identifiability["identifiability_analysis_receipt_id"], "interval_residual_receipt_id": residuals["interval_residual_receipt_id"], "request_id": request["request_id"], "parameter_order": policy["parameter_order"], "prior_parameter_intervals": {name: list(prior_box[index]) for index, name in enumerate(policy["parameter_order"])}, "contracted_parameter_outer_intervals": output_intervals, "parameter_width_ratios": {name: widths_after[index] / widths_before[index] for index, name in enumerate(policy["parameter_order"])}, "box_volume_ratio": volume_ratio, "sweeps_executed": sweeps, "contraction_witness_count": len(witnesses), "contraction_witnesses": witnesses, "probe_constraint_pass_count": sum(probe_pass), "constraint_count": len(constraints), "outer_enclosure_only": True, "all_points_feasible_claimed": False, "parameter_contraction_executed": True, "point_estimate_emitted": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["feasible_parameter_contraction_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
