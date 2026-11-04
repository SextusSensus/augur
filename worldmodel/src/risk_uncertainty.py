"""Input-only uncertainty scoring and selective-risk metrics for structured forecasts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .multi_horizon_dynamics import DirectHorizonModel, fit_direct_model, predict_direct
from .sequence_dynamics import RolloutBatch


@dataclass(frozen=True, slots=True)
class ScaleCalibration:
    alpha: float
    quantile: float
    scores: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-risk-scale-conformal/1.0",
            "alpha": self.alpha,
            "nominal_coverage": 1.0 - self.alpha,
            "quantile": self.quantile,
            "scores": self.scores,
        }


@dataclass(frozen=True, slots=True)
class LogResidualModel:
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray

    def predict_scale(self, features: np.ndarray) -> np.ndarray:
        _validate_matrix(features, "risk features")
        design = np.column_stack((np.ones(len(features)), (features - self.mean) / self.scale))
        result = np.exp(np.clip(design @ self.weights, -20.0, 20.0))
        return validate_scales(result)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-log-residual-risk/1.0",
            "ridge": self.ridge,
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "weights": self.weights.tolist(),
        }


def _validate_matrix(value: np.ndarray, label: str) -> None:
    if value.ndim != 2 or len(value) == 0 or not np.isfinite(value).all():
        raise ContractValidationError(f"{label} must be a nonempty finite matrix")


def validate_scales(scales: np.ndarray) -> np.ndarray:
    result = np.asarray(scales, dtype=np.float64)
    if result.ndim != 1 or len(result) == 0 or not np.isfinite(result).all() or np.any(result <= 0):
        raise ContractValidationError("uncertainty scales must be finite and strictly positive")
    return result


def require_data_role(role: str, *, allowed: Sequence[str], operation: str) -> None:
    if role not in set(allowed):
        raise ContractValidationError(f"data role {role!r} is not allowed for {operation}")


def endpoint_errors(base_model: DirectHorizonModel, batch: RolloutBatch) -> tuple[np.ndarray, np.ndarray]:
    if batch.horizon != base_model.horizon:
        raise ContractValidationError("endpoint-error batch and model horizons differ")
    prediction, _, _ = predict_direct(base_model, batch.input_only())
    coordinate_error = np.abs(prediction - batch.true_environment[:, -1])
    sample_rmse = np.sqrt(np.mean(np.square(coordinate_error), axis=1))
    return coordinate_error, sample_rmse


def fit_episode_ensemble(
    fit_batch: RolloutBatch, *, ridge: float, members: int
) -> tuple[DirectHorizonModel, ...]:
    if not isinstance(members, int) or members < 3:
        raise ContractValidationError("ensemble requires at least three members")
    episodes = np.unique(fit_batch.episode)
    if len(episodes) < members:
        raise ContractValidationError("ensemble members exceed available episodes")
    models = []
    for member in range(members):
        held_group = set(int(value) for value in episodes[member::members])
        keep = np.asarray([int(value) not in held_group for value in fit_batch.episode])
        subset = RolloutBatch(
            fit_batch.episode[keep], fit_batch.start_frame[keep], fit_batch.actions[keep],
            fit_batch.true_agent[keep], fit_batch.true_environment[keep],
        )
        models.append(fit_direct_model(subset, use_action=True, ridge=ridge))
    return tuple(models)


def ensemble_scale(
    ensemble: Sequence[DirectHorizonModel], payload: Mapping[str, Any]
) -> np.ndarray:
    if len(ensemble) < 3 or len({model.horizon for model in ensemble}) != 1:
        raise ContractValidationError("ensemble is missing members or mixes horizons")
    predictions = np.stack([predict_direct(model, payload)[0] for model in ensemble], axis=0)
    scale = np.mean(np.std(predictions, axis=0, ddof=1), axis=1)
    floor = max(float(np.median(scale)) * 1e-6, 1e-9)
    return validate_scales(scale + floor)


def raw_shift_features(base_model: DirectHorizonModel, batch: RolloutBatch) -> dict[str, np.ndarray]:
    payload = batch.input_only()
    _, leverage, _ = predict_direct(base_model, payload)
    agent = payload["initial_agent"]
    environment = payload["initial_environment"]
    actions = payload["actions"]
    relative_actions = actions - agent[:, None, :]
    increments = np.diff(np.concatenate((agent[:, None, :], actions), axis=1), axis=1)
    initial_norm = np.sqrt(
        np.mean(np.square((environment - base_model.mean[:16]) / base_model.scale[:16]), axis=1)
    )
    return {
        "initial_state_standardized_norm": initial_norm,
        "action_path_length": np.sum(np.linalg.norm(increments, axis=2), axis=1),
        "action_roughness": np.sum(np.linalg.norm(np.diff(increments, axis=1), axis=2), axis=1),
        "leverage": leverage,
        "mean_action_displacement": np.mean(np.linalg.norm(relative_actions, axis=2), axis=1),
        "max_action_displacement": np.max(np.linalg.norm(relative_actions, axis=2), axis=1),
        "final_action_displacement": np.linalg.norm(actions[:, -1] - agent, axis=1),
    }


def compact_risk_features(
    base_model: DirectHorizonModel,
    batch: RolloutBatch,
    disagreement: np.ndarray,
) -> np.ndarray:
    raw = raw_shift_features(base_model, batch)
    disagreement = validate_scales(disagreement)
    if len(disagreement) != len(batch.episode):
        raise ContractValidationError("ensemble disagreement length differs from risk batch")
    environment = batch.true_environment[:, 0].reshape(-1, 8, 2)
    agent = batch.true_agent[:, 0]
    relative = environment - agent[:, None, :]
    result = np.column_stack((
        *(raw[key] for key in sorted(raw)),
        disagreement,
        environment.mean(axis=(1, 2)),
        environment.std(axis=(1, 2)),
        np.mean(np.linalg.norm(relative, axis=2), axis=1),
        np.std(np.linalg.norm(relative, axis=2), axis=1),
    ))
    _validate_matrix(result, "compact risk features")
    return result


def standardize_reference(features: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    _validate_matrix(features, "reference risk features")
    mean, scale = features.mean(axis=0), features.std(axis=0)
    scale[scale < 1e-12] = 1.0
    return (features - mean) / scale, mean, scale


def local_residual_scale(
    reference_features: np.ndarray,
    reference_errors: np.ndarray,
    query_features: np.ndarray,
    *,
    neighbors: int,
    mean: np.ndarray,
    scale: np.ndarray,
    exclude_episode: tuple[np.ndarray, np.ndarray] | None = None,
) -> np.ndarray:
    _validate_matrix(reference_features, "reference risk features")
    _validate_matrix(query_features, "query risk features")
    errors = validate_scales(np.maximum(np.asarray(reference_errors, dtype=np.float64), 1e-9))
    if len(reference_features) != len(errors) or not 1 <= neighbors <= len(errors):
        raise ContractValidationError("local residual reference or neighbor count is invalid")
    reference = (reference_features - mean) / scale
    query = (query_features - mean) / scale
    result = np.empty(len(query), dtype=np.float64)
    for start in range(0, len(query), 256):
        stop = min(start + 256, len(query))
        distances = np.sum(np.square(query[start:stop, None, :] - reference[None, :, :]), axis=2)
        if exclude_episode is not None:
            reference_episode, query_episode = exclude_episode
            distances[query_episode[start:stop, None] == reference_episode[None, :]] = np.inf
        nearest = np.argpartition(distances, neighbors - 1, axis=1)[:, :neighbors]
        selected_distances = np.take_along_axis(distances, nearest, axis=1)
        weights = 1.0 / np.maximum(np.sqrt(selected_distances), 1e-6)
        selected_errors = errors[nearest]
        result[start:stop] = np.sum(weights * selected_errors, axis=1) / np.sum(weights, axis=1)
    return validate_scales(np.maximum(result, 1e-9))


def fit_log_residual(features: np.ndarray, errors: np.ndarray, *, ridge: float) -> LogResidualModel:
    _validate_matrix(features, "log-residual features")
    errors = validate_scales(np.maximum(np.asarray(errors, dtype=np.float64), 1e-9))
    if len(features) != len(errors) or not np.isfinite(ridge) or ridge < 0:
        raise ContractValidationError("log-residual fitting inputs are invalid")
    mean, scale = features.mean(axis=0), features.std(axis=0)
    scale[scale < 1e-12] = 1.0
    design = np.column_stack((np.ones(len(features)), (features - mean) / scale))
    penalty = np.eye(design.shape[1]) * float(ridge)
    penalty[0, 0] = 0.0
    weights = np.linalg.solve(design.T @ design + penalty, design.T @ np.log(errors))
    return LogResidualModel(float(ridge), mean, scale, weights)


def calibrate_scale(
    coordinate_error: np.ndarray, scales: np.ndarray, *, alpha: float
) -> ScaleCalibration:
    _validate_matrix(coordinate_error, "coordinate errors")
    scales = validate_scales(scales)
    if len(coordinate_error) != len(scales) or not np.isfinite(alpha) or not 0 < alpha < 1:
        raise ContractValidationError("scale calibration inputs are invalid")
    scores = (coordinate_error / scales[:, None]).reshape(-1)
    level = min(1.0, np.ceil((len(scores) + 1) * (1.0 - alpha)) / len(scores))
    return ScaleCalibration(float(alpha), float(np.quantile(scores, level, method="higher")), len(scores))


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


def _auc(labels: np.ndarray, scores: np.ndarray) -> float:
    positives = labels.astype(bool)
    positive_count, negative_count = int(positives.sum()), int((~positives).sum())
    if positive_count == 0 or negative_count == 0:
        raise ContractValidationError("AUROC requires positive and negative examples")
    ranks = _average_ranks(scores) + 1.0
    return float((ranks[positives].sum() - positive_count * (positive_count + 1) / 2) / (positive_count * negative_count))


def ranking_metrics(errors: np.ndarray, scales: np.ndarray) -> dict[str, Any]:
    errors = validate_scales(np.maximum(np.asarray(errors, dtype=np.float64), 1e-9))
    scales = validate_scales(scales)
    if len(errors) != len(scales):
        raise ContractValidationError("risk errors and scales differ in length")
    order = np.argsort(scales, kind="mergesort")
    count = len(errors)
    quintile = max(1, count // 5)
    worst_threshold = float(np.quantile(errors, 0.8, method="higher"))
    overall = float(np.sqrt(np.mean(np.square(errors))))
    retained = {}
    for fraction in (0.25, 0.5, 0.75, 1.0):
        retained_count = max(1, int(np.floor(count * fraction)))
        retained[str(fraction)] = float(np.sqrt(np.mean(np.square(errors[order[:retained_count]]))))
    return {
        "spearman_scale_error": float(np.corrcoef(_average_ranks(scales), _average_ranks(errors))[0, 1]),
        "worst_quintile_auroc": _auc(errors >= worst_threshold, scales),
        "top_bottom_quintile_rmse_ratio": float(
            np.sqrt(np.mean(np.square(errors[order[-quintile:]])))
            / np.sqrt(np.mean(np.square(errors[order[:quintile]])))
        ),
        "lowest_50_percent_rmse_ratio": retained["0.5"] / overall,
        "overall_sample_rmse_native": overall,
        "risk_coverage_rmse_native": retained,
        "windows": count,
    }


def coverage_metrics(
    coordinate_error: np.ndarray,
    scales: np.ndarray,
    calibration: ScaleCalibration,
) -> dict[str, Any]:
    _validate_matrix(coordinate_error, "coordinate errors")
    scales = validate_scales(scales)
    if len(coordinate_error) != len(scales):
        raise ContractValidationError("coverage errors and scales differ in length")
    half_width = scales * calibration.quantile
    covered = coordinate_error <= half_width[:, None]
    return {
        "nominal_marginal_coverage": 1.0 - calibration.alpha,
        "marginal_coordinate_coverage": float(np.mean(covered)),
        "complete_endpoint_coverage": float(np.mean(np.all(covered, axis=1))),
        "mean_half_width_native": float(np.mean(half_width)),
        "median_half_width_native": float(np.median(half_width)),
    }


__all__ = [
    "LogResidualModel", "ScaleCalibration", "calibrate_scale", "compact_risk_features",
    "coverage_metrics", "endpoint_errors", "ensemble_scale", "fit_episode_ensemble",
    "fit_log_residual", "local_residual_scale", "ranking_metrics", "raw_shift_features",
    "standardize_reference", "validate_scales",
    "require_data_role",
]
