from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cross_task_evaluation_preregistration import CrossTaskEvaluationPreregistrationError, compile_cross_task_evaluation_preregistration
from src.variable_scene_reasoning_contract import canonical

GATE4 = ROOT / "data/round-660-external-insertion-tensorization-evidence.json"
TENSORS = ROOT / "data/round-660-external-insertion-tensorization-certificate.json"
ROLES = ROOT / "data/round-660-external-insertion-role-commitment-certificate.json"
POLICY = ROOT / "specs/round660_gate5_cross_task_evaluation_adaptation_policy.json"
PACKAGE = ROOT / "examples/round659_external_aloha_training/package"
STATE_ONLY = ROOT / "build/round659-checkpoints/selected-aloha-state-only-ablation.safetensors"
OBJECTIVE = ROOT / "data/round-659-external-aloha-training-objective-certificate.json"
BUNDLE = ROOT / "build/round660-tensors"


def build(gate4: Path = GATE4, tensors: Path = TENSORS, roles: Path = ROLES, policy: Path = POLICY, package: Path = PACKAGE, state_only: Path = STATE_ONLY, objective: Path = OBJECTIVE, bundle: Path = BUNDLE):
    return compile_cross_task_evaluation_preregistration(gate4, tensors, roles, policy, package, state_only, objective, bundle)


