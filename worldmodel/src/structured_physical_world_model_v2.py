"""Graph-native nonvisual dynamics model for structured robot/world states.

The model predicts distributions over action-conditioned next-state residuals. It has
no image/video encoder and does not generate pixels or geometry.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StructuredPhysicalWorldModelConfig:
    node_width: int = 31
    action_width: int = 8
    edge_width: int = 6
    hidden_width: int = 128
    message_layers: int = 4
    node_types: int = 4
    task_types: int = 3
    body_types: int = 1
    embedding_width: int = 16
    dropout: float = 0.0


def _torch():
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("PyTorch is required") from exc
    return torch


def build_model(config: StructuredPhysicalWorldModelConfig | None = None):
    torch = _torch()
    nn = torch.nn
    cfg = config or StructuredPhysicalWorldModelConfig()

    class MessageLayer(nn.Module):
        def __init__(self):
            super().__init__()
            h = cfg.hidden_width
            self.edge_mlp = nn.Sequential(nn.Linear(2 * h + cfg.edge_width, h), nn.SiLU(), nn.Linear(h, h))
            self.node_mlp = nn.Sequential(nn.Linear(2 * h, h), nn.SiLU(), nn.Linear(h, h))
            self.edge_norm = nn.LayerNorm(h)
            self.node_norm = nn.LayerNorm(h)

        def forward(self, nodes, edge_index, edge_features):
            batch, node_count, hidden = nodes.shape
            source = edge_index[0].long()
            target = edge_index[1].long()
            source_nodes = nodes.index_select(1, source)
            target_nodes = nodes.index_select(1, target)
            messages = self.edge_norm(self.edge_mlp(torch.cat((source_nodes, target_nodes, edge_features), dim=-1)))
            aggregate = torch.zeros((batch, node_count, hidden), dtype=nodes.dtype, device=nodes.device)
            aggregate.index_add_(1, target, messages)
            counts = torch.zeros(node_count, dtype=nodes.dtype, device=nodes.device)
            counts.index_add_(0, target, torch.ones_like(target, dtype=nodes.dtype))
            aggregate = aggregate / counts.clamp_min(1.0)[None, :, None]
            update = self.node_mlp(torch.cat((nodes, aggregate), dim=-1))
            return self.node_norm(nodes + update), messages

    class Model(nn.Module):
        def __init__(self):
            super().__init__()
            h = cfg.hidden_width
            e = cfg.embedding_width
            self.node_type_embedding = nn.Embedding(cfg.node_types, e)
            self.task_embedding = nn.Embedding(cfg.task_types, e)
            self.body_embedding = nn.Embedding(cfg.body_types, e)
            self.node_encoder = nn.Sequential(nn.Linear(2 * cfg.node_width + 3 * e, h), nn.SiLU(), nn.Linear(h, h), nn.LayerNorm(h))
            self.action_encoder = nn.Sequential(nn.Linear(cfg.action_width, h), nn.SiLU(), nn.Linear(h, h))
            self.message_layers = nn.ModuleList(MessageLayer() for _ in range(cfg.message_layers))
            self.mean_head = nn.Sequential(nn.Linear(h, h), nn.SiLU(), nn.Linear(h, cfg.node_width))
            self.log_variance_head = nn.Sequential(nn.Linear(h, h), nn.SiLU(), nn.Linear(h, cfg.node_width))
            self.validity_head = nn.Linear(h, 1)
            self.contact_head = nn.Sequential(nn.Linear(h, h // 2), nn.SiLU(), nn.Linear(h // 2, 1))

        def forward(self, state, node_feature_mask, edge_index, edge_features, action, task_index, body_index=None):
            if state.ndim != 3 or state.shape[1:] != (cfg.node_types, cfg.node_width):
                raise ValueError("state shape differs")
            batch = state.shape[0]
            if node_feature_mask.shape not in {(cfg.node_types, cfg.node_width), (batch, cfg.node_types, cfg.node_width)}:
                raise ValueError("node feature mask shape differs")
            if edge_index.shape != (2, cfg.node_types * (cfg.node_types - 1)) or edge_features.shape != (batch, edge_index.shape[1], cfg.edge_width):
                raise ValueError("edge structure differs")
            if action.shape != (batch, cfg.action_width) or task_index.shape != (batch,):
                raise ValueError("action/task shape differs")
            mask = node_feature_mask if node_feature_mask.ndim == 3 else node_feature_mask.unsqueeze(0).expand(batch, -1, -1)
            body_index = torch.zeros_like(task_index) if body_index is None else body_index
            node_types = torch.arange(cfg.node_types, device=state.device)[None, :].expand(batch, -1)
            task = self.task_embedding(task_index.long())[:, None, :].expand(-1, cfg.node_types, -1)
            body = self.body_embedding(body_index.long())[:, None, :].expand(-1, cfg.node_types, -1)
            node_type = self.node_type_embedding(node_types)
            nodes = self.node_encoder(torch.cat((state * mask, mask.to(state.dtype), node_type, task, body), dim=-1))
            action_context = self.action_encoder(action)
            robot_selector = torch.zeros((1, cfg.node_types, 1), dtype=nodes.dtype, device=nodes.device)
            robot_selector[:, 0, :] = 1.0
            nodes = nodes + robot_selector * action_context[:, None, :]
            messages = None
            for layer in self.message_layers:
                nodes, messages = layer(nodes, edge_index, edge_features)
            delta_mean = self.mean_head(nodes) * mask
            log_variance = self.log_variance_head(nodes).clamp(-10.0, 6.0) * mask
            return {
                "next_state_mean": state + delta_mean,
                "delta_mean": delta_mean,
                "log_variance": log_variance,
                "contact_logits": self.contact_head(messages).squeeze(-1),
                "validity_logits": self.validity_head(nodes).squeeze(-1),
                "node_feature_mask": mask,
            }

    return Model()


def parameter_inventory(model) -> dict[str, int]:
    groups = {"encoders": 0, "relational_core": 0, "prediction_heads": 0}
    for name, parameter in model.named_parameters():
        if name.startswith("message_layers"):
            groups["relational_core"] += parameter.numel()
        elif name.endswith("head.weight") or name.endswith("head.bias") or "_head." in name:
            groups["prediction_heads"] += parameter.numel()
        else:
            groups["encoders"] += parameter.numel()
    groups["total"] = sum(groups.values())
    return groups


__all__ = ["StructuredPhysicalWorldModelConfig", "build_model", "parameter_inventory"]
