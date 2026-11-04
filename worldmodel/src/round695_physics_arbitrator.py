from __future__ import annotations

import torch
import torch.nn as nn


class PhysicsArbitrator(nn.Module):
    """Candidate-local, task-shared convex fusion of flat and graph successors."""

    INPUT_WIDTH = 41

    def __init__(self):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(self.INPUT_WIDTH, 64),
            nn.LayerNorm(64),
            nn.GELU(),
            nn.Linear(64, 64),
            nn.GELU(),
            nn.Linear(64, 4),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        if features.shape[-1] != self.INPUT_WIDTH:
            raise ValueError("physics arbitration feature width differs")
        return torch.sigmoid(self.network(features))


def arbitration_features(
    task_one_hot: torch.Tensor,
    action: torch.Tensor,
    goal: torch.Tensor,
    goal_mask: torch.Tensor,
    flat_utility: torch.Tensor,
    graph_utility: torch.Tensor,
    current: torch.Tensor,
    node_mask: torch.Tensor,
    flat_successor: torch.Tensor,
    graph_successor: torch.Tensor,
) -> torch.Tensor:
    mask = node_mask.to(flat_successor.dtype)
    denominator = mask.sum(dim=-1).clamp_min(1.0)
    disagreement = (torch.abs(flat_successor - graph_successor) * mask).sum(-1) / denominator
    flat_motion = (torch.abs(flat_successor - current) * mask).sum(-1) / denominator
    graph_motion = (torch.abs(graph_successor - current) * mask).sum(-1) / denominator
    density = mask.mean(-1)
    return torch.cat(
        [
            task_one_hot,
            action,
            goal,
            goal_mask,
            flat_utility[:, None],
            graph_utility[:, None],
            disagreement,
            flat_motion,
            graph_motion,
            density,
        ],
        dim=-1,
    )


def fuse_successors(flat: torch.Tensor, graph: torch.Tensor, graph_weight: torch.Tensor) -> torch.Tensor:
    return graph_weight[:, :, None] * graph + (1.0 - graph_weight[:, :, None]) * flat


__all__ = ["PhysicsArbitrator", "arbitration_features", "fuse_successors"]
