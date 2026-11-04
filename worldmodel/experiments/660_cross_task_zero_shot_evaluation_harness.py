from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cross_task_zero_shot_evaluation import CrossTaskZeroShotEvaluationError, evaluate_cross_task_zero_shot
from src.variable_scene_reasoning_contract import canonical

GATE6 = ROOT / "data/round-660-episode-block-conformal-calibration-evidence.json"
CALIBRATION = ROOT / "data/round-660-episode-block-conformal-calibration-certificate.json"
PREREG = ROOT / "data/round-660-cross-task-evaluation-preregistration-certificate.json"
TENSORS = ROOT / "data/round-660-external-insertion-tensorization-certificate.json"
ROLES = ROOT / "data/round-660-external-insertion-role-commitment-certificate.json"
PACKAGE = ROOT / "examples/round659_external_aloha_training/package"
STATE_ONLY = ROOT / "build/round659-checkpoints/selected-aloha-state-only-ablation.safetensors"
OBJECTIVE = ROOT / "data/round-659-external-aloha-training-objective-certificate.json"
CACHE = ROOT / "data/external-cache/lerobot-aloha-insertion-scripted-8ab660"
BUNDLE = ROOT / "build/round660-tensors"


def build(gate6: Path = GATE6, calibration: Path = CALIBRATION, prereg: Path = PREREG, tensors: Path = TENSORS, roles: Path = ROLES, package: Path = PACKAGE, state_only: Path = STATE_ONLY, objective: Path = OBJECTIVE, cache: Path = CACHE, bundle: Path = BUNDLE):
    return evaluate_cross_task_zero_shot(gate6, calibration, prereg, tensors, roles, package, state_only, objective, cache, bundle)


