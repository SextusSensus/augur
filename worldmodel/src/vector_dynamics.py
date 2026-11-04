"""Deterministic structured-vector dynamics used by the external-data Gauntlet."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from .contracts import ContractValidationError
from .lerobot_adapter import VectorTransitions


@dataclass(frozen=True, slots=True)
class VectorDynamicsModel:
    use_action: bool
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray

    def predict(self, transitions: VectorTransitions) -> np.ndarray:
        features = _features(transitions, self.use_action)
        normalized = (features - self.mean) / self.scale
        design = np.column_stack((np.ones(len(features)), normalized))
        return transitions.environment + design @ self.weights

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-vector-dynamics/1.0",
            "model_family": "standardized-residual-ridge",
            "use_action": self.use_action,
            "ridge": self.ridge,
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "weights": self.weights.tolist(),
        }


def _features(transitions: VectorTransitions, use_action: bool) -> np.ndarray:
    env = transitions.environment
    agent = transitions.agent
    parts = [env, agent]
    keypoints = env.reshape(-1, 8, 2)
    relative = keypoints - agent[:, None, :]
    parts.extend((relative.reshape(-1, 16), np.linalg.norm(relative, axis=2)))
    if use_action:
        action_delta = transitions.action - agent
        parts.extend((transitions.action, action_delta, np.linalg.norm(action_delta, axis=1, keepdims=True)))
    return np.column_stack(parts)


def _fit(transitions: VectorTransitions, use_action: bool, ridge: float) -> VectorDynamicsModel:
    x = _features(transitions, use_action)
    target = transitions.next_environment - transitions.environment
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-12] = 1.0
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))
    penalty = np.eye(design.shape[1]) * ridge
    penalty[0, 0] = 0.0
    weights = np.linalg.solve(design.T @ design + penalty, design.T @ target)
    return VectorDynamicsModel(use_action, float(ridge), mean, scale, weights)


def fit_vector_model(transitions: VectorTransitions, *, use_action: bool, ridge: float) -> VectorDynamicsModel:
    """Fit one declared ridge candidate without performing model selection."""
    if not np.isfinite(ridge) or ridge < 0:
        raise ContractValidationError("ridge must be finite and nonnegative")
    return _fit(transitions, use_action, float(ridge))


def rmse(prediction: np.ndarray, target: np.ndarray, mask: np.ndarray | None = None) -> float:
    if mask is not None:
        prediction, target = prediction[mask], target[mask]
    if len(prediction) == 0:
        raise ContractValidationError("metric subset is empty")
    return float(np.sqrt(np.mean(np.square(prediction - target))))


def evaluate(model: VectorDynamicsModel, transitions: VectorTransitions) -> dict[str, float | int]:
    prediction = model.predict(transitions)
    dynamic = np.linalg.norm(transitions.next_environment - transitions.environment, axis=1) > 1e-6
    return {
        "all_rmse_native": rmse(prediction, transitions.next_environment),
        "dynamic_rmse_native": rmse(prediction, transitions.next_environment, dynamic),
        "transitions": len(transitions.episode),
        "dynamic_transitions": int(dynamic.sum()),
    }


def persistence_metrics(transitions: VectorTransitions) -> dict[str, float | int]:
    dynamic = np.linalg.norm(transitions.next_environment - transitions.environment, axis=1) > 1e-6
    return {
        "all_rmse_native": rmse(transitions.environment, transitions.next_environment),
        "dynamic_rmse_native": rmse(transitions.environment, transitions.next_environment, dynamic),
        "transitions": len(transitions.episode),
        "dynamic_transitions": int(dynamic.sum()),
    }


def select_model(
    train: VectorTransitions,
    validation: VectorTransitions,
    *,
    use_action: bool,
    ridge_candidates: Sequence[float],
) -> tuple[VectorDynamicsModel, list[dict[str, float]]]:
    candidates = [float(value) for value in ridge_candidates]
    if not candidates or any(not np.isfinite(value) or value < 0 for value in candidates):
        raise ContractValidationError("ridge candidates must be finite and nonnegative")
    trace = []
    models = []
    for ridge in candidates:
        model = _fit(train, use_action, ridge)
        metrics = evaluate(model, validation)
        trace.append({"ridge": ridge, "all_rmse_native": float(metrics["all_rmse_native"]), "dynamic_rmse_native": float(metrics["dynamic_rmse_native"])})
        models.append(model)
    index = min(range(len(models)), key=lambda i: (trace[i]["dynamic_rmse_native"], trace[i]["all_rmse_native"], candidates[i]))
    return models[index], trace


def canonical_json(payload: Any) -> bytes:
    return (json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def artifact_sha256(model: VectorDynamicsModel) -> str:
    return hashlib.sha256(canonical_json(model.to_dict())).hexdigest()


__all__ = [
    "VectorDynamicsModel", "artifact_sha256", "canonical_json", "evaluate",
    "fit_vector_model", "persistence_metrics", "rmse", "select_model",
]
