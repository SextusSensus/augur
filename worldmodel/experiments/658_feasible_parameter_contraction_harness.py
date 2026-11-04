from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.feasible_parameter_contraction import FeasibleParameterContractionError, contract_feasible_parameters
from src.variable_scene_reasoning_contract import canonical

GATE4 = ROOT / "data/round-658-identifiability-analysis-evidence.json"
IDENTIFIABILITY = ROOT / "data/round-658-identifiability-analysis-certificate.json"
RESIDUALS = ROOT / "data/round-658-interval-residual-construction-certificate.json"
POLICY = ROOT / "specs/round658_gate5_feasible_parameter_contraction_policy.json"
REQUEST = ROOT / "examples/round658_physical_law_identification/smooth-parameter-contraction-request.json"


def build(gate4: Path = GATE4, identifiability: Path = IDENTIFIABILITY, residuals: Path = RESIDUALS, policy: Path = POLICY, request: Path = REQUEST) -> dict:
    return contract_feasible_parameters(gate4, identifiability, residuals, policy, request)


def main() -> int:
    inputs = (GATE4, IDENTIFIABILITY, RESIDUALS, POLICY, REQUEST)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate4_identifiability_evidence_and_receipt_are_self_verified", result["gate_4_evidence_identity"] == "fe9a0666ebf241397af1419fd594e0306c64c9bf765fd21d5dcad3c671067961" and result["identifiability_analysis_receipt_id"] == "1a81cf0386b2407961a11aeac0c11a2c2c31bc617e3406b3dde4cdd8c2e87c71")
    check("exact_gate3_residual_receipt_is_bound", result["interval_residual_receipt_id"] == "e59b573aebe5e3c885ebe7447300fbd883c96318324a7451665cd1b333f138cc" and result["constraint_count"] == 6)
    expected_priors = {"mass": [1.0, 3.0], "damping": [0.0, 1.5], "stiffness": [2.0, 6.0]}
    check("declared_physical_prior_box_is_preserved_in_certificate", result["prior_parameter_intervals"] == expected_priors)
    output = result["contracted_parameter_outer_intervals"]
    check("mass_damping_and_stiffness_outer_intervals_contract_inside_priors", all(expected_priors[name][0] <= output[name][0] <= output[name][1] <= expected_priors[name][1] for name in result["parameter_order"]) and output["mass"][0] > 1.79 and output["mass"][1] < 2.20 and output["damping"][1] < 1.10 and output["stiffness"][0] > 3.49 and output["stiffness"][1] < 4.51)
    check("known_fixture_point_remains_inside_every_contracted_interval", output["mass"][0] <= 2.0 <= output["mass"][1] and output["damping"][0] <= 0.5 <= output["damping"][1] and output["stiffness"][0] <= 4.0 <= output["stiffness"][1])
    check("known_fixture_probe_satisfies_all_six_interval_constraints", result["probe_constraint_pass_count"] == result["constraint_count"] == 6)
    check("contracted_box_volume_is_below_four_percent_of_prior", 0.03 < result["box_volume_ratio"] < 0.04 and all(0.0 < value < 1.0 for value in result["parameter_width_ratios"].values()))
    check("deterministic_contractor_converges_within_frozen_sweep_budget", 1 < result["sweeps_executed"] < 256)
    constraint_receipts = {item["constraint_receipt"] for item in json.loads(RESIDUALS.read_text())["constraints"]}
    witness_valid = True
    for witness in result["contraction_witnesses"]:
        unsigned = dict(witness)
        receipt = unsigned.pop("witness_receipt")
        previous, derived, contracted = witness["previous_interval"], witness["derived_interval"], witness["contracted_interval"]
        witness_valid &= receipt == hashlib.sha256(canonical(unsigned)).hexdigest() and witness["constraint_receipt"] in constraint_receipts and contracted == [max(previous[0], derived[0]), min(previous[1], derived[1])] and previous[0] <= contracted[0] <= contracted[1] <= previous[1]
    check("all_contraction_witnesses_are_self_verified_and_constraint_bound", result["contraction_witness_count"] == len(result["contraction_witnesses"]) == 83 and witness_valid)
    check("canonical_sweep_and_constraint_order_is_deterministic", all(result["contraction_witnesses"][index]["sweep"] <= result["contraction_witnesses"][index + 1]["sweep"] for index in range(len(result["contraction_witnesses"]) - 1)) and result["feasible_parameter_contraction_receipt_id"] == build()["feasible_parameter_contraction_receipt_id"])
    check("certificate_states_outer_enclosure_without_all_points_claim", result["outer_enclosure_only"] and not result["all_points_feasible_claimed"])
    with tempfile.TemporaryDirectory(prefix="wm658-g5-") as temporary:
        directory = Path(temporary)
        output_path = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_feasible_parameter_contraction.py"), "--gate4-evidence", str(GATE4), "--identifiability-certificate", str(IDENTIFIABILITY), "--residual-certificate", str(RESIDUALS), "--policy", str(POLICY), "--request", str(REQUEST), "--output", str(output_path)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output_path.read_text()) if output_path.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("feasible_parameter_contraction_receipt_id") == result["feasible_parameter_contraction_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        base = json.loads(REQUEST.read_text())

        def refused(mutator) -> bool:
            attacked = copy.deepcopy(base)
            mutator(attacked)
            path = directory / f"attack-{len(list(directory.glob('attack-*.json')))}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(request=path)
                return False
            except (FeasibleParameterContractionError, ValueError, OSError, ZeroDivisionError):
                return True

        check("negative_zero_width_reversed_and_nonfinite_priors_fail_closed", all((
            refused(lambda value: value["prior_parameter_intervals"].__setitem__("mass", [-1.0, 3.0])),
            refused(lambda value: value["prior_parameter_intervals"].__setitem__("mass", [2.0, 2.0])),
            refused(lambda value: value["prior_parameter_intervals"].__setitem__("damping", [1.0, 0.0])),
            refused(lambda value: value["prior_parameter_intervals"].__setitem__("stiffness", [2.0, 1e309])),
        )))
        check("dimension_mismatch_empty_set_and_infeasible_probe_fail_closed", all((
            refused(lambda value: value["parameter_dimensions"].__setitem__("mass", [1, 0, 0, 0, 0, 0, 0])),
            refused(lambda value: value["prior_parameter_intervals"].__setitem__("mass", [10.0, 11.0])),
            refused(lambda value: value["feasibility_probe"].__setitem__("mass", [10.0, 10.0])),
        )))
        substitutions = []
        for original, identity_key, mutator, keyword in (
            (GATE4, "evidence_identity", lambda value: value.__setitem__("evidence_identity", "0" * 64), "gate4"),
            (IDENTIFIABILITY, "identifiability_analysis_receipt_id", lambda value: value.__setitem__("certified_rank", 2), "identifiability"),
            (RESIDUALS, "interval_residual_receipt_id", lambda value: value["constraints"][0].__setitem__("force_interval", [9.0, 10.0]), "residuals"),
            (POLICY, "", lambda value: value["contraction_invariants"].__setitem__("empty_intersection_fails_closed", False), "policy"),
        ):
            attacked = json.loads(original.read_text())
            mutator(attacked)
            path = directory / f"bad-{keyword}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(**{keyword: path})
                substitutions.append(False)
            except (FeasibleParameterContractionError, ValueError, OSError):
                substitutions.append(True)
        check("lineage_identifiability_residual_and_policy_substitution_fail_closed", all(substitutions))
        check("contraction_emits_no_point_training_law_or_authority", result["parameter_contraction_executed"] and not any(result[name] for name in ("point_estimate_emitted", "calibrated_law_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.feasible-parameter-contraction-evidence.v1", "round": 658, "gate": 5, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate_4_evidence_identity": result["gate_4_evidence_identity"], "identifiability_analysis_receipt_id": result["identifiability_analysis_receipt_id"], "interval_residual_receipt_id": result["interval_residual_receipt_id"], "feasible_parameter_contraction_receipt_id": result["feasible_parameter_contraction_receipt_id"], "contracted_parameter_outer_intervals": result["contracted_parameter_outer_intervals"], "box_volume_ratio": result["box_volume_ratio"], "sweeps_executed": result["sweeps_executed"], "contraction_witness_count": result["contraction_witness_count"], "probe_constraint_pass_count": result["probe_constraint_pass_count"], "outer_enclosure_only": True, "all_points_feasible_claimed": False, "parameter_contraction_executed": True, "point_estimate_emitted": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-feasible-parameter-contraction-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-feasible-parameter-contraction-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