def refused(function) -> bool:
    try:
        function()
        return False
    except (CrossTaskZeroShotEvaluationError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    shards = sorted((CACHE / "data/chunk-000").glob("*.parquet")); package_files = sorted(PACKAGE.glob("*")); zero_inputs = sorted(BUNDLE.glob("zero_shot_test-*.npy"))
    inputs = [GATE6, CALIBRATION, PREREG, TENSORS, ROLES, STATE_ONLY, OBJECTIVE, *shards, *package_files, *zero_inputs]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build(); checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate6_calibration_evidence_and_receipt_are_exact", result["gate6_evidence_identity"] == "f76cb49ed14a8a29cfead62f26613b464b6c553a0e9f14c610d2749192a5cb02" and result["episode_conformal_calibration_receipt_id"] == "40a1d163ec67fcb98db8a5e8aedbd35c4695fd0adfedd65a0b51f8af8f656875")
    check("preregistration_tensorization_and_role_lineage_are_exact", result["evaluation_preregistration_receipt_id"] == "ee8de41532af4b560836bd22b56a58eb886151dcc3ea4a261770aced65bb51b7" and result["cross_task_tensorization_receipt_id"] == "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072" and result["cross_task_role_commitment_receipt_id"] == "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa")
    check("sealed_conditioned_and_state_only_models_remain_immutable", result["frozen_zero_shot_package_receipt_id"] == "5a7ba0d4981ad0d6c401224997af2390f41d71c08208df66d22d3dcaeadec6e9")
    check("exact_twenty_episode_7980_transition_role_is_opened_once", result["zero_shot_episode_ids"] == [5, 8, 10, 11, 13, 14, 16, 17, 18, 19, 22, 23, 24, 25, 26, 31, 32, 38, 42, 49] and result["zero_shot_episode_count"] == 20 and result["zero_shot_transition_count"] == 7980 and result["zero_shot_open_count"] == 1 and result["deterministic_replay_is_not_an_additional_scientific_open"])
    check("opened_input_and_target_commitments_match_preregistered_bytes", result["opened_input_commitment_sha256"] == "2af9e2086843e21d9778889623f04c40152a57858ac5254f2523fbf238c03259" and result["opened_target_commitment_sha256"] == "6fb0dfe16f67bb56446b2df179966a06e4827cae1c043676fe60ebf5a5659b50")
    metrics = result["one_step_metrics"]
    check("five_one_step_models_have_finite_rmse_mae_and_exact_counts", set(metrics) == {"conditioned", "persistence", "direct_command", "servo", "state_only"} and all(math.isfinite(row["rmse"]) and math.isfinite(row["mae"]) and row["scalar_count"] == 111720 for row in metrics.values()))
    check("conditioned_and_primary_baseline_one_step_metrics_are_exact", math.isclose(metrics["conditioned"]["rmse"], 0.06351081943646895, rel_tol=0, abs_tol=1e-15) and math.isclose(metrics["persistence"]["rmse"], 0.010543032197841746, rel_tol=0, abs_tol=1e-15) and math.isclose(metrics["servo"]["rmse"], 0.006413982815461358, rel_tol=0, abs_tol=1e-15))
    check("negative_transfer_is_detected_and_failure_is_not_hidden", result["negative_transfer_detected"] and result["negative_transfer_reasons"] == ["conditioned_one_step_worse_than_persistence", "conditioned_one_step_worse_than_round659_train_only_servo", "conditioned_horizon10_worse_than_persistence"] and metrics["conditioned"]["rmse"] > metrics["persistence"]["rmse"] > metrics["servo"]["rmse"])
    check("all_four_subgroups_and_twenty_episode_reports_are_complete", set(result["one_step_subgroup_metrics"]) == {"left_arm", "left_gripper", "right_arm", "right_gripper"} and all(set(row) == set(metrics) for row in result["one_step_subgroup_metrics"].values()) and set(map(int, result["one_step_per_episode_metrics"])) == set(result["zero_shot_episode_ids"]))
    rollout = result["rollout_terminal_metrics"]
    check("all_frozen_rollout_horizons_and_models_are_reported", set(rollout) == {"1", "5", "10", "25"} and all(set(row) == set(metrics) for row in rollout.values()) and math.isclose(rollout["10"]["conditioned"]["rmse"], 0.2934583773281008, rel_tol=0, abs_tol=1e-14) and math.isclose(rollout["10"]["persistence"]["rmse"], 0.062398406721027484, rel_tol=0, abs_tol=1e-14))
    coverage = result["episode_path_coverage"]
    check("episode_path_and_transition_coverage_are_reported_honestly", len(coverage["coordinate_episode_path_coverage"]) == 14 and coverage["simultaneous_episode_path_coverage"] == 0.85 and len(coverage["covered_simultaneous_episode_ids"]) == 17 and coverage["formal_claim_is_conditional_on_gate6_assumptions"] and math.isclose(coverage["transition_simultaneous_coverage"], 0.9987468671679198, rel_tol=0, abs_tol=1e-15))
    check("preregistered_acceptance_rejects_zero_shot_and_requires_adaptation", result["acceptance"] == {"finite_all_metrics": True, "persistence": False, "servo": False, "state_only": True, "horizon10_persistence": False, "simultaneous_episode_path_coverage": True} and not result["zero_shot_accepted"] and result["adaptation_required"] and result["status"] == "zero_shot_rejected_adaptation_required" and result["adaptation_trigger_rule"] == "if_and_only_if_zero_shot_acceptance_is_false")
    check("test_open_emits_no_raw_target_and_performs_no_training_or_retuning", result["zero_shot_test_targets_opened"] and not result["adapted_test_targets_opened"] and result["test_metrics_computed"] and result["inference_executed"] and not result["raw_test_target_artifact_emitted"] and not result["training_executed"] and not result["retuning_after_open_performed"] and not (BUNDLE / "zero_shot_test-target.npy").exists())
    unsigned = dict(result); receipt = unsigned.pop("zero_shot_evaluation_receipt_id")
    check("complete_zero_shot_evaluation_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm660-g7-") as temporary:
        directory = Path(temporary); output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "evaluate_cross_task_zero_shot.py"), "--gate6-evidence", str(GATE6), "--calibration-certificate", str(CALIBRATION), "--preregistration-certificate", str(PREREG), "--tensorization-certificate", str(TENSORS), "--role-certificate", str(ROLES), "--package-root", str(PACKAGE), "--state-only-checkpoint", str(STATE_ONLY), "--round659-objective", str(OBJECTIVE), "--cache-root", str(CACHE), "--bundle-root", str(BUNDLE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_and_replay_are_deterministic_and_inputs_immutable", run.returncode == 0 and cli.get("zero_shot_evaluation_receipt_id") == receipt == build()["zero_shot_evaluation_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate6 = json.loads(GATE6.read_text(encoding="utf-8")); bad_gate6["calibration_rmse"] = 0; bad_gate6_path = directory / "bad-gate6.json"; bad_gate6_path.write_bytes(canonical(bad_gate6))
        bad_package = directory / "package"; shutil.copytree(PACKAGE, bad_package); model = bad_package / "model.safetensors"; model.write_bytes(model.read_bytes()[:-1] + b"0")
        bad_cache = directory / "cache"; shutil.copytree(CACHE, bad_cache); shard = bad_cache / "data/chunk-000/file-002.parquet"; shard.write_bytes(shard.read_bytes()[:-1] + b"0")
        check("lineage_model_or_opened_target_source_mutation_fails_closed_with_no_authority", refused(lambda: build(gate6=bad_gate6_path)) and refused(lambda: build(package=bad_package)) and refused(lambda: build(cache=bad_cache)) and not result["visual_processing_performed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {"schema": "worldmodel.round660.cross-task-zero-shot-evaluation-evidence.v1", "round": 660, "gate": 7, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate6_evidence_identity": result["gate6_evidence_identity"], "zero_shot_evaluation_receipt_id": receipt, "zero_shot_episode_count": 20, "zero_shot_transition_count": 7980, "zero_shot_open_count": 1, "one_step_rmse": {name: row["rmse"] for name, row in metrics.items()}, "horizon10_rmse": {name: row["rmse"] for name, row in rollout["10"].items()}, "simultaneous_episode_path_coverage": coverage["simultaneous_episode_path_coverage"], "acceptance": result["acceptance"], "zero_shot_accepted": False, "negative_transfer_detected": True, "negative_transfer_reasons": result["negative_transfer_reasons"], "adaptation_required": True, "raw_test_target_artifact_emitted": False, "retuning_after_open_performed": False, "zero_shot_test_targets_opened": True, "adapted_test_targets_opened": False, "test_metrics_computed": True, "inference_executed": True, "training_executed": False, "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-660-cross-task-zero-shot-evaluation-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-660-cross-task-zero-shot-evaluation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
