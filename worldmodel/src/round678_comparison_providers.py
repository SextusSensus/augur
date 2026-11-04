"""Fail-closed provider interfaces for the Round 678 four-way comparison.

This module performs no training, optimizer creation, checkpoint selection,
protected-data access, or hardware dispatch.
"""
from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter_ns
from typing import Callable, Protocol

import numpy as np


TASKS = ("PickCube-v1", "PushCube-v1", "PegInsertionSide-v1")
PROVIDERS = ("our_model", "tdmpc2", "task_specific_policy", "persistence_or_analytic_controller")


class Round678ProviderError(ValueError):
    """Raised when a request or provider output violates the frozen contract."""


@dataclass(frozen=True)
class ComparisonRequest:
    state: np.ndarray
    node_feature_mask: np.ndarray
    edge_index: np.ndarray
    edge_features: np.ndarray
    task_id: str
    embodiment_id: int
    previous_action: np.ndarray
    candidate_actions: np.ndarray
    task_geometry: np.ndarray
    task_geometry_mask: np.ndarray
    decision_index: int = -1


@dataclass(frozen=True)
class ProviderResult:
    provider_id: str
    candidate_scores: np.ndarray
    selected_candidate_index: int | None
    abstention_reason: str | None
    wall_time_ns: int
    model_calls: int
    candidate_state_evaluations: int
    fallback_used: bool


class CandidateProvider(Protocol):
    provider_id: str

    def score(self, request: ComparisonRequest) -> ProviderResult: ...


def validate_request(request: ComparisonRequest) -> None:
    arrays = {
        "state": (request.state, (4, 31)),
        "node_feature_mask": (request.node_feature_mask, (4, 31)),
        "edge_index": (request.edge_index, (2, 12)),
        "edge_features": (request.edge_features, (12, 6)),
        "previous_action": (request.previous_action, (8,)),
        "candidate_actions": (request.candidate_actions, (8, 8)),
        "task_geometry": (request.task_geometry, (6,)),
        "task_geometry_mask": (request.task_geometry_mask, (6,)),
    }
    for name, (value, shape) in arrays.items():
        if np.asarray(value).shape != shape:
            raise Round678ProviderError(f"{name} shape differs from {shape}")
        if name not in {"node_feature_mask", "task_geometry_mask"} and not np.isfinite(value).all():
            raise Round678ProviderError(f"{name} contains nonfinite values")
    if np.asarray(request.node_feature_mask).dtype != np.bool_:
        raise Round678ProviderError("node_feature_mask must be boolean")
    if np.asarray(request.task_geometry_mask).dtype != np.bool_:
        raise Round678ProviderError("task_geometry_mask must be boolean")
    if request.task_id not in TASKS:
        raise Round678ProviderError("unsupported task_id")
    if request.embodiment_id != 0:
        raise Round678ProviderError("unsupported embodiment_id")
    if not isinstance(request.decision_index, (int, np.integer)) or int(request.decision_index) < -1:
        raise Round678ProviderError("decision_index must be an integer at least -1")


def _finalize(
    provider_id: str,
    raw_scores: np.ndarray,
    started_ns: int,
    *,
    model_calls: int,
    candidate_state_evaluations: int,
    fallback_used: bool = False,
) -> ProviderResult:
    scores = np.asarray(raw_scores, dtype=np.float64)
    elapsed = perf_counter_ns() - started_ns
    if scores.shape != (8,) or not np.isfinite(scores).all():
        return ProviderResult(provider_id, np.full(8, np.nan), None, "invalid_candidate_scores", elapsed, model_calls, candidate_state_evaluations, fallback_used)
    maximum = np.max(scores)
    winners = np.flatnonzero(scores == maximum)
    if len(winners) != 1:
        return ProviderResult(provider_id, scores, None, "non_unique_maximum", elapsed, model_calls, candidate_state_evaluations, fallback_used)
    return ProviderResult(provider_id, scores, int(winners[0]), None, elapsed, model_calls, candidate_state_evaluations, fallback_used)


