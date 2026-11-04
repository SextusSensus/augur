from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROUND655_SEAL = "c1e894393575810bcfccded76fdfe1b7eb4271fdc678ebd25ff44b8a6f04d087"
CONTRACT_SHA256 = "f0a19fd20b69098e1a399bc65de02b5d5f3cb509ca463a14a3c1e050cd2302ad"


class VariableSceneReasoningContractError(ValueError):
    pass


def canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise VariableSceneReasoningContractError("JSON input differs") from error
    if not isinstance(value, dict):
        raise VariableSceneReasoningContractError("JSON root differs")
    return value


def _verify_round655_seal(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    identity = unsigned.pop("evidence_identity", None)
    calculated = hashlib.sha256(canonical(unsigned)).hexdigest()
    if (
        value.get("schema") != "worldmodel.round655.packaging-regression-seal-evidence.v1"
        or value.get("round") != 655
        or value.get("gate") != 10
        or value.get("status") != "pass"
        or value.get("seal_gate_closed") is not True
        or identity != ROUND655_SEAL
        or calculated != ROUND655_SEAL
        or value.get("physical_execution_authorized") is not False
    ):
        raise VariableSceneReasoningContractError("Round 655 seal differs")
    return value


def _validate_contract(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != CONTRACT_SHA256:
        raise VariableSceneReasoningContractError("frozen contract bytes differ")
    value = _load(path)
    cardinality = value.get("cardinality_bounds", {})
    if cardinality != {
        "minimum_entities": 1,
        "maximum_entities": 256,
        "maximum_relation_queries": 4096,
        "maximum_action_candidates": 1024,
    }:
        raise VariableSceneReasoningContractError("cardinality bounds differ")
    if len(value.get("entity_type_descriptor_fields", [])) != 6:
        raise VariableSceneReasoningContractError("entity descriptor differs")
    if len(value.get("supported_geometry_models", [])) != 5:
        raise VariableSceneReasoningContractError("geometry registry differs")
    if not all(value.get("quantity_invariants", {}).values()):
        raise VariableSceneReasoningContractError("quantity invariants differ")
    if len(value.get("relation_operator_descriptor_fields", [])) != 6:
        raise VariableSceneReasoningContractError("relation descriptor differs")
    if len(value.get("supported_relation_operator_kernels", [])) != 7:
        raise VariableSceneReasoningContractError("relation kernel registry differs")
    if len(value.get("affordance_descriptor_fields", [])) != 8:
        raise VariableSceneReasoningContractError("affordance descriptor differs")
    if not all(value.get("composition_invariants", {}).values()):
        raise VariableSceneReasoningContractError("composition invariants differ")
    if len(value.get("mandatory_abstention", [])) != 10:
        raise VariableSceneReasoningContractError("abstention registry differs")
    if not all(value.get("claim_policy", {}).values()):
        raise VariableSceneReasoningContractError("claim boundary differs")
    if any(value.get("modalities", {}).values()):
        raise VariableSceneReasoningContractError("modality boundary differs")
    authority = value.get("authority", {})
    if authority.get("proposal_only") is not True or any(
        authority.get(key) is not False
        for key in (
            "dispatch_authorized",
            "safety_approval_received",
            "deployment_approved",
            "physical_execution_authorized",
        )
    ):
        raise VariableSceneReasoningContractError("authority boundary differs")
    return value


def compile_variable_scene_reasoning_contract(
    round655_seal_path: Path,
    contract_path: Path,
) -> dict[str, Any]:
    predecessor = _verify_round655_seal(round655_seal_path)
    contract = _validate_contract(contract_path)
    result: dict[str, Any] = {
        "schema": "worldmodel.round656.variable-scene-reasoning-contract-certificate.v1",
        "status": "obligations_materialized",
        "round_655_seal_evidence_identity": predecessor["evidence_identity"],
        "contract_id": contract["contract_id"],
        "cardinality_bounds": contract["cardinality_bounds"],
        "entity_descriptor_field_count": len(contract["entity_type_descriptor_fields"]),
        "geometry_model_count": len(contract["supported_geometry_models"]),
        "quantity_invariant_count": len(contract["quantity_invariants"]),
        "relation_descriptor_field_count": len(contract["relation_operator_descriptor_fields"]),
        "relation_operator_kernel_count": len(contract["supported_relation_operator_kernels"]),
        "affordance_descriptor_field_count": len(contract["affordance_descriptor_fields"]),
        "composition_invariant_count": len(contract["composition_invariants"]),
        "mandatory_abstention_count": len(contract["mandatory_abstention"]),
        "entity_type_descriptor_fields": contract["entity_type_descriptor_fields"],
        "supported_geometry_models": contract["supported_geometry_models"],
        "quantity_invariants": contract["quantity_invariants"],
        "relation_operator_descriptor_fields": contract["relation_operator_descriptor_fields"],
        "supported_relation_operator_kernels": contract["supported_relation_operator_kernels"],
        "affordance_descriptor_fields": contract["affordance_descriptor_fields"],
        "composition_invariants": contract["composition_invariants"],
        "mandatory_abstention": contract["mandatory_abstention"],
        "claim_policy": contract["claim_policy"],
        "contract_materialization_executed": True,
        "scene_ingestion_executed": False,
        "relation_reasoning_executed": False,
        "affordance_compilation_executed": False,
        "reachable_scene_construction_executed": False,
        "action_selection_executed": False,
        "proposal_emitted": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["variable_scene_reasoning_contract_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

