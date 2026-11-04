"""Direct multi-horizon structured dynamics with split-conformal uncertainty."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .sequence_dynamics import RolloutBatch
from .vector_dynamics import canonical_json


@dataclass(frozen=True, slots=True)
class DirectHorizonModel:
    horizon: int
    use_action: bool
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray
    gram_inverse: np.ndarray

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-direct-horizon/1.0",
            "model_family": "standardized-direct-endpoint-residual-ridge",
            "horizon": self.horizon,
            "use_action": self.use_action,
            "ridge": self.ridge,
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "weights": self.weights.tolist(),
            "gram_inverse": self.gram_inverse.tolist(),
        }


@dataclass(frozen=True, slots=True)
class ConformalCalibration:
    horizon: int
    alpha: float
    quantile: float
    calibration_scores: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-split-conformal/1.0",
            "horizon": self.horizon,
            "alpha": self.alpha,
            "nominal_coverage": 1.0 - self.alpha,
            "quantile": self.quantile,
            "calibration_scores": self.calibration_scores,
        }


def validate_episode_partitions(
    partitions: Mapping[str, Sequence[int]], *, expected_counts: Mapping[str, int]
) -> dict[str, list[int]]:
    if set(partitions) != set(expected_counts):
        raise ContractValidationError("episode partition names do not match the frozen design")
    resolved: dict[str, list[int]] = {}
    seen: set[int] = set()
    for name in expected_counts:
        values = [int(value) for value in partitions[name]]
        if len(values) != expected_counts[name] or len(set(values)) != len(values):
            raise ContractValidationError(f"episode partition {name} has an invalid count or duplicates")
        overlap = seen & set(values)
        if overlap:
            raise ContractValidationError("episode partition leakage detected")
        seen.update(values)
        resolved[name] = values
    return resolved


def _validate_payload(payload: Mapping[str, Any], horizon: int) -> dict[str, np.ndarray]:
    if not isinstance(payload, Mapping) or set(payload) != {"initial_agent", "initial_environment", "actions"}:
        raise ContractValidationError(
            "direct prediction input may contain only initial_agent, initial_environment, and actions"
        )
    agent = np.asarray(payload["initial_agent"], dtype=np.float64)
    environment = np.asarray(payload["initial_environment"], dtype=np.float64)
    actions = np.asarray(payload["actions"], dtype=np.float64)
    count = len(agent) if agent.ndim == 2 else -1
    if agent.shape != (count, 2) or environment.shape != (count, 16) or actions.shape != (count, horizon, 2):
        raise ContractValidationError("direct prediction dimensions or action horizon do not match")
    if not all(np.isfinite(value).all() for value in (agent, environment, actions)):
        raise ContractValidationError("direct prediction inputs must be finite")
    return {"initial_agent": agent, "initial_environment": environment, "actions": actions}


def _features(values: Mapping[str, np.ndarray], use_action: bool) -> np.ndarray:
    agent = values["initial_agent"]
    environment = values["initial_environment"]
    keypoints = environment.reshape(-1, 8, 2)
    relative = keypoints - agent[:, None, :]
    parts = [environment, agent, relative.reshape(-1, 16), np.linalg.norm(relative, axis=2)]
    if use_action:
        actions = values["actions"]
        relative_actions = actions - agent[:, None, :]
        increments = np.diff(np.concatenate((agent[:, None, :], actions), axis=1), axis=1)
        parts.extend((
            actions.reshape(len(agent), -1),
            relative_actions.reshape(len(agent), -1),
            increments.reshape(len(agent), -1),
            np.linalg.norm(relative_actions, axis=2),
            actions.mean(axis=1),
            actions[:, -1] - actions[:, 0],
        ))
    return np.column_stack(parts)


def _design(features: np.ndarray, mean: np.ndarray, scale: np.ndarray) -> np.ndarray:
    return np.column_stack((np.ones(len(features)), (features - mean) / scale))


def fit_direct_model(batch: RolloutBatch, *, use_action: bool, ridge: float) -> DirectHorizonModel:
    if not np.isfinite(ridge) or ridge < 0:
        raise ContractValidationError("ridge must be finite and nonnegative")
    values = _validate_payload(batch.input_only(), batch.horizon)
    features = _features(values, use_action)
    target = batch.true_environment[:, -1] - batch.true_environment[:, 0]
    mean, scale = features.mean(axis=0), features.std(axis=0)
    scale[scale < 1e-12] = 1.0
    design = _design(features, mean, scale)
    penalty = np.eye(design.shape[1]) * float(ridge)
    penalty[0, 0] = 0.0
    gram = design.T @ design + penalty
    gram_inverse = np.linalg.inv(gram)
    weights = gram_inverse @ design.T @ target
    return DirectHorizonModel(batch.horizon, use_action, float(ridge), mean, scale, weights, gram_inverse)


def predict_direct(
    model: DirectHorizonModel, payload: Mapping[str, Any]
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    values = _validate_payload(payload, model.horizon)
    design = _design(_features(values, model.use_action), model.mean, model.scale)
    endpoint = values["initial_environment"] + design @ model.weights
    leverage = np.sqrt(np.maximum(1.0, 1.0 + np.einsum("ij,jk,ik->i", design, model.gram_inverse, design)))
    if not np.isfinite(endpoint).all() or not np.isfinite(leverage).all():
        raise ContractValidationError("direct prediction produced non-finite output")
    audit = {
        "input_fields": sorted(values),
        "future_observation_reads": 0,
        "target_state_available_to_prediction": False,
        "horizon": model.horizon,
    }
    return endpoint, leverage, audit


def endpoint_metrics(batch: RolloutBatch, prediction: np.ndarray) -> dict[str, Any]:
    target = batch.true_environment[:, -1]
    if prediction.shape != target.shape or not np.isfinite(prediction).all():
        raise ContractValidationError("endpoint prediction has invalid shape or values")
    dynamic = np.linalg.norm(target - batch.true_environment[:, 0], axis=1) > 1e-6
    if not dynamic.any():
        raise ContractValidationError("dynamic endpoint subset is empty")
    error = prediction - target
    return {
        "windows": len(batch.episode),
        "episodes": len(np.unique(batch.episode)),
        "dynamic_windows": int(dynamic.sum()),
        "environment_endpoint_rmse_native": float(np.sqrt(np.mean(np.square(error)))),
        "dynamic_environment_endpoint_rmse_native": float(np.sqrt(np.mean(np.square(error[dynamic])))),
    }


def select_direct_model(
    fit: RolloutBatch,
    selection: RolloutBatch,
    *,
    use_action: bool,
    ridge_candidates: Sequence[float],
) -> tuple[DirectHorizonModel, list[dict[str, Any]]]:
    if fit.horizon != selection.horizon:
        raise ContractValidationError("fit and selection horizons differ")
    candidates = [float(value) for value in ridge_candidates]
    if not candidates or any(not np.isfinite(value) or value < 0 for value in candidates):
        raise ContractValidationError("ridge candidates must be finite and nonnegative")
    models, trace = [], []
    for ridge in candidates:
        model = fit_direct_model(fit, use_action=use_action, ridge=ridge)
        prediction, _, _ = predict_direct(model, selection.input_only())
        metrics = endpoint_metrics(selection, prediction)
        models.append(model)
        trace.append({"ridge": ridge, **metrics})
    index = min(range(len(models)), key=lambda i: (
        trace[i]["dynamic_environment_endpoint_rmse_native"],
        trace[i]["environment_endpoint_rmse_native"],
        trace[i]["ridge"],
    ))
    return models[index], trace


def calibrate_conformal(
    model: DirectHorizonModel, calibration: RolloutBatch, *, alpha: float
) -> ConformalCalibration:
    if calibration.horizon != model.horizon:
        raise ContractValidationError("calibration and model horizons differ")
    if not np.isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ContractValidationError("alpha must be strictly between zero and one")
    prediction, leverage, _ = predict_direct(model, calibration.input_only())
    scores = (np.abs(prediction - calibration.true_environment[:, -1]) / leverage[:, None]).reshape(-1)
    level = min(1.0, np.ceil((len(scores) + 1) * (1.0 - alpha)) / len(scores))
    quantile = float(np.quantile(scores, level, method="higher"))
    return ConformalCalibration(model.horizon, float(alpha), quantile, len(scores))


def uncertainty_metrics(
    model: DirectHorizonModel,
    calibration: ConformalCalibration,
    batch: RolloutBatch,
) -> dict[str, Any]:
    if model.horizon != calibration.horizon or batch.horizon != model.horizon:
        raise ContractValidationError("uncertainty model, calibration, and batch horizons differ")
    prediction, leverage, _ = predict_direct(model, batch.input_only())
    half_width = leverage * calibration.quantile
    error = np.abs(prediction - batch.true_environment[:, -1])
    covered = error <= half_width[:, None]
    dynamic = np.linalg.norm(batch.true_environment[:, -1] - batch.true_environment[:, 0], axis=1) > 1e-6
    sample_rmse = np.sqrt(np.mean(np.square(error), axis=1))
    rank_width = _average_ranks(half_width)
    rank_error = _average_ranks(sample_rmse)
    correlation = float(np.corrcoef(rank_width, rank_error)[0, 1]) if len(batch.episode) > 1 else 0.0
    return {
        "nominal_marginal_coverage": 1.0 - calibration.alpha,
        "marginal_coordinate_coverage": float(np.mean(covered)),
        "complete_endpoint_coverage": float(np.mean(np.all(covered, axis=1))),
        "dynamic_marginal_coordinate_coverage": float(np.mean(covered[dynamic])),
        "mean_half_width_native": float(np.mean(half_width)),
        "median_half_width_native": float(np.median(half_width)),
        "minimum_half_width_native": float(np.min(half_width)),
        "maximum_half_width_native": float(np.max(half_width)),
        "spearman_width_error": correlation,
        "windows": len(batch.episode),
        "dynamic_windows": int(dynamic.sum()),
    }


def _average_ranks(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=np.float64)
    sorted_values = values[order]
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and sorted_values[end] == sorted_values[start]:
            end += 1
        ranks[order[start:end]] = (start + end - 1) / 2.0
        start = end
    return ranks


def model_payload(model: DirectHorizonModel, calibration: ConformalCalibration) -> dict[str, Any]:
    payload = {
        "schema_version": "worldmodel-multi-horizon-package/1.0",
        "model": model.to_dict(),
        "calibration": calibration.to_dict(),
    }
    return {**payload, "sha256": hashlib.sha256(canonical_json(payload)).hexdigest()}


__all__ = [
    "ConformalCalibration", "DirectHorizonModel", "calibrate_conformal",
    "endpoint_metrics", "fit_direct_model", "model_payload", "predict_direct",
    "select_direct_model", "uncertainty_metrics", "validate_episode_partitions",
]
