from __future__ import annotations

import hashlib
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_aloha_checkpoint_calibration import ExternalAlohaCheckpointCalibrationError, calibrate_external_aloha_checkpoint
from src.variable_scene_reasoning_contract import canonical

GATE6 = ROOT / "data/round-659-external-aloha-neural-training-evidence.json"
TRAINING = ROOT / "data/round-659-external-aloha-neural-training-certificate.json"
OBJECTIVE = ROOT / "data/round-659-external-aloha-training-objective-certificate.json"
POLICY = ROOT / "specs/round659_gate7_checkpoint_calibration_policy.json"
BUNDLE = ROOT / "build/round659-tensors"
CHECKPOINT = ROOT / "build/round659-checkpoints/selected-aloha-residual-mlp.safetensors"
CERTIFICATE = ROOT / "data/round-659-external-aloha-checkpoint-calibration-certificate.json"


def build(**overrides):
    values = {"gate6_evidence_path": GATE6, "training_certificate_path": TRAINING, "objective_certificate_path": OBJECTIVE, "policy_path": POLICY, "bundle_root": BUNDLE, "checkpoint_path": CHECKPOINT}
    values.update(overrides)
    return calibrate_external_aloha_checkpoint(**values)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalAlohaCheckpointCalibrationError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    result = build()
    stored = json.loads(CERTIFICATE.read_text(encoding="utf-8"))
    checks = []
    def check(name, passed): checks.append({"name": name, "passed": bool(passed)})

    check("certificate_rebuild_is_exact", result == stored)
    unsigned = dict(result); receipt = unsigned.pop("calibration_receipt_id")
    check("calibration_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    check("gate6_training_and_checkpoint_lineage_are_exact", result["gate6_evidence_identity"] == "f1785bdab7af78a66ba355daa62d2bde137761751c60a13e235c0127bff768e2" and result["training_receipt_id"] == "c3e3c1b93b6ab91dd64b7391832f29f200b9bc88562c5439e3b2bde0d9d39702" and result["checkpoint_identity"]["sha256"] == "f466acf27c3e7e25dc22aea954af6157df5161efe722980900a824efe792770f")
    check("calibration_uses_exactly_2793_rows_and_14_coordinates", result["calibration_rows"] == 2793 and result["coordinate_count"] == 14)
    expected_order = min(2793, math.ceil((2793 + 1) * (1 - 0.1 / 14)))
    check("bonferroni_order_statistic_is_exact", result["miscoverage_alpha"] == 0.1 and result["coordinate_miscoverage_alpha"] == 0.1 / 14 and result["order_statistic_one_based"] == expected_order == 2775)
    check("all_coordinate_radii_are_finite_nonnegative", len(result["coordinate_radii"]) == 14 and all(math.isfinite(value) and value >= 0 for value in result["coordinate_radii"]))
    target_coverage = expected_order / 2793
    check("coordinate_empirical_coverage_matches_order_statistic", all(abs(value - target_coverage) < 1e-15 for value in result["coordinate_empirical_coverage"]))
    check("simultaneous_empirical_coverage_is_bounded_and_reported", 0 <= result["simultaneous_empirical_coverage"] <= 1 and abs(result["simultaneous_empirical_coverage"] - 0.9240959541711421) < 1e-15)
    summary = result["calibration_error_summary"]
    check("error_summary_is_finite_complete_and_matches_gate6", math.isfinite(summary["native_rmse"]) and math.isfinite(summary["native_mae"]) and len(summary["rmse_by_coordinate"]) == len(summary["mae_by_coordinate"]) == 14 and summary["maximum_absolute_error"] >= max(result["coordinate_radii"]) and abs(summary["native_rmse"] - 0.0004975461717266651) < 1e-12)
    check("normalization_is_train_only_and_test_statistics_are_excluded", result["normalization"]["source_role"] == "train" and result["normalization"]["test_statistics_used"] is False)
    check("post_selection_boundary_is_explicit_and_nonclaiming", result["uncertainty_label"] == "post_selection_empirical_calibration" and result["same_calibration_role_used_for_seed_selection"] is True and result["untouched_split_conformal_guarantee"] is False and result["independent_calibration_required_for_formal_guarantee"] is True)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in (GATE6, TRAINING, OBJECTIVE, POLICY, CHECKPOINT, BUNDLE / "calibration-input.npy", BUNDLE / "calibration-target.npy")}
    check("repeat_calibration_is_deterministic_and_inputs_are_immutable", build() == result and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in before})
    with tempfile.TemporaryDirectory(prefix="wm659-g7-") as temporary:
        root = Path(temporary)
        bad_policy = json.loads(POLICY.read_text()); bad_policy["selection_reuse_boundary"]["untouched_split_conformal_guarantee"] = True
        bad_policy_path = root / "policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        bad_gate6 = json.loads(GATE6.read_text()); bad_gate6["test_targets_opened"] = True
        bad_gate6_path = root / "gate6.json"; bad_gate6_path.write_bytes(canonical(bad_gate6))
        check("overclaiming_policy_and_stale_gate6_fail_closed", refused(lambda: build(policy_path=bad_policy_path)) and refused(lambda: build(gate6_evidence_path=bad_gate6_path)))
        bad_checkpoint = root / "checkpoint.safetensors"; shutil.copy2(CHECKPOINT, bad_checkpoint); payload = bytearray(bad_checkpoint.read_bytes()); payload[-1] ^= 1; bad_checkpoint.write_bytes(payload)
        check("checkpoint_substitution_fails_closed", refused(lambda: build(checkpoint_path=bad_checkpoint)))
        bad_bundle = root / "bundle"; shutil.copytree(BUNDLE, bad_bundle); (bad_bundle / "test-target.npy").write_bytes(b"forbidden")
        check("test_target_presence_fails_closed", refused(lambda: build(bundle_root=bad_bundle)))
    check("test_visual_hardware_deployment_and_authority_remain_closed", result["test_input_rows_read"] == result["test_target_rows_read"] == 0 and result["test_targets_opened"] is False and result["test_metrics_computed"] is False and result["visual_processing_performed"] is False and result["hardware_dispatch_performed"] is False and result["deployment_approved"] is False and result["physical_execution_authorized"] is False)
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round659.external-aloha-checkpoint-calibration-evidence.v1","round":659,"gate":7,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate6_evidence_identity":result["gate6_evidence_identity"],"calibration_receipt_id":receipt,"checkpoint_sha256":result["checkpoint_identity"]["sha256"],"calibration_rows":result["calibration_rows"],"coordinate_count":result["coordinate_count"],"simultaneous_empirical_coverage":result["simultaneous_empirical_coverage"],"uncertainty_label":result["uncertainty_label"],"untouched_split_conformal_guarantee":False,"test_rows_read":0,"test_targets_opened":False,"test_metrics_computed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-659-external-aloha-checkpoint-calibration-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
