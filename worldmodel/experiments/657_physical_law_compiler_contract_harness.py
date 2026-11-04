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

from src.physical_law_compiler_contract import PhysicalLawCompilerContractError, compile_physical_law_compiler_contract
from src.variable_scene_reasoning_contract import canonical

SEAL = ROOT / "data/round-656-packaging-regression-seal-evidence.json"
CONTRACT = ROOT / "specs/round657_gate1_physical_law_compiler_contract.json"


def build(contract: Path = CONTRACT, seal: Path = SEAL) -> dict:
    return compile_physical_law_compiler_contract(seal, contract)


def main() -> int:
    inputs = (SEAL, CONTRACT)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("round656_variable_scene_reasoning_seal_is_self_verified", result["round_656_seal_evidence_identity"] == "c8251d66f2519871db4d33d5c092430d171516cfaa0c1597b3680b18f95c4fa1")
    check("all_seven_si_base_dimensions_are_explicit", result["si_base_dimension_count"] == 7 and result["si_base_dimensions"] == ["length", "mass", "time", "electric_current", "thermodynamic_temperature", "amount_of_substance", "luminous_intensity"])
    check("quantities_bind_symbol_dimensions_frame_components_domain_and_uncertainty", result["quantity_descriptor_field_count"] == 6 and set(result["quantity_descriptor_fields"]) == {"symbol", "dimension_vector", "frame", "component_order", "value_domain", "uncertainty_interval"})
    check("laws_bind_family_inputs_parameters_dag_outputs_domain_and_proofs", result["law_descriptor_field_count"] == 8 and {"law_family", "expression_dag", "validity_domain", "proof_obligations"} <= set(result["law_descriptor_fields"]))
    check("seven_physical_law_families_cover_reasoning_boundaries", result["law_family_count"] == 7 and set(result["law_families"]) == {"kinematic", "energy", "constitutive", "constraint", "contact", "actuation", "observation"})
    check("eight_content_addressable_expression_node_kinds_are_frozen", result["expression_node_kind_count"] == 8 and {"constant", "quantity_reference", "parameter_reference", "piecewise", "time_derivative"} <= set(result["expression_node_kinds"]))
    check("sixteen_algebraic_reduction_and_domain_sensitive_operators_are_registered", result["supported_operator_count"] == 16 and {"add", "multiply", "divide", "integer_power", "dot", "sqrt", "exp", "log", "clamp"} <= set(result["supported_operators"]))
    check("ten_compiler_stages_end_in_proof_checked_operator_emission", result["compiler_stage_count"] == 10 and result["compiler_stages"][0] == "schema_validation" and result["compiler_stages"][-1] == "certified_operator_emission" and {"cycle_detection", "dimension_inference", "interval_domain_analysis", "symbolic_differentiation"} <= set(result["compiler_stages"]))
    check("dimension_algebra_has_eight_mandatory_invariants", result["dimension_invariant_count"] == 8 and all(result["dimension_invariants"].values()) and result["dimension_invariants"]["transcendental_arguments_dimensionless"] and result["dimension_invariants"]["time_derivative_subtracts_time_dimension"])
    check("spatial_quantities_require_five_explicit_frame_invariants", result["frame_invariant_count"] == 5 and all(result["frame_invariants"].values()) and result["frame_invariants"]["frame_transform_must_be_explicit"])
    check("gradients_hessians_nonsmoothness_dimensions_and_numerical_checks_are_obligatory", result["differentiation_obligation_count"] == 5 and all(result["differentiation_obligations"].values()))
    check("law_graph_quantity_parameter_branch_and_derivative_resources_are_bounded", result["resource_bounds"] == {"maximum_laws": 256, "maximum_nodes_per_law": 4096, "maximum_quantities": 1024, "maximum_parameters": 1024, "maximum_piecewise_branches": 256, "maximum_derivative_order": 2})
    check("twelve_fail_closed_semantic_numeric_and_freshness_reasons_are_explicit", result["mandatory_abstention_count"] == 12 and {"unknown_symbol", "cyclic_expression", "dimension_mismatch", "operator_domain_violation", "singular_division", "unsupported_nonsmooth_derivative", "unbounded_output", "stale_law_revision"} <= set(result["mandatory_abstention"]))
    check("valid_compilation_does_not_claim_discovery_truth_or_calibration", result["claim_policy"]["declarative_law_is_not_discovered_law"] and result["claim_policy"]["dimensionally_valid_is_not_physically_true"] and result["claim_policy"]["compiled_operator_is_not_calibrated_model"])
    with tempfile.TemporaryDirectory(prefix="wm657-g1-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_physical_law_compiler_contract.py"), "--round656-seal", str(SEAL), "--contract", str(CONTRACT), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_contract_inputs_are_immutable", run.returncode == 0 and cli.get("physical_law_compiler_contract_receipt_id") == result["physical_law_compiler_contract_receipt_id"] == build()["physical_law_compiler_contract_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        base = json.loads(CONTRACT.read_text())
        mutations = (
            lambda value: value["si_base_dimensions"].pop(),
            lambda value: value["quantity_descriptor_fields"].remove("dimension_vector"),
            lambda value: value["law_descriptor_fields"].remove("proof_obligations"),
            lambda value: value["law_families"].append("language_guess"),
            lambda value: value["expression_node_kinds"].remove("time_derivative"),
            lambda value: value["supported_operators"].append("eval_python"),
            lambda value: value["compiler_stages"].remove("cycle_detection"),
            lambda value: value["dimension_invariants"].__setitem__("addition_requires_equal_dimensions", False),
            lambda value: value["frame_invariants"].__setitem__("frame_transform_must_be_explicit", False),
            lambda value: value["differentiation_obligations"].__setitem__("derivative_dimensions_verified", False),
            lambda value: value["resource_bounds"].__setitem__("maximum_derivative_order", 3),
            lambda value: value["mandatory_abstention"].remove("singular_division"),
            lambda value: value["claim_policy"].__setitem__("dimensionally_valid_is_not_physically_true", False),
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
            except (PhysicalLawCompilerContractError, ValueError, OSError):
                refused.append(True)
        bad_seal = json.loads(SEAL.read_text())
        bad_seal["evidence_identity"] = "0" * 64
        path = directory / "bad-seal.json"
        path.write_bytes(canonical(bad_seal))
        try:
            build(seal=path)
            refused.append(False)
        except (PhysicalLawCompilerContractError, ValueError, OSError):
            refused.append(True)
        check("dimension_frame_dag_operator_derivative_resource_claim_authority_and_lineage_attacks_fail_closed", all(refused) and result["contract_materialization_executed"] and not any(result[key] for key in ("dimension_inference_executed", "expression_evaluation_executed", "symbolic_differentiation_executed", "certified_operator_emitted", "proposal_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round657.physical-law-compiler-contract-evidence.v1", "round": 657, "gate": 1, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round_656_seal_evidence_identity": result["round_656_seal_evidence_identity"], "physical_law_compiler_contract_receipt_id": result["physical_law_compiler_contract_receipt_id"], "si_base_dimension_count": result["si_base_dimension_count"], "law_family_count": result["law_family_count"], "supported_operator_count": result["supported_operator_count"], "mandatory_abstention_count": result["mandatory_abstention_count"], "contract_materialization_executed": True, "dimension_inference_executed": False, "expression_evaluation_executed": False, "symbolic_differentiation_executed": False, "certified_operator_emitted": False, "proposal_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-657-physical-law-compiler-contract-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
