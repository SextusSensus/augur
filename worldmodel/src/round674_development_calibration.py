"""One-use development calibration for the frozen Round 673 primary ensemble."""
from __future__ import annotations

import dataclasses
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from .multitask_development_calibration import _load_aloha, _load_droid
from .panda_push_typed_transitions import _target_commitment
from .round672_development_training_runner import HORIZONS, TaskTensors
from .round673_functional_rollout import load_tasks
from .round674_evaluator import evaluate_rollout, restore_frozen_model
from .variable_scene_reasoning_contract import canonical


class Round674DevelopmentCalibrationError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _compile_sequences(metadata: np.ndarray) -> dict[int, np.ndarray]:
    lookup = {(int(episode), int(frame)): index for index, (episode, frame) in enumerate(metadata)}
    result: dict[int, np.ndarray] = {}
    for horizon in HORIZONS:
        sequences = []
        for index, (episode, frame) in enumerate(metadata):
            rows = [lookup.get((int(episode), int(frame) + offset)) for offset in range(horizon)]
            if all(row is not None for row in rows):
                sequences.append(rows)
        result[horizon] = np.asarray(sequences, np.int32)
    return result


def _task_from_arrays(template: TaskTensors, state: np.ndarray, action: np.ndarray, next_state: np.ndarray, metadata: np.ndarray) -> TaskTensors:
    if len(state) != len(action) or len(state) != len(next_state) or len(state) != len(metadata):
        raise Round674DevelopmentCalibrationError("calibration tensor cardinality differs")
    carrier = np.zeros((len(state), 32), np.float32)
    target = np.zeros((len(state), 32), np.float32)
    carrier[:, : template.state_dim] = state
    carrier[:, template.state_dim : template.state_dim + template.action_dim] = action
    target[:, : template.state_dim] = next_state
    task = dataclasses.replace(template, carrier=carrier, target_next=target, metadata=np.asarray(metadata, np.int32), sequences={})
    task.sequences = _compile_sequences(task.metadata)
    return task


def _load_calibration_tasks(root: Path, policy: dict[str, Any], templates: list[TaskTensors]) -> list[TaskTensors]:
    by_id = {task.task_id: task for task in templates}
    tasks = []
    for source in policy["sources"]:
        for key in ("data", "roles"):
            if _sha256(root / source[key]) != source[f"{key}_sha256"]:
                raise Round674DevelopmentCalibrationError("calibration source custody differs")
        if "episodes" in source and _sha256(root / source["episodes"]) != source["episodes_sha256"]:
            raise Round674DevelopmentCalibrationError("calibration episode custody differs")
        task_id = source["task_id"]
        template = by_id[task_id]
        if task_id == "aloha-transfer-cube":
            legacy = {**source, "reconstructed_target_npy_sha256": source["target_commitment"]}
            values, delta, metadata = _load_aloha(root, legacy)
            state = values[:, :14]; action = values[:, 14:28]; next_state = state + delta
        elif task_id == "droid-instruction-conditioned":
            legacy = {**source, "target_commitment_sha256": source["target_commitment"]}
            values, delta, metadata = _load_droid(root, legacy)
            state = values[:, :7]; action = values[:, 14:21]; next_state = state + delta[:, :7]
            next_state[:, 3:6] = np.arctan2(np.sin(next_state[:, 3:6]), np.cos(next_state[:, 3:6]))
        else:
            roles = json.loads((root / source["roles"]).read_text())
            episode_ids = np.asarray(roles["role_certificates"][source["source_role"]]["episode_ids"], np.int64)
            archive = np.load(root / source["data"])
            states = np.asarray(archive["state"], np.float32)
            actions = np.asarray(archive["action"], np.float32)
            if _target_commitment(states.astype(np.float64), episode_ids, source["commitment_horizons"]) != source["target_commitment"]:
                raise Round674DevelopmentCalibrationError("Panda calibration target commitment differs")
            state = states[episode_ids, :-1].reshape(-1, 13)
            action = actions[episode_ids].reshape(-1, 3)
            next_state = states[episode_ids, 1:].reshape(-1, 13)
            metadata = np.asarray([(int(episode), frame) for episode in episode_ids for frame in range(64)], np.int32)
        if len(state) != source["one_step_example_count"] or len(np.unique(metadata[:, 0])) != source["episode_count"]:
            raise Round674DevelopmentCalibrationError("calibration population differs")
        tasks.append(_task_from_arrays(template, np.asarray(state, np.float32), np.asarray(action, np.float32), np.asarray(next_state, np.float32), metadata))
    return tasks


def _circular_error(predicted: np.ndarray, target: np.ndarray, wrapped: tuple[int, ...]) -> np.ndarray:
    error = predicted - target
    for index in wrapped:
        error[..., index] = np.arctan2(np.sin(error[..., index]), np.cos(error[..., index]))
    return error


