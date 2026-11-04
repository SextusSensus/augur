from __future__ import annotations

import copy
import hashlib
import json
import math
import tempfile
from pathlib import Path
from typing import Any

from src.dimension_dag_validator import compile_dimension_dag_validation
from src.physical_law_interval_evaluator import I, compile_interval_evaluation
from src.variable_scene_reasoning_contract import canonical

GATE7_EVIDENCE = "574c3439f847e3f79d812e8136768c0b403a23a6c21998a6d91827dec3c04405"
POLICY_SHA256 = "f9dc4ddd56aeddf84d55fe9fe28a4c66de21dd785e940837ec946642e8bb49a0"


class TypedCalibratedLawRevisionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise TypedCalibratedLawRevisionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise TypedCalibratedLawRevisionError("JSON root differs")
    return value


def _verify_identity(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or hashlib.sha256(canonical(unsigned)).hexdigest() != expected:
        raise TypedCalibratedLawRevisionError(f"{label} differs")


def _verify_gate7(path: Path) -> dict[str, Any]:
    value = _load(path)
    _verify_identity(value, "evidence_identity", GATE7_EVIDENCE, "worldmodel.round658.heldout-intervention-validation-evidence.v1", "Gate 7 evidence")
    if value.get("round") != 658 or value.get("gate") != 7 or value.get("status") != "pass" or value.get("checks_passed") != 16 or value.get("heldout_cases_passed") != 6 or value.get("identified_intervals_updated_from_heldout") is not False:
        raise TypedCalibratedLawRevisionError("Gate 7 acceptance differs")
    return value


def _certificate(path: Path, key: str, schema: str, expected: str, label: str) -> dict[str, Any]:
    value = _load(path)
    _verify_identity(value, key, expected, schema, label)
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise TypedCalibratedLawRevisionError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.typed-calibrated-law-revision-policy.v1" or value.get("identified_parameter_order") != ["mass", "damping", "stiffness", "coulomb_friction", "normal_restitution"] or value.get("compiler_bound_parameters") != ["damping", "stiffness"] or value.get("supplemental_typed_parameters") != ["mass", "coulomb_friction", "normal_restitution"]:
        raise TypedCalibratedLawRevisionError("revision policy identity differs")
    if len(value.get("revision_invariants", {})) != 10 or not all(value["revision_invariants"].values()) or len(value.get("comparison_outputs", [])) != 5 or len(value.get("mandatory_abstention", [])) != 12:
        raise TypedCalibratedLawRevisionError("revision obligations differ")
    return value


def _interval(value: Any, label: str) -> I:
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
        raise TypedCalibratedLawRevisionError(f"{label} differs")
    try:
        return I(float(value[0]), float(value[1]))
    except ValueError as error:
        raise TypedCalibratedLawRevisionError(f"{label} invalid") from error


def _output_map(evaluation: dict[str, Any]) -> dict[str, Any]:
    result = {}
    for law in evaluation["law_certificates"]:
        for output in law["outputs"]:
            result[output["symbol"]] = output["interval"]
    return result


def _width(value: Any) -> float:
    rows = value if isinstance(value, list) and value and isinstance(value[0], list) else [value]
    return sum(float(row[1]) - float(row[0]) for row in rows)


def emit_typed_calibrated_law_revision(gate7_evidence_path: Path, heldout_certificate_path: Path, smooth_certificate_path: Path, contact_certificate_path: Path, policy_path: Path, request_path: Path, round657_gate1_evidence_path: Path, round657_gate2_evidence_path: Path, round657_gate2_policy_path: Path, round657_gate3_policy_path: Path, law_set_path: Path, base_bindings_path: Path) -> dict[str, Any]:
    gate7 = _verify_gate7(gate7_evidence_path)
    policy = _validate_policy(policy_path)
    heldout = _certificate(heldout_certificate_path, "heldout_intervention_validation_receipt_id", "worldmodel.round658.heldout-intervention-validation-certificate.v1", gate7.get("heldout_intervention_validation_receipt_id"), "heldout certificate")
    smooth = _certificate(smooth_certificate_path, "feasible_parameter_contraction_receipt_id", "worldmodel.round658.feasible-parameter-contraction-certificate.v1", heldout.get("smooth_parameter_contraction_receipt_id"), "smooth certificate")
    contact = _certificate(contact_certificate_path, "hybrid_contact_identification_receipt_id", "worldmodel.round658.hybrid-contact-identification-certificate.v1", heldout.get("hybrid_contact_identification_receipt_id"), "contact certificate")
    request = _load(request_path)
    if request.get("schema") != "worldmodel.round658.typed-calibrated-law-revision-request.v1" or not isinstance(request.get("request_id"), str) or not request["request_id"]:
        raise TypedCalibratedLawRevisionError("request differs")
    if hashlib.sha256(law_set_path.read_bytes()).hexdigest() != policy["round_657_law_set_sha256"]:
        raise TypedCalibratedLawRevisionError("Round 657 law set hash mismatch")
    request_binding = (request_path.resolve().parent / request.get("round657_base_bindings_file", "")).resolve()
    if request_binding != base_bindings_path.resolve():
        raise TypedCalibratedLawRevisionError("base binding path differs")
    source_hashes_before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in (law_set_path, base_bindings_path)}
    identified = {**smooth["contracted_parameter_outer_intervals"], **contact["contact_parameter_outer_intervals"]}
    if set(identified) != set(policy["identified_parameter_order"]):
        raise TypedCalibratedLawRevisionError("identified parameter registry differs")
    priors = request.get("declared_prior_intervals")
    if not isinstance(priors, dict) or set(priors) != set(policy["identified_parameter_order"]):
        raise TypedCalibratedLawRevisionError("prior registry differs")
    for name in policy["identified_parameter_order"]:
        interval = _interval(identified[name], f"identified {name}")
        prior = _interval(priors[name], f"prior {name}")
        if not (prior.lo <= interval.lo <= interval.hi <= prior.hi):
            raise TypedCalibratedLawRevisionError("prior does not enclose identified interval")
    dimensions = compile_dimension_dag_validation(round657_gate1_evidence_path, round657_gate2_policy_path, law_set_path)
    base_bindings = _load(base_bindings_path)
    identified_bindings = copy.deepcopy(base_bindings)
    prior_bindings = copy.deepcopy(base_bindings)
    for name in policy["compiler_bound_parameters"]:
        identified_bindings["parameter_intervals"][name] = identified[name]
        prior_bindings["parameter_intervals"][name] = priors[name]
    with tempfile.TemporaryDirectory(prefix="wm658-g8-") as temporary:
        directory = Path(temporary)
        identified_path = directory / "identified-bindings.json"
        prior_path = directory / "prior-bindings.json"
        identified_path.write_bytes(canonical(identified_bindings))
        prior_path.write_bytes(canonical(prior_bindings))
        identified_evaluation = compile_interval_evaluation(round657_gate2_evidence_path, round657_gate3_policy_path, law_set_path, identified_path, enforce_frozen_inputs=False)
        prior_evaluation = compile_interval_evaluation(round657_gate2_evidence_path, round657_gate3_policy_path, law_set_path, prior_path, enforce_frozen_inputs=False)
    identified_outputs = _output_map(identified_evaluation)
    prior_outputs = _output_map(prior_evaluation)
    rows = []
    for symbol in ("elastic_potential_energy_twice", "damping_force"):
        row = {"output": symbol, "identified_interval": identified_outputs[symbol], "prior_interval": prior_outputs[symbol], "identified_width": _width(identified_outputs[symbol]), "prior_width": _width(prior_outputs[symbol])}
        row["width_not_increased"] = row["identified_width"] <= row["prior_width"]
        rows.append(row)
    smooth_probe = request.get("smooth_consequence_probe", {})
    x, v, force, dt = (_interval(smooth_probe.get(name), f"smooth probe {name}") for name in ("position", "velocity", "force", "time_step"))
    def next_velocity(parameters: dict[str, Any]) -> I:
        mass, damping, stiffness = (_interval(parameters[name], name) for name in ("mass", "damping", "stiffness"))
        net_force = force.sub(damping.mul(v)).sub(stiffness.mul(x))
        return v.add(dt.mul(net_force.div(mass)))
    identified_next, prior_next = next_velocity(identified), next_velocity(priors)
    contact_probe = request.get("contact_consequence_probe", {})
    closing = _interval(contact_probe.get("closing_normal_speed"), "closing speed")
    normal_impulse = _interval(contact_probe.get("normal_impulse"), "normal impulse")
    identified_impact = _interval(identified["normal_restitution"], "restitution").mul(closing)
    prior_impact = _interval(priors["normal_restitution"], "prior restitution").mul(closing)
    identified_slide = _interval(identified["coulomb_friction"], "friction").mul(normal_impulse)
    prior_slide = _interval(priors["coulomb_friction"], "prior friction").mul(normal_impulse)
    for symbol, identified_value, prior_value in (("smooth_next_velocity", identified_next, prior_next), ("impact_post_velocity", identified_impact, prior_impact), ("sliding_impulse_magnitude", identified_slide, prior_slide)):
        row = {"output": symbol, "identified_interval": identified_value.as_list(), "prior_interval": prior_value.as_list(), "identified_width": identified_value.hi - identified_value.lo, "prior_width": prior_value.hi - prior_value.lo}
        row["width_not_increased"] = row["identified_width"] <= row["prior_width"]
        rows.append(row)
    if [row["output"] for row in rows] != policy["comparison_outputs"] or not all(row["width_not_increased"] for row in rows):
        raise TypedCalibratedLawRevisionError("consequence width not improved")
    identified_width_sum = sum(row["identified_width"] for row in rows)
    prior_width_sum = sum(row["prior_width"] for row in rows)
    if not identified_width_sum < prior_width_sum:
        raise TypedCalibratedLawRevisionError("aggregate consequence width not reduced")
    revision: dict[str, Any] = {"schema": policy["emitted_revision_schema"], "revision_id": request["request_id"], "round657_law_set_sha256": policy["round_657_law_set_sha256"], "parameter_order": policy["identified_parameter_order"], "parameter_dimensions": policy["parameter_dimensions"], "identified_parameter_intervals": identified, "compiler_parameter_intervals": {name: identified[name] for name in policy["compiler_bound_parameters"]}, "supplemental_typed_parameter_intervals": {name: identified[name] for name in policy["supplemental_typed_parameters"]}, "heldout_intervention_validation_receipt_id": heldout["heldout_intervention_validation_receipt_id"], "smooth_parameter_contraction_receipt_id": smooth["feasible_parameter_contraction_receipt_id"], "hybrid_contact_identification_receipt_id": contact["hybrid_contact_identification_receipt_id"], "proposal_only": True, "dispatch_authorized": False}
    revision["calibrated_law_revision_id"] = hashlib.sha256(canonical(revision)).hexdigest()
    if source_hashes_before != {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_hashes_before}:
        raise TypedCalibratedLawRevisionError("source law mutated")
    result: dict[str, Any] = {"schema": "worldmodel.round658.typed-calibrated-law-revision-certificate.v1", "status": "validated_typed_law_revision_emitted", "gate_7_evidence_identity": gate7["evidence_identity"], "heldout_intervention_validation_receipt_id": heldout["heldout_intervention_validation_receipt_id"], "smooth_parameter_contraction_receipt_id": smooth["feasible_parameter_contraction_receipt_id"], "hybrid_contact_identification_receipt_id": contact["hybrid_contact_identification_receipt_id"], "round657_dimension_dag_validation_receipt_id": dimensions["dimension_dag_validation_receipt_id"], "identified_interval_evaluation_receipt_id": identified_evaluation["interval_evaluation_receipt_id"], "prior_interval_evaluation_receipt_id": prior_evaluation["interval_evaluation_receipt_id"], "emitted_revision": revision, "consequence_comparisons": rows, "identified_consequence_width_sum": identified_width_sum, "prior_consequence_width_sum": prior_width_sum, "aggregate_consequence_width_ratio": identified_width_sum / prior_width_sum, "round657_dimension_compiler_reused": True, "round657_interval_evaluator_reused": True, "source_law_bytes_immutable": True, "calibrated_law_emitted": True, "fixture_calibrated_only": True, "external_calibration_claimed": False, "proposal_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["typed_calibrated_law_revision_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
