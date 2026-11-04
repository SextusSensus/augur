"""Development-only samplers and losses for Round 678 baseline training.

No optimizer is constructed in this module. Campaign runners may do so only
after a separate authorization artifact.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from .round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter


@dataclass(frozen=True)
class SequenceBatch:
    observation: torch.Tensor
    action: torch.Tensor
    utility: torch.Tensor
    terminated: torch.Tensor
    task: torch.Tensor
    starts: np.ndarray


class DevelopmentTensorStore:
    def __init__(self, path: Path):
        with np.load(path, allow_pickle=False) as source:
            self.arrays = {name: source[name].copy() for name in source.files}
        if len(self.arrays["observation"]) != 11790:
            raise ValueError("Round 678 development tensor population differs")

    def eligible_sequence_starts(self, horizon: int = 3) -> np.ndarray:
        n = len(self.arrays["episode_id"]); eligible = []
        for start in range(n - horizon + 1):
            stop = start + horizon
            same_episode = np.all(self.arrays["episode_id"][start:stop] == self.arrays["episode_id"][start]) and np.all(self.arrays["task_index"][start:stop] == self.arrays["task_index"][start])
            consecutive = np.array_equal(self.arrays["step_index"][start:stop], np.arange(self.arrays["step_index"][start], self.arrays["step_index"][start] + horizon))
            preterminal = not np.any(self.arrays["terminated"][start:stop-1])
            if same_episode and consecutive and preterminal: eligible.append(start)
        return np.asarray(eligible, dtype=np.int32)

    def sequence_batch(self, *, seed: int, batch_size: int, horizon: int = 3, draw: int = 0) -> SequenceBatch:
        eligible = self.eligible_sequence_starts(horizon)
        rng = np.random.default_rng(np.random.SeedSequence([seed, draw]))
        starts = rng.choice(eligible, size=batch_size, replace=len(eligible) < batch_size)
        obs = np.stack([self.arrays["normalized_observation"][starts]] + [self.arrays["normalized_next_observation"][starts + t] for t in range(horizon)], axis=0)
        action = np.stack([self.arrays["normalized_action"][starts + t] for t in range(horizon)], axis=0)
        utility = np.stack([self.arrays["utility_target"][starts + t] for t in range(horizon)], axis=0)
        terminated = np.stack([self.arrays["terminated"][starts + t] for t in range(horizon)], axis=0)
        task = self.arrays["task_index"][starts]
        return SequenceBatch(torch.from_numpy(obs), torch.from_numpy(action), torch.from_numpy(utility), torch.from_numpy(terminated), torch.from_numpy(task.astype(np.int64)), starts)

    def policy_batch(self, *, task: int, seed: int, batch_size: int, draw: int = 0):
        rows = np.flatnonzero(self.arrays["task_index"] == task)
        rng = np.random.default_rng(np.random.SeedSequence([seed, draw]))
        selected = rng.choice(rows, size=batch_size, replace=len(rows) < batch_size)
        return torch.from_numpy(self.arrays["normalized_observation"][selected]), torch.from_numpy(self.arrays["normalized_action"][selected]), selected


def tdmpc2_losses(adapter: TDMPC2ArchitectureAdapter, batch: SequenceBatch) -> dict[str, torch.Tensor]:
    model, cfg, math = adapter.model, adapter.cfg, adapter._math
    obs, action, reward, terminated, task = batch.observation, batch.action, batch.utility, batch.terminated, batch.task
    horizon, batch_size = action.shape[:2]
    if horizon != 3:
        raise ValueError("TD-MPC2 horizon differs")
    discount = torch.tensor([0.95, 0.95, 0.95], dtype=obs.dtype, device=obs.device)[task].view(1, batch_size, 1)
    with torch.no_grad():
        next_z = model.encode(obs[1:], task)
        policy_next, _ = model.pi(next_z, task)
        target_q = model.Q(next_z, policy_next, task, return_type="min", target=True)
        td_target = reward + discount * (1.0 - terminated) * target_q
    z = model.encode(obs[0], task); predicted = []
    consistency = torch.zeros((), dtype=obs.dtype)
    for t in range(horizon):
        z = model.next(z, action[t], task); predicted.append(z)
        consistency = consistency + F.mse_loss(z, next_z[t]) * cfg.rho**t
    zs = torch.stack([model.encode(obs[0], task)] + predicted, dim=0)
    q_logits = model.Q(zs[:-1], action, task, return_type="all")
    reward_logits = model.reward(zs[:-1], action, task)
    reward_loss = torch.zeros_like(consistency); value_loss = torch.zeros_like(consistency)
    for t in range(horizon):
        reward_loss = reward_loss + math.soft_ce(reward_logits[t], reward[t], cfg).mean() * cfg.rho**t
        for q in range(cfg.num_q):
            value_loss = value_loss + math.soft_ce(q_logits[q, t], td_target[t], cfg).mean() * cfg.rho**t
    consistency = consistency / horizon; reward_loss = reward_loss / horizon; value_loss = value_loss / (horizon * cfg.num_q)
    model_loss = cfg.consistency_coef * consistency + cfg.reward_coef * reward_loss + cfg.value_coef * value_loss
    policy_action, info = model.pi(zs.detach(), task)
    policy_q = model.Q(zs.detach(), policy_action, task, return_type="avg", detach=True)
    temporal = torch.pow(torch.tensor(cfg.rho, dtype=obs.dtype, device=obs.device), torch.arange(len(policy_q), dtype=obs.dtype, device=obs.device))
    policy_loss = (-(cfg.entropy_coef * info["scaled_entropy"] + policy_q).mean(dim=(1, 2)) * temporal).mean()
    return {"model_loss": model_loss, "consistency_loss": consistency, "reward_loss": reward_loss, "value_loss": value_loss, "policy_loss": policy_loss}


def behavior_cloning_loss(adapter: TaskPolicyArchitectureAdapter, task_name: str, observation: torch.Tensor, target_action: torch.Tensor) -> torch.Tensor:
    prediction = adapter.policies[task_name](observation)
    return F.mse_loss(prediction, target_action)


__all__ = ["DevelopmentTensorStore", "SequenceBatch", "behavior_cloning_loss", "tdmpc2_losses"]
