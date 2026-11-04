from __future__ import annotations

import torch
import torch.nn as nn


class BoundedRetentionAdapter(nn.Module):
    FEATURE_WIDTH = 26
    MAXIMUM_CORRECTION = 0.25

    def __init__(self) -> None:
        super().__init__(); self.network = nn.Sequential(nn.Linear(self.FEATURE_WIDTH, 64), nn.LayerNorm(64), nn.GELU(), nn.Linear(64, 64), nn.GELU(), nn.Linear(64, 1)); nn.init.zeros_(self.network[-1].weight); nn.init.zeros_(self.network[-1].bias)

    def forward(self, features: torch.Tensor, uncertain: torch.Tensor) -> torch.Tensor:
        if features.ndim != 3 or features.shape[-1] != self.FEATURE_WIDTH or uncertain.shape != features.shape[:1]: raise ValueError("Round739 adapter tensor shapes differ")
        correction = self.MAXIMUM_CORRECTION * torch.tanh(self.network(features).squeeze(-1)); return torch.where(uncertain[:, None], correction, torch.zeros_like(correction))


__all__ = ["BoundedRetentionAdapter"]
