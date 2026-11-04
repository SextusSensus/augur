"""Deterministic Round 672 development training core.

The zero-step audit may call every function here. Positive optimizer updates require a
separate, hash-bound authorization and are intentionally not exposed yet.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .hierarchical_relational_dynamics_v1 import build_model
from .round672_rollout_training_semantics import compile_sequences


class Round672DevelopmentTrainingError(ValueError):
    pass


HORIZONS = (1, 2, 5, 10, 25)
HORIZON_CYCLE = (1,) * 35 + (2,) * 25 + (5,) * 20 + (10,) * 12 + (25,) * 8
MODE_CYCLE = ("teacher_forced",) * 60 + ("closed_loop",) * 40


@dataclass
class TaskTensors:
    task_id: str
    prefix: str
    body_id: int
    task_code: int
    state_dim: int
    action_dim: int
    carrier: np.ndarray
    target_next: np.ndarray
    metadata: np.ndarray
    center: np.ndarray
    scale: np.ndarray
    residual_center: np.ndarray
    residual_scale: np.ndarray
    descriptors: dict[str, np.ndarray]
    relations: np.ndarray
    relation_types: np.ndarray
    sequences: dict[int, np.ndarray]
    wrapped_indices: tuple[int, ...]
    analytic: dict[str, Any] | None


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_tasks(root: Path, policy_path: Path) -> list[TaskTensors]:
    policy = json.loads(policy_path.read_text())
    if policy.get("status") != "frozen-before-runner-implementation-or-training" or policy.get("training_allowed"):
        raise Round672DevelopmentTrainingError("training semantics authority differs")
    manifest_path = root / policy["tensor_manifest"]["path"]
    if _sha(manifest_path) != policy["tensor_manifest"]["sha256"]:
        raise Round672DevelopmentTrainingError("training tensor lineage differs")
    manifest = json.loads(manifest_path.read_text())
    tensor_dir = manifest_path.parent
    source_policy = json.loads((root / "specs/round672_gate6_development_tensor_preflight.json").read_text())
    sources = {item["task_id"]: item for item in source_policy["sources"]}
    descriptors = ("entity_kind", "quantity_family", "role_id", "topology_id", "frame_id", "valid_mask", "continuous_target_mask", "contact_target_mask", "exact_copy_mask")
    tasks = []
    for summary in manifest["tasks"]:
        task_id = summary["task_id"]
        source = sources[task_id]
        prefix = source["prefix"]
        analytic = json.loads((root / source["analytic_prior"]).read_text()) if task_id == "panda-contact-push" else None
        task = TaskTensors(
            task_id=task_id,
            prefix=prefix,
            body_id=summary["body_id"],
            task_code=summary["task_id_code"],
            state_dim=summary["state_dimension"],
            action_dim=summary["action_dimension"],
            carrier=np.load(tensor_dir / f"{prefix}-carrier.npy", mmap_mode="r"),
            target_next=np.load(tensor_dir / f"{prefix}-target_next.npy", mmap_mode="r"),
            metadata=np.load(tensor_dir / f"{prefix}-metadata.npy", mmap_mode="r"),
            center=np.load(tensor_dir / f"{prefix}-normalization_center.npy"),
            scale=np.load(tensor_dir / f"{prefix}-normalization_scale.npy"),
            residual_center=np.load(tensor_dir / f"{prefix}-residual_center.npy"),
            residual_scale=np.load(tensor_dir / f"{prefix}-residual_scale.npy"),
            descriptors={name: np.load(tensor_dir / f"{prefix}-{name}.npy") for name in descriptors},
            relations=np.load(tensor_dir / f"{prefix}-relations.npy"),
            relation_types=np.load(tensor_dir / f"{prefix}-relation_types.npy"),
            sequences={},
            wrapped_indices=tuple(source["wrapped_state_indices"]),
            analytic=analytic,
        )
        task.sequences = compile_sequences(tensor_dir, summary, list(HORIZONS))
        tasks.append(task)
    if len(tasks) != 3:
        raise Round672DevelopmentTrainingError("development task count differs")
    return tasks


def schedule_entry(step_index: int) -> dict[str, Any]:
    if step_index < 0:
        raise Round672DevelopmentTrainingError("negative step index")
    cycle = step_index % 100
    # Coprime rotation prevents rollout mode and horizon from remaining nested.
    return {"source_index": step_index % 3, "horizon": HORIZON_CYCLE[cycle], "mode": MODE_CYCLE[(cycle * 37) % 100], "cycle_index": cycle}


def deterministic_batch(task: TaskTensors, horizon: int, seed: int, batch_ordinal: int, batch_size: int = 128) -> np.ndarray:
    sequences = task.sequences[horizon]
    episode = task.metadata[sequences[:, 0], 0]
    unique = np.unique(episode)
    rng = np.random.default_rng(seed + horizon * 1009 + batch_ordinal // max(1, math.ceil(len(sequences) / batch_size)))
    episode_order = rng.permutation(unique)
    order = np.concatenate([np.flatnonzero(episode == item) for item in episode_order])
    start = (batch_ordinal * batch_size) % len(order)
    selected = np.resize(order, start + batch_size)[start : start + batch_size]
    return sequences[selected]


def _dynamic_proposal(task: TaskTensors, state, action):
    import torch

    proposal = state.clone()
    if task.task_id == "panda-contact-push":
        parameters = task.analytic["parameters"]
        gain = torch.as_tensor(parameters["diagonal_action_gain"], dtype=state.dtype, device=state.device)
        retention = torch.as_tensor(parameters["diagonal_velocity_retention"], dtype=state.dtype, device=state.device)
        dt = float(task.analytic["time_step_seconds"])
        proposal[:, 0:3] = state[:, 0:3] + action[:, 0:3] * gain
        proposal[:, 3:6] = state[:, 3:6] + dt * state[:, 6:9]
        proposal[:, 6:9] = state[:, 6:9] * retention
        proposal[:, 9:12] = state[:, 9:12]
        proposal[:, 12] = state[:, 12]
    for index in task.wrapped_indices:
        proposal[:, index] = torch.atan2(torch.sin(proposal[:, index]), torch.cos(proposal[:, index]))
    return proposal


def rollout_loss(model, task: TaskTensors, sequences: np.ndarray, horizon: int, mode: str, variant: str = "primary"):
    import torch
    import torch.nn.functional as F

    if mode not in {"teacher_forced", "closed_loop"} or sequences.shape[1] != horizon:
        raise Round672DevelopmentTrainingError("rollout batch differs")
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
        native = torch.as_tensor(np.asarray(task.carrier[row]), device=device).clone()
        if mode == "closed_loop" and rollout_step > 0:
            native[:, : task.state_dim] = state
        else:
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
        proposal_state = _dynamic_proposal(task, state, action)
        proposal = torch.zeros_like(native)
        proposal[:, : task.state_dim] = proposal_state
        predicted = proposal + out["mean"] * residual_scale + residual_center
        predicted = torch.where(exact, native, predicted)
        predicted = torch.where(valid, predicted, torch.zeros_like(predicted))
        for index in task.wrapped_indices:
            predicted[:, index] = torch.atan2(torch.sin(predicted[:, index]), torch.cos(predicted[:, index]))
        target = torch.as_tensor(np.asarray(task.target_next[row]), device=device)
        error = predicted - target
        for index in task.wrapped_indices:
            error[:, index] = torch.atan2(torch.sin(error[:, index]), torch.cos(error[:, index]))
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
            raise Round672DevelopmentTrainingError("nonfinite rollout loss")
        losses.append(step_loss)
        diagnostics.append({"step": rollout_step, "continuous": float(continuous_loss.detach()), "reconstruction": float(reconstruction.detach()), "residual_regularizer": float(residual_regularizer.detach()), "contact": float(contact_loss.detach())})
        state = predicted[:, : task.state_dim]
    total = torch.stack(losses).mean()
    return total, {"task_id": task.task_id, "horizon": horizon, "mode": mode, "variant": variant, "steps": diagnostics, "loss": float(total.detach()), "batch_size": batch}


def initialized_model(seed: int, device: str = "cpu"):
    import torch

    torch.manual_seed(seed)
    if device.startswith("cuda"):
        torch.cuda.manual_seed_all(seed)
    return build_model().to(device)


__all__ = ["HORIZONS", "Round672DevelopmentTrainingError", "TaskTensors", "deterministic_batch", "initialized_model", "load_tasks", "rollout_loss", "schedule_entry"]
