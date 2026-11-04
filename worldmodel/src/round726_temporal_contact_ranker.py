from __future__ import annotations

import torch
import torch.nn as nn


class TemporalContactResidualSetRanker(nn.Module):
    INPUT_WIDTH = 424

    def __init__(self) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(self.INPUT_WIDTH, 192), nn.LayerNorm(192), nn.GELU(),
            nn.Linear(192, 96), nn.LayerNorm(96), nn.GELU(),
        )
        self.head = nn.Sequential(
            nn.Linear(192, 96), nn.LayerNorm(96), nn.GELU(), nn.Linear(96, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        encoded = self.encoder(features)
        context = encoded.max(dim=1, keepdim=True).values.expand(-1, features.shape[1], -1)
        return self.head(torch.cat([encoded, context], dim=-1)).squeeze(-1)

    def forward_exact(self, features: torch.Tensor) -> torch.Tensor:
        if features.ndim != 3 or features.shape[0] != 1 or features.shape[1:] != (8, self.INPUT_WIDTH):
            raise ValueError("exact temporal contact inference requires [1,8,424]")
        encoded = torch.stack([self.encoder(features[:, i]).squeeze(0) for i in range(8)])
        context = encoded.max(dim=0).values
        return torch.stack([self.head(torch.cat([encoded[i], context])[None]).squeeze() for i in range(8)])


__all__ = ["TemporalContactResidualSetRanker"]
