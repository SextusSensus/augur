from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

ROUND656_SEAL = "c8251d66f2519871db4d33d5c092430d171516cfaa0c1597b3680b18f95c4fa1"
CONTRACT_SHA256 = "d0b7fdcefe83be224c26c39071a1180cd6e9d27ffa1c77e5c83a834a21fe0fec"


class PhysicalLawCompilerContractError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise PhysicalLawCompilerContractError("JSON input differs") from error
    if not isinstance(value, dict):
        raise PhysicalLawCompilerContractError("JSON root differs")
    return value


def _verify_round656_seal(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != "worldmodel.round656.packaging-regression-seal-evidence.v1" or value.get("round") != 656 or value.get("gate") != 10 or value.get("status") != "pass" or value.get("seal_gate_closed") is not True or stored != ROUND656_SEAL or hashlib.sha256(canonical(unsigned)).hexdigest() != ROUND656_SEAL or value.get("physical_execution_authorized") is not False:
        raise PhysicalLawCompilerContractError("Round 656 seal differs")
    return value


def _validate_contract(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != CONTRACT_SHA256:
        raise PhysicalLawCompilerContractError("frozen contract bytes differ")
    value = _load(path)
    expected_counts = {"si_base_dimensions": 7, "quantity_descriptor_fields": 6, "law_descriptor_fields": 8, "law_families": 7, "expression_node_kinds": 8, "supported_operators": 16, "compiler_stages": 10, "mandatory_abstention": 12}
    if any(len(value.get(name, [])) != count for name, count in expected_counts.items()):
        raise PhysicalLawCompilerContractError("contract registry differs")
    if not all(value.get("dimension_invariants", {}).values()) or len(value.get("dimension_invariants", {})) != 8:
        raise PhysicalLawCompilerContractError("dimension invariants differ")
    if not all(value.get("frame_invariants", {}).values()) or len(value.get("frame_invariants", {})) != 5:
        raise PhysicalLawCompilerContractError("frame invariants differ")
    if not all(value.get("differentiation_obligations", {}).values()) or len(value.get("differentiation_obligations", {})) != 5:
        raise PhysicalLawCompilerContractError("differentiation obligations differ")
    if value.get("resource_bounds") != {"maximum_laws": 256, "maximum_nodes_per_law": 4096, "maximum_quantities": 1024, "maximum_parameters": 1024, "maximum_piecewise_branches": 256, "maximum_derivative_order": 2}:
        raise PhysicalLawCompilerContractError("resource bounds differ")
    if not all(value.get("claim_policy", {}).values()) or len(value.get("claim_policy", {})) != 5:
        raise PhysicalLawCompilerContractError("claim boundary differs")
    if any(value.get("modalities", {}).values()):
        raise PhysicalLawCompilerContractError("modality boundary differs")
    authority = value.get("authority", {})
    if authority.get("proposal_only") is not True or any(authority.get(name) is not False for name in ("dispatch_authorized", "safety_approval_received", "deployment_approved", "physical_execution_authorized")):
        raise PhysicalLawCompilerContractError("authority boundary differs")
    return value


def compile_physical_law_compiler_contract(round656_seal_path: Path, contract_path: Path) -> dict[str, Any]:
    predecessor = _verify_round656_seal(round656_seal_path)
    contract = _validate_contract(contract_path)
    result: dict[str, Any] = {"schema": "worldmodel.round657.physical-law-compiler-contract-certificate.v1", "status": "obligations_materialized", "round_656_seal_evidence_identity": predecessor["evidence_identity"], "contract_id": contract["contract_id"], "si_base_dimension_count": len(contract["si_base_dimensions"]), "quantity_descriptor_field_count": len(contract["quantity_descriptor_fields"]), "law_descriptor_field_count": len(contract["law_descriptor_fields"]), "law_family_count": len(contract["law_families"]), "expression_node_kind_count": len(contract["expression_node_kinds"]), "supported_operator_count": len(contract["supported_operators"]), "compiler_stage_count": len(contract["compiler_stages"]), "dimension_invariant_count": len(contract["dimension_invariants"]), "frame_invariant_count": len(contract["frame_invariants"]), "differentiation_obligation_count": len(contract["differentiation_obligations"]), "resource_bounds": contract["resource_bounds"], "mandatory_abstention_count": len(contract["mandatory_abstention"]), "si_base_dimensions": contract["si_base_dimensions"], "quantity_descriptor_fields": contract["quantity_descriptor_fields"], "law_descriptor_fields": contract["law_descriptor_fields"], "law_families": contract["law_families"], "expression_node_kinds": contract["expression_node_kinds"], "supported_operators": contract["supported_operators"], "compiler_stages": contract["compiler_stages"], "dimension_invariants": contract["dimension_invariants"], "frame_invariants": contract["frame_invariants"], "differentiation_obligations": contract["differentiation_obligations"], "mandatory_abstention": contract["mandatory_abstention"], "claim_policy": contract["claim_policy"], "contract_materialization_executed": True, "dimension_inference_executed": False, "expression_evaluation_executed": False, "symbolic_differentiation_executed": False, "certified_operator_emitted": False, "proposal_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["physical_law_compiler_contract_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
