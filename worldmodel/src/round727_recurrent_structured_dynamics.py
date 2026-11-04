from __future__ import annotations

import torch
import torch.nn as nn


class RecurrentStructuredResidualDynamics(nn.Module):
    HISTORY_WIDTH = 204
    QUERY_WIDTH = 20
    OUTPUT_WIDTH = 124

    def __init__(self) -> None:
        super().__init__()
        self.history_encoder = nn.GRU(self.HISTORY_WIDTH, 128, batch_first=True)
        self.head = nn.Sequential(
            nn.Linear(128 + self.QUERY_WIDTH, 192), nn.LayerNorm(192), nn.GELU(),
            nn.Linear(192, 192), nn.LayerNorm(192), nn.GELU(),
            nn.Linear(192, self.OUTPUT_WIDTH),
        )

    def forward(self, history: torch.Tensor, lengths: torch.Tensor, query: torch.Tensor) -> torch.Tensor:
        if history.ndim != 3 or query.ndim != 3 or lengths.ndim != 1:
            raise ValueError("recurrent dynamics tensor ranks differ")
        packed = nn.utils.rnn.pack_padded_sequence(history, lengths.cpu(), batch_first=True, enforce_sorted=False)
        _, hidden = self.history_encoder(packed)
        belief = hidden[-1, :, None, :].expand(-1, query.shape[1], -1)
        return self.head(torch.cat([belief, query], dim=-1))


__all__ = ["RecurrentStructuredResidualDynamics"]
