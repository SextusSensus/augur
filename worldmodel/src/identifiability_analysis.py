from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE3_EVIDENCE = "0ecaa226c6b9471b0845a54040c1329b2baa6e981a02e23a9cbcd7678cff6654"
POLICY_SHA256 = "fa6263a1629052c271cfbd01509ba68b19cec7dedef2b0bf5c4ac2477cf4eb4b"


class IdentifiabilityAnalysisError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise IdentifiabilityAnalysisError("JSON input differs") from error
    if not isinstance(value, dict):
        raise IdentifiabilityAnalysisError("JSON root differs")
    return value


def _verify_gate3(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != "worldmodel.round658.interval-residual-construction-evidence.v1" or value.get("round") != 658 or value.get("gate") != 3 or value.get("status") != "pass" or value.get("checks_passed") != 16 or stored != GATE3_EVIDENCE or hashlib.sha256(canonical(unsigned)).hexdigest() != GATE3_EVIDENCE:
        raise IdentifiabilityAnalysisError("Gate 3 evidence differs")
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise IdentifiabilityAnalysisError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.identifiability-analysis-policy.v1" or value.get("parameter_order") != ["mass", "damping", "stiffness"] or value.get("coefficient_order") != ["acceleration", "velocity", "position"]:
        raise IdentifiabilityAnalysisError("policy identity differs")
    if value.get("normalization") != "midpoint_column_l2" or value.get("uncertainty_rank_certificate") != "weyl_smallest_singular_value_minus_frobenius_radius":
        raise IdentifiabilityAnalysisError("rank method differs")
    for name in ("minimum_certified_singular_value", "maximum_certified_condition_number", "strong_correlation_threshold"):
        if isinstance(value.get(name), bool) or not isinstance(value.get(name), (int, float)) or not math.isfinite(value[name]) or value[name] <= 0.0:
            raise IdentifiabilityAnalysisError("threshold differs")
    eigensolver = value.get("jacobi_eigensolver", {})
    if eigensolver != {"maximum_sweeps": 100, "off_diagonal_tolerance": 1e-14, "negative_eigenvalue_tolerance": 1e-12}:
        raise IdentifiabilityAnalysisError("eigensolver policy differs")
    if len(value.get("identifiability_invariants", {})) != 8 or not all(value["identifiability_invariants"].values()) or len(value.get("mandatory_abstention", [])) != 12:
        raise IdentifiabilityAnalysisError("obligations differ")
    return value


def _jacobi_eigenvalues(matrix: list[list[float]], maximum_sweeps: int, tolerance: float) -> tuple[list[float], int]:
    a = [row[:] for row in matrix]
    n = len(a)
    for sweep in range(maximum_sweeps + 1):
        p, q = max(((i, j) for i in range(n) for j in range(i + 1, n)), key=lambda pair: abs(a[pair[0]][pair[1]]))
        if abs(a[p][q]) <= tolerance:
            return sorted((a[index][index] for index in range(n)), reverse=True), sweep
        if sweep == maximum_sweeps:
            break
        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        tau = (aqq - app) / (2.0 * apq)
        t = (1.0 if tau >= 0.0 else -1.0) / (abs(tau) + math.sqrt(1.0 + tau * tau))
        c = 1.0 / math.sqrt(1.0 + t * t)
        s = t * c
        a[p][p] = app - t * apq
        a[q][q] = aqq + t * apq
        a[p][q] = a[q][p] = 0.0
        for k in range(n):
            if k in (p, q):
                continue
            akp, akq = a[k][p], a[k][q]
            a[k][p] = a[p][k] = c * akp - s * akq
            a[k][q] = a[q][k] = s * akp + c * akq
    raise IdentifiabilityAnalysisError("eigensolver nonconvergence")


def analyze_regressor(constraints: list[dict[str, Any]], coefficient_order: list[str], parameter_order: list[str], policy: dict[str, Any]) -> dict[str, Any]:
    if not constraints or len(coefficient_order) != len(parameter_order) or len(parameter_order) != 3:
        raise IdentifiabilityAnalysisError("regressor shape differs")
    midpoint_rows: list[list[float]] = []
    radius_rows: list[list[float]] = []
    for constraint in constraints:
        coefficients = constraint.get("coefficient_intervals", {})
        midpoint_row, radius_row = [], []
        for name in coefficient_order:
            interval = coefficients.get(name)
            if not isinstance(interval, list) or len(interval) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in interval) or interval[0] > interval[1]:
                raise IdentifiabilityAnalysisError("invalid coefficient interval")
            midpoint_row.append((interval[0] + interval[1]) / 2.0)
            radius_row.append((interval[1] - interval[0]) / 2.0)
        midpoint_rows.append(midpoint_row)
        radius_rows.append(radius_row)
    column_scales = [math.sqrt(sum(row[column] ** 2 for row in midpoint_rows)) for column in range(3)]
    if any(not math.isfinite(scale) or scale <= 0.0 for scale in column_scales):
        raise IdentifiabilityAnalysisError("zero excitation column")
    normalized = [[row[column] / column_scales[column] for column in range(3)] for row in midpoint_rows]
    normalized_radii = [[row[column] / column_scales[column] for column in range(3)] for row in radius_rows]
    gram = [[sum(row[i] * row[j] for row in normalized) for j in range(3)] for i in range(3)]
    eigenvalues, sweeps = _jacobi_eigenvalues(gram, policy["jacobi_eigensolver"]["maximum_sweeps"], policy["jacobi_eigensolver"]["off_diagonal_tolerance"])
    negative_tolerance = policy["jacobi_eigensolver"]["negative_eigenvalue_tolerance"]
    if any(value < -negative_tolerance for value in eigenvalues):
        raise IdentifiabilityAnalysisError("negative Gram eigenvalue")
    singular_values = [math.sqrt(max(0.0, value)) for value in eigenvalues]
    perturbation_bound = math.sqrt(sum(value * value for row in normalized_radii for value in row))
    lower_bounds = [max(0.0, value - perturbation_bound) for value in singular_values]
    upper_bounds = [value + perturbation_bound for value in singular_values]
    minimum = policy["minimum_certified_singular_value"]
    certified_rank = sum(value > minimum for value in lower_bounds)
    condition_upper = math.inf if lower_bounds[-1] <= 0.0 else upper_bounds[0] / lower_bounds[-1]
    full = certified_rank == 3 and condition_upper <= policy["maximum_certified_condition_number"]
    correlations = [[sum(row[i] * row[j] for row in normalized) for j in range(3)] for i in range(3)]
    coupled_pairs = []
    for i in range(3):
        for j in range(i + 1, 3):
            if abs(correlations[i][j]) >= policy["strong_correlation_threshold"]:
                coupled_pairs.append({"parameters": [parameter_order[i], parameter_order[j]], "correlation": correlations[i][j]})
    return {"row_count": len(constraints), "column_count": 3, "column_scales": column_scales, "normalized_gram_matrix": gram, "singular_values": singular_values, "singular_value_lower_bounds": lower_bounds, "singular_value_upper_bounds": upper_bounds, "coefficient_uncertainty_frobenius_bound": perturbation_bound, "certified_rank": certified_rank, "condition_number_upper_bound": condition_upper, "full_identifiability_certified": full, "observable_parameters": parameter_order[:] if full else [], "unresolved_parameters": [] if full else parameter_order[:], "coupled_parameter_pairs": coupled_pairs, "jacobi_sweeps": sweeps}


