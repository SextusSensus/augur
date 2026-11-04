from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cross_task_episode_conformal_calibration import CrossTaskEpisodeConformalCalibrationError, calibrate_cross_task_episode_conformal
from src.variable_scene_reasoning_contract import canonical

GATE5 = ROOT / "data/round-660-cross-task-evaluation-preregistration-evidence.json"
PREREG = ROOT / "data/round-660-cross-task-evaluation-preregistration-certificate.json"
TENSORS = ROOT / "data/round-660-external-insertion-tensorization-certificate.json"
PACKAGE = ROOT / "examples/round659_external_aloha_training/package"
BUNDLE = ROOT / "build/round660-tensors"


def build(gate5: Path = GATE5, prereg: Path = PREREG, tensors: Path = TENSORS, package: Path = PACKAGE, bundle: Path = BUNDLE):
    return calibrate_cross_task_episode_conformal(gate5, prereg, tensors, package, bundle)


def refused(function) -> bool:
    try:
        function()
        return False
    except (CrossTaskEpisodeConformalCalibrationError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    package_files = sorted(PACKAGE.glob("*")); calibration_files = sorted(BUNDLE.glob("independent_calibration-*.npy"))
    inputs = [GATE5, PREREG, TENSORS, *package_files, *calibration_files]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build(); checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate5_preregistration_evidence_and_receipt_are_exact", result["gate5_evidence_identity"] == "03b565ed740926f313f8e18e734313ccec5c2fe67991fec835d865d7a24953fc" and result["evaluation_preregistration_receipt_id"] == "ee8de41532af4b560836bd22b56a58eb886151dcc3ea4a261770aced65bb51b7")
    check("tensorization_and_frozen_package_lineage_are_exact", result["cross_task_tensorization_receipt_id"] == "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072" and result["frozen_zero_shot_package_receipt_id"] == "5a7ba0d4981ad0d6c401224997af2390f41d71c08208df66d22d3dcaeadec6e9" and result["frozen_conditioned_checkpoint_sha256"] == "f466acf27c3e7e25dc22aea954af6157df5161efe722980900a824efe792770f")
    check("calibration_tensor_hashes_are_bound_to_gate4", result["calibration_input_sha256"] == "7b64a76dd511736f036b54117253de17b2ae9bc5eee85e50703a4b25f0d01235" and result["calibration_target_sha256"] == "d60b3c08ff0970bfcebe5ddcb54b96aee29422c3ef2affb917527da88c7a9caa")
    check("exact_ten_independent_episodes_and_3990_transitions_are_opened", result["calibration_episode_ids"] == [2, 9, 12, 21, 34, 35, 39, 40, 45, 48] and result["calibration_episode_count"] == 10 and result["calibration_transition_count"] == 3990 and result["calibration_open_count"] == 1)
    check("frozen_model_inference_runs_without_training_or_retuning", result["inference_executed"] and not result["training_executed"] and not result["retuning_performed"] and result["deterministic_replay_is_not_an_additional_scientific_open"])
    check("aggregate_calibration_rmse_and_mae_are_finite_and_exact", math.isclose(result["calibration_rmse"], 0.06925732841020378, rel_tol=0, abs_tol=1e-15) and math.isclose(result["calibration_mae"], 0.03454071356382596, rel_tol=0, abs_tol=1e-15))
    check("all_ten_per_episode_metrics_are_finite_and_role_exact", set(map(int, result["per_episode_rmse"].keys())) == set(result["calibration_episode_ids"]) and all(math.isfinite(value) and value >= 0 for value in result["per_episode_rmse"].values()))
    coordinate_scores = np.asarray(result["episode_coordinate_path_scores"], dtype=np.float64); simultaneous_scores = np.asarray(result["episode_simultaneous_path_scores"], dtype=np.float64)
    check("episode_path_score_arrays_are_finite_and_complete", coordinate_scores.shape == (10, 14) and simultaneous_scores.shape == (10,) and np.isfinite(coordinate_scores).all() and np.isfinite(simultaneous_scores).all() and np.all(coordinate_scores >= 0) and np.all(simultaneous_scores >= 0))
    coordinate_radii = np.asarray(result["coordinate_path_radii"], dtype=np.float64)
    check("coordinate_path_radii_are_rank_ten_episode_maxima", coordinate_radii.shape == (14,) and np.array_equal(coordinate_radii, np.sort(coordinate_scores, axis=0)[9]))
    base = np.asarray(result["simultaneous_scale_coordinate_radii"], dtype=np.float64); simultaneous_radii = np.asarray(result["simultaneous_path_radii"], dtype=np.float64)
    check("simultaneous_path_radius_uses_rank_ten_scaled_maximum", math.isclose(result["simultaneous_multiplier"], float(np.sort(simultaneous_scores)[9]), rel_tol=0, abs_tol=0) and np.allclose(simultaneous_radii, base * result["simultaneous_multiplier"], rtol=0, atol=0) and math.isclose(result["simultaneous_multiplier"], 575.8522291446509, rel_tol=0, abs_tol=1e-12))
    check("formal_statement_is_episode_level_and_assumption_conditioned", result["calibration_unit"] == "whole_episode" and result["miscoverage_alpha"] == 0.1 and result["order_statistic_rank"] == 10 and result["formal_coverage_is_conditional_on_assumptions"] and len(result["formal_coverage_assumptions"]) == 3 and "under_episode_exchangeability" in result["formal_coverage_statement"])
    check("zero_shot_and_adapted_test_targets_remain_sealed", not result["zero_shot_test_targets_opened"] and not result["adapted_test_targets_opened"] and not result["test_metrics_computed"] and not (BUNDLE / "zero_shot_test-target.npy").exists() and not (BUNDLE / "adapted_test-target.npy").exists())
    unsigned = dict(result); receipt = unsigned.pop("episode_conformal_calibration_receipt_id")
    check("complete_episode_conformal_calibration_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm660-g6-") as temporary:
        directory = Path(temporary); output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "calibrate_cross_task_episode_conformal.py"), "--gate5-evidence", str(GATE5), "--preregistration-certificate", str(PREREG), "--tensorization-certificate", str(TENSORS), "--package-root", str(PACKAGE), "--bundle-root", str(BUNDLE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_and_replay_are_deterministic_and_inputs_immutable", run.returncode == 0 and cli.get("episode_conformal_calibration_receipt_id") == receipt == build()["episode_conformal_calibration_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate5 = json.loads(GATE5.read_text(encoding="utf-8")); bad_gate5["miscoverage_alpha"] = 0.2; bad_gate5_path = directory / "bad-gate5.json"; bad_gate5_path.write_bytes(canonical(bad_gate5))
        bad_package = directory / "package"; shutil.copytree(PACKAGE, bad_package); model = bad_package / "model.safetensors"; model.write_bytes(model.read_bytes()[:-1] + b"0")
        bad_bundle = directory / "bundle"; shutil.copytree(BUNDLE, bad_bundle); target = bad_bundle / "independent_calibration-target.npy"; target.write_bytes(target.read_bytes()[:-1] + b"0")
        check("predecessor_model_or_calibration_target_mutation_fails_closed", refused(lambda: build(gate5=bad_gate5_path)) and refused(lambda: build(package=bad_package)) and refused(lambda: build(bundle=bad_bundle)))
    check("calibration_performs_no_visual_hardware_deployment_or_authority_action", not result["visual_processing_performed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {"schema": "worldmodel.round660.episode-block-conformal-calibration-evidence.v1", "round": 660, "gate": 6, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate5_evidence_identity": result["gate5_evidence_identity"], "episode_conformal_calibration_receipt_id": receipt, "frozen_zero_shot_package_receipt_id": result["frozen_zero_shot_package_receipt_id"], "calibration_episode_count": 10, "calibration_transition_count": 3990, "calibration_open_count": 1, "calibration_rmse": result["calibration_rmse"], "calibration_mae": result["calibration_mae"], "simultaneous_multiplier": result["simultaneous_multiplier"], "coordinate_path_radii": result["coordinate_path_radii"], "simultaneous_path_radii": result["simultaneous_path_radii"], "formal_coverage_is_conditional_on_assumptions": True, "zero_shot_test_targets_opened": False, "adapted_test_targets_opened": False, "test_metrics_computed": False, "inference_executed": True, "training_executed": False, "retuning_performed": False, "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-660-episode-block-conformal-calibration-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-660-episode-block-conformal-calibration-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
