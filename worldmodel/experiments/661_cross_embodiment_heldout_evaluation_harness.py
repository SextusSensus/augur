from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

CERT = ROOT / "data/round-661-cross-embodiment-heldout-evaluation-certificate.json"
BUNDLE = ROOT / "data/round-661-shared-typed-transition-tensors"
CHECKPOINTS = ROOT / "build/round661-checkpoints"


def main() -> int:
    certificate = json.loads(CERT.read_text(encoding="utf-8"))
    checks: list[dict[str, object]] = []

    def check(name: str, passed: object) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    unsigned = dict(certificate)
    receipt = unsigned.pop("heldout_evaluation_receipt_id", None)
    check("certificate_is_content_addressed", certificate.get("schema") == "worldmodel.round661.cross-embodiment-heldout-evaluation-certificate.v1" and receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    check("gate7_and_frozen_policy_lineage_are_exact", certificate.get("gate7_evidence_identity") == "b9d87b25e9c801bfee9e676d6fb9e0c414456756222857cad8bbdd301d2b5dd8" and certificate.get("gate7_receipt_id") == "5b2de89e9e44eb7a273e8c99a06c79c702c35cc669c32e285c9d08b07d99f0fe" and certificate.get("policy_sha256") == "9329d32ec0483a096ae3f02b101631fba40522c538fa8a55126c3d1718458239")
    heldout, stress = certificate["roles"]["droid_heldout_task_test"], certificate["roles"]["droid_stress"]
    check("heldout_task_role_opens_once_with_exact_cardinality", certificate["heldout_task_target_open_count"] == heldout["target_open_count"] == 1 and heldout["episode_count"] == 8 and heldout["transition_count"] == 2509)
    check("stress_role_opens_once_with_exact_cardinality", certificate["stress_target_open_count"] == stress["target_open_count"] == 1 and stress["episode_count"] == 57 and stress["transition_count"] == 16946)
    check("both_opened_roles_bind_precommitted_target_hashes", heldout["target_commitment_sha256"] == "d194f4626d6807d7b880963b3f7000e09ee95721b941f16c53f1dded3fac950e" and stress["target_commitment_sha256"] == "c0ebfdd548e7a73d1ff320eab5cd46fd449c14e46e1c078e7b6a445a9f9ec078")
    model_names = {"source_conditioned", "source_state_only", "adapted_shared", "target_from_scratch_specialist", "target_state_only_specialist", "persistence", "target_train_servo", "adapted_action_permuted"}
    check("one_step_metrics_cover_all_frozen_models_baselines_and_intervention", set(heldout["aggregate_one_step"]) == set(stress["aggregate_one_step"]) == model_names)
    check("all_one_step_metrics_are_finite", all(math.isfinite(float(value)) for role in (heldout, stress) for metrics in role["aggregate_one_step"].values() for value in metrics.values()))
    check("episode_and_task_subgroups_are_complete", len(heldout["per_episode_one_step"]) == 8 and len(heldout["per_task_one_step"]) == 8 and len(stress["per_episode_one_step"]) == 57 and len(stress["per_task_one_step"]) == 4)
    check("all_preregistered_rollout_horizons_are_computed", set(heldout["rollout"]) == set(stress["rollout"]) == {"1", "5", "10", "25"} and all(row["eligible_start_count"] > 0 for role in (heldout, stress) for row in role["rollout"].values()))
    check("all_rollout_metrics_are_finite", all(math.isfinite(float(value)) for role in (heldout, stress) for horizon in role["rollout"].values() for metrics in horizon["models"].values() for value in metrics.values()))
    check("source_conformal_radius_is_diagnostic_not_misapplied_to_adapted_model", heldout["conformal"]["reference_model"] == stress["conformal"]["reference_model"] == "source_conditioned" and heldout["conformal"]["reference_zero_shot_calibration_radius"] == stress["conformal"]["reference_zero_shot_calibration_radius"] == 2.6409729719161987 and heldout["conformal"]["adapted_scores_evaluated_against_reference_radius_diagnostic_only"] and stress["conformal"]["adapted_scores_evaluated_against_reference_radius_diagnostic_only"] and not heldout["conformal"]["formal_adapted_coverage_claim"] and not stress["conformal"]["formal_adapted_coverage_claim"] and heldout["conformal"]["empirical_episode_coverage_diagnostic"] == 1.0 and abs(stress["conformal"]["empirical_episode_coverage_diagnostic"] - 56 / 57) < 1e-15)
    metric = heldout["aggregate_one_step"]
    roll10 = heldout["rollout"]["10"]["models"]
    adapted, persistence, servo, scratch, state, permuted = (metric[name]["normalized_rmse"] for name in ("adapted_shared", "persistence", "target_train_servo", "target_from_scratch_specialist", "target_state_only_specialist", "adapted_action_permuted"))
    criteria = certificate["heldout_acceptance_criteria"]
    recomputed = {"beats_persistence": adapted <= .95 * persistence, "beats_target_train_servo": adapted <= .98 * servo, "competitive_with_target_scratch": adapted <= 1.05 * scratch, "beats_target_state_only": adapted <= .9 * state, "action_permutation_increases_error": permuted >= 1.01 * adapted, "horizon10_beats_persistence": roll10["adapted_shared"]["normalized_rmse"] <= .98 * roll10["persistence"]["normalized_rmse"]}
    check("heldout_acceptance_is_recomputed_from_frozen_thresholds", criteria == recomputed and certificate["heldout_accepted"] == all(recomputed.values()))
    check("mixed_result_and_rejection_are_reported_honestly", certificate["status"] == "heldout_rejected" and not certificate["heldout_accepted"] and criteria["beats_persistence"] and criteria["beats_target_state_only"] and criteria["action_permutation_increases_error"] and criteria["horizon10_beats_persistence"] and not criteria["beats_target_train_servo"] and not criteria["competitive_with_target_scratch"])
    negative = certificate["negative_transfer"]
    check("negative_transfer_against_target_specialist_is_mandatorily_reported", certificate["negative_transfer_detected"] and negative["adapted_exceeds_target_specialist"] == (adapted > 1.05 * scratch) and negative["adapted_horizon10_exceeds_persistence"] == (roll10["adapted_shared"]["normalized_rmse"] > roll10["persistence"]["normalized_rmse"]))
    checkpoint_files = {"source_conditioned": "round661-source-conditioned.safetensors", "source_state_only": "round661-source-state-only.safetensors", "adapted_shared": "round661-adapted-shared.safetensors", "target_from_scratch_specialist": "round661-target-from-scratch.safetensors", "target_state_only_specialist": "round661-target-state-only.safetensors"}
    check("all_evaluated_checkpoints_remain_exact", all(hashlib.sha256((CHECKPOINTS / filename).read_bytes()).hexdigest() == certificate["checkpoint_sha256"][name] for name, filename in checkpoint_files.items()))
    help_run = subprocess.run([sys.executable, str(ROOT / "evaluate_cross_embodiment_heldout.py"), "--help"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    check("targets_remain_nonmaterialized_and_authority_closed", help_run.returncode == 0 and certificate["raw_target_artifact_emitted"] is False and not any((BUNDLE / name).exists() for name in ("droid-calibration-target-residual.npy", "droid-heldout-task-test-target-residual.npy", "droid-stress-target-residual.npy")) and certificate["retry_count"] == 0 and not certificate["retuning_performed"] and not certificate["training_executed"] and certificate["inference_executed"] and not certificate["visual_processing_performed"] and not certificate["hardware_dispatch_performed"] and not certificate["deployment_approved"] and not certificate["physical_execution_authorized"])

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round661.cross-embodiment-heldout-evaluation-evidence.v1",
        "round": 661, "gate": 8, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "gate7_evidence_identity": certificate["gate7_evidence_identity"], "heldout_evaluation_receipt_id": receipt,
        "heldout_accepted": certificate["heldout_accepted"], "negative_transfer_detected": certificate["negative_transfer_detected"],
        "adapted_normalized_rmse": adapted, "persistence_normalized_rmse": persistence,
        "servo_normalized_rmse": servo, "target_scratch_normalized_rmse": scratch,
        "adapted_horizon10_normalized_rmse": roll10["adapted_shared"]["normalized_rmse"],
        "persistence_horizon10_normalized_rmse": roll10["persistence"]["normalized_rmse"],
        "heldout_task_target_open_count": 1, "stress_target_open_count": 1,
        "raw_target_artifact_emitted": False, "retuning_performed": False,
        "visual_processing_performed": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-661-cross-embodiment-heldout-evaluation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
