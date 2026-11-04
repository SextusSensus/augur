from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.typed_token_dynamics import build_typed_token_dynamics
from src.variable_scene_reasoning_contract import canonical

CERT = ROOT / "data/round-661-cross-embodiment-source-training-zero-shot-certificate.json"
POLICY = ROOT / "specs/round661_gate5_cross_embodiment_evaluation_policy.json"
ROLES = ROOT / "data/round-661-droid-task-role-commitment.json"
BUNDLE = ROOT / "data/round-661-shared-typed-transition-tensors"
CHECKPOINTS = ROOT / "build/round661-checkpoints"


def main() -> int:
    import torch
    from safetensors import safe_open
    from safetensors.torch import load_file

    certificate = json.loads(CERT.read_text(encoding="utf-8"))
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    roles = json.loads(ROLES.read_text(encoding="utf-8"))
    checks: list[dict[str, object]] = []

    def check(name: str, passed: object) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    unsigned = dict(certificate)
    receipt = unsigned.pop("source_training_zero_shot_receipt_id", None)
    check("certificate_is_content_addressed_and_binds_gate5", certificate.get("schema") == "worldmodel.round661.cross-embodiment-source-training-zero-shot-certificate.v1" and receipt == hashlib.sha256(canonical(unsigned)).hexdigest() and certificate.get("preregistration_receipt_id") == "dbae39978a3915679e0f3991978697ece224d195241a97bc9db6485dd1ce9080" and certificate.get("preregistration_evidence_identity") == "ec42729b964846f9c305c13c56a9be059314d075549cc3cd014c5a33fa44f289")
    source = certificate["source_training"]
    check("exactly_two_aloha_only_models_complete_frozen_budget", source["only_role"] == "aloha_source_train" and source["rows"] == 13965 and source["models_trained"] == 2 and source["optimizer_steps_completed"] == 1100 and source["conditioned"]["optimizer_steps"] == source["state_only"]["optimizer_steps"] == 550 and source["conditioned"]["epochs_completed"] == source["state_only"]["epochs_completed"] == 10)
    check("training_losses_are_finite", math.isfinite(source["conditioned"]["final_normalized_train_mse"]) and math.isfinite(source["state_only"]["final_normalized_train_mse"]))
    checkpoint_ok = True
    for name, filename, state_only in (("conditioned", "round661-source-conditioned.safetensors", False), ("state_only", "round661-source-state-only.safetensors", True)):
        path = CHECKPOINTS / filename
        row = certificate["checkpoints"][name]
        model = build_typed_token_dynamics(state_only=state_only)
        state = load_file(str(path), device="cpu")
        with safe_open(str(path), framework="pt", device="cpu") as handle:
            metadata = handle.metadata()
        checkpoint_ok &= path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"] and path.stat().st_size == row["bytes"] and set(state) == set(model.state_dict()) and sum(value.numel() for value in state.values()) == 17697 and metadata.get("preregistration_receipt") == certificate["preregistration_receipt_id"] and metadata.get("state_only") == str(state_only).lower()
    check("both_frozen_checkpoints_are_exact_typed_models", checkpoint_ok)
    normalization = certificate["normalization"]
    check("normalization_is_source_only_and_droid_scales_are_fixed", len(normalization["aloha_input_mean"]) == len(normalization["aloha_input_std"]) == 28 and len(normalization["aloha_target_std"]) == 14 and normalization["droid_fixed_target_scales"] == [0.02, 0.02, 0.02, 0.1, 0.1, 0.1, 0.1] and normalization["droid_statistics_fitted"] is False and min(normalization["aloha_input_std"] + normalization["aloha_target_std"]) >= 0.000001)
    calibration = certificate["zero_shot_calibration"]
    check("calibration_opened_exactly_one_precommitted_eight_episode_role", calibration["role"] == "droid_calibration" and calibration["target_open_count"] == 1 and calibration["episode_count"] == 8 and calibration["transition_count"] == 2826 and calibration["target_commitment_sha256"] == roles["roles"]["calibration"]["target_commitment_sha256"])
    metrics = calibration["aggregate_metrics"]
    check("all_required_zero_shot_models_and_metrics_are_finite", set(metrics) == {"conditioned", "state_only", "persistence", "action_permuted"} and all(math.isfinite(float(value)) for row in metrics.values() for value in row.values()))
    check("native_metric_groups_episode_and_task_reports_are_complete", all(set(row) == {"normalized_rmse", "normalized_mae", "translation_rmse_metres", "orientation_rmse_wrapped_radians", "gripper_rmse_normalized"} for row in metrics.values()) and len(calibration["per_episode_metrics"]) == 8 and len(calibration["per_task_metrics"]) == 8)
    scores = calibration["episode_conformal_scores"]
    check("whole_episode_conformal_rank_eight_is_recomputed", len(scores) == 8 and calibration["conformal_rank"] == 8 and calibration["conformal_normalized_radius"] == max(row["score"] for row in scores) and all(math.isfinite(row["score"]) and row["score"] >= 0 for row in scores))
    criteria = calibration["acceptance_criteria"]
    c, p, s, a = (metrics[name]["normalized_rmse"] for name in ("conditioned", "persistence", "state_only", "action_permuted"))
    check("acceptance_criteria_are_recomputed_not_asserted", criteria["all_metrics_finite"] and criteria["beats_persistence"] == (c <= 0.95 * p) and criteria["beats_state_only"] == (c <= 0.95 * s) and criteria["action_permutation_increases_error"] == (a >= 1.01 * c) and calibration["accepted"] == all(criteria.values()))
    check("negative_zero_shot_result_is_reported_and_activates_adaptation", certificate["status"] == "zero_shot_failed_adaptation_required" and calibration["accepted"] is False and certificate["conditional_adaptation_required"] is True and criteria["beats_persistence"] is False and criteria["action_permutation_increases_error"] is False)
    check("persistence_failure_is_quantitatively_visible", c == 1.1229466946230133 and p == 0.17630842839721933 and c > 6.0 * p)
    source_hashes = certificate["source_tensor_sha256"]
    check("all_frozen_inputs_remain_byte_exact", all((BUNDLE / name).is_file() and hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() == digest for name, digest in source_hashes.items()))
    check("no_calibration_heldout_or_stress_target_artifact_was_emitted", not any((BUNDLE / name).exists() for name in ("droid-calibration-target-residual.npy", "droid-heldout-task-test-target-residual.npy", "droid-stress-target-residual.npy")) and certificate["calibration_target_artifact_emitted"] is False and certificate["heldout_task_targets_opened"] is False and certificate["stress_targets_opened"] is False)
    help_run = subprocess.run([sys.executable, str(ROOT / "train_cross_embodiment_source.py"), "--help"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    check("zero_code_training_entrypoint_is_available", help_run.returncode == 0 and "DROID calibration once" in help_run.stdout)
    check("claim_boundary_and_authority_remain_closed", certificate["training_executed"] and certificate["inference_executed"] and not certificate["heldout_metrics_computed"] and not certificate["retuning_performed"] and not certificate["visual_processing_performed"] and not certificate["hardware_dispatch_performed"] and not certificate["deployment_approved"] and not certificate["physical_execution_authorized"])

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round661.cross-embodiment-source-training-zero-shot-evidence.v1",
        "round": 661, "gate": 6, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "source_training_zero_shot_receipt_id": receipt,
        "source_conditioned_checkpoint_sha256": certificate["checkpoints"]["conditioned"]["sha256"],
        "source_state_only_checkpoint_sha256": certificate["checkpoints"]["state_only"]["sha256"],
        "source_optimizer_steps_completed": 1100,
        "calibration_target_open_count": 1,
        "zero_shot_accepted": calibration["accepted"],
        "conditional_adaptation_required": certificate["conditional_adaptation_required"],
        "conditioned_normalized_rmse": c, "persistence_normalized_rmse": p,
        "heldout_task_targets_opened": False, "stress_targets_opened": False,
        "visual_processing_performed": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-661-cross-embodiment-source-training-zero-shot-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
