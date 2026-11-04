from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical


GATE6_EVIDENCE = "f1785bdab7af78a66ba355daa62d2bde137761751c60a13e235c0127bff768e2"
TRAINING_RECEIPT = "c3e3c1b93b6ab91dd64b7391832f29f200b9bc88562c5439e3b2bde0d9d39702"
CHECKPOINT_SHA256 = "f466acf27c3e7e25dc22aea954af6157df5161efe722980900a824efe792770f"
POLICY_SHA256 = "e227d7434e7a6af0317aee454a3d3d88a3f6004770c6f933170ae44858e12c42"


class ExternalAlohaCheckpointCalibrationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaCheckpointCalibrationError("calibration JSON differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaCheckpointCalibrationError("calibration JSON root differs")
    return value


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise ExternalAlohaCheckpointCalibrationError(label + " differs")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def calibrate_external_aloha_checkpoint(
    gate6_evidence_path: Path,
    training_certificate_path: Path,
    objective_certificate_path: Path,
    policy_path: Path,
    bundle_root: Path,
    checkpoint_path: Path,
) -> dict[str, Any]:
    try:
        import torch
        from safetensors import safe_open
        from safetensors.torch import load_file
    except ImportError as error:
        raise ExternalAlohaCheckpointCalibrationError("PyTorch and SafeTensors are required") from error
    evidence = _load(gate6_evidence_path)
    _verify(evidence, "evidence_identity", GATE6_EVIDENCE, "worldmodel.round659.external-aloha-neural-training-evidence.v1", "Gate 6 evidence")
    training = _load(training_certificate_path)
    _verify(training, "training_receipt_id", TRAINING_RECEIPT, "worldmodel.round659.external-aloha-neural-training-certificate.v1", "training certificate")
    objective = _load(objective_certificate_path)
    objective_unsigned = dict(objective)
    objective_receipt = objective_unsigned.pop("training_objective_receipt_id", None)
    if objective_receipt != training.get("training_objective_receipt_id") or objective_receipt != hashlib.sha256(canonical(objective_unsigned)).hexdigest():
        raise ExternalAlohaCheckpointCalibrationError("objective lineage differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise ExternalAlohaCheckpointCalibrationError("frozen Gate 7 policy differs")
    policy = _load(policy_path)
    if policy.get("gate6_evidence_identity") != evidence["evidence_identity"] or policy.get("training_receipt_id") != training["training_receipt_id"]:
        raise ExternalAlohaCheckpointCalibrationError("Gate 7 lineage differs")
    if policy["selection_reuse_boundary"]["untouched_split_conformal_guarantee"] is not False or policy["selection_reuse_boundary"]["permitted_label"] != "post_selection_empirical_calibration":
        raise ExternalAlohaCheckpointCalibrationError("calibration claim boundary differs")
    if _sha(checkpoint_path) != CHECKPOINT_SHA256 or training.get("checkpoint_sha256") != CHECKPOINT_SHA256:
        raise ExternalAlohaCheckpointCalibrationError("selected checkpoint differs")
    if checkpoint_path.stat().st_size > policy["resource_bounds"]["maximum_checkpoint_bytes"]:
        raise ExternalAlohaCheckpointCalibrationError("selected checkpoint exceeds bound")
    if (bundle_root / "test-target.npy").exists():
        raise ExternalAlohaCheckpointCalibrationError("test target artifact exists")
    calibration_input_path = bundle_root / "calibration-input.npy"
    calibration_target_path = bundle_root / "calibration-target.npy"
    before = {_path.name: _sha(_path) for _path in (calibration_input_path, calibration_target_path)}
    cx = np.load(calibration_input_path, allow_pickle=False)
    cy = np.load(calibration_target_path, allow_pickle=False)
    if cx.shape != (2793, 42) or cy.shape != (2793, 14) or not np.isfinite(cx).all() or not np.isfinite(cy).all():
        raise ExternalAlohaCheckpointCalibrationError("calibration tensors differ")
    input_mean = np.asarray(objective["normalization"]["input"]["mean"], dtype=np.float64)
    input_std = np.asarray(objective["normalization"]["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(objective["normalization"]["target"]["mean"], dtype=np.float64)
    target_std = np.asarray(objective["normalization"]["target"]["std"], dtype=np.float64)
    normalized = ((cx.astype(np.float64) - input_mean) / input_std).astype(np.float32)
    model = torch.nn.Sequential(torch.nn.Linear(42, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 14))
    state = load_file(str(checkpoint_path), device="cpu")
    model.load_state_dict(state)
    model.eval()
    with safe_open(str(checkpoint_path), framework="pt", device="cpu") as handle:
        metadata = handle.metadata()
    if metadata.get("schema") != "worldmodel.round659.selected-aloha-residual-mlp.v1" or metadata.get("selected_seed") != str(training["selected_seed"]):
        raise ExternalAlohaCheckpointCalibrationError("checkpoint metadata differs")
    with torch.inference_mode():
        normalized_prediction = model(torch.from_numpy(normalized)).numpy()
    prediction = normalized_prediction.astype(np.float64) * target_std + target_mean
    error = cy.astype(np.float64) - prediction
    absolute_error = np.abs(error)
    alpha = float(policy["calibration"]["miscoverage_alpha"])
    coordinate_alpha = alpha / 14.0
    order = min(cx.shape[0], int(math.ceil((cx.shape[0] + 1) * (1.0 - coordinate_alpha))))
    radii = np.partition(absolute_error, order - 1, axis=0)[order - 1]
    coordinate_coverage = np.mean(absolute_error <= radii, axis=0, dtype=np.float64)
    simultaneous_coverage = float(np.mean(np.all(absolute_error <= radii, axis=1), dtype=np.float64))
    rmse_by_coordinate = np.sqrt(np.mean(error * error, axis=0, dtype=np.float64))
    mae_by_coordinate = np.mean(absolute_error, axis=0, dtype=np.float64)
    after = {_path.name: _sha(_path) for _path in (calibration_input_path, calibration_target_path)}
    if before != after:
        raise ExternalAlohaCheckpointCalibrationError("calibration mutated source tensors")
    result = {
        "schema": "worldmodel.round659.external-aloha-checkpoint-calibration-certificate.v1",
        "status": "post-selection-empirical-calibration-frozen",
        "gate6_evidence_identity": evidence["evidence_identity"],
        "training_receipt_id": training["training_receipt_id"],
        "training_objective_receipt_id": objective_receipt,
        "checkpoint_identity": {"sha256": _sha(checkpoint_path), "bytes": checkpoint_path.stat().st_size, "selected_seed": training["selected_seed"]},
        "normalization": objective["normalization"],
        "calibration_rows": int(cx.shape[0]),
        "coordinate_count": 14,
        "miscoverage_alpha": alpha,
        "coordinate_miscoverage_alpha": coordinate_alpha,
        "order_statistic_one_based": order,
        "coordinate_radii": [float(value) for value in radii],
        "coordinate_empirical_coverage": [float(value) for value in coordinate_coverage],
        "simultaneous_empirical_coverage": simultaneous_coverage,
        "calibration_error_summary": {
            "native_rmse": float(np.sqrt(np.mean(error * error, dtype=np.float64))),
            "native_mae": float(np.mean(absolute_error, dtype=np.float64)),
            "rmse_by_coordinate": [float(value) for value in rmse_by_coordinate],
            "mae_by_coordinate": [float(value) for value in mae_by_coordinate],
            "maximum_absolute_error": float(np.max(absolute_error)),
        },
        "uncertainty_label": "post_selection_empirical_calibration",
        "same_calibration_role_used_for_seed_selection": True,
        "untouched_split_conformal_guarantee": False,
        "independent_calibration_required_for_formal_guarantee": True,
        "calibration_tensor_sha256": before,
        "test_input_rows_read": 0,
        "test_target_rows_read": 0,
        "test_targets_opened": False,
        "test_metrics_computed": False,
        "visual_processing_performed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["calibration_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaCheckpointCalibrationError", "calibrate_external_aloha_checkpoint"]
