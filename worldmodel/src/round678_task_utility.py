"""Prospective task utilities for the Round 678 equal-candidate comparison."""
from __future__ import annotations

import numpy as np

from .round678_comparison_providers import ComparisonRequest, Round678ProviderError


def _unit_quaternion(q: np.ndarray) -> np.ndarray:
    q = np.asarray(q, dtype=np.float64)
    norm = np.linalg.norm(q, axis=-1, keepdims=True)
    if not np.isfinite(q).all() or np.any(norm <= 1e-12):
        raise Round678ProviderError("invalid quaternion in task utility")
    return q / norm


def _rotate(q: np.ndarray, vector: np.ndarray) -> np.ndarray:
    """Rotate vectors by unit wxyz quaternions; invariant to quaternion sign."""
    q = _unit_quaternion(q)
    vector = np.asarray(vector, dtype=np.float64)
    xyz = q[..., 1:]
    uv = np.cross(xyz, vector)
    uuv = np.cross(xyz, uv)
    return vector + 2.0 * (q[..., :1] * uv + uuv)


def _inverse_rotate(q: np.ndarray, vector: np.ndarray) -> np.ndarray:
    q = _unit_quaternion(q).copy()
    q[..., 1:] *= -1.0
    return _rotate(q, vector)


def _anchor_drift(successors: np.ndarray, current: np.ndarray) -> np.ndarray:
    target = np.linalg.norm(successors[..., 2, :3] - current[2, :3], axis=-1)
    workspace = np.linalg.norm(successors[..., 3, :3] - current[3, :3], axis=-1)
    return (target + workspace) / 0.01


def prospective_task_utility(successors: np.ndarray, request: ComparisonRequest) -> np.ndarray:
    """Return [members, candidates] utilities using no observed successor/outcome."""
    states = np.asarray(successors, dtype=np.float64)
    if states.ndim != 4 or states.shape[1:] != (8, 4, 31) or not np.isfinite(states).all():
        raise Round678ProviderError("successor tensor differs")
    geometry = np.asarray(request.task_geometry, dtype=np.float64)
    mask = np.asarray(request.task_geometry_mask, dtype=np.bool_)
    drift = _anchor_drift(states, np.asarray(request.state, dtype=np.float64))

    if request.task_id == "PickCube-v1":
        if mask.tolist() != [True, True, True, False, False, False]:
            raise Round678ProviderError("PickCube task geometry mask differs")
        goal_threshold, static_threshold, _cube_half_size = geometry[:3]
        if not (goal_threshold > 0 and static_threshold > 0):
            raise Round678ProviderError("PickCube task geometry differs")
        distance = np.linalg.norm(states[..., 1, :3] - request.state[2, :3], axis=-1)
        arm_speed = np.linalg.norm(states[..., 0, 22:29], axis=-1)
        return -distance / goal_threshold - np.maximum(arm_speed - static_threshold, 0.0) / static_threshold - drift

    if request.task_id == "PushCube-v1":
        if mask.tolist() != [True, True, True, False, False, False]:
            raise Round678ProviderError("PushCube task geometry mask differs")
        goal_radius, maximum_z, cube_half_size = geometry[:3]
        if not (goal_radius > 0 and maximum_z >= cube_half_size > 0):
            raise Round678ProviderError("PushCube task geometry differs")
        distance_xy = np.linalg.norm(states[..., 1, :2] - request.state[2, :2], axis=-1)
        z_excess = np.maximum(states[..., 1, 2] - maximum_z, 0.0) / 0.005
        return -distance_xy / goal_radius - z_excess - drift

    if request.task_id == "PegInsertionSide-v1":
        if not mask.all():
            raise Round678ProviderError("PegInsertion task geometry mask differs")
        half_length, peg_radius, offset_y, offset_z, hole_radius, x_min = geometry
        if not (0.085 <= half_length <= 0.125 and 0.015 <= peg_radius <= 0.025 and hole_radius > peg_radius and abs(x_min + 0.015) <= 1e-7):
            raise Round678ProviderError("PegInsertion task geometry differs")
        peg_position = states[..., 1, :3]
        peg_q = states[..., 1, 3:7]
        head_local = np.zeros_like(peg_position)
        head_local[..., 0] = half_length
        head_world = peg_position + _rotate(peg_q, head_local)
        box_position = np.asarray(request.state[2, :3], dtype=np.float64)
        box_q = np.asarray(request.state[2, 3:7], dtype=np.float64)
        hole_local = np.array([0.0, offset_y, offset_z], dtype=np.float64)
        hole_world = box_position + _rotate(box_q, hole_local)
        head_in_hole = _inverse_rotate(box_q, head_world - hole_world)
        violation = (
            np.maximum(x_min - head_in_hole[..., 0], 0.0) / 0.015
            + np.abs(head_in_hole[..., 1]) / hole_radius
            + np.abs(head_in_hole[..., 2]) / hole_radius
        )
        return -violation - drift

    raise Round678ProviderError("unsupported task utility")


__all__ = ["prospective_task_utility"]
