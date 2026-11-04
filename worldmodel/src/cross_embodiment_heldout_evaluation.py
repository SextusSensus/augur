from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.typed_token_dynamics import build_typed_token_dynamics
from src.variable_scene_reasoning_contract import canonical


GATE7_EVIDENCE = "b9d87b25e9c801bfee9e676d6fb9e0c414456756222857cad8bbdd301d2b5dd8"
GATE7_RECEIPT = "5b2de89e9e44eb7a273e8c99a06c79c702c35cc669c32e285c9d08b07d99f0fe"
POLICY_SHA256 = "9329d32ec0483a096ae3f02b101631fba40522c538fa8a55126c3d1718458239"


class CrossEmbodimentHeldoutEvaluationError(ValueError):
    pass


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossEmbodimentHeldoutEvaluationError(f"invalid JSON: {path}") from error
    if not isinstance(value, dict):
        raise CrossEmbodimentHeldoutEvaluationError("JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify(value: dict[str, Any], key: str, expected: str, schema: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossEmbodimentHeldoutEvaluationError(f"{schema} differs")


def _wrap(value: np.ndarray) -> np.ndarray:
    return np.arctan2(np.sin(value), np.cos(value))


def _normalize_input(values: np.ndarray) -> np.ndarray:
    scales = np.ones(28, dtype=np.float64)
    scales[3:6] = math.pi
    return (values.astype(np.float64) / scales).astype(np.float32)


def _metric(actual: np.ndarray, predicted: np.ndarray, scales: np.ndarray) -> dict[str, float]:
    error = predicted.astype(np.float64) - actual.astype(np.float64)
    error[:, 3:6] = _wrap(error[:, 3:6])
    normalized = error / scales
    return {
        "normalized_rmse": float(np.sqrt(np.mean(normalized ** 2))),
        "normalized_mae": float(np.mean(np.abs(normalized))),
        "translation_rmse_metres": float(np.sqrt(np.mean(error[:, :3] ** 2))),
        "orientation_rmse_wrapped_radians": float(np.sqrt(np.mean(error[:, 3:6] ** 2))),
        "gripper_rmse_normalized": float(np.sqrt(np.mean(error[:, 6] ** 2))),
    }


def _open_targets(cache_root: Path, episodes: list[int], metadata: np.ndarray, inputs: np.ndarray) -> tuple[np.ndarray, np.ndarray, str]:
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise CrossEmbodimentHeldoutEvaluationError("PyArrow is required") from error
    data = pq.read_table(cache_root / "data/chunk-000/file-000.parquet", columns=["observation.state", "action", "task_index"])
    states = data["observation.state"].to_pylist()
    actions = data["action"].to_pylist()
    tasks = data["task_index"].to_pylist()
    episode_rows = pq.read_table(cache_root / "meta/episodes/chunk-000/file-000.parquet", columns=["episode_index", "dataset_from_index", "dataset_to_index"]).to_pylist()
    expected_inputs: list[list[float]] = []
    expected_metadata: list[list[int]] = []
    targets: list[list[float]] = []
    task_ids: list[int] = []
    target_records: list[dict[str, Any]] = []
    for episode in episodes:
        row = episode_rows[episode]
        start, stop = int(row["dataset_from_index"]), int(row["dataset_to_index"])
        for index in range(start, stop - 1):
            state = np.asarray(states[index], dtype=np.float64)
            nxt = np.asarray(states[index + 1], dtype=np.float64)
            residual = nxt - state
            residual[3:6] = _wrap(residual[3:6])
            expected_inputs.append(list(state) + [0.0] * 7 + list(actions[index]) + [0.0] * 7)
            expected_metadata.append([2, episode, index - start])
            targets.append(list(residual) + [0.0] * 7)
            task_ids.append(int(tasks[index]))
            target_records.append({"episode_index": episode, "frame_index": index - start, "next_state": states[index + 1]})
    if not np.array_equal(np.asarray(expected_inputs, dtype=np.float32), inputs) or not np.array_equal(np.asarray(expected_metadata, dtype=np.int32), metadata):
        raise CrossEmbodimentHeldoutEvaluationError("opened role differs from committed inputs")
    return np.asarray(targets, dtype=np.float32), np.asarray(task_ids, dtype=np.int32), hashlib.sha256(canonical(target_records)).hexdigest()


def _model_predict(torch: Any, model: Any, values: np.ndarray, descriptor: np.ndarray, scales: np.ndarray, batch: int = 1024) -> np.ndarray:
    outputs: list[np.ndarray] = []
    normalized = _normalize_input(values)
    d = torch.from_numpy(np.ascontiguousarray(descriptor, dtype=np.int16))
    with torch.inference_mode():
        for start in range(0, len(values), batch):
            prediction = model(torch.from_numpy(normalized[start:start + batch]), d)[:, :7].cpu().numpy().astype(np.float64)
            outputs.append(prediction * scales)
    return np.concatenate(outputs, axis=0) if outputs else np.empty((0, 7), dtype=np.float64)


def _load_model(load_file: Any, path: Path, state_only: bool, expected_hash: str) -> Any:
    if _sha(path) != expected_hash:
        raise CrossEmbodimentHeldoutEvaluationError(f"checkpoint differs: {path.name}")
    model = build_typed_token_dynamics(state_only=state_only).cpu()
    model.load_state_dict(load_file(str(path), device="cpu"), strict=True)
    model.eval()
    return model


def _group(actual: np.ndarray, predictions: dict[str, np.ndarray], metadata: np.ndarray, tasks: np.ndarray, scales: np.ndarray) -> tuple[dict[str, Any], dict[str, Any]]:
    per_episode: dict[str, Any] = {}
    task_groups: dict[str, list[int]] = {}
    for episode in sorted(set(int(value) for value in metadata[:, 1])):
        indices = np.flatnonzero(metadata[:, 1] == episode)
        per_episode[str(episode)] = {name: _metric(actual[indices, :7], predicted[indices], scales) for name, predicted in predictions.items()}
        task_groups.setdefault(str(int(tasks[indices[0]])), []).extend(indices.tolist())
    per_task = {task: {name: _metric(actual[indices, :7], predicted[indices], scales) for name, predicted in predictions.items()} for task, indices in task_groups.items()}
    return per_episode, per_task


def _rollout(torch: Any, models: dict[str, Any], values: np.ndarray, targets: np.ndarray, metadata: np.ndarray,
             descriptor: np.ndarray, scales: np.ndarray, servo_gain: np.ndarray, horizons: list[int]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    model_names = list(models)
    for horizon in horizons:
        starts: list[int] = []
        for episode in sorted(set(int(value) for value in metadata[:, 1])):
            indices = np.flatnonzero(metadata[:, 1] == episode)
            starts.extend(indices[: max(0, len(indices) - horizon + 1)].tolist())
        starts_array = np.asarray(starts, dtype=np.int64)
        true_state = values[starts_array, :7].astype(np.float64).copy()
        for offset in range(horizon):
            residual = targets[starts_array + offset, :7].astype(np.float64)
            true_state += residual
            true_state[:, 3:6] = _wrap(true_state[:, 3:6])
        predicted_states = {name: values[starts_array, :7].astype(np.float64).copy() for name in model_names}
        persistence = values[starts_array, :7].astype(np.float64).copy()
        servo = persistence.copy()
        for offset in range(horizon):
            rows = starts_array + offset
            action = values[rows, 14:21].astype(np.float64)
            servo += action * servo_gain
            servo[:, 3:6] = _wrap(servo[:, 3:6])
            for name, model in models.items():
                model_input = values[rows].copy()
                model_input[:, :7] = predicted_states[name]
                residual = _model_predict(torch, model, model_input, descriptor, scales)
                predicted_states[name] += residual
                predicted_states[name][:, 3:6] = _wrap(predicted_states[name][:, 3:6])
        metrics = {name: _metric(true_state, state, scales) for name, state in predicted_states.items()}
        metrics["persistence"] = _metric(true_state, persistence, scales)
        metrics["target_train_servo"] = _metric(true_state, servo, scales)
        result[str(horizon)] = {"eligible_start_count": int(len(starts)), "models": metrics}
    return result


def evaluate_cross_embodiment_heldout(
    gate7_certificate_path: Path, gate7_evidence_path: Path, gate6_certificate_path: Path,
    policy_path: Path, role_certificate_path: Path, bundle_root: Path, droid_cache_root: Path,
    checkpoint_root: Path,
) -> dict[str, Any]:
    try:
        import torch
        from safetensors.torch import load_file
    except ImportError as error:
        raise CrossEmbodimentHeldoutEvaluationError("PyTorch and SafeTensors are required") from error
    gate7, evidence, gate6, policy, roles = map(_json, (gate7_certificate_path, gate7_evidence_path, gate6_certificate_path, policy_path, role_certificate_path))
    _verify(gate7, "target_adaptation_receipt_id", GATE7_RECEIPT, "worldmodel.round661.cross-embodiment-target-adaptation-certificate.v1")
    _verify(evidence, "evidence_identity", GATE7_EVIDENCE, "worldmodel.round661.cross-embodiment-target-adaptation-evidence.v1")
    if _sha(policy_path) != POLICY_SHA256 or gate7.get("retry_count") != 0:
        raise CrossEmbodimentHeldoutEvaluationError("frozen heldout policy or adaptation lineage differs")
    forbidden = [bundle_root / name for name in ("droid-heldout-task-test-target-residual.npy", "droid-stress-target-residual.npy", "droid-calibration-target-residual.npy")]
    if any(path.exists() for path in forbidden):
        raise CrossEmbodimentHeldoutEvaluationError("forbidden raw target artifact exists")
    files = ["droid-heldout-task-test-input-values.npy", "droid-heldout-task-test-metadata.npy", "droid-stress-input-values.npy", "droid-stress-metadata.npy", "droid-input-descriptor.npy"]
    hashes = {name: _sha(bundle_root / name) for name in files}
    descriptor = np.load(bundle_root / files[-1], allow_pickle=False)
    checkpoint_specs = {
        "source_conditioned": ("round661-source-conditioned.safetensors", False, gate6["checkpoints"]["conditioned"]["sha256"]),
        "source_state_only": ("round661-source-state-only.safetensors", True, gate6["checkpoints"]["state_only"]["sha256"]),
        "adapted_shared": ("round661-adapted-shared.safetensors", False, gate7["checkpoints"]["adapted_shared"]["sha256"]),
        "target_from_scratch_specialist": ("round661-target-from-scratch.safetensors", False, gate7["checkpoints"]["target_from_scratch_specialist"]["sha256"]),
        "target_state_only_specialist": ("round661-target-state-only.safetensors", True, gate7["checkpoints"]["target_state_only_specialist"]["sha256"]),
    }
    models = {name: _load_model(load_file, checkpoint_root / filename, state_only, digest) for name, (filename, state_only, digest) in checkpoint_specs.items()}
    torch.set_num_threads(1)
    scales = np.asarray(policy["normalization"]["droid_target_scales"], dtype=np.float64)
    servo_gain = np.asarray(gate7["target_train_servo"]["per_coordinate_gain"], dtype=np.float64)
    started = time.monotonic()
    role_outputs: dict[str, Any] = {}
    for role_name, prefix in (("droid_heldout_task_test", "droid-heldout-task-test"), ("droid_stress", "droid-stress")):
        values = np.load(bundle_root / f"{prefix}-input-values.npy", allow_pickle=False)
        metadata = np.load(bundle_root / f"{prefix}-metadata.npy", allow_pickle=False)
        source_role = "heldout_task_test" if role_name.endswith("heldout_task_test") else "stress"
        targets, tasks, commitment = _open_targets(droid_cache_root, roles["roles"][source_role]["episode_indices"], metadata, values)
        if commitment != roles["roles"][source_role]["target_commitment_sha256"]:
            raise CrossEmbodimentHeldoutEvaluationError(f"{role_name} target commitment differs")
        predictions = {name: _model_predict(torch, model, values, descriptor, scales) for name, model in models.items()}
        predictions["persistence"] = np.zeros((len(values), 7), dtype=np.float64)
        predictions["target_train_servo"] = values[:, 14:21].astype(np.float64) * servo_gain
        permuted_values = values.copy()
        shift = int(policy["zero_shot_calibration"]["action_permutation"]["shift"])
        for episode in sorted(set(int(value) for value in metadata[:, 1])):
            indices = np.flatnonzero(metadata[:, 1] == episode)
            permuted_values[indices, 14:21] = np.roll(values[indices, 14:21], shift=shift, axis=0)
        predictions["adapted_action_permuted"] = _model_predict(torch, models["adapted_shared"], permuted_values, descriptor, scales)
        aggregate = {name: _metric(targets[:, :7], prediction, scales) for name, prediction in predictions.items()}
        per_episode, per_task = _group(targets, predictions, metadata, tasks, scales)
        episode_scores = []
        radius = float(gate6["zero_shot_calibration"]["conformal_normalized_radius"])
        for episode in sorted(set(int(value) for value in metadata[:, 1])):
            indices = np.flatnonzero(metadata[:, 1] == episode)
            error = predictions["adapted_shared"][indices] - targets[indices, :7]
            error[:, 3:6] = _wrap(error[:, 3:6])
            score = float(np.max(np.abs(error) / scales))
            episode_scores.append({"episode_index": episode, "score": score, "covered": score <= radius})
        rollouts = _rollout(torch, models, values, targets, metadata, descriptor, scales, servo_gain, list(policy["metrics"]["rollout"]["horizons"]))
        role_outputs[role_name] = {
            "target_open_count": 1, "target_commitment_sha256": commitment,
            "episode_count": len(set(int(value) for value in metadata[:, 1])), "transition_count": int(len(values)),
            "aggregate_one_step": aggregate, "per_episode_one_step": per_episode, "per_task_one_step": per_task,
            "rollout": rollouts,
            "conformal": {
                "reference_model": "source_conditioned",
                "reference_zero_shot_calibration_radius": radius,
                "adapted_scores_evaluated_against_reference_radius_diagnostic_only": True,
                "formal_adapted_coverage_claim": False,
                "reason_formal_claim_unavailable": "radius_was_calibrated_for_frozen_source_model_not_post_calibration_adapted_model",
                "episode_scores": episode_scores,
                "covered_episodes_diagnostic": sum(row["covered"] for row in episode_scores),
                "empirical_episode_coverage_diagnostic": sum(row["covered"] for row in episode_scores) / len(episode_scores),
            },
        }
    heldout = role_outputs["droid_heldout_task_test"]
    metric = heldout["aggregate_one_step"]
    rollout10 = heldout["rollout"]["10"]["models"]
    thresholds = policy["heldout_evaluation"]["heldout_task_acceptance"]
    adapted_rmse = metric["adapted_shared"]["normalized_rmse"]
    criteria = {
        "beats_persistence": adapted_rmse <= float(thresholds["adapted_maximum_normalized_rmse_fraction_of_persistence"]) * metric["persistence"]["normalized_rmse"],
        "beats_target_train_servo": adapted_rmse <= float(thresholds["adapted_maximum_normalized_rmse_fraction_of_target_train_servo"]) * metric["target_train_servo"]["normalized_rmse"],
        "competitive_with_target_scratch": adapted_rmse <= float(thresholds["adapted_maximum_normalized_rmse_fraction_of_target_from_scratch_specialist"]) * metric["target_from_scratch_specialist"]["normalized_rmse"],
        "beats_target_state_only": adapted_rmse <= float(thresholds["adapted_maximum_normalized_rmse_fraction_of_target_state_only_specialist"]) * metric["target_state_only_specialist"]["normalized_rmse"],
        "action_permutation_increases_error": metric["adapted_action_permuted"]["normalized_rmse"] >= (1.0 + float(thresholds["action_permutation_minimum_rmse_increase_fraction"])) * adapted_rmse,
        "horizon10_beats_persistence": rollout10["adapted_shared"]["normalized_rmse"] <= float(thresholds["horizon10_adapted_maximum_normalized_rmse_fraction_of_persistence"]) * rollout10["persistence"]["normalized_rmse"],
    }
    accepted = all(criteria.values())
    negative_policy = policy["heldout_evaluation"]["negative_transfer"]
    negative_transfer = {
        "adapted_exceeds_target_specialist": adapted_rmse > float(negative_policy["flag_if_adapted_rmse_exceeds_target_specialist_fraction"]) * metric["target_from_scratch_specialist"]["normalized_rmse"],
        "adapted_horizon10_exceeds_persistence": rollout10["adapted_shared"]["normalized_rmse"] > rollout10["persistence"]["normalized_rmse"],
    }
    if {name: _sha(bundle_root / name) for name in files} != hashes or any(path.exists() for path in forbidden):
        raise CrossEmbodimentHeldoutEvaluationError("evaluation mutated frozen inputs or emitted target artifacts")
    result: dict[str, Any] = {
        "schema": "worldmodel.round661.cross-embodiment-heldout-evaluation-certificate.v1",
        "status": "heldout_accepted" if accepted else "heldout_rejected",
        "gate7_evidence_identity": GATE7_EVIDENCE, "gate7_receipt_id": GATE7_RECEIPT, "policy_sha256": POLICY_SHA256,
        "models_frozen_before_open": list(models), "checkpoint_sha256": {name: digest for name, (_, _, digest) in checkpoint_specs.items()},
        "roles": role_outputs, "heldout_acceptance_criteria": criteria, "heldout_accepted": accepted,
        "negative_transfer": negative_transfer, "negative_transfer_detected": any(negative_transfer.values()),
        "wall_clock_seconds_observed": time.monotonic() - started,
        "heldout_task_target_open_count": 1, "stress_target_open_count": 1,
        "raw_target_artifact_emitted": False, "retuning_performed": False, "retry_count": 0,
        "training_executed": False, "inference_executed": True, "visual_processing_performed": False,
        "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    result["heldout_evaluation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossEmbodimentHeldoutEvaluationError", "evaluate_cross_embodiment_heldout"]
