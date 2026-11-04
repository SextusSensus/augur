"""Independently selected weighted heads for complete physical transitions."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .physical_outcome_model import FEATURE_NAMES, expand, expanded_size, sigmoid, validate_input
from .sequential_transition_model import OUTPUT_NAMES


@dataclass(frozen=True, slots=True)
class RegressionHead:
    name: str
    degree: int
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray

    def __post_init__(self) -> None:
        size = expanded_size(self.degree)
        if self.name not in {"position", "velocity", "impulse"} or not math.isfinite(self.ridge) or self.ridge <= 0 or self.mean.shape != (size,) or self.scale.shape != (size,) or self.weights.ndim != 2 or self.weights.shape[0] != size + 1 or self.weights.shape[1] != (2 if self.name in {"position", "velocity"} else 1) or not all(np.isfinite(value).all() for value in (self.mean, self.scale, self.weights)) or np.any(self.scale <= 0):
            raise ContractValidationError("factorized regression head is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-factorized-regression-head/1.0", "name": self.name, "feature_names": list(FEATURE_NAMES), "degree": self.degree, "ridge": self.ridge, "mean": self.mean.tolist(), "scale": self.scale.tolist(), "weights": self.weights.tolist()}


@dataclass(frozen=True, slots=True)
class ContactHead:
    degree: int
    ridge: float
    threshold: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray

    def __post_init__(self) -> None:
        size = expanded_size(self.degree)
        if not math.isfinite(self.ridge) or self.ridge <= 0 or not math.isfinite(self.threshold) or not 0 < self.threshold < 1 or self.mean.shape != (size,) or self.scale.shape != (size,) or self.weights.shape != (size + 1,) or not all(np.isfinite(value).all() for value in (self.mean, self.scale, self.weights)) or np.any(self.scale <= 0):
            raise ContractValidationError("factorized contact head is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-factorized-contact-head/1.0", "feature_names": list(FEATURE_NAMES), "degree": self.degree, "ridge": self.ridge, "threshold": self.threshold, "mean": self.mean.tolist(), "scale": self.scale.tolist(), "weights": self.weights.tolist()}


@dataclass(frozen=True, slots=True)
class FactorizedTransitionModel:
    impulse_scale_n_s: float
    maximum_action_speed_m_s: float
    position: RegressionHead
    velocity: RegressionHead
    impulse: RegressionHead
    contact: ContactHead

    def __post_init__(self) -> None:
        if not math.isfinite(self.impulse_scale_n_s) or self.impulse_scale_n_s <= 0 or not math.isfinite(self.maximum_action_speed_m_s) or self.maximum_action_speed_m_s <= 0 or self.position.name != "position" or self.velocity.name != "velocity" or self.impulse.name != "impulse":
            raise ContractValidationError("factorized transition model is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-factorized-transition-model/1.0", "feature_names": list(FEATURE_NAMES), "output_names": list(OUTPUT_NAMES), "impulse_scale_n_s": self.impulse_scale_n_s, "maximum_action_speed_m_s": self.maximum_action_speed_m_s, "heads": {"position": self.position.to_dict(), "velocity": self.velocity.to_dict(), "impulse": self.impulse.to_dict(), "contact": self.contact.to_dict()}}


def _weighted_design(inputs: Sequence[Mapping[str, Any]], degree: int, row_weights: Sequence[float], maximum_speed: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    raw = np.stack([validate_input(payload, maximum_speed) for payload in inputs]); weights = np.asarray(row_weights, dtype=float)
    if weights.shape != (len(raw),) or not np.isfinite(weights).all() or np.any(weights <= 0):
        raise ContractValidationError("factorized row weights are invalid")
    weights = weights / weights.mean(); features = expand(raw, degree); mean = np.average(features, axis=0, weights=weights); scale = np.sqrt(np.average((features - mean) ** 2, axis=0, weights=weights)); scale[scale < 1e-12] = 1.0; design = np.column_stack((np.ones(len(features)), (features - mean) / scale)); return raw, design, weights, np.stack((mean, scale))


def fit_regression(name: str, inputs: Sequence[Mapping[str, Any]], targets: Sequence[Sequence[float]] | Sequence[float], row_weights: Sequence[float], *, degree: int, ridge: float, maximum_action_speed_m_s: float) -> RegressionHead:
    raw, design, weights, stats = _weighted_design(inputs, degree, row_weights, maximum_action_speed_m_s); target = np.asarray(targets, dtype=float)
    if target.ndim == 1:
        target = target[:, None]
    if target.shape[0] != len(raw) or not np.isfinite(target).all() or not math.isfinite(ridge) or ridge <= 0:
        raise ContractValidationError("factorized regression targets are invalid")
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0; solution = np.linalg.solve(design.T @ (weights[:, None] * design) + penalty, design.T @ (weights[:, None] * target)); return RegressionHead(name, int(degree), float(ridge), stats[0], stats[1], solution)


def fit_contact(inputs: Sequence[Mapping[str, Any]], labels: Sequence[bool], row_weights: Sequence[float], *, degree: int, ridge: float, threshold: float, maximum_action_speed_m_s: float) -> ContactHead:
    raw, design, weights, stats = _weighted_design(inputs, degree, row_weights, maximum_action_speed_m_s); target = np.asarray(labels, dtype=float)
    if target.shape != (len(raw),) or np.any((target != 0) & (target != 1)) or not target.any() or target.all():
        raise ContractValidationError("factorized contact targets are invalid")
    coefficients = np.zeros(design.shape[1]); penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    for _ in range(100):
        probability = sigmoid(design @ coefficients); curvature = np.maximum(probability * (1 - probability), 1e-8); step = np.linalg.solve(design.T @ ((weights * curvature)[:, None] * design) + penalty, design.T @ (weights * (probability - target)) + penalty @ coefficients); coefficients -= step
        if np.linalg.norm(step) < 1e-10:
            break
    return ContactHead(int(degree), float(ridge), float(threshold), stats[0], stats[1], coefficients)


def _head_design(head, raw: np.ndarray) -> np.ndarray:
    features = expand(raw, head.degree); return np.column_stack((np.ones(len(features)), (features - head.mean) / head.scale))


def predict_regression(head: RegressionHead, inputs: Sequence[Mapping[str, Any]], maximum_action_speed_m_s: float) -> np.ndarray:
    raw = np.stack([validate_input(payload, maximum_action_speed_m_s) for payload in inputs]); result = _head_design(head, raw) @ head.weights
    if not np.isfinite(result).all():
        raise ContractValidationError("factorized regression prediction is invalid")
    return result


def predict_contact(head: ContactHead, inputs: Sequence[Mapping[str, Any]], maximum_action_speed_m_s: float) -> tuple[np.ndarray, np.ndarray]:
    raw = np.stack([validate_input(payload, maximum_action_speed_m_s) for payload in inputs]); probability = sigmoid(_head_design(head, raw) @ head.weights)
    if not np.isfinite(probability).all():
        raise ContractValidationError("factorized contact prediction is invalid")
    return probability, probability >= head.threshold


def predict(model: FactorizedTransitionModel, inputs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    raw = np.stack([validate_input(payload, model.maximum_action_speed_m_s) for payload in inputs]); position = raw[:, 2:4] + _head_design(model.position, raw) @ model.position.weights; velocity = _head_design(model.velocity, raw) @ model.velocity.weights; log_impulse = (_head_design(model.impulse, raw) @ model.impulse.weights)[:, 0]; impulse = np.maximum(0.0, model.impulse_scale_n_s * np.expm1(np.clip(log_impulse, -50, 20))); probability = sigmoid(_head_design(model.contact, raw) @ model.contact.weights)
    if not all(np.isfinite(value).all() for value in (position, velocity, impulse, probability)):
        raise ContractValidationError("factorized transition prediction is invalid")
    return [{"next_object_position_m": p.tolist(), "next_object_velocity_m_s": v.tolist(), "contact_probability": float(c), "force_contact": bool(c >= model.contact.threshold), "normal_impulse_n_s": float(j)} for p, v, c, j in zip(position, velocity, probability, impulse)]


def regression_from_dict(payload: Mapping[str, Any]) -> RegressionHead:
    fields = {"schema_version", "name", "feature_names", "degree", "ridge", "mean", "scale", "weights"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-factorized-regression-head/1.0" or tuple(payload.get("feature_names", ())) != FEATURE_NAMES:
        raise ContractValidationError("factorized regression checkpoint fields differ")
    return RegressionHead(str(payload["name"]), int(payload["degree"]), float(payload["ridge"]), np.asarray(payload["mean"], dtype=float), np.asarray(payload["scale"], dtype=float), np.asarray(payload["weights"], dtype=float))


def contact_from_dict(payload: Mapping[str, Any]) -> ContactHead:
    fields = {"schema_version", "feature_names", "degree", "ridge", "threshold", "mean", "scale", "weights"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-factorized-contact-head/1.0" or tuple(payload.get("feature_names", ())) != FEATURE_NAMES:
        raise ContractValidationError("factorized contact checkpoint fields differ")
    return ContactHead(int(payload["degree"]), float(payload["ridge"]), float(payload["threshold"]), np.asarray(payload["mean"], dtype=float), np.asarray(payload["scale"], dtype=float), np.asarray(payload["weights"], dtype=float))


def from_dict(payload: Mapping[str, Any]) -> FactorizedTransitionModel:
    if not isinstance(payload, Mapping) or set(payload) != {"schema_version", "feature_names", "output_names", "impulse_scale_n_s", "maximum_action_speed_m_s", "heads"} or payload.get("schema_version") != "worldmodel-factorized-transition-model/1.0" or tuple(payload.get("feature_names", ())) != FEATURE_NAMES or tuple(payload.get("output_names", ())) != OUTPUT_NAMES or not isinstance(payload.get("heads"), Mapping) or set(payload["heads"]) != {"position", "velocity", "impulse", "contact"}:
        raise ContractValidationError("factorized transition checkpoint fields differ")
    return FactorizedTransitionModel(float(payload["impulse_scale_n_s"]), float(payload["maximum_action_speed_m_s"]), regression_from_dict(payload["heads"]["position"]), regression_from_dict(payload["heads"]["velocity"]), regression_from_dict(payload["heads"]["impulse"]), contact_from_dict(payload["heads"]["contact"]))


__all__ = ["ContactHead", "FactorizedTransitionModel", "RegressionHead", "fit_contact", "fit_regression", "from_dict", "predict", "predict_contact", "predict_regression"]