def _cell(models: list[Any], task: TaskTensors, sequences: np.ndarray, horizon: int, mode: str, alpha: float, fallback_quantile: float, batch_size: int = 64) -> dict[str, Any]:
    continuous = np.asarray(task.descriptors["continuous_target_mask"], bool)
    contact = np.asarray(task.descriptors["contact_target_mask"], bool)
    residual_scale = np.maximum(np.asarray(task.residual_scale, np.float64), 1e-6)
    sums = {key: 0.0 for key in ("normalized_sq", "normalized_abs", "native_sq", "persistence_sq", "physics_sq", "nll", "permuted_sq")}
    count = 0
    episode_scores: dict[int, float] = {}
    episode_epistemic: dict[int, float] = {}
    contact_counts = {"tp": 0, "tn": 0, "positive": 0, "negative": 0}
    for start in range(0, len(sequences), batch_size):
        chunk = sequences[start : start + batch_size]
        evaluations = [evaluate_rollout(model, task, chunk, horizon, mode) for model in models]
        predictions = np.stack([evaluation.predicted for evaluation in evaluations])
        target = evaluations[0].target.astype(np.float64)
        mean = predictions.mean(axis=0).astype(np.float64)
        aleatoric = np.stack([evaluation.aleatoric_variance for evaluation in evaluations]).mean(axis=0).astype(np.float64)
        epistemic_variance = predictions.var(axis=0).astype(np.float64)
        total_variance = np.maximum(aleatoric + epistemic_variance, 1e-12)
        error = _circular_error(mean, target, task.wrapped_indices)
        persistence_error = _circular_error(evaluations[0].persistence.astype(np.float64), target, task.wrapped_indices)
        physics_error = _circular_error(evaluations[0].physics_proposal.astype(np.float64), target, task.wrapped_indices)
        mask = np.broadcast_to(continuous, error.shape)
        scale = np.broadcast_to(residual_scale, error.shape)
        standardized = error / scale
        sums["normalized_sq"] += float(np.square(standardized[mask]).sum())
        sums["normalized_abs"] += float(np.abs(standardized[mask]).sum())
        sums["native_sq"] += float(np.square(error[mask]).sum())
        sums["persistence_sq"] += float(np.square((persistence_error / scale)[mask]).sum())
        sums["physics_sq"] += float(np.square((physics_error / scale)[mask]).sum())
        sums["nll"] += float((0.5 * (np.square(error) / total_variance + np.log(total_variance)))[mask].sum())
        count += int(mask.sum())
        permutation = np.roll(np.arange(len(chunk)), 1)
        permuted_predictions = np.stack([evaluate_rollout(model, task, chunk, horizon, mode, action_permutation=permutation).predicted for model in models]).mean(axis=0).astype(np.float64)
        permuted_error = _circular_error(permuted_predictions, target, task.wrapped_indices) / scale
        sums["permuted_sq"] += float(np.square(permuted_error[mask]).sum())
        score_coordinate = np.abs(error) / np.sqrt(total_variance)
        epistemic_coordinate = np.sqrt(epistemic_variance) / scale
        episodes = task.metadata[chunk[:, 0], 0]
        for row_index, episode in enumerate(episodes):
            score = float(np.max(score_coordinate[row_index][:, continuous]))
            uncertainty = float(np.max(epistemic_coordinate[row_index][:, continuous]))
            episode_scores[int(episode)] = max(episode_scores.get(int(episode), 0.0), score)
            episode_epistemic[int(episode)] = max(episode_epistemic.get(int(episode), 0.0), uncertainty)
        if contact.any():
            probability = np.stack([evaluation.contact_probability for evaluation in evaluations]).mean(axis=0)
            label = target[..., contact] >= 0.5
            predicted = probability[..., contact] >= 0.5
            contact_counts["tp"] += int(np.sum(predicted & label)); contact_counts["tn"] += int(np.sum((~predicted) & (~label)))
            contact_counts["positive"] += int(np.sum(label)); contact_counts["negative"] += int(np.sum(~label))
    scores = np.asarray([episode_scores[key] for key in sorted(episode_scores)], np.float64)
    uncertainties = np.asarray([episode_epistemic[key] for key in sorted(episode_epistemic)], np.float64)
    n = len(scores); conformal_rank = min(n, math.ceil((n + 1) * (1 - alpha))); fallback_rank = min(n, math.ceil((n + 1) * fallback_quantile))
    rmse = math.sqrt(sums["normalized_sq"] / count); permuted_rmse = math.sqrt(sums["permuted_sq"] / count)
    result = {
        "sequence_count": len(sequences), "episode_count": n, "continuous_coordinate_uses": count,
        "normalized_rmse": rmse, "normalized_mae": sums["normalized_abs"] / count,
        "native_rmse": math.sqrt(sums["native_sq"] / count),
        "persistence_normalized_rmse": math.sqrt(sums["persistence_sq"] / count),
        "physics_normalized_rmse": math.sqrt(sums["physics_sq"] / count),
        "negative_log_likelihood": sums["nll"] / count,
        "episode_path_maximum": float(scores.max()),
        "action_permutation_relative_rmse_increase": permuted_rmse / max(rmse, 1e-12) - 1.0,
        "conformal_rank": conformal_rank, "conformal_radius": float(np.sort(scores)[conformal_rank - 1]),
        "empirical_episode_coverage": float(np.mean(scores <= np.sort(scores)[conformal_rank - 1])),
        "fallback_rank": fallback_rank, "epistemic_threshold": float(np.sort(uncertainties)[fallback_rank - 1]),
        "episode_score_sha256": hashlib.sha256(scores.astype("<f8").tobytes()).hexdigest(),
        "episode_epistemic_sha256": hashlib.sha256(uncertainties.astype("<f8").tobytes()).hexdigest(),
    }
    if contact.any():
        result["contact_balanced_accuracy"] = 0.5 * (contact_counts["tp"] / max(contact_counts["positive"], 1) + contact_counts["tn"] / max(contact_counts["negative"], 1))
    if not all(np.isfinite(value) for key, value in result.items() if isinstance(value, float)):
        raise Round674DevelopmentCalibrationError("nonfinite calibration result")
    return result


