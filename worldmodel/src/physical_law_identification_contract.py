from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

ROUND657_SEAL = "6086f8d6535516014fcb424f8b8db503ed220718ff6c349c087737a44bf2b8e0"
CONTRACT_SHA256 = "54dc1fbbf0f1b1627e99a54894db1410835baeca5339139ab311d873f186f44f"


class PhysicalLawIdentificationContractError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise PhysicalLawIdentificationContractError("JSON input differs") from error
    if not isinstance(value, dict):
        raise PhysicalLawIdentificationContractError("JSON root differs")
    return value


def _verify_round657_seal(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round657.packaging-regression-seal-evidence.v1"
        or value.get("round") != 657
        or value.get("gate") != 10
        or value.get("status") != "pass"
        or value.get("seal_gate_closed") is not True
        or stored != ROUND657_SEAL
        or hashlib.sha256(canonical(unsigned)).hexdigest() != ROUND657_SEAL
        or value.get("physical_execution_authorized") is not False
    ):
        raise PhysicalLawIdentificationContractError("Round 657 seal differs")
    return value


def _validate_contract(path: Path) -> dict[str, Any]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != CONTRACT_SHA256:
        raise PhysicalLawIdentificationContractError("frozen contract bytes differ")
    value = _load(path)
    expected_counts = {
        "parameter_families": 5,
        "observation_fields": 9,
        "identification_stages": 10,
        "mandatory_abstention": 12,
    }
    if any(len(value.get(name, [])) != count for name, count in expected_counts.items()):
        raise PhysicalLawIdentificationContractError("contract registry differs")
    expected_maps = {
        "identifiability_obligations": 8,
        "evidence_invariants": 6,
        "solver_requirements": 6,
        "claim_policy": 5,
    }
    if any(len(value.get(name, {})) != count or not all(value[name].values()) for name, count in expected_maps.items()):
        raise PhysicalLawIdentificationContractError("mandatory obligations differ")
    if value.get("resource_bounds") != {
        "maximum_trajectories": 4096,
        "maximum_transitions": 1000000,
        "maximum_parameters": 1024,
        "maximum_solver_iterations": 10000,
        "maximum_branch_cells": 65536,
        "maximum_heldout_horizon": 1024,
    }:
        raise PhysicalLawIdentificationContractError("resource bounds differ")
    if any(value.get("modalities", {}).values()):
        raise PhysicalLawIdentificationContractError("modality boundary differs")
    authority = value.get("authority", {})
    if authority.get("proposal_only") is not True or any(
        authority.get(name) is not False
        for name in ("dispatch_authorized", "safety_approval_received", "deployment_approved", "physical_execution_authorized")
    ):
        raise PhysicalLawIdentificationContractError("authority boundary differs")
    return value


def compile_physical_law_identification_contract(round657_seal_path: Path, contract_path: Path) -> dict[str, Any]:
    predecessor = _verify_round657_seal(round657_seal_path)
    contract = _validate_contract(contract_path)
    result: dict[str, Any] = {
        "schema": "worldmodel.round658.physical-law-identification-contract-certificate.v1",
        "status": "obligations_materialized",
        "round_657_seal_evidence_identity": predecessor["evidence_identity"],
        "contract_id": contract["contract_id"],
        "parameter_families": contract["parameter_families"],
        "parameter_family_count": len(contract["parameter_families"]),
        "observation_fields": contract["observation_fields"],
        "observation_field_count": len(contract["observation_fields"]),
        "identification_stages": contract["identification_stages"],
        "identification_stage_count": len(contract["identification_stages"]),
        "identifiability_obligations": contract["identifiability_obligations"],
        "identifiability_obligation_count": len(contract["identifiability_obligations"]),
        "evidence_invariants": contract["evidence_invariants"],
        "evidence_invariant_count": len(contract["evidence_invariants"]),
        "solver_requirements": contract["solver_requirements"],
        "solver_requirement_count": len(contract["solver_requirements"]),
        "resource_bounds": contract["resource_bounds"],
        "mandatory_abstention": contract["mandatory_abstention"],
        "mandatory_abstention_count": len(contract["mandatory_abstention"]),
        "claim_policy": contract["claim_policy"],
        "contract_materialization_executed": True,
        "trajectory_ingestion_executed": False,
        "residual_construction_executed": False,
        "identifiability_analysis_executed": False,
        "parameter_contraction_executed": False,
        "heldout_validation_executed": False,
        "calibrated_law_emitted": False,
        "proposal_emitted": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["physical_law_identification_contract_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