def refused(function) -> bool:
    try:
        function()
        return False
    except (CrossTaskEvaluationPreregistrationError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    package_files = sorted(PACKAGE.glob("*")); tensor_files = sorted(BUNDLE.glob("*.npy"))
    inputs = [GATE4, TENSORS, ROLES, POLICY, STATE_ONLY, OBJECTIVE, *package_files, *tensor_files]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build(); checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate4_tensorization_evidence_is_exact", result["gate4_evidence_identity"] == "22681391e9b699e200620300a0283c83a26346078db00861c383dce9039f57bb")
    check("tensorization_and_role_receipts_are_exact", result["cross_task_tensorization_receipt_id"] == "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072" and result["cross_task_role_commitment_receipt_id"] == "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa")
    check("evaluation_and_adaptation_policy_bytes_are_frozen", result["policy_sha256"] == "4380ae728947e72546a6d585cafd236ebb5b0045882c696c0976de81c556d385")
    check("sealed_conditioned_package_and_checkpoint_are_bound", result["frozen_zero_shot_package_receipt_id"] == "5a7ba0d4981ad0d6c401224997af2390f41d71c08208df66d22d3dcaeadec6e9" and result["frozen_conditioned_checkpoint_sha256"] == "f466acf27c3e7e25dc22aea954af6157df5161efe722980900a824efe792770f")
    check("state_only_checkpoint_and_round659_objective_are_frozen", result["frozen_state_only_checkpoint_sha256"] == "4d3043999ea491d1ef9d45aa8a9d43ba135cbcf1f5fd204be657c6ea6c67cd53" and len(result["baseline_names"]) == 4)
    check("all_four_committed_episode_roles_are_preserved", [len(result["role_certificates"][name]["episode_ids"]) for name in ("independent_calibration", "zero_shot_test", "adaptation_train", "adapted_test")] == [10, 20, 12, 8] and sum(row["transitions"] for row in result["role_certificates"].values()) == 19950)
    check("four_comparators_are_frozen_before_inference", result["baseline_names"] == ["persistence", "direct_command", "round659_train_only_servo", "frozen_round659_state_only"])
    check("one_step_rollout_subgroup_and_episode_metrics_are_frozen", result["one_step_metrics"] == ["native_coordinate_rmse", "native_coordinate_mae"] and result["rollout_horizons"] == [1, 5, 10, 25] and set(result["subgroups"]) == {"left_arm", "left_gripper", "right_arm", "right_gripper"})
    calibration = result["independent_calibration"]
    check("episode_block_conformal_rank_and_assumptions_are_explicit", calibration["calibration_unit"] == "whole_episode" and calibration["episode_count"] == 10 and calibration["coordinate_order_statistic_rank"] == calibration["simultaneous_order_statistic_rank"] == 10 and calibration["miscoverage_alpha"] == 0.1 and len(calibration["assumptions"]) == 3 and "under_episode_exchangeability" in calibration["formal_claim"])
    acceptance = result["zero_shot_acceptance"]
    check("zero_shot_acceptance_thresholds_are_complete_and_conjunctive", acceptance["all_thresholds_required"] and acceptance["conditioned_maximum_rmse_fraction_of_persistence"] == 0.8 and acceptance["conditioned_maximum_rmse_fraction_of_servo"] == 0.98 and acceptance["conditioned_maximum_rmse_fraction_of_state_only"] == 0.95 and acceptance["horizon10_conditioned_maximum_rmse_fraction_of_persistence"] == 0.95 and acceptance["simultaneous_episode_path_coverage_minimum"] == 0.8)
    check("negative_transfer_must_be_reported_against_nonlearned_baselines", result["negative_transfer"]["failure_is_reported_not_hidden"] and result["negative_transfer"]["flag_if_conditioned_horizon10_rmse_exceeds_persistence"] and result["negative_transfer"]["flag_if_conditioned_one_step_rmse_exceeds_any_of"] == ["persistence", "round659_train_only_servo"])
    adaptation = result["conditional_adaptation"]
    check("adaptation_is_single_seed_single_model_and_strictly_conditional", adaptation["trigger"] == "if_and_only_if_zero_shot_acceptance_is_false" and adaptation["if_zero_shot_accepted"] == "adaptation_forbidden_and_adapted_test_remains_unopened" and adaptation["only_training_role"] == "adaptation_train" and adaptation["optimizer"]["seed"] == 66001 and adaptation["optimizer"]["epochs"] == 20 and result["adaptation_optimizer_steps_maximum"] == 380 and adaptation["failed_adaptation_is_reported_not_retried"])
    check("all_targets_metrics_inference_and_training_remain_unopened", not result["calibration_targets_opened"] and not result["zero_shot_test_targets_opened"] and not result["adapted_test_targets_opened"] and not result["metrics_computed"] and not result["inference_executed"] and not result["training_executed"] and not (BUNDLE / "zero_shot_test-target.npy").exists() and not (BUNDLE / "adapted_test-target.npy").exists())
    unsigned = dict(result); receipt = unsigned.pop("evaluation_preregistration_receipt_id")
    check("complete_evaluation_preregistration_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm660-g5-") as temporary:
        directory = Path(temporary); output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "compile_cross_task_evaluation_preregistration.py"), "--gate4-evidence", str(GATE4), "--tensorization-certificate", str(TENSORS), "--role-certificate", str(ROLES), "--policy", str(POLICY), "--package-root", str(PACKAGE), "--state-only-checkpoint", str(STATE_ONLY), "--round659-objective", str(OBJECTIVE), "--bundle-root", str(BUNDLE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_all_inputs_are_immutable", run.returncode == 0 and cli.get("evaluation_preregistration_receipt_id") == receipt == build()["evaluation_preregistration_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate4 = json.loads(GATE4.read_text(encoding="utf-8")); bad_gate4["bundle_bytes"] = 0; bad_gate4_path = directory / "bad-gate4.json"; bad_gate4_path.write_bytes(canonical(bad_gate4))
        bad_policy = json.loads(POLICY.read_text(encoding="utf-8")); bad_policy["conditional_adaptation"]["optimizer"]["epochs"] = 21; bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        bad_package = directory / "package"; shutil.copytree(PACKAGE, bad_package); model = bad_package / "model.safetensors"; model.write_bytes(model.read_bytes()[:-1] + b"0")
        bad_bundle = directory / "bundle"; shutil.copytree(BUNDLE, bad_bundle); (bad_bundle / "zero_shot_test-target.npy").write_bytes(b"attack")
        check("lineage_policy_model_or_early_target_mutation_fails_closed_with_no_authority", refused(lambda: build(gate4=bad_gate4_path)) and refused(lambda: build(policy=bad_policy_path)) and refused(lambda: build(package=bad_package)) and refused(lambda: build(bundle=bad_bundle)) and not result["retuning_performed"] and not result["visual_processing_performed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {"schema": "worldmodel.round660.cross-task-evaluation-preregistration-evidence.v1", "round": 660, "gate": 5, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate4_evidence_identity": result["gate4_evidence_identity"], "evaluation_preregistration_receipt_id": receipt, "policy_sha256": result["policy_sha256"], "frozen_zero_shot_package_receipt_id": result["frozen_zero_shot_package_receipt_id"], "frozen_conditioned_checkpoint_sha256": result["frozen_conditioned_checkpoint_sha256"], "frozen_state_only_checkpoint_sha256": result["frozen_state_only_checkpoint_sha256"], "baseline_count": 4, "rollout_horizons": [1, 5, 10, 25], "calibration_unit": "whole_episode", "calibration_episode_count": 10, "miscoverage_alpha": 0.1, "conformal_order_statistic_rank": 10, "adaptation_trigger": adaptation["trigger"], "maximum_adaptation_optimizer_steps": 380, "calibration_targets_opened": False, "zero_shot_test_targets_opened": False, "adapted_test_targets_opened": False, "metrics_computed": False, "inference_executed": False, "training_executed": False, "retuning_performed": False, "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-660-cross-task-evaluation-preregistration-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-660-cross-task-evaluation-preregistration-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
