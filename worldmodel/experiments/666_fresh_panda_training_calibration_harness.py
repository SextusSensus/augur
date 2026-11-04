from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.variable_scene_reasoning_contract import canonical


GATE4 = ROOT / "data/round-666-training-calibration-execution-preregistration-evidence.json"
RESULT = ROOT / "data/round-666-fresh-panda-training-calibration.json"
MODELS = ROOT / "data/round666-panda-push-models"
RECEIPT_ID = "daee8ab3dcdea7c8f887e91b759d31f4455ee470085cf1cf13f09f92b04d680f"
GATE4_ID = "2604459f7a413bd97e15facc044985900a3d1209785d1f164323dabefbed479e"
EXPECTED_CHECKPOINTS = {
    "hybrid_residual": "146830ade027285192de44bb64571d4f432782bdd11663a8fe4176983fa09e73",
    "learned_only": "e5c486ecf13bd30916e6ea6cd1298c7317de1d05a891d6b19f87b78141f0cc7e",
    "state_only": "a2b16c3b1331a3d0b550d69bb12e6faca4d4c56259ffb556eda551c2323d7f8f",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    checkpoint_paths = tuple(MODELS / result["checkpoints"][name]["path"] for name in EXPECTED_CHECKPOINTS)
    linear_path = MODELS / result["linear_residual_artifact"]["path"]
    inputs = (GATE4, RESULT, *checkpoint_paths, linear_path)
    before = {str(path): sha256(path) for path in inputs}
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("gate4_execution_authorization_is_exact", result["gate4_evidence_identity"] == GATE4_ID)
    check("training_calibration_receipt_is_exact", result["training_calibration_receipt_id"] == RECEIPT_ID)
    unsigned = dict(result)
    stored_receipt = unsigned.pop("training_calibration_receipt_id")
    check("complete_result_is_content_addressed", stored_receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    check("three_models_were_trained", result["models_trained"] == 3 and set(result["checkpoints"]) == set(EXPECTED_CHECKPOINTS))
    check("runtime_optimizer_total_is_exact", result["optimizer_steps_completed_runtime"] == 3000)
    check("each_model_completed_exact_runtime_budget", all(result["training_losses"][name]["optimizer_steps_completed"] == 1000 for name in EXPECTED_CHECKPOINTS))
    check("losses_decreased_for_all_models", all(result["training_losses"][name]["final_full_total_loss"] < result["training_losses"][name]["first_minibatch_total_loss"] for name in EXPECTED_CHECKPOINTS))
    check("final_checkpoint_hashes_are_exact", {name: result["checkpoints"][name]["sha256"] for name in EXPECTED_CHECKPOINTS} == EXPECTED_CHECKPOINTS)
    check("checkpoint_files_match_certificates", all(sha256(MODELS / result["checkpoints"][name]["path"]) == EXPECTED_CHECKPOINTS[name] for name in EXPECTED_CHECKPOINTS))
    check("train_only_linear_baseline_is_content_addressed", sha256(linear_path) == result["linear_residual_artifact"]["sha256"] == "78377d0697fc6fca398097c328246fced54052c385123154a5f127c45cbffc2b")
    check("checkpoints_preceded_calibration", result["checkpoint_hashes_finalized_before_calibration"])
    check("fresh_calibration_commitment_is_exact", result["calibration"]["target_commitment"] == "a3edad87212ca1b0b6095b0df7b4d914059d36a17f7972498bf5a4ef0243d3d3")
    check("finite_sample_calibration_is_complete", result["calibration"]["episode_count"] == result["calibration"]["score_count"] == 48 and result["calibration"]["finite_sample_rank"] == 45 and result["calibration"]["empirical_episode_coverage"] >= 0.9)
    check("no_retry_or_checkpoint_selection_occurred", result["retry_count"] == 0 and not result["checkpoint_selection_performed"])
    check("only_calibration_targets_are_open", result["calibration_targets_opened"] and not result["heldout_targets_opened"] and not result["stress_targets_opened"])

    with tempfile.TemporaryDirectory(prefix="wm666-g5-") as temporary:
        temp_root = Path(temporary)
        replay_models = temp_root / "models"
        replay_result = temp_root / "result.json"
        run = subprocess.run(
            [
                sys.executable,
                str(ROOT / "train_and_calibrate_fresh_panda.py"),
                "--output-dir",
                str(replay_models),
                "--output",
                str(replay_result),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        replay = json.loads(replay_result.read_text(encoding="utf-8")) if replay_result.exists() else {}
        check(
            "full_training_replay_is_byte_identical_inputs_immutable_and_no_authority_claimed",
            run.returncode == 0
            and replay_result.read_bytes() == RESULT.read_bytes()
            and all((replay_models / path.name).read_bytes() == path.read_bytes() for path in (*checkpoint_paths, linear_path))
            and replay == result
            and before == {str(path): sha256(path) for path in inputs}
            and not result["hardware_dispatch_performed"]
            and not result["deployment_approved"]
            and not result["physical_execution_authorized"],
        )

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round666.fresh-panda-training-calibration-evidence.v1",
        "round": 666,
        "gate": 5,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate4_evidence_identity": GATE4_ID,
        "training_calibration_receipt_id": RECEIPT_ID,
        "optimizer_steps_completed_runtime": 3000,
        "calibration_empirical_episode_coverage": result["calibration"]["empirical_episode_coverage"],
        "calibration_targets_opened": True,
        "heldout_targets_opened": False,
        "stress_targets_opened": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-666-fresh-panda-training-calibration-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
