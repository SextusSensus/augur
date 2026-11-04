"""Physics-aware supervised objective for Round 675 structured dynamics training."""
from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn.functional as F


@dataclass(frozen=True)
class Round675ObjectiveConfig:
    control_dt_seconds: float = 0.05
    gaussian_nll_weight: float = 1.0
    quaternion_geodesic_weight: float = 0.25
    kinematic_consistency_weight: float = 0.10
    static_anchor_weight: float = 0.10
    continuation_weight: float = 0.05
    weak_interaction_weight: float = 0.05
    interaction_linear_velocity_change_threshold: float = 0.02
    interaction_angular_velocity_change_threshold: float = 0.02
    epsilon: float = 1e-8


def normalize_inputs(state, edge_features, action, normalization):
    mask = normalization["node_feature_mask"].to(state.device)
    state_normalized = ((state - normalization["state_mean"].to(state.device)) / normalization["state_scale"].to(state.device)) * mask
    edge_normalized = (edge_features - normalization["edge_mean"].to(state.device)) / normalization["edge_scale"].to(state.device)
    action_normalized = (action - normalization["action_mean"].to(state.device)) / normalization["action_scale"].to(state.device)
    return state_normalized, edge_normalized, action_normalized, mask


def normalized_delta_target(state, next_state, normalization):
    mask = normalization["node_feature_mask"].to(state.device)
    current_q = state[..., 3:7]
    next_q = next_state[..., 3:7]
    sign = torch.where((current_q * next_q).sum(dim=-1, keepdim=True) < 0, -torch.ones_like(next_q[..., :1]), torch.ones_like(next_q[..., :1]))
    aligned_next = torch.cat((next_state[..., :3], next_q * sign, next_state[..., 7:]), dim=-1)
    return (((aligned_next - state) - normalization["delta_mean"].to(state.device)) / normalization["delta_scale"].to(state.device)) * mask


def physical_prediction(state, normalized_delta, normalization, epsilon: float = 1e-8):
    mask = normalization["node_feature_mask"].to(state.device)
    delta = (normalized_delta * normalization["delta_scale"].to(state.device) + normalization["delta_mean"].to(state.device)) * mask
    raw = state + delta
    quaternion = raw[..., 3:7]
    quaternion = quaternion / quaternion.square().sum(dim=-1, keepdim=True).clamp_min(epsilon).sqrt()
    next_state = torch.cat((raw[..., :3], quaternion, raw[..., 7:]), dim=-1) * mask
    return next_state, delta


def weak_interaction_targets(state, next_state, edge_index, config: Round675ObjectiveConfig):
    linear_change = torch.linalg.vector_norm(next_state[:, 1, 7:10] - state[:, 1, 7:10], dim=-1)
    angular_change = torch.linalg.vector_norm(next_state[:, 1, 10:13] - state[:, 1, 10:13], dim=-1)
    active = ((linear_change > config.interaction_linear_velocity_change_threshold) | (angular_change > config.interaction_angular_velocity_change_threshold)).to(state.dtype)
    labels = torch.zeros((state.shape[0], edge_index.shape[1]), dtype=state.dtype, device=state.device)
    robot_object = ((edge_index[0] == 0) & (edge_index[1] == 1)) | ((edge_index[0] == 1) & (edge_index[1] == 0))
    labels[:, robot_object] = active[:, None]
    return labels


def objective(model_output, state, next_state, terminated, truncated, edge_index, normalization, config: Round675ObjectiveConfig | None = None):
    cfg = config or Round675ObjectiveConfig()
    mask = normalization["node_feature_mask"].to(state.device).expand(state.shape[0], -1, -1)
    target = normalized_delta_target(state, next_state, normalization)
    error = model_output["delta_mean"] - target
    log_variance = model_output["log_variance"]
    gaussian_nll = (0.5 * (torch.exp(-log_variance) * error.square() + log_variance) * mask).sum() / mask.sum()
    predicted_next, physical_delta = physical_prediction(state, model_output["delta_mean"], normalization, cfg.epsilon)
    target_q = next_state[..., 3:7]
    target_q = target_q / target_q.square().sum(dim=-1, keepdim=True).clamp_min(cfg.epsilon).sqrt()
    predicted_q = predicted_next[..., 3:7]
    dot = (predicted_q * target_q).sum(dim=-1).abs().clamp_max(1.0)
    quaternion_geodesic = (1.0 - dot.square()).mean()
    object_displacement = predicted_next[:, 1, :3] - state[:, 1, :3]
    trapezoid_velocity = 0.5 * cfg.control_dt_seconds * (state[:, 1, 7:10] + predicted_next[:, 1, 7:10])
    kinematic_consistency = (object_displacement - trapezoid_velocity).square().mean()
    static_anchor = physical_delta[:, 2:4, :13].square().mean()
    continuation_target = (~(terminated.bool() | truncated.bool())).to(state.dtype)[:, None].expand(-1, 4)
    continuation = F.binary_cross_entropy_with_logits(model_output["validity_logits"], continuation_target)
    interaction_target = weak_interaction_targets(state, next_state, edge_index, cfg)
    weak_interaction = F.binary_cross_entropy_with_logits(model_output["contact_logits"], interaction_target)
    components = {
        "gaussian_nll": gaussian_nll,
        "quaternion_geodesic": quaternion_geodesic,
        "kinematic_consistency": kinematic_consistency,
        "static_anchor": static_anchor,
        "continuation": continuation,
        "weak_interaction_proxy": weak_interaction,
    }
    total = (
        cfg.gaussian_nll_weight * gaussian_nll
        + cfg.quaternion_geodesic_weight * quaternion_geodesic
        + cfg.kinematic_consistency_weight * kinematic_consistency
        + cfg.static_anchor_weight * static_anchor
        + cfg.continuation_weight * continuation
        + cfg.weak_interaction_weight * weak_interaction
    )
    return {"total": total, "components": components, "predicted_next_state": predicted_next, "interaction_proxy_target": interaction_target}


__all__ = ["Round675ObjectiveConfig", "normalize_inputs", "normalized_delta_target", "objective", "physical_prediction", "weak_interaction_targets"]
