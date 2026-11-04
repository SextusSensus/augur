"""GPU-safe functional rollout composition for Round 673.

This module reuses the frozen Round 672 data and sampler contracts but never mutates a
differentiable view in place.
"""
from __future__ import annotations

import numpy as np

from .round672_development_training_runner import (
    HORIZONS,
    Round672DevelopmentTrainingError,
    TaskTensors,
    load_tasks as load_round672_tasks,
)


class Round673FunctionalRolloutError(Round672DevelopmentTrainingError):
    pass


def load_tasks(root, policy_path):
    """Load frozen tensors and apply the preregistered degenerate-IQR fallback."""
    tasks = load_round672_tasks(root, policy_path)
    tensor_dir = root / "data/round672-development-tensors"
    for task in tasks:
        residual = np.load(tensor_dir / f"{task.prefix}-one_step_residual.npy", mmap_mode="r")
        empirical_std = np.asarray(residual.std(axis=0), np.float32)
        task.residual_scale = np.where(task.residual_scale <= 1.000001e-6, np.maximum(empirical_std, 1e-6), task.residual_scale).astype(np.float32)
    return tasks


def _wrap_columns(value, indices: tuple[int, ...]):
    import torch

    wrapped = set(indices)
    return torch.stack([
        torch.atan2(torch.sin(value[:, index]), torch.cos(value[:, index])) if index in wrapped else value[:, index]
        for index in range(value.shape[1])
    ], dim=1)


def dynamic_proposal(task: TaskTensors, state, action):
    import torch

    if task.task_id == "panda-contact-push":
        parameters = task.analytic["parameters"]
        gain = torch.as_tensor(parameters["diagonal_action_gain"], dtype=state.dtype, device=state.device)
        retention = torch.as_tensor(parameters["diagonal_velocity_retention"], dtype=state.dtype, device=state.device)
        dt = float(task.analytic["time_step_seconds"])
        proposal = torch.cat((
            state[:, 0:3] + action[:, 0:3] * gain,
            state[:, 3:6] + dt * state[:, 6:9],
            state[:, 6:9] * retention,
            state[:, 9:12],
            state[:, 12:13],
        ), dim=1)
    else:
        proposal = state
    return _wrap_columns(proposal, task.wrapped_indices) if task.wrapped_indices else proposal


def rollout_loss(model, task: TaskTensors, sequences: np.ndarray, horizon: int, mode: str, variant: str = "primary"):
    import torch
    import torch.nn.functional as F

    if mode not in {"teacher_forced", "closed_loop"} or sequences.shape[1] != horizon:
        raise Round673FunctionalRolloutError("rollout batch differs")
    device = next(model.parameters()).device
    batch = len(sequences)
    state = torch.as_tensor(np.asarray(task.carrier[sequences[:, 0], : task.state_dim]), device=device)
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
    task_id = torch.full((batch,), task.task_code, dtype=torch.long, device=device)
    horizon_id = torch.full((batch,), HORIZONS.index(horizon), dtype=torch.long, device=device)
    relation_index = torch.as_tensor(task.relations, dtype=torch.long, device=device).expand(batch, -1, -1)
    relation_type = torch.as_tensor(task.relation_types, dtype=torch.long, device=device).expand(batch, -1)
    losses = []
    diagnostics = []
    for rollout_step in range(horizon):
        row = sequences[:, rollout_step]
        observed = torch.as_tensor(np.asarray(task.carrier[row]), device=device)
        native = observed if mode == "teacher_forced" or rollout_step == 0 else torch.cat((state, observed[:, task.state_dim:]), dim=1)
        state = native[:, : task.state_dim]
        action = native[:, task.state_dim : task.state_dim + task.action_dim]
        normalized = torch.where(valid, (native - center) / scale, torch.zeros_like(native))
        out = model(
            normalized[:, :, None], valid, **descriptor_ids,
            horizon_id=horizon_id, body_id=body, task_id=task_id,
            relation_index=None if variant == "no_relations" else relation_index,
            relation_type=None if variant == "no_relations" else relation_type,
            state_only=variant == "state_only",
            use_body_adapter=variant != "no_body_adapter",
            use_task_adapter=variant != "no_task_adapter",
        )
        proposal_state = dynamic_proposal(task, state, action)
        proposal = torch.cat((proposal_state, torch.zeros((batch, 32-task.state_dim), dtype=state.dtype, device=device)), dim=1)
        predicted = proposal + out["mean"] * residual_scale + residual_center
        predicted = torch.where(exact, native, predicted)
        predicted = torch.where(valid, predicted, torch.zeros_like(predicted))
        predicted = _wrap_columns(predicted, task.wrapped_indices) if task.wrapped_indices else predicted
        target = torch.as_tensor(np.asarray(task.target_next[row]), device=device)
        error = predicted - target
        error = _wrap_columns(error, task.wrapped_indices) if task.wrapped_indices else error
        standardized = error / residual_scale.clamp_min(1e-6)
        log_variance = out["log_variance"]
        nll = 0.5 * (standardized.square() * torch.exp(-log_variance) + log_variance)
        continuous_loss = nll[continuous].mean() + F.huber_loss(standardized[continuous], torch.zeros_like(standardized[continuous]), delta=1.0)
        reconstruction = (error[continuous] / scale.expand_as(error)[continuous].clamp_min(1e-6)).square().mean()
        residual_regularizer = out["mean"][continuous].square().mean()
        contact_loss = torch.zeros((), device=device)
        if bool(contact.any()):
            contact_loss = F.binary_cross_entropy_with_logits(out["contact_logits"][contact], target[contact])
            predicted = torch.where(contact, torch.sigmoid(out["contact_logits"]), predicted)
        step_loss = continuous_loss + 0.10 * reconstruction + 0.05 * residual_regularizer + contact_loss
        if not torch.isfinite(step_loss):
            raise Round673FunctionalRolloutError("nonfinite rollout loss")
        losses.append(step_loss)
        diagnostics.append({"step":rollout_step,"continuous":float(continuous_loss.detach()),"reconstruction":float(reconstruction.detach()),"residual_regularizer":float(residual_regularizer.detach()),"contact":float(contact_loss.detach())})
        state = predicted[:, : task.state_dim]
    total = torch.stack(losses).mean()
    return total, {"task_id":task.task_id,"horizon":horizon,"mode":mode,"variant":variant,"steps":diagnostics,"loss":float(total.detach()),"batch_size":batch}


__all__ = ["Round673FunctionalRolloutError", "dynamic_proposal", "load_tasks", "rollout_loss"]
