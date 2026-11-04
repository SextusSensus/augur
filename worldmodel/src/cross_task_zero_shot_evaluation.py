from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical

GATE6_EVIDENCE = "f76cb49ed14a8a29cfead62f26613b464b6c553a0e9f14c610d2749192a5cb02"
GATE6_RECEIPT = "40a1d163ec67fcb98db8a5e8aedbd35c4695fd0adfedd65a0b51f8af8f656875"
GATE5_RECEIPT = "ee8de41532af4b560836bd22b56a58eb886151dcc3ea4a261770aced65bb51b7"
GATE4_RECEIPT = "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072"
GATE3_RECEIPT = "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa"


class CrossTaskZeroShotEvaluationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossTaskZeroShotEvaluationError("zero-shot JSON input differs") from error
    if not isinstance(value, dict):
        raise CrossTaskZeroShotEvaluationError("zero-shot JSON root differs")
    return value


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossTaskZeroShotEvaluationError(label + " differs")


def _digest_rows(rows: list[tuple[int, int, list[float], list[float]]]) -> str:
    digest = hashlib.sha256()
    for episode, frame, first, second in rows:
        digest.update(struct.pack("<II", episode, frame))
        values = first + second
        digest.update(struct.pack("<" + "f" * len(values), *values))
    return digest.hexdigest()


def _model(torch: Any, input_dimension: int, checkpoint: Path) -> Any:
    try:
        from safetensors.torch import load_file
    except ImportError as error:
        raise CrossTaskZeroShotEvaluationError("safetensors is required") from error
    model = torch.nn.Sequential(torch.nn.Linear(input_dimension, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 14))
    model.load_state_dict(load_file(str(checkpoint), device="cpu"))
    model.eval()
    return model


def _predict(torch: Any, model: Any, state: np.ndarray, action: np.ndarray | None, input_mean: np.ndarray, input_std: np.ndarray, target_mean: np.ndarray, target_std: np.ndarray) -> np.ndarray:
    if action is None:
        features = state
        mean, std = input_mean[:14], input_std[:14]
    else:
        features = np.concatenate((state, action, action - state), axis=1)
        mean, std = input_mean, input_std
    normalized = ((features.astype(np.float64) - mean) / std).astype(np.float32)
    with torch.inference_mode():
        prediction = model(torch.from_numpy(normalized)).numpy()
    return prediction.astype(np.float64) * target_std + target_mean


def _metric(actual: np.ndarray, predicted: np.ndarray) -> dict[str, Any]:
    error = actual.astype(np.float64) - predicted.astype(np.float64)
    absolute = np.abs(error)
    squared_error_sum = float(np.sum(error * error, dtype=np.float64))
    absolute_error_sum = float(np.sum(absolute, dtype=np.float64))
    count = int(error.size)
    return {"rmse": float(math.sqrt(squared_error_sum / count)), "mae": absolute_error_sum / count, "squared_error_sum": squared_error_sum, "absolute_error_sum": absolute_error_sum, "scalar_count": count}


