"""Bounded reflection-invariant conditional quantiles with split conformal correction."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import minimize

from .contracts import ContractValidationError
from .observable_risk_uncertainty import FEATURE_NAMES
from .reflection_equivariant_transition import (
    ReflectionEquivariantTransition,
    from_dict as point_from_dict,
)


def _array(value: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    result = np.asarray(value, dtype=float)
    if result.shape != shape or not np.isfinite(result).all():
        raise ContractValidationError(f"bounded conditional {name} differs")
    return result


def _standardize(features: Sequence[Sequence[float]], mean: np.ndarray, scale: np.ndarray) -> np.ndarray:
    values = np.asarray(features, dtype=float)
    if values.ndim != 2 or values.shape[1] != len(FEATURE_NAMES) or not np.isfinite(values).all():
        raise ContractValidationError("bounded conditional features differ")
    return np.clip((values - mean) / scale, -8.0, 8.0)


def _farthest_centers(values: np.ndarray, count: int) -> np.ndarray:
    if count <= 0 or count > len(values):
        raise ContractValidationError("bounded conditional center count differs")
    order = np.lexsort(values.T[::-1])
    selected = [int(order[0])]
    distance = np.sum((values - values[selected[0]]) ** 2, axis=1)
    for _ in range(1, count):
        candidate = int(np.argmax(distance))
        selected.append(candidate)
        distance = np.minimum(distance, np.sum((values - values[candidate]) ** 2, axis=1))
    return values[selected]


def _basis(values: np.ndarray, centers: np.ndarray, bandwidth: float) -> np.ndarray:
    distance = np.sum((values[:, None, :] - centers[None, :, :]) ** 2, axis=2)
    radial = np.exp(-distance / (2.0 * bandwidth * bandwidth))
    # Raw invariant coordinates retain smooth global trends; radial units add bounded interactions.
    return np.column_stack((values, radial))


def _support_distance(values: np.ndarray, centers: np.ndarray) -> np.ndarray:
    return np.sqrt(np.min(np.sum((values[:, None, :] - centers[None, :, :]) ** 2, axis=2), axis=1))


def _heads(residuals: Sequence[Sequence[float]]) -> np.ndarray:
    errors = np.abs(np.asarray(residuals, dtype=float))
    if errors.ndim != 2 or errors.shape[1] != 5 or len(errors) == 0 or not np.isfinite(errors).all():
        raise ContractValidationError("bounded conditional residuals differ")
    return np.column_stack((np.maximum(errors[:, 0], errors[:, 1]), np.maximum(errors[:, 2], errors[:, 3]), errors[:, 4]))


def _pinball(target: np.ndarray, prediction: np.ndarray, quantile: float) -> float:
    error = target - prediction
    return float(np.mean(np.maximum(quantile * error, (quantile - 1.0) * error)))


def _finite_signed_quantile(values: np.ndarray, target: float) -> float:
    if values.ndim != 1 or len(values) == 0 or not np.isfinite(values).all() or not 0 < target < 1:
        raise ContractValidationError("bounded conditional conformal scores differ")
    rank = min(len(values), max(1, math.ceil((len(values) + 1) * target)))
    return float(np.sort(values)[rank - 1])


@dataclass(frozen=True, slots=True)
class BoundedConditionalUncertainty:
    point_model: ReflectionEquivariantTransition
    mean: np.ndarray
    scale: np.ndarray
    centers: np.ndarray
    bandwidth: float
    coefficients: np.ndarray
    intercepts: np.ndarray
    corrections: tuple[float, float, float]
    maximum_radii: tuple[float, float, float, float, float]
    quantile: float
    alpha: float
    fit_cases: int
    calibration_cases: int

    def __post_init__(self) -> None:
        dimension = len(FEATURE_NAMES)
        if not isinstance(self.point_model, ReflectionEquivariantTransition):
            raise ContractValidationError("bounded conditional point model differs")
        _array(self.mean, (dimension,), "mean")
        scale = _array(self.scale, (dimension,), "scale")
        if np.any(scale <= 0):
            raise ContractValidationError("bounded conditional scale differs")
        if self.centers.ndim != 2 or self.centers.shape[1] != dimension or not np.isfinite(self.centers).all():
            raise ContractValidationError("bounded conditional centers differ")
        width = dimension + len(self.centers)
        _array(self.coefficients, (3, width), "coefficients")
        _array(self.intercepts, (3,), "intercepts")
        corrections = _array(self.corrections, (3,), "corrections")
        maxima = _array(self.maximum_radii, (5,), "maximum radii")
        if np.any(corrections < 0) or np.any(maxima <= 0) or maxima[0] != maxima[1] or maxima[2] != maxima[3]:
            raise ContractValidationError("bounded conditional limits differ")
        if not math.isfinite(self.bandwidth) or self.bandwidth <= 0 or not math.isfinite(self.alpha) or self.alpha < 0:
            raise ContractValidationError("bounded conditional hyperparameters differ")
        if not 0 < self.quantile < 1 or self.fit_cases <= 0 or self.calibration_cases <= 0:
            raise ContractValidationError("bounded conditional role counts differ")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-bounded-conditional-uncertainty/1.0",
            "point_model": self.point_model.to_dict(),
            "feature_names": list(FEATURE_NAMES),
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "centers": self.centers.tolist(),
            "bandwidth": self.bandwidth,
            "coefficients": self.coefficients.tolist(),
            "intercepts": self.intercepts.tolist(),
            "corrections": list(self.corrections),
            "maximum_radii": list(self.maximum_radii),
            "quantile": self.quantile,
            "alpha": self.alpha,
            "fit_cases": self.fit_cases,
            "calibration_cases": self.calibration_cases,
            "fit_role": "source_quantile_fit_cross_validation",
            "calibration_role": "disjoint_source_additive_conformal",
        }


def _fit_candidate(x: np.ndarray, y: np.ndarray, centers: np.ndarray, bandwidth: float, quantile: float, alpha: float) -> tuple[np.ndarray, np.ndarray]:
    design = _basis(x, centers, bandwidth)
    coefficients = []
    intercepts = []
    for column in range(3):
        target = y[:, column]
        smoothing = max(float(np.std(target)) * 0.01, 1e-6)
        initial = np.zeros(design.shape[1] + 1)
        initial[0] = float(np.quantile(target, quantile, method="higher"))

        def objective(parameters):
            prediction = parameters[0] + design @ parameters[1:]
            residual = target - prediction
            scaled = np.clip(-residual / smoothing, -50.0, 50.0)
            loss = quantile * residual + smoothing * np.logaddexp(0.0, scaled)
            derivative_prediction = -quantile + 1.0 / (1.0 + np.exp(-scaled))
            value = float(np.mean(loss) + 0.5 * alpha * np.dot(parameters[1:], parameters[1:]))
            gradient = np.r_[np.mean(derivative_prediction), design.T @ derivative_prediction / len(design) + alpha * parameters[1:]]
            return value, gradient

        result = minimize(objective, initial, method="L-BFGS-B", jac=True, options={"maxiter": 120, "ftol": 1e-10, "gtol": 1e-7, "maxls": 30})
        if not result.success and not np.isfinite(result.fun):
            raise ContractValidationError("bounded conditional optimizer failed")
        intercepts.append(float(result.x[0]))
        coefficients.append(result.x[1:])
    return np.asarray(coefficients), np.asarray(intercepts)


def _predict(x: np.ndarray, centers: np.ndarray, bandwidth: float, coefficients: np.ndarray, intercepts: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, _basis(x, centers, bandwidth) @ coefficients.T + intercepts)


def fit_and_calibrate(
    point_model: ReflectionEquivariantTransition,
    fit_features: Sequence[Sequence[float]],
    fit_residuals: Sequence[Sequence[float]],
    calibration_features: Sequence[Sequence[float]],
    calibration_residuals: Sequence[Sequence[float]],
    *,
    center_candidates: Sequence[int],
    alpha_candidates: Sequence[float],
    folds: int,
    quantile: float,
    target_coverage: float,
    maximum_radii: Sequence[float],
) -> tuple[BoundedConditionalUncertainty, dict[str, Any]]:
    raw = np.asarray(fit_features, dtype=float)
    targets = _heads(fit_residuals)
    if raw.ndim != 2 or raw.shape != (len(targets), len(FEATURE_NAMES)) or folds < 2 or len(raw) % folds:
        raise ContractValidationError("bounded conditional fit role differs")
    mean = raw.mean(axis=0)
    scale = raw.std(axis=0)
    scale[scale < 1e-12] = 1.0
    x = _standardize(raw, mean, scale)
    candidates: list[dict[str, Any]] = []
    indices = np.arange(len(x))
    for center_count in center_candidates:
        for alpha in alpha_candidates:
            losses = []
            coverages = []
            widths = []
            for fold in range(folds):
                validation = indices % folds == fold
                training = ~validation
                centers = _farthest_centers(x[training], int(center_count))
                nearest = _support_distance(x[training], centers)
                bandwidth = max(float(np.quantile(nearest, 0.75, method="higher")), 1e-3)
                coefficients, intercepts = _fit_candidate(x[training], targets[training], centers, bandwidth, quantile, float(alpha))
                prediction = _predict(x[validation], centers, bandwidth, coefficients, intercepts)
                losses.append(np.mean([_pinball(targets[validation, h], prediction[:, h], quantile) for h in range(3)]))
                coverages.append(float(np.mean(targets[validation] <= prediction + 1e-15)))
                widths.append(float(np.mean(prediction)))
            candidates.append({"centers": int(center_count), "alpha": float(alpha), "pinball_loss": float(np.mean(losses)), "head_coverage": float(np.mean(coverages)), "mean_radius": float(np.mean(widths))})
    selected = min(candidates, key=lambda row: (row["pinball_loss"], row["mean_radius"], row["centers"], row["alpha"]))
    centers = _farthest_centers(x, selected["centers"])
    bandwidth = max(float(np.quantile(_support_distance(x, centers), 0.75, method="higher")), 1e-3)
    coefficients, intercepts = _fit_candidate(x, targets, centers, bandwidth, quantile, selected["alpha"])
    calibration_x = _standardize(calibration_features, mean, scale)
    calibration_targets = _heads(calibration_residuals)
    base = _predict(calibration_x, centers, bandwidth, coefficients, intercepts)
    corrections = tuple(max(0.0, _finite_signed_quantile(calibration_targets[:, h] - base[:, h], target_coverage)) for h in range(3))
    model = BoundedConditionalUncertainty(point_model, mean, scale, centers, bandwidth, coefficients, intercepts, corrections, tuple(float(v) for v in maximum_radii), float(quantile), selected["alpha"], len(x), len(calibration_x))
    return model, {"candidates": candidates, "selected": selected}


def radii_for_features(model: BoundedConditionalUncertainty, features: Sequence[Sequence[float]]) -> tuple[np.ndarray, np.ndarray]:
    x = _standardize(features, model.mean, model.scale)
    heads = _predict(x, model.centers, model.bandwidth, model.coefficients, model.intercepts) + np.asarray(model.corrections)
    radii = np.column_stack((heads[:, 0], heads[:, 0], heads[:, 1], heads[:, 1], heads[:, 2]))
    radii = np.minimum(radii, np.asarray(model.maximum_radii))
    return radii, _support_distance(x, model.centers)


def bound_features(model: BoundedConditionalUncertainty, features: Sequence[Sequence[float]], points: Sequence[Sequence[float]]):
    point = np.asarray(points, dtype=float)
    radii, support_distance = radii_for_features(model, features)
    if point.shape != (len(radii), 5) or len(point) == 0 or not np.isfinite(point).all() or np.any(point[:, 4] < 0):
        raise ContractValidationError("bounded conditional point outputs differ")
    low = point - radii
    high = point + radii
    low[:, 4] = np.maximum(0.0, low[:, 4])
    if not np.isfinite(np.column_stack((low, high))).all() or np.any(low > point) or np.any(point > high):
        raise ContractValidationError("bounded conditional interval bounds differ")
    return point, low, high, radii, support_distance


def from_dict(value: Mapping[str, Any]) -> BoundedConditionalUncertainty:
    fields = {"schema_version", "point_model", "feature_names", "mean", "scale", "centers", "bandwidth", "coefficients", "intercepts", "corrections", "maximum_radii", "quantile", "alpha", "fit_cases", "calibration_cases", "fit_role", "calibration_role"}
    if not isinstance(value, Mapping) or set(value) != fields or value.get("schema_version") != "worldmodel-bounded-conditional-uncertainty/1.0" or tuple(value.get("feature_names", ())) != FEATURE_NAMES or value.get("fit_role") != "source_quantile_fit_cross_validation" or value.get("calibration_role") != "disjoint_source_additive_conformal":
        raise ContractValidationError("bounded conditional schema differs")
    centers = np.asarray(value["centers"], dtype=float)
    return BoundedConditionalUncertainty(point_from_dict(value["point_model"]), np.asarray(value["mean"], dtype=float), np.asarray(value["scale"], dtype=float), centers, float(value["bandwidth"]), np.asarray(value["coefficients"], dtype=float), np.asarray(value["intercepts"], dtype=float), tuple(float(v) for v in value["corrections"]), tuple(float(v) for v in value["maximum_radii"]), float(value["quantile"]), float(value["alpha"]), int(value["fit_cases"]), int(value["calibration_cases"]))


__all__ = ["BoundedConditionalUncertainty", "bound_features", "fit_and_calibrate", "from_dict", "radii_for_features"]
