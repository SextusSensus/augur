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

from src.variable_scene_reasoning_contract import (
    VariableSceneReasoningContractError,
    canonical,
    compile_variable_scene_reasoning_contract,
)

SEAL = ROOT / "data/round-655-packaging-regression-seal-evidence.json"
CONTRACT = ROOT / "specs/round656_gate1_variable_scene_reasoning_contract.json"


def build(contract: Path = CONTRACT, seal: Path = SEAL) -> dict:
    return compile_variable_scene_reasoning_contract(seal, contract)


def main() -> int:
    inputs = (SEAL, CONTRACT)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("round655_environment_affordance_seal_is_self_verified", result["round_655_seal_evidence_identity"] == "c1e894393575810bcfccded76fdfe1b7eb4271fdc678ebd25ff44b8a6f04d087")
    check("variable_entity_relation_and_action_cardinality_is_bounded", result["cardinality_bounds"] == {"minimum_entities": 1, "maximum_entities": 256, "maximum_relation_queries": 4096, "maximum_action_candidates": 1024})
    check("entity_types_are_data_descriptors_not_fixed_python_classes", result["entity_descriptor_field_count"] == 6 and set(result["entity_type_descriptor_fields"]) == {"type_id", "geometry_model", "state_quantities", "physical_properties", "capability_references", "required_frames"})
    check("five_geometry_models_are_explicitly_supported", result["geometry_model_count"] == 5 and set(result["supported_geometry_models"]) == {"aabb", "sphere", "capsule", "plane", "articulated_chain"})
    check("six_interval_dimension_frame_invariants_are_mandatory", result["quantity_invariant_count"] == 6 and all(result["quantity_invariants"].values()))
    check("relation_operators_require_complete_typed_semantics", result["relation_descriptor_field_count"] == 6 and {"domain_types", "geometry_prerequisites", "uncertainty_rule", "truth_semantics"} <= set(result["relation_operator_descriptor_fields"]))
    check("seven_physical_relation_kernels_are_registered", result["relation_operator_kernel_count"] == 7 and {"surface_gap", "swept_clearance", "metric_reach", "ray_occlusion", "counterfactual_dependency"} <= set(result["supported_relation_operator_kernels"]))
    check("affordances_are_declarative_predicate_and_effect_schemas", result["affordance_descriptor_field_count"] == 8 and {"required_capabilities", "predicate_conjunction", "causal_effect_schema", "failure_semantics"} <= set(result["affordance_descriptor_fields"]))
    check("permutation_dimension_causality_reachability_and_robustness_are_frozen", result["composition_invariant_count"] == 6 and all(result["composition_invariants"].values()))
    check("ten_fail_closed_abstention_reasons_are_explicit", result["mandatory_abstention_count"] == 10 and {"unknown_geometry", "unsupported_operator", "dimension_mismatch", "ambiguous_frame", "invalid_interval", "resource_budget_exhausted"} <= set(result["mandatory_abstention"]))
    check("schema_driven_scope_does_not_claim_open_world_generalization", result["claim_policy"]["schema_driven_is_not_open_world_semantics"] and result["claim_policy"]["held_out_composition_is_not_arbitrary_world_generalization"])
    check("contract_materialization_performs_no_scene_relation_or_affordance_reasoning", result["contract_materialization_executed"] and not result["scene_ingestion_executed"] and not result["relation_reasoning_executed"] and not result["affordance_compilation_executed"])
    check("contract_performs_no_reachability_selection_or_proposal", not result["reachable_scene_construction_executed"] and not result["action_selection_executed"] and not result["proposal_emitted"])

    with tempfile.TemporaryDirectory(prefix="wm656-g1-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([
            sys.executable,
            str(ROOT / "build_variable_scene_reasoning_contract.py"),
            "--round655-seal", str(SEAL),
            "--contract", str(CONTRACT),
            "--output", str(output),
        ], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("variable_scene_reasoning_contract_receipt_id") == result["variable_scene_reasoning_contract_receipt_id"] == build()["variable_scene_reasoning_contract_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        base = json.loads(CONTRACT.read_text())
        mutations = (
            lambda value: value["cardinality_bounds"].__setitem__("maximum_entities", 257),
            lambda value: value["entity_type_descriptor_fields"].remove("geometry_model"),
            lambda value: value["supported_geometry_models"].append("unknown_mesh"),
            lambda value: value["quantity_invariants"].__setitem__("si_dimension_vector_required", False),
            lambda value: value["relation_operator_descriptor_fields"].remove("uncertainty_rule"),
            lambda value: value["supported_relation_operator_kernels"].append("language_guess"),
            lambda value: value["affordance_descriptor_fields"].remove("causal_effect_schema"),
            lambda value: value["composition_invariants"].__setitem__("entity_storage_permutation_invariant", False),
            lambda value: value["mandatory_abstention"].remove("unsupported_operator"),
            lambda value: value["claim_policy"].__setitem__("schema_driven_is_not_open_world_semantics", False),
            lambda value: value["modalities"].__setitem__("image_input", True),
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
            except (VariableSceneReasoningContractError, ValueError, OSError):
                refused.append(True)
        bad_seal = json.loads(SEAL.read_text())
        bad_seal["evidence_identity"] = "0" * 64
        bad_seal_path = directory / "bad-seal.json"
        bad_seal_path.write_bytes(canonical(bad_seal))
        try:
            build(seal=bad_seal_path)
            refused.append(False)
        except (VariableSceneReasoningContractError, ValueError, OSError):
            refused.append(True)
        check("cardinality_schema_math_composition_claim_authority_and_lineage_attacks_fail_closed", all(refused))

    check("nonvisual_untrained_nondispatching_authority_boundary", not any(result[key] for key in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round656.variable-scene-reasoning-contract-evidence.v1",
        "round": 656, "gate": 1, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "round_655_seal_evidence_identity": result["round_655_seal_evidence_identity"],
        "variable_scene_reasoning_contract_receipt_id": result["variable_scene_reasoning_contract_receipt_id"],
        "maximum_entities": result["cardinality_bounds"]["maximum_entities"],
        "geometry_model_count": result["geometry_model_count"],
        "relation_operator_kernel_count": result["relation_operator_kernel_count"],
        "mandatory_abstention_count": result["mandatory_abstention_count"],
        "contract_materialization_executed": True,
        "scene_ingestion_executed": False, "relation_reasoning_executed": False,
        "affordance_compilation_executed": False, "proposal_emitted": False,
        "repository_fixture_only": True, "visual_processing_performed": False,
        "training_executed": False, "hardware_dispatch_performed": False,
        "safety_approval_received": False, "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-variable-scene-reasoning-contract-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
