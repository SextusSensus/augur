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

from src.identifiability_analysis import IdentifiabilityAnalysisError, analyze_identifiability, analyze_regressor
from src.variable_scene_reasoning_contract import canonical

GATE3 = ROOT / "data/round-658-interval-residual-construction-evidence.json"
RESIDUALS = ROOT / "data/round-658-interval-residual-construction-certificate.json"
POLICY = ROOT / "specs/round658_gate4_identifiability_analysis_policy.json"


def build(gate3: Path = GATE3, residuals: Path = RESIDUALS, policy: Path = POLICY) -> dict:
    return analyze_identifiability(gate3, residuals, policy)


def main() -> int:
    inputs = (GATE3, RESIDUALS, POLICY)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    policy_value = json.loads(POLICY.read_text())
    residual_value = json.loads(RESIDUALS.read_text())
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate3_interval_residual_evidence_is_self_verified", result["gate_3_evidence_identity"] == "0ecaa226c6b9471b0845a54040c1329b2baa6e981a02e23a9cbcd7678cff6654" and result["interval_residual_receipt_id"] == "e59b573aebe5e3c885ebe7447300fbd883c96318324a7451665cd1b333f138cc")
    check("six_by_three_regressor_is_analyzed", result["row_count"] == 6 and result["column_count"] == 3)
    check("all_three_dimensionful_columns_receive_positive_l2_scales", len(result["column_scales"]) == 3 and all(value > 0.0 and math.isfinite(value) for value in result["column_scales"]))
    check("normalized_gram_has_unit_diagonal_and_is_symmetric", all(abs(result["normalized_gram_matrix"][i][i] - 1.0) < 1e-12 for i in range(3)) and all(abs(result["normalized_gram_matrix"][i][j] - result["normalized_gram_matrix"][j][i]) < 1e-15 for i in range(3) for j in range(3)))
    check("jacobi_singular_values_are_positive_descending_and_trace_consistent", result["singular_values"] == sorted(result["singular_values"], reverse=True) and all(value > 0.0 for value in result["singular_values"]) and abs(sum(value * value for value in result["singular_values"]) - 3.0) < 1e-12 and result["jacobi_sweeps"] <= 100)
    check("coefficient_interval_uncertainty_is_retained_as_positive_frobenius_bound", 0.022 < result["coefficient_uncertainty_frobenius_bound"] < 0.023)
    check("weyl_lower_and_upper_singular_bounds_apply_exact_perturbation", all(abs((singular - result["coefficient_uncertainty_frobenius_bound"]) - lower) < 1e-14 for singular, lower in zip(result["singular_values"], result["singular_value_lower_bounds"])) and all(abs((singular + result["coefficient_uncertainty_frobenius_bound"]) - upper) < 1e-14 for singular, upper in zip(result["singular_values"], result["singular_value_upper_bounds"])))
    check("all_three_parameter_directions_are_certifiably_observable", result["certified_rank"] == 3 and result["full_identifiability_certified"] and result["observable_parameters"] == ["mass", "damping", "stiffness"] and result["unresolved_parameters"] == [])
    check("uncertainty_aware_condition_bound_remains_below_policy_limit", 4.24 < result["condition_number_upper_bound"] < 4.26 and result["condition_number_upper_bound"] < policy_value["maximum_certified_condition_number"])
    check("strong_mass_stiffness_correlation_is_reported_without_hiding_full_rank", len(result["coupled_parameter_pairs"]) == 1 and result["coupled_parameter_pairs"][0]["parameters"] == ["mass", "stiffness"] and result["coupled_parameter_pairs"][0]["correlation"] < -0.84)
    reversed_analysis = analyze_regressor(list(reversed(residual_value["constraints"])), result["coefficient_order"] if "coefficient_order" in result else residual_value["coefficient_order"], result["parameter_order"], policy_value)
    check("constraint_storage_order_preserves_rank_and_numeric_certificate", reversed_analysis["certified_rank"] == result["certified_rank"] and all(abs(a - b) < 1e-14 for a, b in zip(reversed_analysis["singular_values"], result["singular_values"])))
    rest_only = [item for item in residual_value["constraints"] if item["trajectory_id"] == "calibration-rest-release"]
    weak = analyze_regressor(rest_only, residual_value["coefficient_order"], residual_value["parameter_order"], policy_value)
    check("single_low_diversity_trajectory_remains_unresolved", weak["certified_rank"] < 3 and not weak["full_identifiability_certified"] and weak["observable_parameters"] == [] and weak["unresolved_parameters"] == ["mass", "damping", "stiffness"])
    widened = copy.deepcopy(residual_value["constraints"])
    for item in widened:
        for interval in item["coefficient_intervals"].values():
            midpoint = sum(interval) / 2.0
            interval[:] = [midpoint - 2.0, midpoint + 2.0]
    dominated = analyze_regressor(widened, residual_value["coefficient_order"], residual_value["parameter_order"], policy_value)
    check("larger_measurement_uncertainty_can_only_destroy_rank_certificate", dominated["coefficient_uncertainty_frobenius_bound"] > result["coefficient_uncertainty_frobenius_bound"] and dominated["certified_rank"] < result["certified_rank"] and not dominated["full_identifiability_certified"])
    with tempfile.TemporaryDirectory(prefix="wm658-g4-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_identifiability_analysis.py"), "--gate3-evidence", str(GATE3), "--residual-certificate", str(RESIDUALS), "--policy", str(POLICY), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("identifiability_analysis_receipt_id") == result["identifiability_analysis_receipt_id"] == build()["identifiability_analysis_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate3 = json.loads(GATE3.read_text())
        bad_gate3["evidence_identity"] = "0" * 64
        gate3_path = directory / "bad-gate3.json"
        gate3_path.write_bytes(canonical(bad_gate3))
        bad_residuals = json.loads(RESIDUALS.read_text())
        bad_residuals["constraints"][0]["coefficient_intervals"]["acceleration"] = [0.0, 0.0]
        residual_path = directory / "bad-residuals.json"
        residual_path.write_bytes(canonical(bad_residuals))
        bad_policy = json.loads(POLICY.read_text())
        bad_policy["identifiability_invariants"]["unresolved_parameters_are_not_point_estimated"] = False
        policy_path = directory / "bad-policy.json"
        policy_path.write_bytes(canonical(bad_policy))
        refused = []
        for kwargs in ({"gate3": gate3_path}, {"residuals": residual_path}, {"policy": policy_path}):
            try:
                build(**kwargs)
                refused.append(False)
            except (IdentifiabilityAnalysisError, ValueError, OSError):
                refused.append(True)
        check("lineage_residual_and_policy_substitution_fail_closed", all(refused))
        check("analysis_emits_no_parameter_point_training_or_authority", result["identifiability_analysis_executed"] and not any(result[name] for name in ("parameter_identification_executed", "point_estimate_emitted", "calibrated_law_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.identifiability-analysis-evidence.v1", "round": 658, "gate": 4, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate_3_evidence_identity": result["gate_3_evidence_identity"], "interval_residual_receipt_id": result["interval_residual_receipt_id"], "identifiability_analysis_receipt_id": result["identifiability_analysis_receipt_id"], "row_count": result["row_count"], "column_count": result["column_count"], "certified_rank": result["certified_rank"], "smallest_singular_value_lower_bound": result["singular_value_lower_bounds"][-1], "condition_number_upper_bound": result["condition_number_upper_bound"], "coupled_parameter_pair_count": len(result["coupled_parameter_pairs"]), "full_identifiability_certified": result["full_identifiability_certified"], "identifiability_analysis_executed": True, "parameter_identification_executed": False, "point_estimate_emitted": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-identifiability-analysis-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-identifiability-analysis-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