def execute(root: Path, authorization_path: Path, output: Path) -> dict[str, Any]:
    authorization = json.loads(authorization_path.read_text())
    if authorization.get("schema") != "worldmodel.round674.development-calibration-authorization.v1" or authorization.get("status") != "authorized-one-use-before-open":
        raise Round674DevelopmentCalibrationError("calibration authorization differs")
    unsigned_authorization = dict(authorization)
    authorization_id = unsigned_authorization.pop("authorization_id", None)
    if authorization_id != hashlib.sha256(canonical(unsigned_authorization)).hexdigest():
        raise Round674DevelopmentCalibrationError("calibration authorization identity differs")
    for key in ("candidate", "custody", "evaluator", "implementation", "static_preflight"):
        if _sha256(root / authorization[key]["path"]) != authorization[key]["sha256"]:
            raise Round674DevelopmentCalibrationError("calibration source custody differs")
    if output.resolve() != (root / authorization["output"]).resolve():
        raise Round674DevelopmentCalibrationError("calibration output path differs")
    if output.exists():
        raise Round674DevelopmentCalibrationError("development calibration already opened")
    registry = root / authorization["one_use_registry"]
    if registry.exists():
        raise Round674DevelopmentCalibrationError("calibration authorization already consumed")
    policy = json.loads((root / authorization["candidate"]["path"]).read_text())
    if policy["development_calibration_open_count"] != 0 or policy["protected_target_open_count"] != 0:
        raise Round674DevelopmentCalibrationError("calibration open boundary differs")
    receipt = {"schema":"worldmodel.round674.development-calibration-consumption.v1","authorization_sha256":_sha256(authorization_path),"open_count_before":0,"open_count_after":1,"retry_count":0}
    receipt["consumption_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    registry.parent.mkdir(parents=True, exist_ok=True)
    with registry.open("xb") as stream:
        stream.write(canonical(receipt))
    custody = json.loads((root / authorization["custody"]["path"]).read_text())
    templates = load_tasks(root, root / custody["rollout_semantics"]["path"])
    tasks = _load_calibration_tasks(root, policy, templates)
    models = []
    before: list[str] = []
    for run_id in custody["primary_members"]:
        item = custody["terminal_models"][run_id]
        models.append(restore_frozen_model(root / item["model"]["path"], item["parameter_digest"]))
        before.append(item["parameter_digest"])
    cells: dict[str, Any] = {}
    for task in tasks:
        for horizon in HORIZONS:
            for mode in ("teacher_forced", "closed_loop"):
                key = f"{task.task_id}|h{horizon}|{mode}"
                cells[key] = _cell(models, task, task.sequences[horizon], horizon, mode, policy["conformal"]["miscoverage_alpha"], policy["fallback"]["quantile"])
    from .round672_development_training_execution import parameter_digest
    if [parameter_digest(model) for model in models] != before:
        raise Round674DevelopmentCalibrationError("calibration modified frozen weights")
    result = {
        "schema":"worldmodel.round674.development-calibration-certificate.v1","round":674,"gate":3,"status":"calibration-complete-thresholds-frozen",
        "authorization_sha256":_sha256(authorization_path),"consumption_id":receipt["consumption_id"],"calibration_role":"development_calibration","calibration_open_count":1,
        "episode_count":sum(source["episode_count"] for source in policy["sources"]),"one_step_example_count":sum(source["one_step_example_count"] for source in policy["sources"]),
        "cell_count":len(cells),"cells":cells,"weights_modified":False,"checkpoint_selection_performed":False,"raw_calibration_target_artifact_emitted":False,
        "protected_target_open_count":0,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"progress_change_allowed":False,
    }
    result["calibration_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    output.parent.mkdir(parents=True, exist_ok=True); output.write_bytes(canonical(result)); return result


__all__ = ["Round674DevelopmentCalibrationError", "execute"]
