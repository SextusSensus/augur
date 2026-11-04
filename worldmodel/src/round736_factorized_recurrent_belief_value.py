from __future__ import annotations

import torch
import torch.nn as nn


class FactorizedRecurrentBeliefValue(nn.Module):
    HISTORY_WIDTH = 204; QUERY_WIDTH = 20; OUTPUT_WIDTH = 124; MODE_COUNT = 3

    def __init__(self) -> None:
        super().__init__()
        self.dynamics_history = nn.GRU(self.HISTORY_WIDTH, 128, batch_first=True)
        self.decision_history = nn.GRU(self.HISTORY_WIDTH, 128, batch_first=True)
        self.dynamics_trunk = nn.Sequential(nn.Linear(148, 192), nn.LayerNorm(192), nn.GELU(), nn.Linear(192, 192), nn.LayerNorm(192), nn.GELU())
        self.mode_logits = nn.Linear(192, self.MODE_COUNT); self.mode_residuals = nn.Linear(192, self.MODE_COUNT * self.OUTPUT_WIDTH); self.mode_log_scales = nn.Linear(192, self.MODE_COUNT * self.OUTPUT_WIDTH)
        self.effect_summary = nn.Sequential(nn.Linear(self.OUTPUT_WIDTH * 2, 64), nn.GELU(), nn.Linear(64, 32))
        self.decision_trunk = nn.Sequential(nn.Linear(128 + self.QUERY_WIDTH + self.MODE_COUNT + 32, 192), nn.LayerNorm(192), nn.GELU(), nn.Linear(192, 128), nn.GELU())
        self.expected_utility = nn.Linear(128, 1); self.downside_utility = nn.Linear(128, 1); self.success_logit = nn.Linear(128, 1); self.information_gain = nn.Linear(128, 1)

    @staticmethod
    def _encode(gru: nn.GRU, history: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        packed = nn.utils.rnn.pack_padded_sequence(history, lengths.cpu(), batch_first=True, enforce_sorted=False); _, hidden = gru(packed); return hidden[-1]

    def forward(self, history: torch.Tensor, lengths: torch.Tensor, query: torch.Tensor) -> dict[str, torch.Tensor]:
        if history.ndim != 3 or lengths.ndim != 1 or query.ndim != 3 or query.shape[-1] != self.QUERY_WIDTH: raise ValueError("factorized belief/value tensor shapes differ")
        dynamics_state = self._encode(self.dynamics_history, history, lengths); decision_state = self._encode(self.decision_history, history, lengths); expanded = dynamics_state[:, None].expand(-1, query.shape[1], -1); encoded = self.dynamics_trunk(torch.cat([expanded, query], dim=-1)); logits = self.mode_logits(encoded); residuals = self.mode_residuals(encoded).reshape(*encoded.shape[:2], self.MODE_COUNT, self.OUTPUT_WIDTH); log_scales = self.mode_log_scales(encoded).reshape_as(residuals).clamp(-6, 3); probability = torch.softmax(logits, dim=-1)
        expected = torch.sum(probability[..., None] * residuals, dim=2); variance = torch.sum(probability[..., None] * ((residuals - expected[:, :, None]) ** 2 + torch.exp(2 * log_scales)), dim=2); physical = self.effect_summary(torch.cat([expected, torch.sqrt(variance.clamp_min(1e-8))], dim=-1).detach()); decision = self.decision_trunk(torch.cat([decision_state[:, None].expand(-1, query.shape[1], -1), query, probability.detach(), physical], dim=-1))
        return {"mode_residuals": residuals, "mode_logits": logits, "mode_log_scales": log_scales, "expected_utility": self.expected_utility(decision).squeeze(-1), "downside_utility": self.downside_utility(decision).squeeze(-1), "success_logit": self.success_logit(decision).squeeze(-1), "information_gain": self.information_gain(decision).squeeze(-1), "mixture_dispersion": variance.mean(dim=-1).detach()}


__all__ = ["FactorizedRecurrentBeliefValue"]
