from __future__ import annotations

import torch
import torch.nn as nn


class MultimodalHybridContactDynamics(nn.Module):
    HISTORY_WIDTH = 204
    QUERY_WIDTH = 20
    OUTPUT_WIDTH = 124
    MODE_COUNT = 3

    def __init__(self) -> None:
        super().__init__()
        self.history_encoder = nn.GRU(self.HISTORY_WIDTH, 128, batch_first=True)
        self.trunk = nn.Sequential(nn.Linear(148, 192), nn.LayerNorm(192), nn.GELU(), nn.Linear(192, 192), nn.LayerNorm(192), nn.GELU())
        self.mode_logits = nn.Linear(192, self.MODE_COUNT)
        self.mode_residuals = nn.Linear(192, self.MODE_COUNT * self.OUTPUT_WIDTH)

    def forward(self, history: torch.Tensor, lengths: torch.Tensor, query: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        if history.ndim != 3 or lengths.ndim != 1 or query.ndim != 3 or query.shape[-1] != self.QUERY_WIDTH:
            raise ValueError("multimodal hybrid dynamics tensor shapes differ")
        packed = nn.utils.rnn.pack_padded_sequence(history, lengths.cpu(), batch_first=True, enforce_sorted=False); _, hidden = self.history_encoder(packed)
        belief = hidden[-1, :, None].expand(-1, query.shape[1], -1); encoded = self.trunk(torch.cat([belief, query], dim=-1)); logits = self.mode_logits(encoded)
        residuals = self.mode_residuals(encoded).reshape(encoded.shape[0], encoded.shape[1], self.MODE_COUNT, self.OUTPUT_WIDTH)
        return residuals, logits

    @staticmethod
    def expected_residual(residuals: torch.Tensor, logits: torch.Tensor) -> torch.Tensor:
        return torch.sum(torch.softmax(logits, dim=-1)[..., None] * residuals, dim=2)


__all__ = ["MultimodalHybridContactDynamics"]
