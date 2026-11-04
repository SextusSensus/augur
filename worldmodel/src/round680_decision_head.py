"""Shared goal-conditioned value head and frozen Round 680 training semantics."""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class Round680TrainingError(ValueError):
    pass


class SharedDecisionValueHead(nn.Module):
    def __init__(self, input_width: int = 477):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_width, 256), nn.LayerNorm(256), nn.GELU(),
            nn.Linear(256, 128), nn.LayerNorm(128), nn.GELU(),
            nn.Linear(128, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.network(features).squeeze(-1)


def canonical_id(value: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tensor_tree_hash(state: dict[str, torch.Tensor]) -> str:
    digest = hashlib.sha256()
    for key in sorted(state):
        value = state[key].detach().cpu().contiguous()
        digest.update(key.encode()); digest.update(str(value.dtype).encode()); digest.update(str(tuple(value.shape)).encode()); digest.update(value.numpy().tobytes())
    return digest.hexdigest()


def task_utility_normalization(utilities: np.ndarray, tasks: np.ndarray, train_mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    means, scales = np.empty(3, np.float32), np.empty(3, np.float32)
    for task in range(3):
        values = utilities[train_mask & (tasks == task)].reshape(-1).astype(np.float64)
        if not len(values) or not np.isfinite(values).all():
            raise Round680TrainingError("task utility training role differs")
        means[task] = values.mean(); scales[task] = values.std()
        if scales[task] <= 1e-8:
            raise Round680TrainingError("task utility scale is degenerate")
    return means, scales


def train_member(
    features: torch.Tensor,
    utilities_raw: torch.Tensor,
    tasks: torch.Tensor,
    utility_mean: torch.Tensor,
    utility_scale: torch.Tensor,
    seed: int,
    steps: int,
    device: torch.device,
) -> tuple[SharedDecisionValueHead, list[dict[str, float]], dict[str, Any]]:
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if device.type == "cuda":
        torch.cuda.manual_seed_all(seed)
    model = SharedDecisionValueHead().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    generator = torch.Generator(device="cpu").manual_seed(seed)
    trace, started = [], perf_counter()
    count = features.shape[0]
    for step in range(1, steps + 1):
        indices = torch.randint(0, count, (64,), generator=generator).to(device)
        x = features[indices]
        raw = utilities_raw[indices]
        task = tasks[indices]
        target = (raw - utility_mean[task, None]) / utility_scale[task, None]
        prediction = model(x)
        regression = F.huber_loss(prediction, target, delta=1.0)
        target_difference = raw[:, :, None] - raw[:, None, :]
        prediction_difference = prediction[:, :, None] - prediction[:, None, :]
        upper = torch.triu(torch.ones((8, 8), dtype=torch.bool, device=device), diagonal=1)
        comparable = (target_difference.abs() > 0.005) & upper[None, :, :]
        if comparable.any():
            ranking = F.softplus(-torch.sign(target_difference[comparable]) * prediction_difference[comparable]).mean()
        else:
            ranking = prediction.sum() * 0.0
        loss = regression + 0.5 * ranking
        optimizer.zero_grad(set_to_none=True); loss.backward()
        gradient_norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
        optimizer.step()
        if step == 1 or step % 100 == 0 or step == steps:
            trace.append({"step": step, "loss": float(loss.detach().cpu()), "regression": float(regression.detach().cpu()), "ranking": float(ranking.detach().cpu()), "gradient_norm_before_clip": gradient_norm})
    elapsed = perf_counter() - started
    model.eval()
    resource = {
        "seed": seed,
        "optimizer_steps": steps,
        "batch_states": 64,
        "candidate_examples_consumed": steps * 64 * 8,
        "wall_time_seconds": elapsed,
        "trainable_parameter_count": sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad),
        "device": str(device),
    }
    return model, trace, resource


__all__ = ["Round680TrainingError", "SharedDecisionValueHead", "canonical_id", "sha256", "task_utility_normalization", "tensor_tree_hash", "train_member"]
