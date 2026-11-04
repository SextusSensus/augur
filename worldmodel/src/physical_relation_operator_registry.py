from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE2_RECEIPT = "1f61e7cdfa992a9364ef2d88e59463e221aca49156da352ae286c31729198e8f"
GATE2_EVIDENCE = "f54997a80892aaaa55c106ba03efeb5e69545e8215bb4ddddff8f1ab7f33da30"
POLICY_SHA256 = "16f13add3ca47b3dedb1020db98fa99fdbf14da541b87c6149038cd22ee8e53e"
BENCHMARK_SHA256 = "d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262"


class PhysicalRelationOperatorError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise PhysicalRelationOperatorError("JSON input differs") from error
    if not isinstance(value, dict):
        raise PhysicalRelationOperatorError("JSON root differs")
    return value


def _self_valid(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def _mid(interval: list[float]) -> float:
    return 0.5 * (interval[0] + interval[1])


def _width(interval: list[float]) -> float:
    return 0.5 * (interval[1] - interval[0])


def _difference(a: list[float], b: list[float]) -> list[float]:
    return [a[0] - b[1], a[1] - b[0]]


def _abs_bounds(interval: list[float]) -> tuple[float, float]:
    lower = 0.0 if interval[0] <= 0 <= interval[1] else min(abs(interval[0]), abs(interval[1]))
    return lower, max(abs(interval[0]), abs(interval[1]))


def _distance_bounds(a: list[list[float]], b: list[list[float]], axes: tuple[int, ...]) -> list[float]:
    bounds = [_abs_bounds(_difference(a[index], b[index])) for index in axes]
    return [math.sqrt(sum(item[0] ** 2 for item in bounds)), math.sqrt(sum(item[1] ** 2 for item in bounds))]


def _position(entity: dict[str, Any]) -> list[list[float]]:
    value = entity.get("position")
    if not isinstance(value, list) or len(value) != 3:
        raise PhysicalRelationOperatorError("position differs")
    return value


def _point_segment_distance(point: list[float], start: list[float], end: list[float]) -> float:
    direction = [end[index] - start[index] for index in range(3)]
    denominator = sum(value * value for value in direction)
    if denominator == 0:
        return math.sqrt(sum((point[index] - start[index]) ** 2 for index in range(3)))
    parameter = max(0.0, min(1.0, sum((point[index] - start[index]) * direction[index] for index in range(3)) / denominator))
    closest = [start[index] + parameter * direction[index] for index in range(3)]
    return math.sqrt(sum((point[index] - closest[index]) ** 2 for index in range(3)))


def evaluate_physical_relation_operators(gate2_evidence_path: Path, policy_path: Path, benchmark_path: Path) -> dict[str, Any]:
    gate2 = _load(gate2_evidence_path)
    if not (gate2.get("schema") == "worldmodel.round656.variable-scene-ingestion-evidence.v1" and gate2.get("status") == "pass" and gate2.get("evidence_identity") == GATE2_EVIDENCE and gate2.get("variable_scene_ingestion_receipt_id") == GATE2_RECEIPT and gate2.get("physical_execution_authorized") is False and _self_valid(gate2)):
        raise PhysicalRelationOperatorError("Gate 2 evidence differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256 or hashlib.sha256(benchmark_path.read_bytes()).hexdigest() != BENCHMARK_SHA256:
        raise PhysicalRelationOperatorError("frozen Gate 3 input bytes differ")
    policy, benchmark = _load(policy_path), _load(benchmark_path)
    if policy.get("round_656_gate2_receipt_id") != GATE2_RECEIPT or policy.get("status") != "frozen-before-execution":
        raise PhysicalRelationOperatorError("Gate 3 policy differs")
    descriptor_fields = {"operator_id", "domain_types", "geometry_prerequisites", "uncertainty_rule", "tolerance", "truth_semantics"}
    descriptors = policy.get("operator_descriptors")
    if not isinstance(descriptors, list) or len(descriptors) != 7 or any(set(item) != descriptor_fields for item in descriptors):
        raise PhysicalRelationOperatorError("operator descriptor differs")
    operators = {item["operator_id"]: item for item in descriptors}
    if len(operators) != 7 or any(item["tolerance"]["value"] < 0 for item in descriptors):
        raise PhysicalRelationOperatorError("operator identity or tolerance differs")
    types = {item["type_id"]: item for item in benchmark["type_descriptors"]}
    scenes = {item["scene_id"]: {entity["entity_id"]: entity for entity in item["entities"]} for item in benchmark["scenes"]}
    certificates: list[dict[str, Any]] = []
    by_query: dict[str, dict[str, Any]] = {}

    for query in policy["queries"]:
        operator = operators.get(query.get("operator_id"))
        scene = scenes.get(query.get("scene_id"))
        if operator is None or scene is None:
            raise PhysicalRelationOperatorError("unknown operator or scene")
        subject, object_ = scene.get(query.get("subject_id")), scene.get(query.get("object_id"))
        if subject is None or object_ is None:
            raise PhysicalRelationOperatorError("unknown or cross-scene entity")
        subject_geometry = types[subject["type_id"]]["geometry_model"]
        object_geometry = types[object_["type_id"]]["geometry_model"]
        domain = operator["domain_types"]
        if subject_geometry not in domain or object_geometry not in domain:
            raise PhysicalRelationOperatorError("operator domain mismatch")
        evidence: dict[str, Any]
        truth: str
        operator_id = operator["operator_id"]
        tolerance = operator["tolerance"]["value"]

        if operator_id == "surface_gap":
            axis = query["axis"]
            half_extent = subject["half_extent_m"][axis]
            subject_surface = [_position(subject)[axis][0] - half_extent, _position(subject)[axis][1] - half_extent]
            object_surface = _position(object_)[axis]
            gap = _difference(subject_surface, object_surface)
            truth = "true" if gap[0] <= tolerance and gap[1] >= -tolerance else "false"
            evidence = {"axis": axis, "subject_surface_interval_m": subject_surface, "object_surface_interval_m": object_surface, "gap_interval_m": gap, "tolerance_m": tolerance}
        elif operator_id == "projected_overlap":
            margins = []
            for axis in query["axes"]:
                subject_min = _position(subject)[axis][0] - subject["half_extent_m"][axis]
                subject_max = _position(subject)[axis][1] + subject["half_extent_m"][axis]
                object_min = _position(object_)[axis][0] - object_["half_extent_m"][axis]
                object_max = _position(object_)[axis][1] + object_["half_extent_m"][axis]
                margins.append(min(subject_min - object_min, object_max - subject_max))
            truth = "true" if min(margins) >= -tolerance else "false"
            evidence = {"axes": query["axes"], "containment_margin_lower_bounds_m": margins, "minimum_margin_m": min(margins)}
        elif operator_id == "metric_reach":
            distance = _distance_bounds(_position(subject), _position(object_), (0, 1, 2))
            bound = query["capability_bound_m"]
            truth = "true" if distance[1] <= bound else "false"
            evidence = {"distance_interval_m": distance, "capability_bound_m": bound, "robust_margin_m": bound - distance[1]}
        elif operator_id == "attachment_state":
            truth = "unresolved"
            evidence = {"explicit_attachment_receipt": None, "proximity_used_as_attachment_evidence": False}
        elif operator_id == "counterfactual_dependency":
            contact = by_query.get(query["contact_query_id"])
            overlap = by_query.get(query["overlap_query_id"])
            if contact is None or overlap is None or contact["truth"] != "true" or overlap["truth"] != "true":
                truth = "unresolved"
                evidence = {"support_prerequisites_complete": False}
            else:
                gravity = query["gravity_interval_m_s2"]
                removed_acceleration = [-gravity[1], -gravity[0]]
                truth = "true" if removed_acceleration[1] < -tolerance else "false"
                evidence = {"support_prerequisites_complete": True, "supported_acceleration_interval_m_s2": [0.0, 0.0], "support_removed_acceleration_interval_m_s2": removed_acceleration, "minimum_acceleration_change_m_s2": gravity[0]}
        elif operator_id == "swept_clearance":
            horizon = query["horizon_s"]
            subject_position, object_position = _position(subject), _position(object_)
            subject_velocity, object_velocity = subject["velocity"], object_["velocity"]
            relative_axes = []
            for axis in (0, 1):
                initial = _difference(object_position[axis], subject_position[axis])
                final_object = [object_position[axis][0] + horizon * object_velocity[axis][0], object_position[axis][1] + horizon * object_velocity[axis][1]]
                final_subject = [subject_position[axis][0] + horizon * subject_velocity[axis][0], subject_position[axis][1] + horizon * subject_velocity[axis][1]]
                final = _difference(final_object, final_subject)
                relative_axes.append([min(initial[0], final[0]), max(initial[1], final[1])])
            distance = math.sqrt(sum(_abs_bounds(interval)[0] ** 2 for interval in relative_axes))
            clearance = distance - subject["radius_m"] - object_["radius_m"]
            truth = "true" if clearance > tolerance else "false"
            evidence = {"horizon_s": horizon, "relative_xy_hull_m": relative_axes, "center_distance_lower_bound_m": distance, "combined_radius_m": subject["radius_m"] + object_["radius_m"], "clearance_lower_bound_m": clearance, "required_clearance_m": tolerance}
        elif operator_id == "ray_occlusion":
            occluder = scene.get(query.get("occluder_id"))
            if occluder is None or types[occluder["type_id"]]["geometry_model"] != "sphere":
                raise PhysicalRelationOperatorError("occluder differs")
            start = [_mid(interval) for interval in _position(subject)]
            end = [_mid(interval) for interval in _position(object_)]
            point = [_mid(interval) for interval in _position(occluder)]
            nominal = _point_segment_distance(point, start, end)
            inflation = math.sqrt(sum(_width(interval) ** 2 for interval in _position(subject))) + math.sqrt(sum(_width(interval) ** 2 for interval in _position(object_))) + math.sqrt(sum(_width(interval) ** 2 for interval in _position(occluder)))
            lower = max(0.0, nominal - inflation)
            threshold = occluder["radius_m"] + tolerance
            truth = "false" if lower > threshold else "true" if nominal + inflation <= threshold else "unresolved"
            evidence = {"nominal_point_segment_distance_m": nominal, "uncertainty_inflation_m": inflation, "distance_lower_bound_m": lower, "inflated_occluder_threshold_m": threshold}
        else:
            raise PhysicalRelationOperatorError("unsupported operator")

        certificate = {"query_id": query["query_id"], "operator_id": operator_id, "scene_id": query["scene_id"], "subject_id": query["subject_id"], "object_id": query["object_id"], "subject_geometry_model": subject_geometry, "object_geometry_model": object_geometry, "uncertainty_rule": operator["uncertainty_rule"], "truth_semantics": operator["truth_semantics"], "truth": truth, "evidence": evidence}
        certificate["relation_certificate_id"] = hashlib.sha256(canonical(certificate)).hexdigest()
        certificates.append(certificate)
        by_query[query["query_id"]] = certificate

    counts = {truth: sum(item["truth"] == truth for item in certificates) for truth in ("true", "false", "unresolved")}
    if counts != policy["expected_truth_counts"]:
        raise PhysicalRelationOperatorError(f"truth counts differ: {counts}")
    result: dict[str, Any] = {
        "schema": "worldmodel.round656.physical-relation-operator-registry.v1",
        "status": "relations_certified",
        "round_656_gate2_evidence_identity": gate2["evidence_identity"],
        "round_656_gate2_receipt_id": GATE2_RECEIPT,
        "operator_descriptor_count": len(descriptors),
        "query_count": len(certificates),
        "truth_counts": counts,
        "relation_certificates": certificates,
        "relation_reasoning_executed": True,
        "affordance_compilation_executed": False,
        "proposal_emitted": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["physical_relation_operator_registry_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

