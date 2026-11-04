"""Three independent structured-state behavior-cloning policy architectures."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from .round678_comparison_providers import ComparisonRequest, TASKS
from .round678_observation_encoding import OBSERVATION_WIDTH, encode_observation


def _policy() -> nn.Module:
    return nn.Sequential(
        nn.Linear(OBSERVATION_WIDTH, 256), nn.LayerNorm(256), nn.SiLU(),
        nn.Linear(256, 256), nn.LayerNorm(256), nn.SiLU(),
        nn.Linear(256, 8), nn.Tanh(),
    )


class TaskPolicyArchitectureAdapter:
    def __init__(self, seed: int = 678301):
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.policies = nn.ModuleDict({task: _policy() for task in TASKS}).cpu().eval()

    @property
    def trainable_parameter_count(self) -> int:
        return sum(parameter.numel() for parameter in self.policies.parameters() if parameter.requires_grad)

    def policy_action(self, request: ComparisonRequest) -> np.ndarray:
        obs = torch.from_numpy(encode_observation(request)).unsqueeze(0)
        with torch.inference_mode():
            action = self.policies[request.task_id](obs)[0]
        return action.cpu().numpy().astype(np.float64)


__all__ = ["TaskPolicyArchitectureAdapter"]
