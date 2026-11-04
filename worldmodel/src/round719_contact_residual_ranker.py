from __future__ import annotations
import torch
import torch.nn as nn


class ContactResidualSetRanker(nn.Module):
    INPUT_WIDTH = 227

    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(self.INPUT_WIDTH, 128), nn.LayerNorm(128), nn.GELU(),
            nn.Linear(128, 64), nn.LayerNorm(64), nn.GELU(),
        )
        self.head = nn.Sequential(
            nn.Linear(128, 64), nn.LayerNorm(64), nn.GELU(), nn.Linear(64, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        encoded = self.encoder(features)
        context = encoded.max(dim=1, keepdim=True).values.expand(-1, features.shape[1], -1)
        return self.head(torch.cat([encoded, context], dim=-1)).squeeze(-1)

    def forward_exact(self, features: torch.Tensor) -> torch.Tensor:
        if features.ndim != 3 or features.shape[0] != 1 or features.shape[1:] != (8, self.INPUT_WIDTH):
            raise ValueError("exact contact inference requires [1,8,227]")
        encoded = torch.stack([self.encoder(features[:, i]).squeeze(0) for i in range(8)])
        context = encoded.max(dim=0).values
        return torch.stack([self.head(torch.cat([encoded[i], context])[None]).squeeze() for i in range(8)])


__all__ = ["ContactResidualSetRanker"]