class WorldModelProvider:
    provider_id = "our_model"

    def __init__(self, predict_members: Callable[[ComparisonRequest], np.ndarray], task_utility: Callable[[np.ndarray, ComparisonRequest], np.ndarray]):
        self._predict_members = predict_members
        self._task_utility = task_utility

    def score(self, request: ComparisonRequest) -> ProviderResult:
        validate_request(request)
        started = perf_counter_ns()
        successors = np.asarray(self._predict_members(request), dtype=np.float64)
        if successors.ndim != 4 or successors.shape[1:] != (8, 4, 31) or not np.isfinite(successors).all():
            return _finalize(self.provider_id, np.full(8, np.nan), started, model_calls=1, candidate_state_evaluations=8)
        member_scores = np.asarray(self._task_utility(successors, request), dtype=np.float64)
        if member_scores.shape != successors.shape[:2]:
            member_scores = np.full(successors.shape[:2], np.nan)
        return _finalize(self.provider_id, member_scores.mean(axis=0), started, model_calls=successors.shape[0], candidate_state_evaluations=8 * successors.shape[0])


class TDMPC2Provider:
    provider_id = "tdmpc2"

    def __init__(self, candidate_scorer: Callable[[ComparisonRequest], np.ndarray]):
        self._candidate_scorer = candidate_scorer

    def score(self, request: ComparisonRequest) -> ProviderResult:
        validate_request(request)
        started = perf_counter_ns()
        return _finalize(self.provider_id, self._candidate_scorer(request), started, model_calls=1, candidate_state_evaluations=8)


class TaskSpecificPolicyProvider:
    provider_id = "task_specific_policy"

    def __init__(self, policy_action: Callable[[ComparisonRequest], np.ndarray], action_scale: np.ndarray):
        self._policy_action = policy_action
        scale = np.asarray(action_scale, dtype=np.float64)
        if scale.shape != (8,) or not np.isfinite(scale).all() or np.any(scale <= 0):
            raise Round678ProviderError("action_scale must be finite positive width eight")
        self._scale = scale

    def score(self, request: ComparisonRequest) -> ProviderResult:
        validate_request(request)
        started = perf_counter_ns()
        action = np.asarray(self._policy_action(request), dtype=np.float64)
        scores = np.full(8, np.nan) if action.shape != (8,) or not np.isfinite(action).all() else -np.sum(((request.candidate_actions - action) / self._scale) ** 2, axis=1)
        return _finalize(self.provider_id, scores, started, model_calls=1, candidate_state_evaluations=8)


class PersistenceAnalyticProvider:
    provider_id = "persistence_or_analytic_controller"

    def __init__(self, action_scale: np.ndarray, analytic_scorer: Callable[[ComparisonRequest], np.ndarray | None] | None = None):
        scale = np.asarray(action_scale, dtype=np.float64)
        if scale.shape != (8,) or not np.isfinite(scale).all() or np.any(scale <= 0):
            raise Round678ProviderError("action_scale must be finite positive width eight")
        self._scale = scale
        self._analytic_scorer = analytic_scorer

    def score(self, request: ComparisonRequest) -> ProviderResult:
        validate_request(request)
        started = perf_counter_ns()
        analytic = None if self._analytic_scorer is None else self._analytic_scorer(request)
        if analytic is not None:
            return _finalize(self.provider_id, analytic, started, model_calls=0, candidate_state_evaluations=8)
        scores = -np.sum(((request.candidate_actions - request.previous_action) / self._scale) ** 2, axis=1)
        return _finalize(self.provider_id, scores, started, model_calls=0, candidate_state_evaluations=8, fallback_used=True)


__all__ = [
    "CandidateProvider", "ComparisonRequest", "PersistenceAnalyticProvider", "PROVIDERS",
    "ProviderResult", "Round678ProviderError", "TASKS", "TDMPC2Provider",
    "TaskSpecificPolicyProvider", "WorldModelProvider", "validate_request",
]
