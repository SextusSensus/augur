from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CERTIFICATE = ROOT / "data/round-659-external-aloha-blind-evaluation-certificate.json"
POLICY = ROOT / "specs/round659_gate8_blind_test_policy.json"


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from src.variable_scene_reasoning_contract import canonical
    certificate = json.loads(CERTIFICATE.read_text(encoding="utf-8"))
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    checks = []
    def check(name, passed): checks.append({"name": name, "passed": bool(passed)})

    unsigned = dict(certificate); receipt = unsigned.pop("blind_evaluation_receipt_id", None)
    check("blind_certificate_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    check("gate7_calibration_and_training_lineage_are_exact", certificate["gate7_evidence_identity"] == "2d783c67bbc1ae86d925cc7ac803b18423ff3c2174c2e06a2e88b171a348b4e0" and certificate["calibration_receipt_id"] == "f80cb184c7afeb373ea2ff74f85917385dcaf2cf9377dd54dbf4cbd9c09999d1" and certificate["training_receipt_id"] == "c3e3c1b93b6ab91dd64b7391832f29f200b9bc88562c5439e3b2bde0d9d39702")
    check("single_open_covers_exact_committed_test_episodes", certificate["test_open_count"] == 1 and certificate["test_episode_ids"] == [6,8,17,20,33,37,42,47] and certificate["test_transition_count"] == 3192)
    check("opened_input_and_target_commitments_match_precommitment", certificate["opened_test_input_commitment_sha256"] == "1f2aa0e1233239767a6e726ca6334024f5492e9746892e84cb84f0e335b0aedb" and certificate["opened_test_target_commitment_sha256"] == "43126f3859e627472accce247e6a6946dc8adad895edb01270b631a988a94511")
    metrics = certificate["one_step_metrics"]
    check("one_step_sufficient_statistics_recompute_all_rmse_values", all(abs(row["rmse"] - math.sqrt(row["squared_error_sum"] / row["scalar_count"])) < 1e-15 and row["scalar_count"] == 44688 for row in metrics.values()))
    conditioned = metrics["conditioned"]["rmse"]
    check("conditioned_model_beats_persistence_precommitment", conditioned <= policy["one_step"]["conditioned_maximum_fraction_of_persistence"] * metrics["persistence"]["rmse"] and certificate["one_step_acceptance"]["persistence"] is True)
    check("conditioned_model_beats_servo_precommitment", conditioned <= policy["one_step"]["conditioned_maximum_fraction_of_servo"] * metrics["servo"]["rmse"] and certificate["one_step_acceptance"]["servo"] is True)
    check("conditioned_model_beats_state_only_ablation_precommitment", conditioned <= policy["one_step"]["conditioned_maximum_fraction_of_ablation"] * metrics["state_only_ablation"]["rmse"] and certificate["one_step_acceptance"]["state_only_ablation"] is True)
    subgroups = certificate["one_step_subgroup_metrics"]
    check("all_four_subgroups_have_recomputable_conditioned_and_comparator_metrics", set(subgroups) == {"left_arm","left_gripper","right_arm","right_gripper"} and all(abs(row["rmse"] - math.sqrt(row["squared_error_sum"] / row["scalar_count"])) < 1e-15 for group in subgroups.values() for row in group.values()))
    episodes = certificate["one_step_per_episode_rmse"]
    check("all_eight_episode_metrics_are_finite_and_conditioned_wins", set(episodes) == {"6","8","17","20","33","37","42","47"} and all(math.isfinite(value) for row in episodes.values() for value in row.values()) and all(row["conditioned"] < row["persistence"] and row["conditioned"] < row["servo"] and row["conditioned"] < row["state_only_ablation"] for row in episodes.values()))
    rollouts = certificate["rollout_terminal_metrics"]
    check("all_precommitted_rollout_horizons_have_recomputable_metrics", set(rollouts) == {"1","5","10","25"} and all(abs(row["rmse"] - math.sqrt(row["squared_error_sum"] / row["scalar_count"])) < 1e-15 for horizon in rollouts.values() for row in horizon.values()))
    check("horizon10_conditioned_model_beats_persistence_threshold", rollouts["10"]["conditioned"]["rmse"] <= policy["rollout"]["horizon10_conditioned_maximum_fraction_of_persistence"] * rollouts["10"]["persistence"]["rmse"] and certificate["horizon10_acceptance"] is True)
    check("conditioned_model_wins_every_rollout_horizon_against_all_comparators", all(row["conditioned"]["rmse"] < row["persistence"]["rmse"] and row["conditioned"]["rmse"] < row["servo"]["rmse"] and row["conditioned"]["rmse"] < row["state_only_ablation"]["rmse"] for row in rollouts.values()))
    uncertainty = certificate["uncertainty_test_diagnostic"]
    check("uncertainty_is_empirical_bounded_and_makes_no_formal_claim", len(uncertainty["coordinate_coverage"]) == 14 and all(0 <= value <= 1 for value in uncertainty["coordinate_coverage"]) and 0 <= uncertainty["simultaneous_coverage"] <= 1 and uncertainty["uncertainty_label"] == "post_selection_empirical_calibration" and uncertainty["formal_coverage_claim"] is False)
    with tempfile.TemporaryDirectory(prefix="wm659-g8-") as temporary:
        repeat_output = Path(temporary) / "already-exists.json"; repeat_output.write_text("sealed", encoding="utf-8")
        run = subprocess.run([sys.executable, str(ROOT / "evaluate_external_aloha_blind_test.py"), "--output", str(repeat_output)], cwd=ROOT, capture_output=True, text=True, timeout=30)
        check("zero_code_cli_refuses_repeat_opening", run.returncode != 0 and repeat_output.read_text(encoding="utf-8") == "sealed")
    check("accepted_result_emits_no_raw_targets_retuning_visual_or_authority", certificate["status"] == "blind-test-accepted" and certificate["blind_test_accepted"] is True and certificate["raw_test_target_artifact_emitted"] is False and certificate["retuning_after_open_performed"] is False and certificate["test_targets_opened"] is True and certificate["test_metrics_computed"] is True and certificate["visual_processing_performed"] is False and certificate["hardware_dispatch_performed"] is False and certificate["deployment_approved"] is False and certificate["physical_execution_authorized"] is False and not (ROOT / "build/round659-tensors/test-target.npy").exists())
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round659.external-aloha-blind-evaluation-evidence.v1","round":659,"gate":8,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"blind_evaluation_receipt_id":receipt,"test_open_count":certificate["test_open_count"],"test_transition_count":certificate["test_transition_count"],"conditioned_one_step_rmse":conditioned,"persistence_one_step_rmse":metrics["persistence"]["rmse"],"servo_one_step_rmse":metrics["servo"]["rmse"],"state_only_ablation_one_step_rmse":metrics["state_only_ablation"]["rmse"],"horizon10_conditioned_rmse":rollouts["10"]["conditioned"]["rmse"],"horizon25_conditioned_rmse":rollouts["25"]["conditioned"]["rmse"],"simultaneous_empirical_test_coverage":uncertainty["simultaneous_coverage"],"blind_test_accepted":certificate["blind_test_accepted"],"raw_test_target_artifact_emitted":False,"retuning_after_open_performed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-659-external-aloha-blind-evaluation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
