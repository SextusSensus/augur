"""Exact shared flat observation encoding for Round 678 learned baselines."""
from __future__ import annotations

import numpy as np

from .round678_comparison_providers import ComparisonRequest, validate_request


OBSERVATION_WIDTH = 341


def encode_observation(request: ComparisonRequest) -> np.ndarray:
    validate_request(request)
    state = np.where(request.node_feature_mask, request.state, 0.0).reshape(-1)
    geometry = np.where(request.task_geometry_mask, request.task_geometry, 0.0)
    blocks = [
        state,
        request.node_feature_mask.astype(np.float32).reshape(-1),
        np.asarray(request.edge_features, dtype=np.float32).reshape(-1),
        geometry.astype(np.float32),
        request.task_geometry_mask.astype(np.float32),
        np.asarray(request.previous_action, dtype=np.float32),
        np.array([1.0], dtype=np.float32),
    ]
    result = np.concatenate(blocks).astype(np.float32, copy=False)
    if result.shape != (OBSERVATION_WIDTH,) or not np.isfinite(result).all():
        raise ValueError("Round 678 observation encoding differs")
    return result


__all__ = ["OBSERVATION_WIDTH", "encode_observation"]
