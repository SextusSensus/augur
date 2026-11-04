from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical

GATE5_EVIDENCE = "03b565ed740926f313f8e18e734313ccec5c2fe67991fec835d865d7a24953fc"
GATE5_RECEIPT = "ee8de41532af4b560836bd22b56a58eb886151dcc3ea4a261770aced65bb51b7"
GATE4_RECEIPT = "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072"


class CrossTaskEpisodeConformalCalibrationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossTaskEpisodeConformalCalibrationError("calibration JSON input differs") from error
    if not isinstance(value, dict):
        raise CrossTaskEpisodeConformalCalibrationError("calibration JSON root differs")
    return value


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossTaskEpisodeConformalCalibrationError(label + " differs")


def _model(torch: Any, checkpoint: Path) -> Any:
    try:
        from safetensors.torch import load_file
    except ImportError as error:
        raise CrossTaskEpisodeConformalCalibrationError("safetensors is required") from error
    model = torch.nn.Sequential(torch.nn.Linear(42, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 14))
    model.load_state_dict(load_file(str(checkpoint), device="cpu"))
    model.eval()
    return model


def calibrate_cross_task_episode_conformal(
    gate5_evidence_path: Path,
    preregistration_certificate_path: Path,
    tensorization_certificate_path: Path,
    package_root: Path,
    bundle_root: Path,
) -> dict[str, Any]:
    gate5 = _load(gate5_evidence_path)
    _verify(gate5, "evidence_identity", GATE5_EVIDENCE, "worldmodel.round660.cross-task-evaluation-preregistration-evidence.v1", "Gate 5 evidence")
    prereg = _load(preregistration_certificate_path)
    _verify(prereg, "evaluation_preregistration_receipt_id", GATE5_RECEIPT, "worldmodel.round660.cross-task-evaluation-preregistration-certificate.v1", "preregistration certificate")
    tensors = _load(tensorization_certificate_path)
    _verify(tensors, "cross_task_tensorization_receipt_id", GATE4_RECEIPT, "worldmodel.round660.cross-task-tensorization-certificate.v1", "tensorization certificate")
    if not (gate5.get("evaluation_preregistration_receipt_id") == prereg["evaluation_preregistration_receipt_id"] and prereg.get("cross_task_tensorization_receipt_id") == tensors["cross_task_tensorization_receipt_id"]):
        raise CrossTaskEpisodeConformalCalibrationError("calibration lineage differs")
    calibration_policy = prereg["independent_calibration"]
    if not (
        calibration_policy.get("calibration_unit") == "whole_episode"
        and calibration_policy.get("episode_count") == 10
        and calibration_policy.get("transitions_per_episode") == 399
        and calibration_policy.get("miscoverage_alpha") == 0.1
        and calibration_policy.get("coordinate_order_statistic_rank") == 10
        and calibration_policy.get("simultaneous_order_statistic_rank") == 10
        and calibration_policy.get("test_roles_forbidden") is True
    ):
        raise CrossTaskEpisodeConformalCalibrationError("calibration policy differs")
    manifest = _load(package_root / "manifest.json")
    model_path = package_root / "model.safetensors"
    if not (
        manifest.get("package_receipt_id") == prereg["frozen_zero_shot_package_receipt_id"]
        and hashlib.sha256(model_path.read_bytes()).hexdigest() == prereg["frozen_conditioned_checkpoint_sha256"]
    ):
        raise CrossTaskEpisodeConformalCalibrationError("frozen calibration model differs")
    for name, row in manifest.get("artifacts", {}).items():
        path = package_root / name
        try:
            matches = path.stat().st_size == row["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
        except (OSError, KeyError) as error:
            raise CrossTaskEpisodeConformalCalibrationError("frozen package artifact unavailable") from error
        if not matches:
            raise CrossTaskEpisodeConformalCalibrationError("frozen package artifact differs")
    normalization = _load(package_root / "normalization.json")["normalization"]
    uncertainty = _load(package_root / "uncertainty.json")
    base_scale = np.asarray(uncertainty.get("coordinate_radii"), dtype=np.float64)
    if base_scale.shape != (14,) or not np.isfinite(base_scale).all() or not np.all(base_scale > 0):
        raise CrossTaskEpisodeConformalCalibrationError("simultaneous score scale differs")
    role_artifacts = {row["file"]: row for row in tensors["artifact_certificates"]["independent_calibration"]}
    expected_files = {"independent_calibration-input.npy", "independent_calibration-target.npy", "independent_calibration-metadata.npy"}
    if set(role_artifacts) != expected_files:
        raise CrossTaskEpisodeConformalCalibrationError("calibration artifact set differs")
    for name, row in role_artifacts.items():
        path = bundle_root / name
        try:
            matches = path.stat().st_size == row["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
        except OSError as error:
            raise CrossTaskEpisodeConformalCalibrationError("calibration artifact unavailable") from error
        if not matches:
            raise CrossTaskEpisodeConformalCalibrationError("calibration artifact differs")
    for forbidden in ("zero_shot_test-target.npy", "adapted_test-target.npy"):
        if (bundle_root / forbidden).exists():
            raise CrossTaskEpisodeConformalCalibrationError("test target artifact exists during calibration")
    x = np.load(bundle_root / "independent_calibration-input.npy", allow_pickle=False)
    y = np.load(bundle_root / "independent_calibration-target.npy", allow_pickle=False)
    metadata = np.load(bundle_root / "independent_calibration-metadata.npy", allow_pickle=False)
    if x.shape != (3990, 42) or y.shape != (3990, 14) or metadata.shape != (3990, 2) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise CrossTaskEpisodeConformalCalibrationError("calibration tensor shape or value differs")
    expected_ids = prereg["role_certificates"]["independent_calibration"]["episode_ids"]
    expected_metadata = np.asarray([(episode, frame) for episode in expected_ids for frame in range(399)], dtype=np.int32)
    if not np.array_equal(metadata, expected_metadata):
        raise CrossTaskEpisodeConformalCalibrationError("calibration episode metadata differs")
    input_mean = np.asarray(normalization["input"]["mean"], dtype=np.float64)
    input_std = np.asarray(normalization["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(normalization["target"]["mean"], dtype=np.float64)
    target_std = np.asarray(normalization["target"]["std"], dtype=np.float64)
    if input_mean.shape != (42,) or input_std.shape != (42,) or target_mean.shape != (14,) or target_std.shape != (14,):
        raise CrossTaskEpisodeConformalCalibrationError("normalization shape differs")
    if not np.isfinite(input_mean).all() or not np.isfinite(input_std).all() or not np.isfinite(target_mean).all() or not np.isfinite(target_std).all() or not np.all(input_std > 0) or not np.all(target_std > 0):
        raise CrossTaskEpisodeConformalCalibrationError("normalization value differs")
    try:
        import torch
    except ImportError as error:
        raise CrossTaskEpisodeConformalCalibrationError("PyTorch is required") from error
    torch.set_num_threads(1)
    model = _model(torch, model_path)
    normalized = ((x.astype(np.float64) - input_mean) / input_std).astype(np.float32)
    with torch.inference_mode():
        prediction_normalized = model(torch.from_numpy(normalized)).numpy()
    prediction = prediction_normalized.astype(np.float64) * target_std + target_mean
    target = y.astype(np.float64)
    error = target - prediction
    absolute_error = np.abs(error)
    if not np.isfinite(error).all():
        raise CrossTaskEpisodeConformalCalibrationError("calibration prediction is nonfinite")
    episode_coordinate_scores = np.empty((10, 14), dtype=np.float64)
    episode_simultaneous_scores = np.empty(10, dtype=np.float64)
    episode_rmse: dict[str, float] = {}
    for index, episode in enumerate(expected_ids):
        rows = slice(index * 399, (index + 1) * 399)
        episode_absolute = absolute_error[rows]
        episode_coordinate_scores[index] = np.max(episode_absolute, axis=0)
        episode_simultaneous_scores[index] = float(np.max(episode_absolute / base_scale))
        episode_rmse[str(episode)] = float(math.sqrt(np.mean(error[rows] ** 2, dtype=np.float64)))
    coordinate_path_radii = np.sort(episode_coordinate_scores, axis=0)[9]
    simultaneous_multiplier = float(np.sort(episode_simultaneous_scores)[9])
    simultaneous_path_radii = base_scale * simultaneous_multiplier
    rmse = float(math.sqrt(np.mean(error * error, dtype=np.float64)))
    mae = float(np.mean(absolute_error, dtype=np.float64))
    result: dict[str, Any] = {
        "schema": "worldmodel.round660.episode-block-conformal-calibration-certificate.v1",
        "status": "independent_episode_block_calibration_complete",
        "gate5_evidence_identity": gate5["evidence_identity"],
        "evaluation_preregistration_receipt_id": prereg["evaluation_preregistration_receipt_id"],
        "cross_task_tensorization_receipt_id": tensors["cross_task_tensorization_receipt_id"],
        "frozen_zero_shot_package_receipt_id": manifest["package_receipt_id"],
        "frozen_conditioned_checkpoint_sha256": prereg["frozen_conditioned_checkpoint_sha256"],
        "calibration_episode_ids": expected_ids,
        "calibration_episode_count": 10,
        "calibration_transition_count": 3990,
        "calibration_open_count": 1,
        "deterministic_replay_is_not_an_additional_scientific_open": True,
        "calibration_input_sha256": role_artifacts["independent_calibration-input.npy"]["sha256"],
        "calibration_target_sha256": role_artifacts["independent_calibration-target.npy"]["sha256"],
        "calibration_rmse": rmse,
        "calibration_mae": mae,
        "per_episode_rmse": episode_rmse,
        "episode_coordinate_path_scores": episode_coordinate_scores.tolist(),
        "episode_simultaneous_path_scores": episode_simultaneous_scores.tolist(),
        "coordinate_path_radii": coordinate_path_radii.tolist(),
        "simultaneous_scale_coordinate_radii": base_scale.tolist(),
        "simultaneous_multiplier": simultaneous_multiplier,
        "simultaneous_path_radii": simultaneous_path_radii.tolist(),
        "calibration_unit": "whole_episode",
        "miscoverage_alpha": 0.1,
        "order_statistic_rank": 10,
        "formal_coverage_statement": calibration_policy["formal_claim"],
        "formal_coverage_assumptions": calibration_policy["assumptions"],
        "formal_coverage_is_conditional_on_assumptions": True,
        "zero_shot_test_targets_opened": False,
        "adapted_test_targets_opened": False,
        "test_metrics_computed": False,
        "retuning_performed": False,
        "inference_executed": True,
        "training_executed": False,
        "visual_processing_performed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["episode_conformal_calibration_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossTaskEpisodeConformalCalibrationError", "calibrate_cross_task_episode_conformal"]
