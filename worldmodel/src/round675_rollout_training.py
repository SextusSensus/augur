"""Deterministic task-balanced window sampling and differentiable rollouts."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch

from .round675_physics_objective import normalize_inputs, objective


@dataclass(frozen=True)
class Round675RolloutConfig:
    batch_size: int = 48
    horizons: tuple[int, ...] = (1, 2, 4, 8)
    task_count: int = 3
    one_step_teacher_fraction: float = 0.4
    multistep_teacher_fraction: float = 0.3
    closed_loop_fraction: float = 0.3


def edge_features_from_state(state, edge_index):
    source = edge_index[0].long()
    target = edge_index[1].long()
    relative_position = state.index_select(1, source)[..., :3] - state.index_select(1, target)[..., :3]
    relative_velocity = state.index_select(1, source)[..., 7:10] - state.index_select(1, target)[..., 7:10]
    return torch.cat((relative_position, relative_velocity), dim=-1)


class TaskBalancedWindowSampler:
    def __init__(self, arrays: dict[str, np.ndarray], config: Round675RolloutConfig | None = None):
        self.arrays = arrays
        self.config = config or Round675RolloutConfig()
        if self.config.batch_size % self.config.task_count:
            raise ValueError("batch size must be divisible by task count")
        offsets = arrays["episode_offsets"]
        self.valid_starts: dict[tuple[int, int], np.ndarray] = {}
        for task in range(self.config.task_count):
            for horizon in self.config.horizons:
                starts = []
                for begin, end in zip(offsets[:-1], offsets[1:]):
                    begin, end = int(begin), int(end)
                    if int(arrays["task_index"][begin]) != task:
                        continue
                    for start in range(begin, end - horizon + 1):
                        if horizon == 1 or not np.any(arrays["terminated"][start : start + horizon - 1] | arrays["truncated"][start : start + horizon - 1]):
                            starts.append(start)
                if not starts:
                    raise ValueError(f"no valid windows for task={task}, horizon={horizon}")
                self.valid_starts[(task, horizon)] = np.asarray(starts, dtype=np.int32)

    def schedule(self, step: int) -> tuple[str, int]:
        phase = step % 10
        if phase < 4:
            return "teacher_forced", 1
        if phase < 7:
            return "teacher_forced", (2, 4, 8)[phase - 4]
        return "closed_loop", (2, 4, 8)[phase - 7]

    def sample_indices(self, step: int, seed: int, horizon: int) -> np.ndarray:
        per_task = self.config.batch_size // self.config.task_count
        rows = []
        for task in range(self.config.task_count):
            candidates = self.valid_starts[(task, horizon)]
            rng = np.random.default_rng(np.random.SeedSequence([seed, step, task, horizon]))
            rows.extend(map(int, rng.choice(candidates, size=per_task, replace=len(candidates) < per_task)))
        return np.asarray(rows, dtype=np.int32)

    def batch(self, step: int, seed: int):
        mode, horizon = self.schedule(step)
        starts = self.sample_indices(step, seed, horizon)
        indices = starts[:, None] + np.arange(horizon, dtype=np.int32)[None, :]
        names = ["state", "next_state", "edge_features", "action", "task_index", "terminated", "truncated"]
        return mode, horizon, starts, {name: self.arrays[name][indices] for name in names}


def rollout_loss(model, batch, mode: str, edge_index, node_mask, normalization, state_only: bool = False, objective_config=None):
    if mode not in {"teacher_forced", "closed_loop"}:
        raise ValueError("rollout mode differs")
    horizon = batch["state"].shape[1]
    predicted_state = None
    totals = []
    components: dict[str, list[torch.Tensor]] = {}
    for time in range(horizon):
        true_state = batch["state"][:, time]
        current = true_state if mode == "teacher_forced" or time == 0 else predicted_state
        physical_edges = batch["edge_features"][:, time] if mode == "teacher_forced" or time == 0 else edge_features_from_state(current, edge_index)
        state_n, edge_n, action_n, mask = normalize_inputs(current, physical_edges, batch["action"][:, time], normalization)
        if state_only:
            action_n = torch.zeros_like(action_n)
        output = model(state_n, node_mask, edge_index, edge_n, action_n, batch["task_index"][:, time])
        result = objective(output, current, batch["next_state"][:, time], batch["terminated"][:, time], batch["truncated"][:, time], edge_index, normalization, objective_config)
        weight = 1.0 / (time + 1.0)
        totals.append(result["total"] * weight)
        for name, value in result["components"].items():
            components.setdefault(name, []).append(value * weight)
        predicted_state = result["predicted_next_state"]
    denominator = sum(1.0 / (time + 1.0) for time in range(horizon))
    return {
        "total": torch.stack(totals).sum() / denominator,
        "components": {name: torch.stack(values).sum() / denominator for name, values in components.items()},
        "terminal_predicted_state": predicted_state,
    }


__all__ = ["Round675RolloutConfig", "TaskBalancedWindowSampler", "edge_features_from_state", "rollout_loss"]