def analyze_identifiability(gate3_evidence_path: Path, residual_certificate_path: Path, policy_path: Path) -> dict[str, Any]:
    gate3 = _verify_gate3(gate3_evidence_path)
    policy = _validate_policy(policy_path)
    certificate = _load(residual_certificate_path)
    unsigned = dict(certificate)
    receipt = unsigned.pop("interval_residual_receipt_id", None)
    if certificate.get("schema") != "worldmodel.round658.interval-residual-construction-certificate.v1" or certificate.get("status") != "constraints_constructed" or receipt != gate3.get("interval_residual_receipt_id") or hashlib.sha256(canonical(unsigned)).hexdigest() != receipt:
        raise IdentifiabilityAnalysisError("residual certificate differs")
    if certificate.get("parameter_order") != policy["parameter_order"] or certificate.get("coefficient_order") != policy["coefficient_order"] or certificate.get("constraint_count") != len(certificate.get("constraints", [])):
        raise IdentifiabilityAnalysisError("regressor registry differs")
    analysis = analyze_regressor(certificate["constraints"], certificate["coefficient_order"], certificate["parameter_order"], policy)
    result: dict[str, Any] = {"schema": "worldmodel.round658.identifiability-analysis-certificate.v1", "status": "full_identifiability_certified" if analysis["full_identifiability_certified"] else "identifiability_unresolved", "gate_3_evidence_identity": gate3["evidence_identity"], "interval_residual_receipt_id": receipt, "parameter_order": certificate["parameter_order"], **analysis, "identifiability_analysis_executed": True, "parameter_identification_executed": False, "point_estimate_emitted": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["identifiability_analysis_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
