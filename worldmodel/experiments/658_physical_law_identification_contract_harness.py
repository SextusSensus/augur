from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.physical_law_identification_contract import (
    PhysicalLawIdentificationContractError,
    compile_physical_law_identification_contract,
)
from src.variable_scene_reasoning_contract import canonical

SEAL = ROOT / "data/round-657-packaging-regression-seal-evidence.json"
CONTRACT = ROOT / "specs/round658_gate1_physical_law_identification_contract.json"


def build(contract: Path = CONTRACT, seal: Path = SEAL) -> dict:
    return compile_physical_law_identification_contract(seal, contract)


def main() -> int:
    inputs = (SEAL, CONTRACT)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("round657_compiler_seal_is_self_verified", result["round_657_seal_evidence_identity"] == "6086f8d6535516014fcb424f8b8db503ed220718ff6c349c087737a44bf2b8e0")
    check("five_parameter_families_cover_smooth_and_contact_physics", result["parameter_family_count"] == 5 and set(result["parameter_families"]) == {"inertial", "viscous_damping", "elastic_stiffness", "coulomb_friction", "normal_restitution"})
    check("nine_observation_fields_bind_time_state_action_units_frames_and_provenance", result["observation_field_count"] == 9 and {"state_before", "action_interval", "state_after", "quantity_dimensions", "coordinate_frames", "provenance"} <= set(result["observation_fields"]))
    check("ten_stages_end_in_heldout_validated_calibrated_law_emission", result["identification_stage_count"] == 10 and result["identification_stages"][0] == "schema_validation" and result["identification_stages"][-1] == "calibrated_law_emission")
    check("eight_identifiability_obligations_preserve_unresolved_parameters", result["identifiability_obligation_count"] == 8 and all(result["identifiability_obligations"].values()) and result["identifiability_obligations"]["unobservable_parameters_remain_unresolved"])
    check("six_evidence_invariants_bind_causal_content_and_split_roles", result["evidence_invariant_count"] == 6 and all(result["evidence_invariants"].values()) and result["evidence_invariants"]["actions_are_interventions_not_labels"])
    check("six_solver_requirements_demand_outer_approximation_and_witnesses", result["solver_requirement_count"] == 6 and all(result["solver_requirements"].values()) and result["solver_requirements"]["interval_outer_approximation"])
    check("trajectory_transition_parameter_iteration_branch_and_horizon_resources_are_bounded", result["resource_bounds"] == {"maximum_trajectories": 4096, "maximum_transitions": 1000000, "maximum_parameters": 1024, "maximum_solver_iterations": 10000, "maximum_branch_cells": 65536, "maximum_heldout_horizon": 1024})
    check("twelve_semantic_identifiability_feasibility_and_freshness_refusals_are_explicit", result["mandatory_abstention_count"] == 12 and {"insufficient_excitation", "nonidentifiable_parameter", "empty_feasible_set", "heldout_leakage", "stale_evidence_revision"} <= set(result["mandatory_abstention"]))
    check("identified_sets_are_not_claimed_as_exact_truth_or_external_calibration", result["claim_policy"]["identified_interval_is_not_exact_truth"] and result["claim_policy"]["fixture_recovery_is_not_external_calibration"])
    check("identification_is_not_policy_training_or_dispatch_authority", result["claim_policy"]["parameter_identification_is_not_policy_training"] and result["claim_policy"]["calibrated_law_is_not_dispatch_authority"])
    check("contract_materialization_executes_without_ingestion_solving_or_emission", result["contract_materialization_executed"] and not any(result[name] for name in ("trajectory_ingestion_executed", "residual_construction_executed", "identifiability_analysis_executed", "parameter_contraction_executed", "heldout_validation_executed", "calibrated_law_emitted")))
    check("round_remains_nonvisual_untrained_nondispatching_and_nonauthoritative", not any(result[name] for name in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    with tempfile.TemporaryDirectory(prefix="wm658-g1-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_physical_law_identification_contract.py"), "--round657-seal", str(SEAL), "--contract", str(CONTRACT), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("physical_law_identification_contract_receipt_id") == result["physical_law_identification_contract_receipt_id"] == build()["physical_law_identification_contract_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        base = json.loads(CONTRACT.read_text())
        mutations = (
            lambda value: value["parameter_families"].pop(),
            lambda value: value["observation_fields"].remove("provenance"),
            lambda value: value["identification_stages"].remove("identifiability_analysis"),
            lambda value: value["identifiability_obligations"].__setitem__("unobservable_parameters_remain_unresolved", False),
            lambda value: value["evidence_invariants"].__setitem__("actions_are_interventions_not_labels", False),
            lambda value: value["solver_requirements"].__setitem__("interval_outer_approximation", False),
            lambda value: value["resource_bounds"].__setitem__("maximum_solver_iterations", 0),
            lambda value: value["mandatory_abstention"].remove("insufficient_excitation"),
            lambda value: value["claim_policy"].__setitem__("identified_interval_is_not_exact_truth", False),
            lambda value: value["modalities"].__setitem__("video_input", True),
            lambda value: value["authority"].__setitem__("dispatch_authorized", True),
        )
        refused = []
        for index, mutation in enumerate(mutations):
            attacked = copy.deepcopy(base)
            mutation(attacked)
            path = directory / f"contract-attack-{index}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(contract=path)
                refused.append(False)
            except (PhysicalLawIdentificationContractError, ValueError, OSError):
                refused.append(True)
        check("schema_identifiability_solver_claim_modality_and_authority_attacks_fail_closed", all(refused))
        bad_seal = json.loads(SEAL.read_text())
        bad_seal["evidence_identity"] = "0" * 64
        path = directory / "bad-seal.json"
        path.write_bytes(canonical(bad_seal))
        try:
            build(seal=path)
            seal_refused = False
        except (PhysicalLawIdentificationContractError, ValueError, OSError):
            seal_refused = True
        check("predecessor_lineage_substitution_fails_closed", seal_refused)
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.physical-law-identification-contract-evidence.v1", "round": 658, "gate": 1, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round_657_seal_evidence_identity": result["round_657_seal_evidence_identity"], "physical_law_identification_contract_receipt_id": result["physical_law_identification_contract_receipt_id"], "parameter_family_count": result["parameter_family_count"], "observation_field_count": result["observation_field_count"], "identification_stage_count": result["identification_stage_count"], "mandatory_abstention_count": result["mandatory_abstention_count"], "contract_materialization_executed": True, "trajectory_ingestion_executed": False, "parameter_contraction_executed": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-physical-law-identification-contract-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
