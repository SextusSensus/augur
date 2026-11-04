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

CERT = ROOT / "data/round-661-cross-embodiment-target-adaptation-certificate.json"
BUNDLE = ROOT / "data/round-661-shared-typed-transition-tensors"
CHECKPOINTS = ROOT / "build/round661-checkpoints"


def main() -> int:
    from safetensors import safe_open
    from safetensors.torch import load_file

    certificate = json.loads(CERT.read_text(encoding="utf-8"))
    checks: list[dict[str, object]] = []

    def check(name: str, passed: object) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    unsigned = dict(certificate)
    receipt = unsigned.pop("target_adaptation_receipt_id", None)
    check("certificate_is_content_addressed", certificate.get("schema") == "worldmodel.round661.cross-embodiment-target-adaptation-certificate.v1" and receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    check("gate6_negative_result_lineage_is_exact", certificate.get("gate6_evidence_identity") == "1ad8442fa4dc966b8b95e3df20a15b31039e8842aa99b4edae39656116292aa6" and certificate.get("gate6_receipt_id") == "dd5af50bbe7ed5768ea7307796d65b5d95261a67256553cc9c1950df58b5b2cb" and certificate.get("trigger") == "zero_shot_failed_adaptation_required")
    training = certificate["target_training"]
    check("only_precommitted_target_train_role_is_consumed", training["only_role"] == "droid_target_train" and training["rows"] == 9831 and training["episode_count"] == 27)
    check("exactly_three_frozen_models_complete_bounded_steps", training["models_trained"] == 3 and training["optimizer_steps_completed"] == 1404 and set(training["runs"]) == {"adapted_shared", "target_from_scratch_specialist", "target_state_only_specialist"} and all(row["epochs_completed"] == 12 and row["optimizer_steps"] == 468 for row in training["runs"].values()))
    check("fixed_initialization_seeds_are_retained", training["runs"]["adapted_shared"]["seed"] == 66101 and training["runs"]["target_from_scratch_specialist"]["seed"] == 66121 and training["runs"]["target_state_only_specialist"]["seed"] == 66122)
    check("all_target_training_losses_are_finite", all(math.isfinite(row["final_normalized_train_mse"]) for row in training["runs"].values()))
    expected = {
        "adapted_shared": ("round661-adapted-shared.safetensors", False, "frozen_source_action_conditioned"),
        "target_from_scratch_specialist": ("round661-target-from-scratch.safetensors", False, "seeded_from_scratch"),
        "target_state_only_specialist": ("round661-target-state-only.safetensors", True, "seeded_from_scratch_action_masked"),
    }
    exact = True
    architecture = True
    lineage = True
    for model_id, (filename, state_only, initialization) in expected.items():
        path = CHECKPOINTS / filename
        row = certificate["checkpoints"][model_id]
        state = load_file(str(path), device="cpu")
        model = build_typed_token_dynamics(state_only=state_only)
        with safe_open(str(path), framework="pt", device="cpu") as handle:
            metadata = handle.metadata()
        exact &= path.is_file() and row["file"] == filename and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"] and path.stat().st_size == row["bytes"]
        architecture &= set(state) == set(model.state_dict()) and sum(value.numel() for value in state.values()) == 17697
        lineage &= row["initialization"] == initialization and metadata.get("initialization") == initialization and metadata.get("model_id") == model_id and metadata.get("gate6_receipt") == certificate["gate6_receipt_id"]
    check("three_target_checkpoints_have_exact_hashes_and_sizes", exact)
    check("all_target_models_retain_the_frozen_architecture", architecture)
    check("adapted_scratch_and_state_only_initialization_lineage_is_explicit", lineage)
    servo = certificate["target_train_servo"]
    check("target_train_servo_is_zero_intercept_clipped_and_finite", servo["fit_role"] == "droid_target_train" and servo["zero_intercept"] and servo["gain_clip"] == [-2.0, 2.0] and len(servo["per_coordinate_gain"]) == 7 and all(math.isfinite(value) and -2.0 <= value <= 2.0 for value in servo["per_coordinate_gain"]) and math.isfinite(servo["target_train_normalized_rmse"]))
    check("all_frozen_target_inputs_remain_byte_exact", all((BUNDLE / name).is_file() and hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() == digest for name, digest in certificate["target_tensor_sha256"].items()))
    check("calibration_is_not_reopened", certificate["calibration_targets_reopened"] is False)
    check("heldout_task_and_stress_targets_remain_sealed", certificate["heldout_task_targets_opened"] is False and certificate["stress_targets_opened"] is False and not any((BUNDLE / name).exists() for name in ("droid-calibration-target-residual.npy", "droid-heldout-task-test-target-residual.npy", "droid-stress-target-residual.npy")))
    check("no_retry_selection_or_heldout_inference_occurs", certificate["retry_count"] == 0 and certificate["retuning_performed"] is False and certificate["heldout_metrics_computed"] is False and certificate["inference_executed"] is False)
    help_run = subprocess.run([sys.executable, str(ROOT / "adapt_cross_embodiment_target.py"), "--help"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    check("zero_code_conditional_adaptation_entrypoint_is_available", help_run.returncode == 0 and "one authorized" in help_run.stdout)
    check("claim_boundary_and_authority_remain_closed", certificate["training_executed"] and not certificate["visual_processing_performed"] and not certificate["hardware_dispatch_performed"] and not certificate["deployment_approved"] and not certificate["physical_execution_authorized"])

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round661.cross-embodiment-target-adaptation-evidence.v1",
        "round": 661, "gate": 7, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "gate6_evidence_identity": certificate["gate6_evidence_identity"],
        "target_adaptation_receipt_id": receipt,
        "optimizer_steps_completed": training["optimizer_steps_completed"],
        "checkpoint_sha256": {name: row["sha256"] for name, row in certificate["checkpoints"].items()},
        "calibration_targets_reopened": False, "heldout_task_targets_opened": False,
        "stress_targets_opened": False, "heldout_metrics_computed": False,
        "visual_processing_performed": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-661-cross-embodiment-target-adaptation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
