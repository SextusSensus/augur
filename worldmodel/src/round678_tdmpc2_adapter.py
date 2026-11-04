"""Architecture-faithful, optimizer-free adapter for pinned TD-MPC2."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

from .round678_comparison_providers import ComparisonRequest, TASKS
from .round678_observation_encoding import OBSERVATION_WIDTH, encode_observation


class TDMPC2ArchitectureAdapter:
    def __init__(self, root: Path, seed: int = 678201):
        source = Path(root) / "data/external-cache/tdmpc2-e9f5932/tdmpc2"
        if str(source) not in sys.path:
            sys.path.insert(0, str(source))
        from common.world_model import WorldModel
        self._math = __import__("common.math", fromlist=["two_hot_inv"])
        self.cfg = SimpleNamespace(
            multitask=True, tasks=list(TASKS), task_dim=64, action_dim=8,
            action_dims=[8, 8, 8], obs="state", obs_shape={"state": (OBSERVATION_WIDTH,)},
            num_enc_layers=2, enc_dim=256, latent_dim=512, mlp_dim=512,
            num_bins=101, vmin=-10.0, vmax=10.0, bin_size=0.2,
            episodic=False, num_q=5, dropout=0.01, simnorm_dim=8,
            log_std_min=-10.0, log_std_max=2.0, tau=0.01,
            horizon=3, batch_size=256, rho=0.5, consistency_coef=20.0,
            reward_coef=0.1, value_coef=0.1, termination_coef=1.0,
            entropy_coef=0.0001, grad_clip_norm=20.0,
        )
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.model = WorldModel(self.cfg).cpu().eval()

    @property
    def trainable_parameter_count(self) -> int:
        return self.model.total_params

    def candidate_scores(self, request: ComparisonRequest) -> np.ndarray:
        obs = torch.from_numpy(encode_observation(request)).unsqueeze(0)
        actions = torch.from_numpy(np.asarray(request.candidate_actions, dtype=np.float32))
        task = torch.tensor([TASKS.index(request.task_id)], dtype=torch.long)
        with torch.inference_mode():
            z = self.model.encode(obs, task).repeat(8, 1)
            tasks = task.repeat(8)
            logits = self.model.Q(z, actions, tasks, return_type="all")
            decoded = self._math.two_hot_inv(logits.reshape(-1, self.cfg.num_bins), self.cfg).reshape(self.cfg.num_q, 8, 1)
            scores = decoded.mean(dim=0).squeeze(-1)
        return scores.cpu().numpy().astype(np.float64)


__all__ = ["TDMPC2ArchitectureAdapter"]
