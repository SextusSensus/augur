from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE1_RECEIPT = "c37e29acbf7bdb672b64b9ab4d390ee2abd365d26698f0d8f9f584a718c06ee1"
GATE1_EVIDENCE = "8ecaa26d3e7fc17f593552db702304b7394170dd106d54bc259c351b3171904d"
POLICY_SHA256 = "b3cdf11261039888aa594fe0046d1e4d202cf52c43abd700e47718651db5e7e4"
BENCHMARK_SHA256 = "d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262"


class VariableSceneIngestionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise VariableSceneIngestionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise VariableSceneIngestionError("JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _self_valid_evidence(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _finite_tree(value: Any) -> bool:
    if _finite_number(value):
        return True
    return isinstance(value, list) and bool(value) and all(_finite_tree(item) for item in value)


def _interval(value: Any) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(_finite_number(item) for item in value) and value[0] <= value[1]


def _quantity(value: Any, components: int) -> bool:
    return isinstance(value, list) and len(value) == components and all(_interval(item) for item in value)


def _rotations(values: list[dict[str, Any]], count: int) -> list[list[dict[str, Any]]]:
    variants: list[list[dict[str, Any]]] = []
    for index in range(count):
        base = list(reversed(values)) if index % 2 else list(values)
        shift = (index // 2) % len(base)
        variants.append(base[shift:] + base[:shift])
    return variants


def materialize_declared_scene_set(
    descriptors: list[dict[str, Any]],
    quantities: dict[str, Any],
    scenes: list[dict[str, Any]],
    permutation_trials_per_scene: int,
    maximum_entities: int = 256,
) -> dict[str, Any]:
    """Canonicalize a new scene set using the Gate 2 schema, without fixture IDs."""
    descriptor_fields = {"type_id", "geometry_model", "required_quantities", "physical_properties", "geometry_parameters", "capability_references", "required_frames"}
    supported_geometry = {"aabb", "sphere", "capsule", "plane", "articulated_chain"}
    registry: dict[str, dict[str, Any]] = {}
    for descriptor in descriptors:
        if not isinstance(descriptor, dict) or set(descriptor) != descriptor_fields:
            raise VariableSceneIngestionError("type descriptor fields differ")
        type_id = descriptor.get("type_id")
        if not isinstance(type_id, str) or not type_id or type_id in registry:
            raise VariableSceneIngestionError("type identity differs")
        if descriptor.get("geometry_model") not in supported_geometry:
            raise VariableSceneIngestionError("unsupported geometry")
        if "world" not in descriptor.get("required_frames", []):
            raise VariableSceneIngestionError("required frame differs")
        registry[type_id] = descriptor
    for definition in quantities.values():
        if set(definition) != {"dimension_vector", "component_order"} or len(definition["dimension_vector"]) != 7 or not definition["component_order"]:
            raise VariableSceneIngestionError("quantity definition differs")
    type_registry_identity = hashlib.sha256(canonical({"type_descriptors": sorted(descriptors, key=lambda item: item["type_id"]), "quantity_definitions": quantities})).hexdigest()
    materialized: list[dict[str, Any]] = []
    instantiated_types: set[str] = set()
    scene_ids: set[str] = set()
    for scene in scenes:
        if set(scene) != {"scene_id", "state_sequence", "source_time_ns", "reference_frame", "entities"} or scene.get("reference_frame") != "world" or scene.get("scene_id") in scene_ids:
            raise VariableSceneIngestionError("scene fields, identity, or frame differ")
        scene_ids.add(scene["scene_id"])
        entities = scene.get("entities")
        if not isinstance(entities, list) or not (1 <= len(entities) <= maximum_entities):
            raise VariableSceneIngestionError("entity budget exceeded")
        identities: set[str] = set()
        normalized: list[dict[str, Any]] = []
        for entity in entities:
            if not isinstance(entity, dict) or not isinstance(entity.get("entity_id"), str) or not entity["entity_id"] or entity["entity_id"] in identities:
                raise VariableSceneIngestionError("duplicate entity identity")
            identities.add(entity["entity_id"])
            descriptor = registry.get(entity.get("type_id"))
            if descriptor is None:
                raise VariableSceneIngestionError("undeclared type")
            allowed = {"entity_id", "type_id", *descriptor["required_quantities"], *descriptor["physical_properties"], *descriptor["geometry_parameters"]}
            if set(entity) != allowed:
                raise VariableSceneIngestionError("entity fields differ")
            for quantity_name in descriptor["required_quantities"]:
                definition = quantities.get(quantity_name)
                if definition is None or not _quantity(entity[quantity_name], len(definition["component_order"])):
                    raise VariableSceneIngestionError("invalid quantity interval")
            if any(not _interval(entity[name]) for name in descriptor["physical_properties"]):
                raise VariableSceneIngestionError("invalid physical property interval")
            if any(not _finite_tree(entity[name]) for name in descriptor["geometry_parameters"]):
                raise VariableSceneIngestionError("invalid geometry parameter")
            instantiated_types.add(entity["type_id"])
            normalized.append(dict(entity))
        normalized.sort(key=lambda item: item["entity_id"])
        identity_payload = {"scene_id": scene["scene_id"], "state_sequence": scene["state_sequence"], "source_time_ns": scene["source_time_ns"], "reference_frame": scene["reference_frame"], "type_registry_identity": type_registry_identity, "entities": normalized}
        scene_identity = hashlib.sha256(canonical(identity_payload)).hexdigest()
        permutation_identities = []
        for variant in _rotations(entities, permutation_trials_per_scene):
            payload = dict(identity_payload)
            payload["entities"] = sorted(variant, key=lambda item: item["entity_id"])
            permutation_identities.append(hashlib.sha256(canonical(payload)).hexdigest())
        if set(permutation_identities) != {scene_identity}:
            raise VariableSceneIngestionError("storage permutation changed identity")
        materialized.append({**identity_payload, "entity_count": len(normalized), "scene_state_identity": scene_identity, "permutation_trial_count": len(permutation_identities)})
    return {"type_registry_identity": type_registry_identity, "scenes": materialized, "instantiated_types": sorted(instantiated_types)}


def ingest_variable_scenes(gate1_evidence_path: Path, policy_path: Path, benchmark_path: Path) -> dict[str, Any]:
    gate1 = _load(gate1_evidence_path)
    if not (
        gate1.get("schema") == "worldmodel.round656.variable-scene-reasoning-contract-evidence.v1"
        and gate1.get("round") == 656
        and gate1.get("gate") == 1
        and gate1.get("status") == "pass"
        and gate1.get("evidence_identity") == GATE1_EVIDENCE
        and gate1.get("variable_scene_reasoning_contract_receipt_id") == GATE1_RECEIPT
        and gate1.get("physical_execution_authorized") is False
        and _self_valid_evidence(gate1)
    ):
        raise VariableSceneIngestionError("Gate 1 evidence differs")
    if _sha(policy_path) != POLICY_SHA256 or _sha(benchmark_path) != BENCHMARK_SHA256:
        raise VariableSceneIngestionError("frozen Gate 2 input bytes differ")
    policy, benchmark = _load(policy_path), _load(benchmark_path)
    if policy.get("round_656_gate1_receipt_id") != GATE1_RECEIPT or policy.get("status") != "frozen-before-execution":
        raise VariableSceneIngestionError("Gate 2 policy differs")
    if set(benchmark) != {"schema", "type_descriptors", "quantity_definitions", "scenes"}:
        raise VariableSceneIngestionError("benchmark fields differ")

    descriptors = benchmark.get("type_descriptors")
    if not isinstance(descriptors, list) or len(descriptors) != policy["required_type_descriptor_count"]:
        raise VariableSceneIngestionError("type descriptor count differs")
    descriptor_fields = {"type_id", "geometry_model", "required_quantities", "physical_properties", "geometry_parameters", "capability_references", "required_frames"}
    registry: dict[str, dict[str, Any]] = {}
    for descriptor in descriptors:
        if not isinstance(descriptor, dict) or set(descriptor) != descriptor_fields:
            raise VariableSceneIngestionError("type descriptor fields differ")
        type_id = descriptor["type_id"]
        if not isinstance(type_id, str) or not type_id or type_id in registry:
            raise VariableSceneIngestionError("type identity differs")
        if descriptor["geometry_model"] not in policy["required_geometry_models"]:
            raise VariableSceneIngestionError("unsupported geometry")
        for field in ("required_quantities", "physical_properties", "geometry_parameters", "capability_references", "required_frames"):
            if not isinstance(descriptor[field], list) or len(descriptor[field]) != len(set(descriptor[field])):
                raise VariableSceneIngestionError("descriptor list differs")
        if "world" not in descriptor["required_frames"]:
            raise VariableSceneIngestionError("required frame differs")
        registry[type_id] = descriptor

    quantities = benchmark.get("quantity_definitions")
    if not isinstance(quantities, dict) or not quantities:
        raise VariableSceneIngestionError("quantity definitions differ")
    for name, definition in quantities.items():
        if set(definition) != {"dimension_vector", "component_order"} or len(definition["dimension_vector"]) != 7 or not all(isinstance(item, int) for item in definition["dimension_vector"]) or not isinstance(definition["component_order"], list) or not definition["component_order"]:
            raise VariableSceneIngestionError("quantity definition differs")
    for descriptor in registry.values():
        if not set(descriptor["required_quantities"]) <= set(quantities):
            raise VariableSceneIngestionError("undeclared quantity differs")

    type_registry_identity = hashlib.sha256(canonical({"type_descriptors": sorted(descriptors, key=lambda item: item["type_id"]), "quantity_definitions": quantities})).hexdigest()
    scenes = benchmark.get("scenes")
    if not isinstance(scenes, list) or [item.get("scene_id") for item in scenes] != policy["required_scene_ids"] or [len(item.get("entities", [])) for item in scenes] != policy["required_entity_counts"]:
        raise VariableSceneIngestionError("scene population differs")
    if [item.get("state_sequence") for item in scenes] != sorted(item.get("state_sequence") for item in scenes) or [item.get("source_time_ns") for item in scenes] != sorted(item.get("source_time_ns") for item in scenes):
        raise VariableSceneIngestionError("stale sequence")

    materialized: list[dict[str, Any]] = []
    all_types: set[str] = set()
    for scene in scenes:
        if set(scene) != {"scene_id", "state_sequence", "source_time_ns", "reference_frame", "entities"} or scene["reference_frame"] != "world":
            raise VariableSceneIngestionError("scene fields or frame differ")
        entities = scene["entities"]
        if not (1 <= len(entities) <= 256):
            raise VariableSceneIngestionError("entity budget exceeded")
        identities: set[str] = set()
        normalized: list[dict[str, Any]] = []
        for entity in entities:
            if not isinstance(entity, dict) or not isinstance(entity.get("entity_id"), str) or not entity["entity_id"] or entity["entity_id"] in identities:
                raise VariableSceneIngestionError("duplicate entity identity")
            identities.add(entity["entity_id"])
            descriptor = registry.get(entity.get("type_id"))
            if descriptor is None:
                raise VariableSceneIngestionError("undeclared type")
            allowed = {"entity_id", "type_id", *descriptor["required_quantities"], *descriptor["physical_properties"], *descriptor["geometry_parameters"]}
            if set(entity) != allowed:
                raise VariableSceneIngestionError("entity fields differ")
            for quantity_name in descriptor["required_quantities"]:
                components = len(quantities[quantity_name]["component_order"])
                if not _quantity(entity[quantity_name], components):
                    raise VariableSceneIngestionError("invalid quantity interval")
            for property_name in descriptor["physical_properties"]:
                if not _interval(entity[property_name]):
                    raise VariableSceneIngestionError("invalid physical property interval")
            for geometry_name in descriptor["geometry_parameters"]:
                if not _finite_tree(entity[geometry_name]):
                    raise VariableSceneIngestionError("invalid geometry parameter")
            all_types.add(entity["type_id"])
            normalized.append(dict(entity))
        normalized.sort(key=lambda item: item["entity_id"])
        identity_payload = {"scene_id": scene["scene_id"], "state_sequence": scene["state_sequence"], "source_time_ns": scene["source_time_ns"], "reference_frame": scene["reference_frame"], "type_registry_identity": type_registry_identity, "entities": normalized}
        scene_identity = hashlib.sha256(canonical(identity_payload)).hexdigest()
        permutation_identities = []
        for variant in _rotations(entities, policy["permutation_trials_per_scene"]):
            payload = dict(identity_payload)
            payload["entities"] = sorted(variant, key=lambda item: item["entity_id"])
            permutation_identities.append(hashlib.sha256(canonical(payload)).hexdigest())
        if set(permutation_identities) != {scene_identity}:
            raise VariableSceneIngestionError("storage permutation changed identity")
        materialized.append({**identity_payload, "entity_count": len(normalized), "scene_state_identity": scene_identity, "permutation_trial_count": len(permutation_identities)})

    result: dict[str, Any] = {
        "schema": "worldmodel.round656.variable-scene-ingestion.v1",
        "status": "scenes_materialized",
        "round_656_gate1_evidence_identity": gate1["evidence_identity"],
        "round_656_gate1_receipt_id": GATE1_RECEIPT,
        "type_registry_identity": type_registry_identity,
        "type_descriptor_count": len(registry),
        "quantity_definition_count": len(quantities),
        "geometry_models_exercised": sorted({descriptor["geometry_model"] for descriptor in registry.values()}),
        "scene_count": len(materialized),
        "total_entity_count": sum(item["entity_count"] for item in materialized),
        "distinct_instantiated_type_count": len(all_types),
        "permutation_trial_count": sum(item["permutation_trial_count"] for item in materialized),
        "scenes": materialized,
        "scene_ingestion_executed": True,
        "relation_reasoning_executed": False,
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
    result["variable_scene_ingestion_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
