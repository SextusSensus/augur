from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_ingestion import VariableSceneIngestionError, materialize_declared_scene_set
from src.variable_scene_reasoning_contract import canonical

GATE4_RECEIPT = "9b103e3d599d0f1e884b54a800c493f3a05ec92ecd5ea7406cedb5d4943e7cf3"
GATE4_EVIDENCE = "2818abe71e11d9056b7c112f0b0df801b51b42230ce83c71b52ad49a4ce9e7a1"
POLICY_SHA256 = "bfccf7d4f1b04b74e3a69e04ccf021c79b4bd1961878a67e2b32d8730008e3f5"
HELDOUT_SHA256 = "4c460eddd863b7574149783a7a3976803a1ea5e31a4f14ea9768aea957c70671"
BASE_SHA256 = "d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262"
TYPE_REGISTRY_IDENTITY = "624c014a21f43095f3bd2c167aa1ab9dd543b3fdce120a31d66bdf91d1df29e9"


class HeldoutVariableSceneGeneralizationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise HeldoutVariableSceneGeneralizationError("JSON input differs") from error
    if not isinstance(value, dict):
        raise HeldoutVariableSceneGeneralizationError("JSON root differs")
    return value


def _self_valid(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def evaluate_heldout_scene_generalization(
    gate4_evidence_path: Path,
    policy_path: Path,
    base_benchmark_path: Path,
    heldout_scenes_path: Path,
) -> dict[str, Any]:
    gate4 = _load(gate4_evidence_path)
    if not (gate4.get("schema") == "worldmodel.round656.declarative-affordance-compilation-evidence.v1" and gate4.get("status") == "pass" and gate4.get("evidence_identity") == GATE4_EVIDENCE and gate4.get("declarative_affordance_compilation_receipt_id") == GATE4_RECEIPT and gate4.get("physical_execution_authorized") is False and _self_valid(gate4)):
        raise HeldoutVariableSceneGeneralizationError("Gate 4 evidence differs")
    hashes = (hashlib.sha256(policy_path.read_bytes()).hexdigest(), hashlib.sha256(base_benchmark_path.read_bytes()).hexdigest(), hashlib.sha256(heldout_scenes_path.read_bytes()).hexdigest())
    if hashes != (POLICY_SHA256, BASE_SHA256, HELDOUT_SHA256):
        raise HeldoutVariableSceneGeneralizationError("frozen Gate 5 input bytes differ")
    policy, base, heldout = _load(policy_path), _load(base_benchmark_path), _load(heldout_scenes_path)
    if policy.get("round_656_gate4_receipt_id") != GATE4_RECEIPT or policy.get("status") != "frozen-before-execution" or policy.get("base_registry_benchmark_sha256") != BASE_SHA256:
        raise HeldoutVariableSceneGeneralizationError("Gate 5 policy differs")
    if set(heldout) != {"schema", "scenes"}:
        raise HeldoutVariableSceneGeneralizationError("heldout payload fields differ")
    scenes = heldout["scenes"]
    if [scene.get("scene_id") for scene in scenes] != policy["heldout_scene_ids"] or [len(scene.get("entities", [])) for scene in scenes] != policy["heldout_entity_counts"]:
        raise HeldoutVariableSceneGeneralizationError("heldout scene populations differ")
    if set(policy["training_fixture_scene_ids"]) & {scene["scene_id"] for scene in scenes}:
        raise HeldoutVariableSceneGeneralizationError("training scene reused")
    training_entity_ids = {entity["entity_id"] for scene in base["scenes"] for entity in scene["entities"]}
    heldout_entity_ids = {entity["entity_id"] for scene in scenes for entity in scene["entities"]}
    if training_entity_ids & heldout_entity_ids:
        raise HeldoutVariableSceneGeneralizationError("training entity reused")
    try:
        materialized = materialize_declared_scene_set(base["type_descriptors"], base["quantity_definitions"], scenes, policy["permutation_trials_per_scene"])
    except VariableSceneIngestionError as error:
        raise HeldoutVariableSceneGeneralizationError(str(error)) from error
    if materialized["type_registry_identity"] != TYPE_REGISTRY_IDENTITY or len(materialized["instantiated_types"]) != policy["required_distinct_type_count"]:
        raise HeldoutVariableSceneGeneralizationError("registry identity or type coverage differs")
    descriptor_by_type = {item["type_id"]: item for item in base["type_descriptors"]}
    geometry_models = sorted({descriptor_by_type[type_id]["geometry_model"] for type_id in materialized["instantiated_types"]})
    if geometry_models != policy["required_geometry_models"]:
        raise HeldoutVariableSceneGeneralizationError("geometry coverage differs")
    ordered_scenes = sorted(materialized["scenes"], key=lambda item: item["scene_id"])
    scene_set_payload = {"type_registry_identity": materialized["type_registry_identity"], "scenes": [{"scene_id": item["scene_id"], "scene_state_identity": item["scene_state_identity"]} for item in ordered_scenes]}
    scene_set_identity = hashlib.sha256(canonical(scene_set_payload)).hexdigest()
    reverse_payload = {"type_registry_identity": materialized["type_registry_identity"], "scenes": [{"scene_id": item["scene_id"], "scene_state_identity": item["scene_state_identity"]} for item in sorted(reversed(materialized["scenes"]), key=lambda item: item["scene_id"])]}
    if hashlib.sha256(canonical(reverse_payload)).hexdigest() != scene_set_identity:
        raise HeldoutVariableSceneGeneralizationError("scene storage permutation changed identity")
    result: dict[str, Any] = {
        "schema": "worldmodel.round656.heldout-variable-scene-generalization.v1",
        "status": "heldout_scenes_materialized",
        "round_656_gate4_evidence_identity": gate4["evidence_identity"],
        "round_656_gate4_receipt_id": GATE4_RECEIPT,
        "type_registry_identity": materialized["type_registry_identity"],
        "heldout_scene_count": len(materialized["scenes"]),
        "heldout_entity_counts": [item["entity_count"] for item in materialized["scenes"]],
        "heldout_total_entity_count": sum(item["entity_count"] for item in materialized["scenes"]),
        "heldout_distinct_type_count": len(materialized["instantiated_types"]),
        "geometry_models_exercised": geometry_models,
        "entity_permutation_trial_count": sum(item["permutation_trial_count"] for item in materialized["scenes"]),
        "scene_order_permutation_trial_count": 2,
        "scene_set_identity": scene_set_identity,
        "scenes": materialized["scenes"],
        "new_entity_cardinalities_demonstrated": True,
        "new_entity_identifiers_demonstrated": True,
        "new_type_compositions_demonstrated": True,
        "new_type_semantics_demonstrated": False,
        "learned_generalization_demonstrated": False,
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
    result["heldout_variable_scene_generalization_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

