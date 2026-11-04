from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.physical_relation_operator_registry import _distance_bounds, _mid, _point_segment_distance, _position, _width
from src.variable_scene_ingestion import VariableSceneIngestionError, materialize_declared_scene_set
from src.variable_scene_reasoning_contract import canonical

GATE8_EVIDENCE = "42cfc45905375d7da0f559df90e1156d0653f75195fc49f3b8200994aa96a33e"
GATE8_RECEIPT = "b70702cfe518df871d1850e04b29cdce2438a7d5f2114af4be06676a4e086447"
BASE_SCENE_IDENTITY = "b4ce1c71ddaed3acba92fe3403fc1844d0c5d3751e8906d6cabab7264c28414b"
POLICY_SHA256 = "53334338fdcde85f2ecc3730015d6aacb4112ca916dfc7a2a86c3bed80130abc"
BENCHMARK_SHA256 = "d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262"


class DynamicVariableSceneProviderError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise DynamicVariableSceneProviderError("JSON input differs") from error
    if not isinstance(value, dict):
        raise DynamicVariableSceneProviderError("JSON root differs")
    return value


def _identity(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _self_valid(value: dict[str, Any], key: str) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    return stored == _identity(unsigned)


def compile_dynamic_variable_scene_provider(gate8_evidence_path: Path, gate8_selection_path: Path, base_scenes_path: Path, benchmark_path: Path, policy_path: Path, request_path: Path) -> dict[str, Any]:
    evidence = _load(gate8_evidence_path)
    if not (evidence.get("schema") == "worldmodel.round656.robust-goal-embodiment-selection-evidence.v1" and evidence.get("status") == "pass" and evidence.get("evidence_identity") == GATE8_EVIDENCE and evidence.get("robust_goal_embodiment_selection_receipt_id") == GATE8_RECEIPT and evidence.get("physical_execution_authorized") is False and _self_valid(evidence, "evidence_identity")):
        raise DynamicVariableSceneProviderError("Gate 8 evidence differs")
    selection = _load(gate8_selection_path)
    if not (selection.get("schema") == "worldmodel.round656.robust-goal-embodiment-selection.v1" and selection.get("status") == "all_goals_robustly_selected_across_embodiments" and selection.get("robust_goal_embodiment_selection_receipt_id") == GATE8_RECEIPT and selection.get("physical_execution_authorized") is False and _self_valid(selection, "robust_goal_embodiment_selection_receipt_id")):
        raise DynamicVariableSceneProviderError("Gate 8 selection differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256 or hashlib.sha256(benchmark_path.read_bytes()).hexdigest() != BENCHMARK_SHA256:
        raise DynamicVariableSceneProviderError("frozen provider inputs differ")
    policy, benchmark, base_set, request = (_load(path) for path in (policy_path, benchmark_path, base_scenes_path, request_path))
    base = next((scene for scene in base_set.get("scenes", []) if scene.get("scene_id") == request.get("base_scene_id")), None)
    if base is None or base.get("scene_state_identity") != BASE_SCENE_IDENTITY or request.get("base_scene_state_identity") != BASE_SCENE_IDENTITY:
        raise DynamicVariableSceneProviderError("base scene differs")
    base_payload = {key: base[key] for key in ("scene_id", "state_sequence", "source_time_ns", "reference_frame", "type_registry_identity", "entities")}
    if _identity(base_payload) != BASE_SCENE_IDENTITY or len(base["entities"]) != base["entity_count"]:
        raise DynamicVariableSceneProviderError("base scene integrity differs")
    required_request = {"schema", "request_id", "base_scene_id", "base_scene_state_identity", "state_sequence", "source_time_ns", "goal_id", "operations", "modalities", "network_access", "user_code_files", "callbacks"}
    if set(request) != required_request or request.get("schema") != "worldmodel.round656.dynamic-variable-scene-request.v1" or request.get("state_sequence", 0) < policy["minimum_fresh_sequence"] or request.get("source_time_ns", 0) <= policy["previous_source_time_ns"]:
        raise DynamicVariableSceneProviderError("request freshness or fields differ")
    if request["modalities"] != {"image_input": False, "image_output": False, "video_input": False, "video_output": False} or request["network_access"] is not False or request["user_code_files"] != [] or request["callbacks"] != []:
        raise DynamicVariableSceneProviderError("provider authority differs")
    if any(token in json.dumps(request).lower() for token in ('"pixels"', '"image_data"', '"video_data"')):
        raise DynamicVariableSceneProviderError("raw modality field forbidden")
    operations = request.get("operations")
    if not isinstance(operations, list) or not operations or len(operations) > policy["resource_bounds"]["maximum_operations"]:
        raise DynamicVariableSceneProviderError("operation budget differs")
    entities = {item["entity_id"]: copy.deepcopy(item) for item in base["entities"]}
    targets = [operation.get("entity_id", operation.get("entity", {}).get("entity_id")) for operation in operations]
    if any(not isinstance(target, str) for target in targets) or len(set(targets)) != len(targets):
        raise DynamicVariableSceneProviderError("duplicate operation target")
    deletes = sorted((operation for operation in operations if operation.get("operation") == "delete"), key=lambda item: item["entity_id"])
    updates = sorted((operation for operation in operations if operation.get("operation") == "update"), key=lambda item: item["entity_id"])
    additions = sorted((operation for operation in operations if operation.get("operation") == "add"), key=lambda item: item["entity"]["entity_id"])
    if len(deletes) + len(updates) + len(additions) != len(operations):
        raise DynamicVariableSceneProviderError("unknown operation")
    operation_receipts = []
    for operation in deletes:
        entity_id = operation["entity_id"]
        if set(operation) != {"operation", "entity_id", "reason"} or entity_id not in entities:
            raise DynamicVariableSceneProviderError("delete unknown identity")
        del entities[entity_id]
        row = {"operation": "delete", "entity_id": entity_id, "reason": operation["reason"]}; row["operation_receipt_id"] = _identity(row); operation_receipts.append(row)
    for operation in updates:
        entity_id, changes = operation["entity_id"], operation.get("changes")
        if set(operation) != {"operation", "entity_id", "changes"} or entity_id not in entities or not isinstance(changes, dict) or not changes or "type_id" in changes or not set(changes).issubset(set(entities[entity_id]) - {"entity_id", "type_id"}):
            raise DynamicVariableSceneProviderError("update identity or fields differ")
        entities[entity_id].update(copy.deepcopy(changes))
        row = {"operation": "update", "entity_id": entity_id, "changed_fields": sorted(changes)}; row["operation_receipt_id"] = _identity(row); operation_receipts.append(row)
    for operation in additions:
        entity = operation.get("entity")
        if set(operation) != {"operation", "entity"} or not isinstance(entity, dict) or entity.get("entity_id") in entities:
            raise DynamicVariableSceneProviderError("add existing identity")
        entities[entity["entity_id"]] = copy.deepcopy(entity)
        row = {"operation": "add", "entity_id": entity["entity_id"], "type_id": entity.get("type_id")}; row["operation_receipt_id"] = _identity(row); operation_receipts.append(row)
    fresh_input = {"scene_id": "dynamic-variable-scene-403", "state_sequence": request["state_sequence"], "source_time_ns": request["source_time_ns"], "reference_frame": "world", "entities": [entities[name] for name in sorted(entities)]}
    try:
        materialized = materialize_declared_scene_set(benchmark["type_descriptors"], benchmark["quantity_definitions"], [fresh_input], 16, policy["resource_bounds"]["maximum_entities"])
    except VariableSceneIngestionError as error:
        raise DynamicVariableSceneProviderError("dynamic entity schema differs") from error
    fresh = materialized["scenes"][0]
    current = {item["entity_id"]: item for item in fresh["entities"]}
    relations = []
    arm, parcel = current.get("arm-d"), current.get("parcel-f")
    if arm is not None and parcel is not None:
        distance = _distance_bounds(_position(arm), _position(parcel), (0, 1, 2))
        relation = {"relation_id": "arm-d-reaches-parcel-f", "operator_id": "metric_reach", "truth": "true" if distance[1] <= policy["geometry"]["arm_reach_bound_m"] else "false", "evidence": {"distance_interval_m": distance, "bound_m": policy["geometry"]["arm_reach_bound_m"]}}
        relation["relation_certificate_id"] = _identity(relation); relations.append(relation)
    base_d, door, bollard = current.get("base-d"), current.get("door-d"), current.get("bollard-d")
    if base_d is not None and door is not None and bollard is not None:
        start, end, point = ([_mid(interval) for interval in _position(entity)] for entity in (base_d, door, bollard))
        nominal = _point_segment_distance(point, start, end)
        inflation = sum(math.sqrt(sum(_width(interval) ** 2 for interval in _position(entity))) for entity in (base_d, door, bollard))
        lower, threshold = max(0.0, nominal - inflation), bollard["radius_m"] + policy["geometry"]["ray_occlusion_tolerance_m"]
        relation = {"relation_id": "base-d-door-d-occluded-by-bollard-d", "operator_id": "ray_occlusion", "truth": "false" if lower > threshold else "unresolved", "evidence": {"distance_lower_bound_m": lower, "threshold_m": threshold}}
        relation["relation_certificate_id"] = _identity(relation); relations.append(relation)
    by_id = {item["relation_id"]: item for item in relations}
    lift_available = by_id.get("arm-d-reaches-parcel-f", {}).get("truth") == "true" and parcel is not None and parcel["mass_kg"][1] <= policy["geometry"]["maximum_payload_kg"]
    observe_available = by_id.get("base-d-door-d-occluded-by-bollard-d", {}).get("truth") == "false"
    passage_available = "person-c" in current
    dispositions = {"lift-parcel-f": {"disposition": "available" if lift_available else "unavailable", "reason": None if lift_available else "capability_or_reach_failure"}, "observe-door-d": {"disposition": "available" if observe_available else "unresolved", "reason": None if observe_available else "unknown_geometry"}, "pass-person-c": {"disposition": "available" if passage_available else "unavailable", "reason": None if passage_available else "stale_target_deleted"}}
    goal_effect = policy["supported_goals"].get(request["goal_id"])
    action_effects = {"lift-parcel-f": "create_attachment", "observe-door-d": "door_belief_refined", "pass-person-c": "base_progresses"}
    eligible = sorted(action for action, disposition in dispositions.items() if disposition["disposition"] == "available" and action_effects[action] == goal_effect)
    if goal_effect is None:
        selected, abstention = None, "unsupported_goal"
    elif len(eligible) == 1:
        selected, abstention = eligible[0], None
    elif not eligible:
        selected, abstention = None, "incomplete_reachable_scene"
    else:
        selected, abstention = None, "insufficient_selection_margin"
    previous_pass = next(item for item in selection["goal_results"] if item["goal_id"] == "advance-through-aisle")["selected_affordance_id"]
    result: dict[str, Any] = {"schema": "worldmodel.round656.dynamic-variable-scene-provider-result.v1", "status": "fresh_scene_recomputed_and_selected" if selected else "fresh_scene_recomputed_and_abstained", "request_id": request["request_id"], "round_656_gate8_evidence_identity": evidence["evidence_identity"], "round_656_gate8_receipt_id": selection["robust_goal_embodiment_selection_receipt_id"], "previous_scene_state_identity": BASE_SCENE_IDENTITY, "fresh_scene": fresh, "operation_receipts": sorted(operation_receipts, key=lambda item: (item["operation"], item["entity_id"])), "operation_counts": {name: sum(item["operation"] == name for item in operation_receipts) for name in ("add", "update", "delete")}, "relation_certificates": relations, "affordance_dispositions": dispositions, "goal_id": request["goal_id"], "eligible_candidates": eligible, "selected_affordance_id": selected, "abstention_reason": abstention, "invalidated_stale_affordance_id": previous_pass if not passage_available else None, "stale_selection_reused": False, "dynamic_recompute_executed": True, "proposal_emitted": False, "raw_perception_executed": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "independent_safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["dynamic_variable_scene_provider_receipt_id"] = _identity(result)
    return result
