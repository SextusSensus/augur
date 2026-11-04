from __future__ import annotations

import torch


def _unit_quaternion(value: torch.Tensor) -> torch.Tensor:
    return value / torch.linalg.vector_norm(value, dim=-1, keepdim=True).clamp_min(1e-12)


def _rotate(quaternion: torch.Tensor, vector: torch.Tensor) -> torch.Tensor:
    quaternion = _unit_quaternion(quaternion)
    xyz = quaternion[..., 1:]
    uv = torch.linalg.cross(xyz, vector, dim=-1)
    uuv = torch.linalg.cross(xyz, uv, dim=-1)
    return vector + 2 * (quaternion[..., :1] * uv + uuv)


def _inverse_rotate(quaternion: torch.Tensor, vector: torch.Tensor) -> torch.Tensor:
    inverse = _unit_quaternion(quaternion).clone()
    inverse[..., 1:] *= -1
    return _rotate(inverse, vector)


def differentiable_peg_utility(successors: torch.Tensor, current: torch.Tensor, geometry: torch.Tensor) -> torch.Tensor:
    """Exact differentiable counterpart of PegInsertion prospective_task_utility."""
    if successors.ndim != 4 or successors.shape[1:] != (8, 4, 31) or current.shape != (successors.shape[0], 4, 31) or geometry.shape != (successors.shape[0], 6):
        raise ValueError("Peg utility tensor shapes differ")
    half_length = geometry[:, 0, None]
    hole_radius = geometry[:, 4, None]
    x_min = geometry[:, 5, None]
    peg_position = successors[:, :, 1, :3]
    peg_quaternion = successors[:, :, 1, 3:7]
    head_local = torch.zeros_like(peg_position); head_local[..., 0] = half_length
    head_world = peg_position + _rotate(peg_quaternion, head_local)
    box_position = current[:, 2, :3]
    box_quaternion = current[:, 2, 3:7]
    hole_local = torch.stack([torch.zeros_like(geometry[:, 2]), geometry[:, 2], geometry[:, 3]], dim=-1)
    hole_world = box_position + _rotate(box_quaternion, hole_local)
    expanded_box_quaternion = box_quaternion[:, None].expand(-1, 8, -1)
    head_in_hole = _inverse_rotate(expanded_box_quaternion, head_world - hole_world[:, None])
    violation = (torch.relu(x_min - head_in_hole[..., 0]) / 0.015 + torch.abs(head_in_hole[..., 1]) / hole_radius + torch.abs(head_in_hole[..., 2]) / hole_radius)
    target_drift = torch.linalg.vector_norm(successors[:, :, 2, :3] - current[:, None, 2, :3], dim=-1)
    workspace_drift = torch.linalg.vector_norm(successors[:, :, 3, :3] - current[:, None, 3, :3], dim=-1)
    return -violation - (target_drift + workspace_drift) / 0.01


__all__ = ["differentiable_peg_utility"]
