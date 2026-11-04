from __future__ import annotations

import copy
import hashlib
import itertools
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.interval_residual_construction import IntervalResidualConstructionError, construct_interval_residuals
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-658-physical-law-identification-contract-evidence.json"
GATE2_POLICY = ROOT / "specs/round658_gate2_trajectory_evidence_ingestion_policy.json"
GATE2 = ROOT / "data/round-658-trajectory-evidence-ingestion-evidence.json"
POLICY = ROOT / "specs/round658_gate3_interval_residual_construction_policy.json"
REQUEST = ROOT / "examples/round658_physical_law_identification/damped-oscillator-residual-request.json"


def build(request: Path = REQUEST, policy: Path = POLICY, gate2: Path = GATE2) -> dict:
    return construct_interval_residuals(GATE1, GATE2_POLICY, gate2, policy, request)


def main() -> int:
    inputs = (GATE1, GATE2_POLICY, GATE2, POLICY, REQUEST, REQUEST.parent / "structured-trajectory-evidence.json")
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate2_trajectory_evidence_is_self_verified", result["gate_2_evidence_identity"] == "7d1b27281293161d20ee10874b32f6a8a1828b2c8d4cffd1be180637e5aa1461" and result["trajectory_evidence_receipt_id"] == "fedc5cbd2d928e6fb0280597319b863fdc72008576526fe5fe8192f6cdab5b99")
    check("six_calibration_transitions_emit_six_constraints", result["constraint_count"] == 6 and len(result["constraints"]) == 6)
    check("all_three_validation_transitions_are_excluded", result["excluded_validation_transition_count"] == 3 and result["validation_transitions_excluded"] and all(not item["trajectory_id"].startswith("validation-") for item in result["constraints"]))
    check("mass_damping_stiffness_and_acceleration_velocity_position_orders_are_explicit", result["parameter_order"] == ["mass", "damping", "stiffness"] and result["coefficient_order"] == ["acceleration", "velocity", "position"])
    check("every_constraint_has_force_dimension", all(item["residual_dimension"] == [1, 1, -2, 0, 0, 0, 0] for item in result["constraints"]))
    check("finite_difference_acceleration_is_outward_enclosed", result["constraints"][0]["coefficient_intervals"]["acceleration"][0] < 1.33 and result["constraints"][0]["coefficient_intervals"]["acceleration"][1] > 1.37)
    check("known_fixture_probe_encloses_zero_in_all_six_constraints", result["probe_zero_enclosed_count"] == 6 and all(item["probe_zero_enclosed"] for item in result["constraints"]))
    exhaustive_enclosed = True
    probe = {"mass": [2.0, 2.0], "damping": [0.5, 0.5], "stiffness": [4.0, 4.0]}
    for item in result["constraints"]:
        coefficient_names = result["coefficient_order"]
        parameter_names = result["parameter_order"]
        values = []
        endpoint_sets = [item["coefficient_intervals"][name] for name in coefficient_names] + [item["force_interval"]]
        for endpoints in itertools.product(*endpoint_sets):
            values.append(sum(endpoints[index] * probe[parameter_names[index]][0] for index in range(3)) - endpoints[3])
        lower, upper = item["probe_residual_interval"]
        exhaustive_enclosed &= lower <= min(values) and upper >= max(values) and math.isfinite(lower) and math.isfinite(upper)
    check("outward_residuals_enclose_all_endpoint_combinations", exhaustive_enclosed and result["outward_rounding_executed"])
    check("six_unique_transition_and_constraint_receipts_are_bound", len({item["transition_id"] for item in result["constraints"]}) == 6 and len({item["constraint_receipt"] for item in result["constraints"]}) == 6)
    with tempfile.TemporaryDirectory(prefix="wm658-g3-") as temporary:
        directory = Path(temporary)
        dataset = json.loads((REQUEST.parent / "structured-trajectory-evidence.json").read_text())
        dataset["trajectories"].reverse()
        for trajectory in dataset["trajectories"]:
            trajectory["transitions"].reverse()
        permuted_dataset = directory / "permuted.json"
        permuted_dataset.write_bytes(canonical(dataset))
        request_value = json.loads(REQUEST.read_text())
        request_value["dataset_file"] = "permuted.json"
        permuted_request = directory / "request.json"
        permuted_request.write_bytes(canonical(request_value))
        alternate = build(request=permuted_request)
        check("trajectory_and_transition_storage_order_preserve_residual_receipt", alternate["interval_residual_receipt_id"] == result["interval_residual_receipt_id"])
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_interval_residual_constraints.py"), "--gate1-evidence", str(GATE1), "--gate2-policy", str(GATE2_POLICY), "--gate2-evidence", str(GATE2), "--policy", str(POLICY), "--request", str(REQUEST), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("interval_residual_receipt_id") == result["interval_residual_receipt_id"] == build()["interval_residual_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        base = json.loads(REQUEST.read_text())

        def refused(mutator, copy_dataset: bool = False) -> bool:
            attacked = copy.deepcopy(base)
            if copy_dataset:
                source = json.loads((REQUEST.parent / "structured-trajectory-evidence.json").read_text())
                source["trajectories"][0]["transitions"][0]["action_interval"] = [8.0, 9.0]
                dataset_path = directory / "substituted.json"
                dataset_path.write_bytes(canonical(source))
                attacked["dataset_file"] = "substituted.json"
            mutator(attacked)
            path = directory / f"attack-{len(list(directory.glob('attack-*.json')))}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(request=path)
                return False
            except (IntervalResidualConstructionError, ValueError, OSError):
                return True

        check("nonpositive_reversed_and_nonfinite_time_steps_fail_closed", all((
            refused(lambda value: value.__setitem__("time_step_interval", [0.0, 0.0])),
            refused(lambda value: value.__setitem__("time_step_interval", [0.2, 0.1])),
            refused(lambda value: value.__setitem__("time_step_interval", [0.1, 1e309])),
        )))
        check("law_parameter_order_and_dimension_substitution_fail_closed", all((
            refused(lambda value: value.__setitem__("law_id", "invented-law")),
            refused(lambda value: value["parameter_probe"].__setitem__("extra", [1.0, 1.0])),
            refused(lambda value: value["parameter_probe_dimensions"].__setitem__("mass", [1, 0, 0, 0, 0, 0, 0])),
        )))
        check("dataset_content_substitution_and_path_escape_fail_closed", all((
            refused(lambda value: None, copy_dataset=True),
            refused(lambda value: value.__setitem__("dataset_file", "../structured-trajectory-evidence.json")),
        )))
        bad_gate2 = json.loads(GATE2.read_text())
        bad_gate2["evidence_identity"] = "0" * 64
        bad_gate2_path = directory / "bad-gate2.json"
        bad_gate2_path.write_bytes(canonical(bad_gate2))
        bad_policy = json.loads(POLICY.read_text())
        bad_policy["interval_arithmetic"]["outward_binary64_rounding"] = False
        bad_policy_path = directory / "bad-policy.json"
        bad_policy_path.write_bytes(canonical(bad_policy))
        lineage_refused = policy_refused = False
        try:
            build(gate2=bad_gate2_path)
        except (IntervalResidualConstructionError, ValueError, OSError):
            lineage_refused = True
        try:
            build(policy=bad_policy_path)
        except (IntervalResidualConstructionError, ValueError, OSError):
            policy_refused = True
        check("lineage_and_interval_policy_substitution_fail_closed", lineage_refused and policy_refused)
        check("construction_does_not_claim_identification_training_or_authority", result["interval_residual_construction_executed"] and not any(result[name] for name in ("parameter_identification_executed", "calibrated_law_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.interval-residual-construction-evidence.v1", "round": 658, "gate": 3, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate_2_evidence_identity": result["gate_2_evidence_identity"], "trajectory_evidence_receipt_id": result["trajectory_evidence_receipt_id"], "interval_residual_receipt_id": result["interval_residual_receipt_id"], "constraint_count": result["constraint_count"], "excluded_validation_transition_count": result["excluded_validation_transition_count"], "probe_zero_enclosed_count": result["probe_zero_enclosed_count"], "interval_residual_construction_executed": True, "outward_rounding_executed": True, "parameter_identification_executed": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-interval-residual-construction-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-interval-residual-construction-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