def evaluate_cross_task_zero_shot(
    gate6_evidence_path: Path,
    calibration_certificate_path: Path,
    preregistration_certificate_path: Path,
    tensorization_certificate_path: Path,
    role_certificate_path: Path,
    package_root: Path,
    state_only_checkpoint_path: Path,
    round659_objective_path: Path,
    cache_root: Path,
    bundle_root: Path,
) -> dict[str, Any]:
    gate6 = _load(gate6_evidence_path)
    _verify(gate6, "evidence_identity", GATE6_EVIDENCE, "worldmodel.round660.episode-block-conformal-calibration-evidence.v1", "Gate 6 evidence")
    calibration = _load(calibration_certificate_path)
    _verify(calibration, "episode_conformal_calibration_receipt_id", GATE6_RECEIPT, "worldmodel.round660.episode-block-conformal-calibration-certificate.v1", "calibration certificate")
    prereg = _load(preregistration_certificate_path)
    _verify(prereg, "evaluation_preregistration_receipt_id", GATE5_RECEIPT, "worldmodel.round660.cross-task-evaluation-preregistration-certificate.v1", "preregistration certificate")
    tensors = _load(tensorization_certificate_path)
    _verify(tensors, "cross_task_tensorization_receipt_id", GATE4_RECEIPT, "worldmodel.round660.cross-task-tensorization-certificate.v1", "tensorization certificate")
    roles = _load(role_certificate_path)
    _verify(roles, "cross_task_role_commitment_receipt_id", GATE3_RECEIPT, "worldmodel.round660.cross-task-role-commitment-certificate.v1", "role certificate")
    if not (gate6.get("episode_conformal_calibration_receipt_id") == calibration["episode_conformal_calibration_receipt_id"] and calibration.get("evaluation_preregistration_receipt_id") == prereg["evaluation_preregistration_receipt_id"] and prereg.get("cross_task_tensorization_receipt_id") == tensors["cross_task_tensorization_receipt_id"] and tensors.get("cross_task_role_commitment_receipt_id") == roles["cross_task_role_commitment_receipt_id"]):
        raise CrossTaskZeroShotEvaluationError("zero-shot lineage differs")
    model_path = package_root / "model.safetensors"
    manifest = _load(package_root / "manifest.json")
    if not (manifest.get("package_receipt_id") == prereg["frozen_zero_shot_package_receipt_id"] and hashlib.sha256(model_path.read_bytes()).hexdigest() == prereg["frozen_conditioned_checkpoint_sha256"] and hashlib.sha256(state_only_checkpoint_path.read_bytes()).hexdigest() == prereg["frozen_state_only_checkpoint_sha256"]):
        raise CrossTaskZeroShotEvaluationError("frozen evaluation model differs")
    for name, row in manifest.get("artifacts", {}).items():
        path = package_root / name
        if not path.is_file() or path.stat().st_size != row["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise CrossTaskZeroShotEvaluationError("frozen package artifact differs")
    normalization = _load(package_root / "normalization.json")["normalization"]
    objective = _load(round659_objective_path)
    if hashlib.sha256(round659_objective_path.read_bytes()).hexdigest() != "e3813f5c71c49dc4e49491729a7a77d385ef83df5a2b764e1d4aaa2f626cbebc":
        raise CrossTaskZeroShotEvaluationError("frozen Round 659 objective differs")
    gains = np.asarray(objective.get("baseline_certificate", {}).get("train_only_per_coordinate_servo_gains"), dtype=np.float64)
    if gains.shape != (14,) or not np.isfinite(gains).all():
        raise CrossTaskZeroShotEvaluationError("frozen servo baseline differs")
    role_rows = {row["file"]: row for row in tensors["artifact_certificates"]["zero_shot_test"]}
    if set(role_rows) != {"zero_shot_test-input.npy", "zero_shot_test-metadata.npy"}:
        raise CrossTaskZeroShotEvaluationError("zero-shot tensor artifact set differs")
    for name, row in role_rows.items():
        path = bundle_root / name
        if not path.is_file() or path.stat().st_size != row["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise CrossTaskZeroShotEvaluationError("zero-shot input artifact differs")
    if (bundle_root / "zero_shot_test-target.npy").exists() or (bundle_root / "adapted_test-target.npy").exists():
        raise CrossTaskZeroShotEvaluationError("raw test target artifact exists")
    test_input = np.load(bundle_root / "zero_shot_test-input.npy", allow_pickle=False)
    test_metadata = np.load(bundle_root / "zero_shot_test-metadata.npy", allow_pickle=False)
    if test_input.shape != (7980, 42) or test_metadata.shape != (7980, 2):
        raise CrossTaskZeroShotEvaluationError("zero-shot input tensor differs")
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        import torch
    except ImportError as error:
        raise CrossTaskZeroShotEvaluationError("PyArrow and PyTorch are required") from error
    shard_paths = [cache_root / f"data/chunk-000/file-{index:03d}.parquet" for index in range(3)]
    expected_hashes = ["ca1ac794a57aedc45665c7406938790af55371f128dac91a5e2f117b082cc56e", "0515a20b6eb63ab586be69db89e049b3650a987872baa654f59ef72545fa2d6c", "351c78b99a4829ce3718aaf6ee91988f59c901071ed785ab0920cb597deb899f"]
    if any(hashlib.sha256(path.read_bytes()).hexdigest() != expected for path, expected in zip(shard_paths, expected_hashes)):
        raise CrossTaskZeroShotEvaluationError("publisher data differs")
    table = pa.concat_tables([pq.read_table(path, columns=["observation.state", "action", "episode_index", "frame_index"]) for path in shard_paths])
    states = table["observation.state"].to_pylist(); actions = table["action"].to_pylist(); episodes = table["episode_index"].to_pylist(); frames = table["frame_index"].to_pylist()
    test_ids = prereg["role_certificates"]["zero_shot_test"]["episode_ids"]
    if test_ids != roles["role_certificates"]["zero_shot_test"]["episode_ids"]:
        raise CrossTaskZeroShotEvaluationError("zero-shot episode role differs")
    input_rows: list[tuple[int, int, list[float], list[float]]] = []
    target_rows: list[tuple[int, int, list[float], list[float]]] = []
    episode_states: dict[int, np.ndarray] = {}; episode_actions: dict[int, np.ndarray] = {}
    for episode in test_ids:
        base = episode * 400
        state_rows = np.asarray(states[base:base + 400], dtype=np.float64); action_rows = np.asarray(actions[base:base + 400], dtype=np.float64)
        if state_rows.shape != (400, 14) or action_rows.shape != (400, 14) or not np.isfinite(state_rows).all() or not np.isfinite(action_rows).all():
            raise CrossTaskZeroShotEvaluationError("zero-shot episode values differ")
        episode_states[episode], episode_actions[episode] = state_rows, action_rows
        for frame in range(399):
            row = base + frame
            if episodes[row] != episode or frames[row] != frame:
                raise CrossTaskZeroShotEvaluationError("zero-shot episode ordering differs")
            input_rows.append((episode, frame, [float(value) for value in states[row]], [float(value) for value in actions[row]]))
            target_rows.append((episode, frame, [float(value) for value in states[row + 1]], []))
    input_commitment = _digest_rows(input_rows); target_commitment = _digest_rows(target_rows)
    committed = roles["role_certificates"]["zero_shot_test"]
    if input_commitment != committed["input_commitment_sha256"] or target_commitment != committed["target_commitment_sha256"]:
        raise CrossTaskZeroShotEvaluationError("opened zero-shot commitment differs")
    expected_metadata = np.asarray([(episode, frame) for episode in test_ids for frame in range(399)], dtype=np.int32)
    if not np.array_equal(test_metadata, expected_metadata):
        raise CrossTaskZeroShotEvaluationError("zero-shot metadata differs")
    state = test_input[:, :14].astype(np.float64); action = test_input[:, 14:28].astype(np.float64)
    target_next_state = np.asarray([row[2] for row in target_rows], dtype=np.float64); target_residual = target_next_state - state
    input_mean = np.asarray(normalization["input"]["mean"], dtype=np.float64); input_std = np.asarray(normalization["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(normalization["target"]["mean"], dtype=np.float64); target_std = np.asarray(normalization["target"]["std"], dtype=np.float64)
    torch.set_num_threads(1)
    conditioned_model = _model(torch, 42, model_path); state_only_model = _model(torch, 14, state_only_checkpoint_path)
    predictions = {
        "conditioned": _predict(torch, conditioned_model, state, action, input_mean, input_std, target_mean, target_std),
        "persistence": np.zeros_like(target_residual),
        "direct_command": action - state,
        "servo": (action - state) * gains,
        "state_only": _predict(torch, state_only_model, state, None, input_mean, input_std, target_mean, target_std),
    }
    one_step = {name: _metric(target_residual, prediction) for name, prediction in predictions.items()}
    subgroups = {subgroup: {name: _metric(target_residual[:, indices], prediction[:, indices]) for name, prediction in predictions.items()} for subgroup, indices in prereg["subgroups"].items()}
    per_episode: dict[str, Any] = {}
    for index, episode in enumerate(test_ids):
        rows = slice(index * 399, (index + 1) * 399)
        per_episode[str(episode)] = {name: {"rmse": _metric(target_residual[rows], prediction[rows])["rmse"], "mae": _metric(target_residual[rows], prediction[rows])["mae"]} for name, prediction in predictions.items()}
    absolute_error = np.abs(target_residual - predictions["conditioned"])
    coordinate_radii = np.asarray(calibration["coordinate_path_radii"], dtype=np.float64); simultaneous_radii = np.asarray(calibration["simultaneous_path_radii"], dtype=np.float64)
    coordinate_episode_path_covered = np.empty((20, 14), dtype=bool); simultaneous_episode_path_covered = np.empty(20, dtype=bool)
    for index in range(20):
        episode_error = absolute_error[index * 399:(index + 1) * 399]
        coordinate_episode_path_covered[index] = np.all(episode_error <= coordinate_radii, axis=0)
        simultaneous_episode_path_covered[index] = bool(np.all(episode_error <= simultaneous_radii))
    coverage = {
        "coordinate_episode_path_coverage": np.mean(coordinate_episode_path_covered, axis=0).tolist(),
        "simultaneous_episode_path_coverage": float(np.mean(simultaneous_episode_path_covered)),
        "covered_simultaneous_episode_ids": [episode for episode, covered in zip(test_ids, simultaneous_episode_path_covered) if covered],
        "transition_coordinate_coverage": np.mean(absolute_error <= coordinate_radii, axis=0).tolist(),
        "transition_simultaneous_coverage": float(np.mean(np.all(absolute_error <= simultaneous_radii, axis=1))),
        "formal_claim_is_conditional_on_gate6_assumptions": True,
    }
    rollout: dict[str, Any] = {}
    for horizon in prereg["rollout_horizons"]:
        accumulated = {name: {"squared_error_sum": 0.0, "absolute_error_sum": 0.0, "scalar_count": 0} for name in predictions}
        for episode in test_ids:
            source_states, source_actions = episode_states[episode], episode_actions[episode]
            starts = np.arange(0, 400 - horizon); actual = source_states[starts + horizon]
            current_conditioned = source_states[starts].copy(); current_state_only = source_states[starts].copy(); current_servo = source_states[starts].copy(); current_direct = source_states[starts].copy(); initial = source_states[starts]
            for step in range(horizon):
                recorded_action = source_actions[starts + step]
                current_conditioned += _predict(torch, conditioned_model, current_conditioned, recorded_action, input_mean, input_std, target_mean, target_std)
                current_state_only += _predict(torch, state_only_model, current_state_only, None, input_mean, input_std, target_mean, target_std)
                current_servo += (recorded_action - current_servo) * gains
                current_direct = recorded_action.copy()
            terminal = {"conditioned": current_conditioned, "persistence": initial, "direct_command": current_direct, "servo": current_servo, "state_only": current_state_only}
            for name, prediction in terminal.items():
                metric = _metric(actual, prediction)
                for key in ("squared_error_sum", "absolute_error_sum", "scalar_count"):
                    accumulated[name][key] += metric[key]
        rollout[str(horizon)] = {name: {**values, "rmse": math.sqrt(values["squared_error_sum"] / values["scalar_count"]), "mae": values["absolute_error_sum"] / values["scalar_count"]} for name, values in accumulated.items()}
    acceptance_policy = prereg["zero_shot_acceptance"]
    conditioned_rmse = one_step["conditioned"]["rmse"]
    acceptance = {
        "finite_all_metrics": all(math.isfinite(metric[key]) for metric in one_step.values() for key in ("rmse", "mae")) and all(math.isfinite(metric[key]) for horizon in rollout.values() for metric in horizon.values() for key in ("rmse", "mae")),
        "persistence": conditioned_rmse <= acceptance_policy["conditioned_maximum_rmse_fraction_of_persistence"] * one_step["persistence"]["rmse"],
        "servo": conditioned_rmse <= acceptance_policy["conditioned_maximum_rmse_fraction_of_servo"] * one_step["servo"]["rmse"],
        "state_only": conditioned_rmse <= acceptance_policy["conditioned_maximum_rmse_fraction_of_state_only"] * one_step["state_only"]["rmse"],
        "horizon10_persistence": rollout["10"]["conditioned"]["rmse"] <= acceptance_policy["horizon10_conditioned_maximum_rmse_fraction_of_persistence"] * rollout["10"]["persistence"]["rmse"],
        "simultaneous_episode_path_coverage": coverage["simultaneous_episode_path_coverage"] >= acceptance_policy["simultaneous_episode_path_coverage_minimum"],
    }
    zero_shot_accepted = all(acceptance.values())
    negative_reasons = []
    if conditioned_rmse > one_step["persistence"]["rmse"]: negative_reasons.append("conditioned_one_step_worse_than_persistence")
    if conditioned_rmse > one_step["servo"]["rmse"]: negative_reasons.append("conditioned_one_step_worse_than_round659_train_only_servo")
    if rollout["10"]["conditioned"]["rmse"] > rollout["10"]["persistence"]["rmse"]: negative_reasons.append("conditioned_horizon10_worse_than_persistence")
    adaptation_required = not zero_shot_accepted
    result: dict[str, Any] = {
        "schema": "worldmodel.round660.cross-task-zero-shot-evaluation-certificate.v1",
        "status": "zero_shot_accepted" if zero_shot_accepted else "zero_shot_rejected_adaptation_required",
        "gate6_evidence_identity": gate6["evidence_identity"], "episode_conformal_calibration_receipt_id": calibration["episode_conformal_calibration_receipt_id"], "evaluation_preregistration_receipt_id": prereg["evaluation_preregistration_receipt_id"], "cross_task_tensorization_receipt_id": tensors["cross_task_tensorization_receipt_id"], "cross_task_role_commitment_receipt_id": roles["cross_task_role_commitment_receipt_id"],
        "frozen_zero_shot_package_receipt_id": manifest["package_receipt_id"], "zero_shot_open_count": 1, "deterministic_replay_is_not_an_additional_scientific_open": True, "zero_shot_episode_ids": test_ids, "zero_shot_episode_count": 20, "zero_shot_transition_count": 7980, "opened_input_commitment_sha256": input_commitment, "opened_target_commitment_sha256": target_commitment,
        "one_step_metrics": one_step, "one_step_subgroup_metrics": subgroups, "one_step_per_episode_metrics": per_episode, "rollout_terminal_metrics": rollout, "episode_path_coverage": coverage, "acceptance": acceptance, "zero_shot_accepted": zero_shot_accepted, "negative_transfer_detected": bool(negative_reasons), "negative_transfer_reasons": negative_reasons, "adaptation_required": adaptation_required, "adaptation_trigger_rule": prereg["conditional_adaptation"]["trigger"],
        "raw_test_target_artifact_emitted": False, "retuning_after_open_performed": False, "zero_shot_test_targets_opened": True, "adapted_test_targets_opened": False, "test_metrics_computed": True, "inference_executed": True, "training_executed": False, "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    result["zero_shot_evaluation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossTaskZeroShotEvaluationError", "evaluate_cross_task_zero_shot"]
