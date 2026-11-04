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

from src.dimension_dag_validator import DimensionDagValidationError, compile_dimension_dag_validation
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-657-physical-law-compiler-contract-evidence.json"
POLICY = ROOT / "specs/round657_gate2_dimension_dag_validation_policy.json"
LAWS = ROOT / "examples/round657_physical_law_compiler/seven-family-typed-laws.json"


def build(gate1: Path = GATE1, policy: Path = POLICY, laws: Path = LAWS, frozen: bool = True) -> dict:
    return compile_dimension_dag_validation(gate1, policy, laws, enforce_frozen_inputs=frozen)


def main() -> int:
    inputs = (GATE1, POLICY, LAWS)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    certificates = {item["law_id"]: item for item in result["law_certificates"]}
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate1_contract_evidence_is_exact_and_self_verified", result["round_657_gate1_evidence_identity"] == "903291097a986b03243bb4ffe21df2fa1d028c11aa503b8a1e728eb40bd2752b" and result["round_657_gate1_receipt_id"] == "d2fd54b5745909da9eb007c8ae6f400ab75a1c4596b4e93d1933f53883299a7b")
    check("all_seven_law_families_receive_dimension_certificates", result["status"] == "seven_law_families_dimensionally_certified" and {item["law_family"] for item in certificates.values()} == {"kinematic", "energy", "constitutive", "constraint", "contact", "actuation", "observation"})
    check("eight_quantities_five_parameters_and_thirty_nodes_are_resolved", result["counts"]["quantity_count"] == 8 and result["counts"]["parameter_count"] == 5 and result["counts"]["expression_node_count"] == 30 and all(item["all_references_resolved"] for item in certificates.values()))
    check("every_expression_is_acyclic_reachable_and_deterministically_topological", all(item["acyclic"] and item["all_nodes_reachable"] and len(item["topological_order"]) == len(item["node_certificates"]) == len(set(item["topological_order"])) for item in certificates.values()))
    check("time_derivative_subtracts_one_time_dimension_and_retains_frame", certificates["velocity-from-position"]["outputs"][0]["dimension_vector"] == [1, 0, -1, 0, 0, 0, 0] and certificates["velocity-from-position"]["outputs"][0]["frame"] == "world")
    check("stiffness_times_squared_displacement_has_energy_dimensions", certificates["elastic-potential-energy"]["outputs"][0]["dimension_vector"] == [2, 1, -2, 0, 0, 0, 0] and certificates["elastic-potential-energy"]["outputs"][0]["frame"] is None)
    check("damping_times_velocity_has_world_frame_force_dimensions", certificates["linear-damping-force"]["outputs"][0]["dimension_vector"] == [1, 1, -2, 0, 0, 0, 0] and certificates["linear-damping-force"]["outputs"][0]["frame"] == "world")
    check("subtraction_and_squared_norm_produce_scalar_length_squared", certificates["target-distance-squared"]["outputs"][0]["dimension_vector"] == [2, 0, 0, 0, 0, 0, 0] and certificates["target-distance-squared"]["outputs"][0]["frame"] is None)
    check("piecewise_contact_branches_preserve_spatial_scalar_frame", certificates["active-contact-gap"]["outputs"][0]["dimension_vector"] == [1, 0, 0, 0, 0, 0, 0] and certificates["active-contact-gap"]["outputs"][0]["frame"] == "world")
    check("clamped_actuation_retains_robot_frame_force_vector", certificates["bounded-force-command"]["outputs"][0]["dimension_vector"] == [1, 1, -2, 0, 0, 0, 0] and certificates["bounded-force-command"]["outputs"][0]["frame"] == "robot_base")
    check("normalized_exponential_observation_is_dimensionless", certificates["gaussian-position-likelihood"]["outputs"][0]["dimension_vector"] == [0] * 7 and certificates["gaussian-position-likelihood"]["outputs"][0]["frame"] is None)
    check("all_output_law_and_set_identities_are_canonical", all(output["output_certificate_id"] == hashlib.sha256(canonical({key: value for key, value in output.items() if key != "output_certificate_id"})).hexdigest() for item in certificates.values() for output in item["outputs"]) and all(item["law_certificate_id"] == hashlib.sha256(canonical({key: value for key, value in item.items() if key != "law_certificate_id"})).hexdigest() for item in certificates.values()) and result["dimension_dag_validation_receipt_id"] == hashlib.sha256(canonical({key: value for key, value in result.items() if key != "dimension_dag_validation_receipt_id"})).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm657-g2-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_dimension_dag_validation.py"), "--gate1-evidence", str(GATE1), "--policy", str(POLICY), "--laws", str(LAWS), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_frozen_inputs_are_immutable", run.returncode == 0 and cli.get("dimension_dag_validation_receipt_id") == result["dimension_dag_validation_receipt_id"] == build()["dimension_dag_validation_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        base = json.loads(LAWS.read_text())
        reordered = copy.deepcopy(base)
        reordered["quantity_registry"].reverse(); reordered["parameter_registry"].reverse(); reordered["laws"].reverse()
        for law in reordered["laws"]: law["nodes"].reverse()
        path = directory / "reordered.json"; path.write_bytes(canonical(reordered))
        reordered_result = build(laws=path, frozen=False)
        check("registry_law_and_node_storage_order_preserve_complete_receipt", reordered_result["dimension_dag_validation_receipt_id"] == result["dimension_dag_validation_receipt_id"])
        mutations = (
            lambda value: value["laws"][0]["nodes"][0].__setitem__("symbol", "unknown"),
            lambda value: value["laws"][1]["nodes"][1].__setitem__("node_id", "m"),
            lambda value: value["laws"][6]["nodes"][4].__setitem__("inputs", ["likelihood"]),
            lambda value: value["quantity_registry"][1].__setitem__("frame", "robot_base"),
            lambda value: value["quantity_registry"][1].__setitem__("component_order", ["z", "y", "x"]),
            lambda value: value["laws"][6]["nodes"][5].__setitem__("inputs", ["error2"]),
            lambda value: value["laws"][1]["outputs"][0].__setitem__("dimension_vector", [0] * 7),
            lambda value: value["laws"][2]["nodes"].append({"node_id": "unused", "kind": "quantity_reference", "symbol": "velocity"}),
            lambda value: value["laws"][0]["nodes"][1].__setitem__("order", 3),
            lambda value: value["laws"][1]["nodes"][4].__setitem__("operator", "sqrt"),
            lambda value: value["laws"][2]["nodes"][2].__setitem__("inputs", ["v", "v"]),
            lambda value: value["laws"][4]["nodes"][3].__setitem__("conditions", ["g"]),
        )
        refused = []
        for index, mutation in enumerate(mutations):
            attacked = copy.deepcopy(base); mutation(attacked); path = directory / f"law-attack-{index}.json"; path.write_bytes(canonical(attacked))
            try: build(laws=path, frozen=False); refused.append(False)
            except (DimensionDagValidationError, ValueError, OSError, KeyError, TypeError): refused.append(True)
        policy = json.loads(POLICY.read_text()); policy["resource_bounds"]["maximum_nodes_per_law"] = 2; path = directory / "resource-policy.json"; path.write_bytes(canonical(policy))
        try: build(policy=path, frozen=False); refused.append(False)
        except (DimensionDagValidationError, ValueError, OSError): refused.append(True)
        bad_gate1 = json.loads(GATE1.read_text()); bad_gate1["evidence_identity"] = "0" * 64; path = directory / "bad-gate1.json"; path.write_bytes(canonical(bad_gate1))
        try: build(gate1=path, frozen=False); refused.append(False)
        except (DimensionDagValidationError, ValueError, OSError): refused.append(True)
        check("symbol_duplicate_cycle_dimension_frame_component_domain_output_reachability_derivative_resource_and_lineage_attacks_fail_closed", all(refused))
    check("validation_performs_no_numeric_evaluation_differentiation_emission_or_authority", result["dimension_inference_executed"] and result["reference_resolution_executed"] and result["cycle_detection_executed"] and not any(result[key] for key in ("numeric_expression_evaluation_executed", "symbolic_differentiation_executed", "certified_operator_emitted", "proposal_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round657.dimension-dag-validation-evidence.v1", "round": 657, "gate": 2, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round_657_gate1_evidence_identity": result["round_657_gate1_evidence_identity"], "round_657_gate1_receipt_id": result["round_657_gate1_receipt_id"], "dimension_dag_validation_receipt_id": result["dimension_dag_validation_receipt_id"], "counts": result["counts"], "dimension_inference_executed": True, "reference_resolution_executed": True, "cycle_detection_executed": True, "numeric_expression_evaluation_executed": False, "symbolic_differentiation_executed": False, "certified_operator_emitted": False, "repository_fixture_only": True, "proposal_emitted": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT / "data/round-657-dimension-dag-validation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks); assert passed == 16, json.dumps(evidence, indent=2); print(json.dumps(evidence, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
