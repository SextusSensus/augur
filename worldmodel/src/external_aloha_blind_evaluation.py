from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical


GATE7_EVIDENCE = "2d783c67bbc1ae86d925cc7ac803b18423ff3c2174c2e06a2e88b171a348b4e0"
CALIBRATION_RECEIPT = "f80cb184c7afeb373ea2ff74f85917385dcaf2cf9377dd54dbf4cbd9c09999d1"
POLICY_SHA256 = "2db6b34301aedf4eb742a5898c32e6466b7ed7ae347d4cc008ebcf24bc3d62e4"
DATA_SHA256 = "4c74dc47dd06f33105116031d9024abaa1080847dbff99629be01a2d6367e441"
TEST_INPUT_COMMITMENT = "1f2aa0e1233239767a6e726ca6334024f5492e9746892e84cb84cf8cb946f"
TEST_TARGET_COMMITMENT = "43126f3859e627472accce247e6a6946dc8adad895edb01270b631a988a94511"


class ExternalAlohaBlindEvaluationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaBlindEvaluationError("blind-evaluation JSON differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaBlindEvaluationError("blind-evaluation JSON root differs")
    return value


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise ExternalAlohaBlindEvaluationError(label + " differs")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _digest_rows(rows: list[tuple[int, int, list[float], list[float]]]) -> str:
    digest = hashlib.sha256()
    for episode, frame, first, second in rows:
        digest.update(struct.pack("<II", episode, frame))
        values = first + second
        digest.update(struct.pack("<" + "f" * len(values), *values))
    return digest.hexdigest()


def _model(torch: Any, input_dimension: int, checkpoint: Path) -> Any:
    from safetensors.torch import load_file
    model = torch.nn.Sequential(torch.nn.Linear(input_dimension, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 14))
    model.load_state_dict(load_file(str(checkpoint), device="cpu"))
    model.eval()
    return model


def _predict(torch: Any, model: Any, state: np.ndarray, action: np.ndarray | None, input_mean: np.ndarray, input_std: np.ndarray, target_mean: np.ndarray, target_std: np.ndarray) -> np.ndarray:
    if action is None:
        features = state
        mean = input_mean[:14]
        std = input_std[:14]
    else:
        features = np.concatenate((state, action, action - state), axis=1)
        mean = input_mean
        std = input_std
    normalized = ((features.astype(np.float64) - mean) / std).astype(np.float32)
    with torch.inference_mode():
        prediction = model(torch.from_numpy(normalized)).numpy()
    return prediction.astype(np.float64) * target_std + target_mean


def _metric(actual: np.ndarray, predicted: np.ndarray) -> dict[str, Any]:
    error = actual.astype(np.float64) - predicted.astype(np.float64)
    squared_error_sum = float(np.sum(error * error, dtype=np.float64))
    count = int(error.size)
    return {"rmse": float(math.sqrt(squared_error_sum / count)), "squared_error_sum": squared_error_sum, "scalar_count": count}


def evaluate_external_aloha_blind_test(
    gate7_evidence_path: Path,
    calibration_certificate_path: Path,
    training_certificate_path: Path,
    objective_certificate_path: Path,
    split_certificate_path: Path,
    policy_path: Path,
    cache_root: Path,
    bundle_root: Path,
    conditioned_checkpoint_path: Path,
    ablation_checkpoint_path: Path,
) -> dict[str, Any]:
    try:
        import pyarrow.parquet as pq
        import torch
    except ImportError as error:
        raise ExternalAlohaBlindEvaluationError("PyArrow and PyTorch are required") from error
    gate7 = _load(gate7_evidence_path)
    _verify(gate7, "evidence_identity", GATE7_EVIDENCE, "worldmodel.round659.external-aloha-checkpoint-calibration-evidence.v1", "Gate 7 evidence")
    calibration = _load(calibration_certificate_path)
    _verify(calibration, "calibration_receipt_id", CALIBRATION_RECEIPT, "worldmodel.round659.external-aloha-checkpoint-calibration-certificate.v1", "calibration certificate")
    training = _load(training_certificate_path)
    training_unsigned = dict(training); training_receipt = training_unsigned.pop("training_receipt_id", None)
    if training_receipt != calibration.get("training_receipt_id") or training_receipt != hashlib.sha256(canonical(training_unsigned)).hexdigest():
        raise ExternalAlohaBlindEvaluationError("training lineage differs")
    objective = _load(objective_certificate_path)
    split = _load(split_certificate_path)
    if split.get("episode_split_commitment_receipt_id") != "33fe2863a85c9bb8b0db68b71c39d938edbc1b6bf4e09a18c973616a376ea703" or split.get("test_target_commitment_sha256") != TEST_TARGET_COMMITMENT:
        raise ExternalAlohaBlindEvaluationError("split commitment differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise ExternalAlohaBlindEvaluationError("frozen blind-test policy differs")
    policy = _load(policy_path)
    if policy.get("gate7_evidence_identity") != gate7["evidence_identity"] or policy.get("calibration_receipt_id") != calibration["calibration_receipt_id"] or policy["opening"]["maximum_open_count"] != 1:
        raise ExternalAlohaBlindEvaluationError("blind-test policy lineage differs")
    data_path = cache_root / "data/chunk-000/file-000.parquet"
    if _sha(data_path) != DATA_SHA256:
        raise ExternalAlohaBlindEvaluationError("publisher data differs")
    if _sha(conditioned_checkpoint_path) != training.get("checkpoint_sha256") or _sha(ablation_checkpoint_path) != training.get("ablation_checkpoint_sha256"):
        raise ExternalAlohaBlindEvaluationError("evaluation checkpoint differs")
    if (bundle_root / "test-target.npy").exists():
        raise ExternalAlohaBlindEvaluationError("raw test target artifact exists")
    test_input = np.load(bundle_root / "test-input.npy", allow_pickle=False)
    test_metadata = np.load(bundle_root / "test-metadata.npy", allow_pickle=False)
    if test_input.shape != (3192, 42) or test_metadata.shape != (3192, 2):
        raise ExternalAlohaBlindEvaluationError("test input tensor differs")

    table = pq.read_table(data_path, columns=["observation.state", "action", "episode_index", "frame_index"])
    states = table["observation.state"].to_pylist(); actions = table["action"].to_pylist(); episodes = table["episode_index"].to_pylist(); frames = table["frame_index"].to_pylist()
    test_ids = policy["test_episode_ids"]
    input_rows: list[tuple[int, int, list[float], list[float]]] = []
    target_rows: list[tuple[int, int, list[float], list[float]]] = []
    episode_states: dict[int, np.ndarray] = {}
    episode_actions: dict[int, np.ndarray] = {}
    for episode in test_ids:
        base = episode * 400
        state_rows = np.asarray(states[base:base + 400], dtype=np.float64)
        action_rows = np.asarray(actions[base:base + 400], dtype=np.float64)
        if state_rows.shape != (400, 14) or action_rows.shape != (400, 14) or not np.isfinite(state_rows).all() or not np.isfinite(action_rows).all():
            raise ExternalAlohaBlindEvaluationError("test episode values differ")
        episode_states[episode] = state_rows
        episode_actions[episode] = action_rows
        for frame in range(399):
            row = base + frame
            if episodes[row] != episode or frames[row] != frame:
                raise ExternalAlohaBlindEvaluationError("test episode ordering differs")
            input_rows.append((episode, frame, [float(x) for x in states[row]], [float(x) for x in actions[row]]))
            target_rows.append((episode, frame, [float(x) for x in states[row + 1]], []))
    input_commitment = _digest_rows(input_rows)
    target_commitment = _digest_rows(target_rows)
    if input_commitment != split["test_input_commitment_sha256"] or target_commitment != split["test_target_commitment_sha256"]:
        raise ExternalAlohaBlindEvaluationError("opened test commitment differs")
    expected_metadata = np.asarray([(episode, frame) for episode in test_ids for frame in range(399)], dtype=np.int32)
    if not np.array_equal(test_metadata, expected_metadata):
        raise ExternalAlohaBlindEvaluationError("test metadata differs")
    state = test_input[:, :14].astype(np.float64)
    action = test_input[:, 14:28].astype(np.float64)
    target_next_state = np.asarray([row[2] for row in target_rows], dtype=np.float64)
    target_residual = target_next_state - state
    input_mean = np.asarray(objective["normalization"]["input"]["mean"], dtype=np.float64)
    input_std = np.asarray(objective["normalization"]["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(objective["normalization"]["target"]["mean"], dtype=np.float64)
    target_std = np.asarray(objective["normalization"]["target"]["std"], dtype=np.float64)
    gains = np.asarray(objective["baseline_certificate"]["train_only_per_coordinate_servo_gains"], dtype=np.float64)
    torch.set_num_threads(1)
    conditioned_model = _model(torch, 42, conditioned_checkpoint_path)
    ablation_model = _model(torch, 14, ablation_checkpoint_path)
    predictions = {
        "conditioned": _predict(torch, conditioned_model, state, action, input_mean, input_std, target_mean, target_std),
        "persistence": np.zeros_like(target_residual),
        "servo": (action - state) * gains,
        "state_only_ablation": _predict(torch, ablation_model, state, None, input_mean, input_std, target_mean, target_std),
    }
    one_step = {name: _metric(target_residual, prediction) for name, prediction in predictions.items()}
    subgroups = {}
    for subgroup, indices in policy["subgroups"].items():
        subgroups[subgroup] = {name: _metric(target_residual[:, indices], prediction[:, indices]) for name, prediction in predictions.items()}
    per_episode = {}
    offset = 0
    for episode in test_ids:
        episode_slice = slice(offset, offset + 399)
        per_episode[str(episode)] = {name: _metric(target_residual[episode_slice], prediction[episode_slice])["rmse"] for name, prediction in predictions.items()}
        offset += 399
    radii = np.asarray(calibration["coordinate_radii"], dtype=np.float64)
    absolute_error = np.abs(target_residual - predictions["conditioned"])
    uncertainty = {
        "coordinate_coverage": [float(value) for value in np.mean(absolute_error <= radii, axis=0, dtype=np.float64)],
        "simultaneous_coverage": float(np.mean(np.all(absolute_error <= radii, axis=1), dtype=np.float64)),
        "uncertainty_label": "post_selection_empirical_calibration",
        "formal_coverage_claim": False,
    }
    rollout = {}
    for horizon in policy["rollout"]["horizons"]:
        accumulated = {name: {"squared_error_sum": 0.0, "scalar_count": 0} for name in predictions}
        for episode in test_ids:
            source_states = episode_states[episode]
            source_actions = episode_actions[episode]
            starts = np.arange(0, 400 - horizon)
            actual = source_states[starts + horizon]
            current_conditioned = source_states[starts].copy()
            current_ablation = source_states[starts].copy()
            current_servo = source_states[starts].copy()
            initial = source_states[starts]
            for step in range(horizon):
                recorded_action = source_actions[starts + step]
                current_conditioned += _predict(torch, conditioned_model, current_conditioned, recorded_action, input_mean, input_std, target_mean, target_std)
                current_ablation += _predict(torch, ablation_model, current_ablation, None, input_mean, input_std, target_mean, target_std)
                current_servo += (recorded_action - current_servo) * gains
            terminal_predictions = {"conditioned": current_conditioned, "persistence": initial, "servo": current_servo, "state_only_ablation": current_ablation}
            for name, prediction in terminal_predictions.items():
                metric = _metric(actual, prediction)
                accumulated[name]["squared_error_sum"] += metric["squared_error_sum"]
                accumulated[name]["scalar_count"] += metric["scalar_count"]
        rollout[str(horizon)] = {name: {**values, "rmse": math.sqrt(values["squared_error_sum"] / values["scalar_count"])} for name, values in accumulated.items()}
    conditioned_rmse = one_step["conditioned"]["rmse"]
    one_step_acceptance = {
        "persistence": conditioned_rmse <= policy["one_step"]["conditioned_maximum_fraction_of_persistence"] * one_step["persistence"]["rmse"],
        "servo": conditioned_rmse <= policy["one_step"]["conditioned_maximum_fraction_of_servo"] * one_step["servo"]["rmse"],
        "state_only_ablation": conditioned_rmse <= policy["one_step"]["conditioned_maximum_fraction_of_ablation"] * one_step["state_only_ablation"]["rmse"],
    }
    horizon10_acceptance = rollout["10"]["conditioned"]["rmse"] <= policy["rollout"]["horizon10_conditioned_maximum_fraction_of_persistence"] * rollout["10"]["persistence"]["rmse"]
    accepted = all(one_step_acceptance.values()) and horizon10_acceptance
    result = {
        "schema": "worldmodel.round659.external-aloha-blind-evaluation-certificate.v1",
        "status": "blind-test-accepted" if accepted else "blind-test-rejected",
        "gate7_evidence_identity": gate7["evidence_identity"],
        "calibration_receipt_id": calibration["calibration_receipt_id"],
        "training_receipt_id": training_receipt,
        "test_open_count": 1,
        "test_episode_ids": test_ids,
        "test_transition_count": 3192,
        "opened_test_input_commitment_sha256": input_commitment,
        "opened_test_target_commitment_sha256": target_commitment,
        "one_step_metrics": one_step,
        "one_step_subgroup_metrics": subgroups,
        "one_step_per_episode_rmse": per_episode,
        "uncertainty_test_diagnostic": uncertainty,
        "rollout_terminal_metrics": rollout,
        "one_step_acceptance": one_step_acceptance,
        "horizon10_acceptance": horizon10_acceptance,
        "blind_test_accepted": accepted,
        "raw_test_target_artifact_emitted": False,
        "retuning_after_open_performed": False,
        "test_targets_opened": True,
        "test_metrics_computed": True,
        "visual_processing_performed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["blind_evaluation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaBlindEvaluationError", "evaluate_external_aloha_blind_test"]
