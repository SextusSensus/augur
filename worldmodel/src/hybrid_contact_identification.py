from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE5_EVIDENCE = "bc4561f3b17907595464b4ea1d8dc3a090b3ed88c098471ba30240d00f737be6"
POLICY_SHA256 = "3d488ff55a949da1dffe85ad49036d8ef53e9b89553bd0f2fa961a6f42bf2fa9"


class HybridContactIdentificationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise HybridContactIdentificationError("JSON input differs") from error
    if not isinstance(value, dict):
        raise HybridContactIdentificationError("JSON root differs")
    return value


def _verify_identity(value: dict[str, Any], identity_key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(identity_key, None)
    if value.get("schema") != schema or stored != expected or hashlib.sha256(canonical(unsigned)).hexdigest() != expected:
        raise HybridContactIdentificationError(f"{label} differs")


def _verify_gate5(path: Path) -> dict[str, Any]:
    value = _load(path)
    _verify_identity(value, "evidence_identity", GATE5_EVIDENCE, "worldmodel.round658.feasible-parameter-contraction-evidence.v1", "Gate 5 evidence")
    if value.get("round") != 658 or value.get("gate") != 5 or value.get("status") != "pass" or value.get("checks_passed") != 16 or value.get("outer_enclosure_only") is not True:
        raise HybridContactIdentificationError("Gate 5 acceptance differs")
    return value


def _validate_policy(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise HybridContactIdentificationError("frozen policy bytes differ")
    value = _load(path)
    if value.get("schema") != "worldmodel.round658.hybrid-contact-identification-policy.v1" or value.get("parameters") != ["coulomb_friction", "normal_restitution"] or len(value.get("event_types", [])) != 4:
        raise HybridContactIdentificationError("policy identity differs")
    if set(value.get("identification_rules", {})) != set(value["event_types"]) or len(value.get("mode_invariants", {})) != 8 or not all(value["mode_invariants"].values()) or len(value.get("interval_arithmetic", {})) != 5 or not all(value["interval_arithmetic"].values()):
        raise HybridContactIdentificationError("contact obligations differ")
    if value.get("physical_domains") != {"coulomb_friction": [0.0, 1.5], "normal_restitution": [0.0, 1.0]} or value.get("resource_bounds") != {"maximum_events": 1000000, "maximum_mode_branches_per_event": 8} or len(value.get("mandatory_abstention", [])) != 12:
        raise HybridContactIdentificationError("contact bounds differ")
    return value


def _interval(value: Any, label: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
        raise HybridContactIdentificationError(f"{label} differs")
    lower, upper = float(value[0]), float(value[1])
    if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
        raise HybridContactIdentificationError(f"{label} invalid")
    return lower, upper


def _down(value: float) -> float:
    return math.nextafter(value, -math.inf)


def _up(value: float) -> float:
    return math.nextafter(value, math.inf)


def _absolute(value: tuple[float, float]) -> tuple[float, float]:
    if value[0] <= 0.0 <= value[1]:
        return 0.0, _up(max(-value[0], value[1]))
    magnitudes = (abs(value[0]), abs(value[1]))
    return _down(min(magnitudes)), _up(max(magnitudes))


def _divide_positive(numerator: tuple[float, float], denominator: tuple[float, float]) -> tuple[float, float]:
    if denominator[0] <= 0.0:
        raise HybridContactIdentificationError("nonpositive denominator")
    return _down(numerator[0] / denominator[1]), _up(numerator[1] / denominator[0])


def _intersect(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    result = max(a[0], b[0]), min(a[1], b[1])
    if result[0] > result[1]:
        raise HybridContactIdentificationError("empty contact parameter set")
    return result


def identify_hybrid_contact_parameters(gate5_evidence_path: Path, smooth_certificate_path: Path, policy_path: Path, request_path: Path) -> dict[str, Any]:
    gate5 = _verify_gate5(gate5_evidence_path)
    policy = _validate_policy(policy_path)
    smooth = _load(smooth_certificate_path)
    _verify_identity(smooth, "feasible_parameter_contraction_receipt_id", gate5.get("feasible_parameter_contraction_receipt_id"), "worldmodel.round658.feasible-parameter-contraction-certificate.v1", "smooth parameter certificate")
    request = _load(request_path)
    if request.get("schema") != "worldmodel.round658.hybrid-contact-identification-request.v1" or not isinstance(request.get("request_id"), str) or not request["request_id"] or request.get("parameter_dimensions") != policy["parameter_dimensions"]:
        raise HybridContactIdentificationError("request differs")
    evidence_file = request.get("contact_evidence_file")
    if not isinstance(evidence_file, str) or not evidence_file:
        raise HybridContactIdentificationError("contact evidence path differs")
    root = request_path.resolve().parent
    evidence_path = (root / evidence_file).resolve()
    try:
        evidence_path.relative_to(root)
    except ValueError as error:
        raise HybridContactIdentificationError("contact evidence path escapes request directory") from error
    contact = _load(evidence_path)
    if contact.get("schema") != "worldmodel.round658.hybrid-contact-evidence.v1" or not isinstance(contact.get("dataset_id"), str) or not contact["dataset_id"] or not isinstance(contact.get("revision"), int) or contact["revision"] < 1:
        raise HybridContactIdentificationError("contact dataset differs")
    events = contact.get("events")
    if not isinstance(events, list) or not events or len(events) > policy["resource_bounds"]["maximum_events"]:
        raise HybridContactIdentificationError("contact event resource differs")
    normalized_contact = dict(contact)
    normalized_contact["events"] = sorted(events, key=lambda item: item.get("event_id", "") if isinstance(item, dict) else "")
    content_sha256 = hashlib.sha256(canonical(normalized_contact)).hexdigest()
    if request.get("contact_evidence_sha256") != content_sha256:
        raise HybridContactIdentificationError("contact content mismatch")
    provenance = contact.get("provenance")
    if not isinstance(provenance, dict) or set(provenance) != {"source_id", "source_kind", "revision", "license"} or any(not isinstance(value, str) or not value for value in provenance.values()):
        raise HybridContactIdentificationError("contact provenance differs")
    priors = request.get("prior_parameter_intervals")
    if not isinstance(priors, dict) or set(priors) != set(policy["parameters"]):
        raise HybridContactIdentificationError("contact prior registry differs")
    friction = _interval(priors["coulomb_friction"], "friction prior")
    restitution = _interval(priors["normal_restitution"], "restitution prior")
    if friction[0] < 0.0 or friction[1] > 1.5 or restitution[0] < 0.0 or restitution[1] > 1.0:
        raise HybridContactIdentificationError("contact prior outside physical domain")
    expected_dimensions = {"velocity": [1, 0, -1, 0, 0, 0, 0], "impulse": [1, 1, -1, 0, 0, 0, 0]}
    expected_frames = {"normal_velocity": "contact_normal", "tangent_velocity": "contact_tangent", "normal_impulse": "contact_normal", "tangent_impulse": "contact_tangent"}
    seen: set[str] = set()
    event_certificates = []
    ambiguous_count = 0
    branch_count = 0
    counts = {name: 0 for name in policy["event_types"]}
    for event in normalized_contact["events"]:
        if not isinstance(event, dict) or not isinstance(event.get("event_id"), str) or not event["event_id"] or event["event_id"] in seen or event.get("event_type") not in counts:
            raise HybridContactIdentificationError("contact event identity differs")
        seen.add(event["event_id"])
        event_type = event["event_type"]
        counts[event_type] += 1
        if event.get("dimensions") != expected_dimensions or event.get("frames") != expected_frames:
            raise HybridContactIdentificationError("contact dimension or frame differs")
        pre_normal = _interval(event.get("pre_normal_velocity"), "pre normal velocity")
        post_normal = _interval(event.get("post_normal_velocity"), "post normal velocity")
        normal_impulse = _interval(event.get("normal_impulse"), "normal impulse")
        tangent_impulse = _interval(event.get("tangent_impulse"), "tangent impulse")
        pre_slip = _interval(event.get("pre_tangent_slip"), "pre tangent slip")
        post_slip = _interval(event.get("post_tangent_slip"), "post tangent slip")
        if normal_impulse[0] <= 0.0:
            raise HybridContactIdentificationError("nonpositive normal impulse")
        modes: list[str]
        identified_interval: tuple[float, float]
        parameter: str
        if event_type == "normal_impact":
            if pre_normal[1] >= 0.0 or post_normal[0] < 0.0:
                raise HybridContactIdentificationError("invalid impact direction")
            closing_speed = _absolute(pre_normal)
            identified_interval = _divide_positive(post_normal, closing_speed)
            restitution = _intersect(restitution, identified_interval)
            modes, parameter = ["impact"], "normal_restitution"
        else:
            ratio = _divide_positive(_absolute(tangent_impulse), normal_impulse)
            parameter = "coulomb_friction"
            if event_type == "tangential_slide":
                if pre_slip[0] <= 0.0 <= pre_slip[1] or not ((pre_slip[0] > 0.0 and tangent_impulse[1] < 0.0) or (pre_slip[1] < 0.0 and tangent_impulse[0] > 0.0)):
                    raise HybridContactIdentificationError("slide direction inconsistent")
                friction = _intersect(friction, ratio)
                identified_interval, modes = ratio, ["slide"]
            elif event_type == "tangential_stick":
                if not (post_slip[0] <= 0.0 <= post_slip[1]):
                    raise HybridContactIdentificationError("stick does not contain zero slip")
                identified_interval = ratio[0], friction[1]
                friction = _intersect(friction, identified_interval)
                modes = ["stick"]
            else:
                if not (post_slip[0] <= 0.0 <= post_slip[1]):
                    raise HybridContactIdentificationError("ambiguous event lacks zero slip")
                stick_branch = (ratio[0], friction[1])
                slide_branch = ratio
                identified_interval = min(stick_branch[0], slide_branch[0]), max(stick_branch[1], slide_branch[1])
                friction = _intersect(friction, identified_interval)
                modes = ["stick", "slide"]
                ambiguous_count += 1
        branch_count += len(modes)
        certificate = {"event_id": event["event_id"], "event_type": event_type, "parameter": parameter, "identified_interval": list(identified_interval), "retained_modes": modes}
        certificate["event_receipt"] = hashlib.sha256(canonical(certificate)).hexdigest()
        event_certificates.append(certificate)
    result: dict[str, Any] = {"schema": "worldmodel.round658.hybrid-contact-identification-certificate.v1", "status": "contact_parameter_outer_intervals_identified", "gate_5_evidence_identity": gate5["evidence_identity"], "smooth_parameter_contraction_receipt_id": smooth["feasible_parameter_contraction_receipt_id"], "request_id": request["request_id"], "contact_dataset_id": contact["dataset_id"], "contact_evidence_sha256": content_sha256, "event_count": len(event_certificates), "event_type_counts": counts, "event_certificates": event_certificates, "retained_mode_branch_count": branch_count, "ambiguous_event_count": ambiguous_count, "contact_parameter_outer_intervals": {"coulomb_friction": list(friction), "normal_restitution": list(restitution)}, "hybrid_contact_identification_executed": True, "ambiguous_modes_preserved": ambiguous_count > 0, "point_estimate_emitted": False, "calibrated_law_emitted": False, "repository_fixture_only": provenance["source_kind"] == "repository_fixture", "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["hybrid_contact_identification_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
