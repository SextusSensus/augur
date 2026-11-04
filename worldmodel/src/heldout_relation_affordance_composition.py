from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.physical_relation_operator_registry import _abs_bounds, _difference, _distance_bounds, _mid, _point_segment_distance, _position, _width
from src.variable_scene_reasoning_contract import canonical

GATE5_RECEIPT = "5ea5e0af241a5af4454eefe306939c2950c2fdd30f9fb58e4612a034e3b5bd80"
GATE5_EVIDENCE = "8ed11c913794ff698fd5bda820916d7eb956467c746de1f6b1f7ebbe09ee07cd"
POLICY_SHA256 = "4cc32e5e5f3594aaa6ca455f34f7052771dab0d23c9513ac8b96f72856935c10"
BASE_SHA256 = "d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262"


class HeldoutRelationAffordanceCompositionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise HeldoutRelationAffordanceCompositionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise HeldoutRelationAffordanceCompositionError("JSON root differs")
    return value


def _self_valid(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def compose_heldout_relations_and_affordances(gate5_evidence_path: Path, heldout_scenes_path: Path, policy_path: Path, base_benchmark_path: Path) -> dict[str, Any]:
    gate5 = _load(gate5_evidence_path)
    if not (gate5.get("schema") == "worldmodel.round656.heldout-variable-scene-generalization-evidence.v1" and gate5.get("status") == "pass" and gate5.get("evidence_identity") == GATE5_EVIDENCE and gate5.get("heldout_variable_scene_generalization_receipt_id") == GATE5_RECEIPT and gate5.get("physical_execution_authorized") is False and _self_valid(gate5)):
        raise HeldoutRelationAffordanceCompositionError("Gate 5 evidence differs")
    heldout = _load(heldout_scenes_path)
    if heldout.get("heldout_variable_scene_generalization_receipt_id") != GATE5_RECEIPT or heldout.get("scene_set_identity") != gate5.get("scene_set_identity"):
        raise HeldoutRelationAffordanceCompositionError("heldout scene materialization differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256 or hashlib.sha256(base_benchmark_path.read_bytes()).hexdigest() != BASE_SHA256:
        raise HeldoutRelationAffordanceCompositionError("frozen Gate 6 inputs differ")
    policy, base = _load(policy_path), _load(base_benchmark_path)
    if policy.get("round_656_gate5_receipt_id") != GATE5_RECEIPT or policy.get("status") != "frozen-before-execution":
        raise HeldoutRelationAffordanceCompositionError("Gate 6 policy differs")
    scene_record = next((scene for scene in heldout["scenes"] if scene["scene_id"] == policy["scene_id"]), None)
    if scene_record is None:
        raise HeldoutRelationAffordanceCompositionError("heldout scene differs")
    entities = {item["entity_id"]: item for item in scene_record["entities"]}
    types = {item["type_id"]: item for item in base["type_descriptors"]}
    geometry = {entity_id: types[entity["type_id"]]["geometry_model"] for entity_id, entity in entities.items()}
    domains = {
        "surface_gap": ({"aabb"}, {"plane"}), "projected_overlap": ({"aabb"}, {"plane"}),
        "metric_reach": ({"articulated_chain"}, {"aabb"}), "attachment_state": ({"articulated_chain"}, {"aabb"}),
        "counterfactual_dependency": ({"aabb"}, {"plane"}), "swept_clearance": ({"capsule"}, {"capsule"}),
        "ray_occlusion": ({"capsule"}, {"aabb"}),
    }
    relations: list[dict[str, Any]] = []
    by_query: dict[str, dict[str, Any]] = {}
    for query in policy["relation_queries"]:
        operator = query.get("operator_id")
        subject, object_ = entities.get(query.get("subject_id")), entities.get(query.get("object_id"))
        if operator not in domains or subject is None or object_ is None or geometry[subject["entity_id"]] not in domains[operator][0] or geometry[object_["entity_id"]] not in domains[operator][1]:
            raise HeldoutRelationAffordanceCompositionError("operator, entity, or domain differs")
        evidence: dict[str, Any]
        if operator == "surface_gap":
            axis, tolerance = query["axis"], query["tolerance_m"]
            surface = [_position(subject)[axis][0] - subject["half_extent_m"][axis], _position(subject)[axis][1] - subject["half_extent_m"][axis]]
            gap = _difference(surface, _position(object_)[axis])
            truth = "true" if gap[0] <= tolerance and gap[1] >= -tolerance else "false"
            evidence = {"gap_interval_m": gap, "tolerance_m": tolerance}
        elif operator == "projected_overlap":
            margins = []
            for axis in query["axes"]:
                subject_min, subject_max = _position(subject)[axis][0] - subject["half_extent_m"][axis], _position(subject)[axis][1] + subject["half_extent_m"][axis]
                object_min, object_max = _position(object_)[axis][0] - object_["half_extent_m"][axis], _position(object_)[axis][1] + object_["half_extent_m"][axis]
                margins.append(min(subject_min - object_min, object_max - subject_max))
            truth = "true" if min(margins) >= -query["tolerance_m"] else "false"
            evidence = {"containment_margin_lower_bounds_m": margins, "minimum_margin_m": min(margins)}
        elif operator == "metric_reach":
            distance = _distance_bounds(_position(subject), _position(object_), (0, 1, 2))
            truth = "true" if distance[1] <= query["capability_bound_m"] else "false"
            evidence = {"distance_interval_m": distance, "capability_bound_m": query["capability_bound_m"], "robust_margin_m": query["capability_bound_m"] - distance[1]}
        elif operator == "attachment_state":
            truth, evidence = "unresolved", {"explicit_attachment_receipt": None, "proximity_used_as_attachment_evidence": False}
        elif operator == "counterfactual_dependency":
            contact, overlap = by_query.get(query["contact_query_id"]), by_query.get(query["overlap_query_id"])
            if contact is None or overlap is None or contact["truth"] != "true" or overlap["truth"] != "true":
                truth, evidence = "unresolved", {"support_prerequisites_complete": False, "contact_truth": None if contact is None else contact["truth"], "overlap_truth": None if overlap is None else overlap["truth"]}
            else:
                gravity = query["gravity_interval_m_s2"]
                truth, evidence = "true", {"support_prerequisites_complete": True, "support_removed_acceleration_interval_m_s2": [-gravity[1], -gravity[0]]}
        elif operator == "swept_clearance":
            horizon, relative_axes = query["horizon_s"], []
            for axis in (0, 1):
                initial = _difference(_position(object_)[axis], _position(subject)[axis])
                object_final = [_position(object_)[axis][0] + horizon * object_["velocity"][axis][0], _position(object_)[axis][1] + horizon * object_["velocity"][axis][1]]
                subject_final = [_position(subject)[axis][0] + horizon * subject["velocity"][axis][0], _position(subject)[axis][1] + horizon * subject["velocity"][axis][1]]
                final = _difference(object_final, subject_final)
                relative_axes.append([min(initial[0], final[0]), max(initial[1], final[1])])
            center_lower = math.sqrt(sum(_abs_bounds(interval)[0] ** 2 for interval in relative_axes))
            clearance = center_lower - subject["radius_m"] - object_["radius_m"]
            truth = "true" if clearance > query["required_clearance_m"] else "false"
            evidence = {"relative_xy_hull_m": relative_axes, "center_distance_lower_bound_m": center_lower, "clearance_lower_bound_m": clearance, "required_clearance_m": query["required_clearance_m"]}
        else:
            occluder = entities.get(query.get("occluder_id"))
            if occluder is None or geometry[occluder["entity_id"]] != "sphere":
                raise HeldoutRelationAffordanceCompositionError("occluder differs")
            start, end, point = ([_mid(interval) for interval in _position(entity)] for entity in (subject, object_, occluder))
            nominal = _point_segment_distance(point, start, end)
            inflation = sum(math.sqrt(sum(_width(interval) ** 2 for interval in _position(entity))) for entity in (subject, object_, occluder))
            lower, threshold = max(0.0, nominal - inflation), occluder["radius_m"] + query["tolerance_m"]
            truth = "false" if lower > threshold else "true" if nominal + inflation <= threshold else "unresolved"
            evidence = {"nominal_point_segment_distance_m": nominal, "uncertainty_inflation_m": inflation, "distance_lower_bound_m": lower, "inflated_occluder_threshold_m": threshold}
        certificate = {"query_id": query["query_id"], "operator_id": operator, "subject_id": subject["entity_id"], "object_id": object_["entity_id"], "truth": truth, "evidence": evidence}
        certificate["relation_certificate_id"] = hashlib.sha256(canonical(certificate)).hexdigest()
        relations.append(certificate)
        by_query[query["query_id"]] = certificate
    relation_counts = {name: sum(item["truth"] == name for item in relations) for name in ("true", "false", "unresolved")}
    if relation_counts != policy["expected_relation_truth_counts"]:
        raise HeldoutRelationAffordanceCompositionError(f"relation truth counts differ: {relation_counts}")

    capabilities = policy["capability_registry"]
    affordances: list[dict[str, Any]] = []
    for descriptor in policy["affordance_descriptors"]:
        if descriptor["actor_id"] not in entities or descriptor["target_id"] not in entities or not descriptor["predicates"] or len(descriptor["predicates"]) > policy["resource_bounds"]["maximum_predicates_per_affordance"]:
            raise HeldoutRelationAffordanceCompositionError("affordance entity or resource differs")
        predicate_certificates = []
        for predicate in descriptor["predicates"]:
            kind = predicate.get("predicate")
            if kind == "relation_truth":
                relation = by_query.get(predicate.get("query_id"))
                if relation is None:
                    status, evidence = "unresolved", {"reason": "missing_relation_certificate"}
                elif relation["truth"] == "unresolved":
                    status, evidence = "unresolved", {"reason": "relation_truth_unresolved", "relation_certificate_id": relation["relation_certificate_id"]}
                else:
                    status, evidence = ("true" if relation["truth"] == predicate["required_truth"] else "false"), {"actual_truth": relation["truth"], "required_truth": predicate["required_truth"], "relation_certificate_id": relation["relation_certificate_id"]}
            elif kind == "capability_present":
                if predicate.get("actor_id") not in entities:
                    raise HeldoutRelationAffordanceCompositionError("unknown capability actor")
                present = predicate.get("capability_id") in capabilities.get(predicate["actor_id"], [])
                status, evidence = ("true" if present else "false"), {"present": present, "capability_id": predicate.get("capability_id")}
            elif kind == "property_upper_lte":
                entity = entities.get(predicate.get("entity_id"))
                value = None if entity is None else entity.get(predicate.get("property"))
                if not isinstance(value, list) or len(value) != 2:
                    status, evidence = "unresolved", {"reason": "missing_property"}
                else:
                    status, evidence = ("true" if value[1] <= predicate["limit"] else "false"), {"upper": value[1], "limit": predicate["limit"], "dimension": predicate["dimension"], "margin": predicate["limit"] - value[1]}
            else:
                raise HeldoutRelationAffordanceCompositionError("unknown predicate")
            item = {"predicate": kind, "status": status, "evidence": evidence}
            item["predicate_certificate_id"] = hashlib.sha256(canonical(item)).hexdigest()
            predicate_certificates.append(item)
        statuses = {item["status"] for item in predicate_certificates}
        disposition = "unresolved" if "unresolved" in statuses else "unavailable" if "false" in statuses else "available"
        effect = descriptor["effect_schema"]
        if set(effect) != {"effect_type", "target_id", "state_changes", "relation_changes"} or effect["target_id"] != descriptor["target_id"] or not effect["state_changes"] or not effect["relation_changes"]:
            raise HeldoutRelationAffordanceCompositionError("effect schema differs")
        certificate = {"affordance_id": descriptor["affordance_id"], "actor_id": descriptor["actor_id"], "target_id": descriptor["target_id"], "predicate_certificates": predicate_certificates, "effect_schema": effect, "disposition": disposition, "effect_executed": False}
        certificate["affordance_certificate_id"] = hashlib.sha256(canonical(certificate)).hexdigest()
        affordances.append(certificate)
    affordance_counts = {name: sum(item["disposition"] == name for item in affordances) for name in ("available", "unavailable", "unresolved")}
    if affordance_counts != policy["expected_affordance_disposition_counts"]:
        raise HeldoutRelationAffordanceCompositionError(f"affordance counts differ: {affordance_counts}")
    result: dict[str, Any] = {
        "schema": "worldmodel.round656.heldout-relation-affordance-composition.v1", "status": "heldout_composition_certified",
        "round_656_gate5_evidence_identity": gate5["evidence_identity"], "round_656_gate5_receipt_id": GATE5_RECEIPT,
        "scene_id": scene_record["scene_id"], "scene_state_identity": scene_record["scene_state_identity"],
        "relation_certificate_count": len(relations), "relation_truth_counts": relation_counts, "relation_certificates": relations,
        "affordance_certificate_count": len(affordances), "affordance_disposition_counts": affordance_counts, "affordance_certificates": affordances,
        "heldout_relation_composition_executed": True, "heldout_affordance_composition_executed": True,
        "causal_effect_execution_performed": False, "action_selection_executed": False, "proposal_emitted": False,
        "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False,
        "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    result["heldout_relation_affordance_composition_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

