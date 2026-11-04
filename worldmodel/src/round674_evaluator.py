"""Inference-only evaluator for the frozen Round 673 physical dynamics models."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from safetensors.torch import load_file

from .hierarchical_relational_dynamics_v1 import build_model
from .round672_development_training_execution import parameter_digest
from .round672_development_training_runner import HORIZONS, TaskTensors
from .round673_functional_rollout import _wrap_columns, dynamic_proposal


class Round674EvaluationError(RuntimeError):
    pass


@dataclass(frozen=True)
class RolloutEvaluation:
    task_id: str
    horizon: int
    mode: str
    variant: str
    predicted: np.ndarray
    target: np.ndarray
    aleatoric_variance: np.ndarray
    physics_proposal: np.ndarray
    persistence: np.ndarray
    valid_mask: np.ndarray
    continuous_mask: np.ndarray
    contact_mask: np.ndarray
    contact_probability: np.ndarray
    wrapped_indices: tuple[int, ...]


def restore_frozen_model(model_path: Path, expected_parameter_digest: str, device: str = "cuda:0"):
    model = build_model().to(device)
    model.load_state_dict(load_file(str(model_path), device=device))
    model.eval()
    if parameter_digest(model) != expected_parameter_digest:
        raise Round674EvaluationError("frozen model parameter digest differs")
    return model


def evaluate_rollout(
    model,
    task: TaskTensors,
    sequences: np.ndarray,
    horizon: int,
    mode: str,
    variant: str = "primary",
    action_permutation: np.ndarray | None = None,
) -> RolloutEvaluation:
    if mode not in {"teacher_forced", "closed_loop"} or horizon not in HORIZONS or sequences.ndim != 2 or sequences.shape[1] != horizon:
        raise Round674EvaluationError("evaluation rollout request differs")
    if action_permutation is not None and (action_permutation.shape != (len(sequences),) or set(action_permutation.tolist()) != set(range(len(sequences)))):
        raise Round674EvaluationError("action permutation differs")
    device = next(model.parameters()).device
    batch = len(sequences)
    center = torch.as_tensor(task.center, device=device)
    scale = torch.as_tensor(task.scale, device=device)
    residual_center = torch.as_tensor(task.residual_center, device=device)
    residual_scale = torch.as_tensor(task.residual_scale, device=device)
    desc = {name: torch.as_tensor(value, device=device) for name, value in task.descriptors.items()}
    descriptor_ids = {name: desc[name].long().expand(batch, -1) for name in ("entity_kind", "quantity_family", "role_id", "topology_id", "frame_id")}
    valid = desc["valid_mask"].bool().expand(batch, -1)
    continuous = desc["continuous_target_mask"].bool().expand(batch, -1)
    contact = desc["contact_target_mask"].bool().expand(batch, -1)
    exact = desc["exact_copy_mask"].bool().expand(batch, -1)
    body = torch.full((batch,), task.body_id, dtype=torch.long, device=device)
    task_code = torch.full((batch,), task.task_code, dtype=torch.long, device=device)
    horizon_id = torch.full((batch,), HORIZONS.index(horizon), dtype=torch.long, device=device)
    relation_index = torch.as_tensor(task.relations, dtype=torch.long, device=device).expand(batch, -1, -1)
    relation_type = torch.as_tensor(task.relation_types, dtype=torch.long, device=device).expand(batch, -1)
    state = torch.as_tensor(np.asarray(task.carrier[sequences[:, 0], : task.state_dim]), device=device)
    predictions: list[torch.Tensor] = []
    targets: list[torch.Tensor] = []
    variances: list[torch.Tensor] = []
    proposals: list[torch.Tensor] = []
    persistences: list[torch.Tensor] = []
    contacts: list[torch.Tensor] = []
    with torch.inference_mode():
        for rollout_step in range(horizon):
            row = sequences[:, rollout_step]
            observed = torch.as_tensor(np.asarray(task.carrier[row]), device=device)
            native = observed if mode == "teacher_forced" or rollout_step == 0 else torch.cat((state, observed[:, task.state_dim:]), dim=1)
            state = native[:, : task.state_dim]
            action = native[:, task.state_dim : task.state_dim + task.action_dim]
            if action_permutation is not None:
                action = action[torch.as_tensor(action_permutation, dtype=torch.long, device=device)]
                native = torch.cat((native[:, : task.state_dim], action, native[:, task.state_dim + task.action_dim :]), dim=1)
            normalized = torch.where(valid, (native - center) / scale, torch.zeros_like(native))
            output = model(
                normalized[:, :, None], valid, **descriptor_ids,
                horizon_id=horizon_id, body_id=body, task_id=task_code,
                relation_index=None if variant == "no_relations" else relation_index,
                relation_type=None if variant == "no_relations" else relation_type,
                state_only=variant == "state_only",
                use_body_adapter=variant != "no_body_adapter",
                use_task_adapter=variant != "no_task_adapter",
            )
            proposal_state = dynamic_proposal(task, state, action)
            proposal = torch.cat((proposal_state, torch.zeros((batch, 32 - task.state_dim), dtype=state.dtype, device=device)), dim=1)
            predicted = proposal + output["mean"] * residual_scale + residual_center
            predicted = torch.where(exact, native, predicted)
            predicted = torch.where(valid, predicted, torch.zeros_like(predicted))
            predicted = _wrap_columns(predicted, task.wrapped_indices) if task.wrapped_indices else predicted
            contact_probability = torch.sigmoid(output["contact_logits"])
            predicted = torch.where(contact, contact_probability, predicted)
            target = torch.as_tensor(np.asarray(task.target_next[row]), device=device)
            predictions.append(predicted.cpu())
            targets.append(target.cpu())
            variances.append((torch.exp(output["log_variance"]) * residual_scale.square()).cpu())
            proposals.append(proposal.cpu())
            persistence = torch.cat((state, torch.zeros((batch, 32 - task.state_dim), dtype=state.dtype, device=device)), dim=1)
            persistences.append(persistence.cpu())
            contacts.append(contact_probability.cpu())
            state = predicted[:, : task.state_dim]
    return RolloutEvaluation(
        task_id=task.task_id,
        horizon=horizon,
        mode=mode,
        variant=variant,
        predicted=torch.stack(predictions, dim=1).numpy(),
        target=torch.stack(targets, dim=1).numpy(),
        aleatoric_variance=torch.stack(variances, dim=1).numpy(),
        physics_proposal=torch.stack(proposals, dim=1).numpy(),
        persistence=torch.stack(persistences, dim=1).numpy(),
        valid_mask=np.broadcast_to(np.asarray(task.descriptors["valid_mask"], bool), (batch, horizon, 32)).copy(),
        continuous_mask=np.broadcast_to(np.asarray(task.descriptors["continuous_target_mask"], bool), (batch, horizon, 32)).copy(),
        contact_mask=np.broadcast_to(np.asarray(task.descriptors["contact_target_mask"], bool), (batch, horizon, 32)).copy(),
        contact_probability=torch.stack(contacts, dim=1).numpy(),
        wrapped_indices=task.wrapped_indices,
    )


def prediction_metrics(evaluation: RolloutEvaluation, residual_scale: np.ndarray) -> dict[str, float]:
    mask = evaluation.continuous_mask
    error = evaluation.predicted - evaluation.target
    persistence_error = evaluation.persistence - evaluation.target
    physics_error = evaluation.physics_proposal - evaluation.target
    for index in evaluation.wrapped_indices:
        error[:, :, index] = np.arctan2(np.sin(error[:, :, index]), np.cos(error[:, :, index]))
        persistence_error[:, :, index] = np.arctan2(np.sin(persistence_error[:, :, index]), np.cos(persistence_error[:, :, index]))
        physics_error[:, :, index] = np.arctan2(np.sin(physics_error[:, :, index]), np.cos(physics_error[:, :, index]))
    scale = np.broadcast_to(np.asarray(residual_scale, np.float64), error.shape)
    standardized = error / np.maximum(scale, 1e-6)
    variance = np.maximum(evaluation.aleatoric_variance, 1e-12)
    values = {
        "normalized_rmse": float(np.sqrt(np.mean(np.square(standardized[mask])))),
        "normalized_mae": float(np.mean(np.abs(standardized[mask]))),
        "native_rmse": float(np.sqrt(np.mean(np.square(error[mask])))),
        "persistence_normalized_rmse": float(np.sqrt(np.mean(np.square((persistence_error / np.maximum(scale, 1e-6))[mask])))),
        "physics_normalized_rmse": float(np.sqrt(np.mean(np.square((physics_error / np.maximum(scale, 1e-6))[mask])))),
        "negative_log_likelihood": float(np.mean((0.5 * (np.square(error) / variance + np.log(variance)))[mask])),
        "episode_path_maximum": float(np.max(np.abs(standardized[mask]))),
    }
    if not all(np.isfinite(value) for value in values.values()):
        raise Round674EvaluationError("nonfinite prediction metric")
    return values


__all__ = ["RolloutEvaluation", "Round674EvaluationError", "evaluate_rollout", "prediction_metrics", "restore_frozen_model"]
