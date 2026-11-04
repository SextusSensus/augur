"""Compact learned one-step physical outcome model for Round 63 states."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError

FEATURE_NAMES = (
    "robot_x", "robot_y", "object_x", "object_y", "object_velocity_x",
    "object_velocity_y", "action_velocity_x", "action_velocity_y", "duration_s",
)


def validate_input(payload: Mapping[str, Any], maximum_action_speed_m_s: float = 1.5) -> np.ndarray:
    fields = {"robot_position_m", "object_position_m", "object_velocity_m_s", "action_velocity_m_s", "duration_s"}
    if not isinstance(payload, Mapping) or set(payload) != fields:
        raise ContractValidationError("physical outcome input fields differ")
    vectors = [np.asarray(payload[name], dtype=float) for name in ("robot_position_m", "object_position_m", "object_velocity_m_s", "action_velocity_m_s")]
    duration = float(payload["duration_s"])
    if (
        any(value.shape != (2,) or not np.isfinite(value).all() for value in vectors)
        or not math.isfinite(duration) or duration <= 0
        or np.linalg.norm(vectors[-1]) > maximum_action_speed_m_s + 1e-12
    ):
        raise ContractValidationError("physical outcome input is invalid")
    return np.concatenate((*vectors, np.asarray([duration], dtype=float)))


def expand(raw: np.ndarray, degree: int) -> np.ndarray:
    values = np.asarray(raw, dtype=float)
    single = values.ndim == 1
    if single:
        values = values[None, :]
    if values.ndim != 2 or values.shape[1] != len(FEATURE_NAMES) or not np.isfinite(values).all() or degree not in {1, 2}:
        raise ContractValidationError("physical outcome feature expansion is invalid")
    terms = [values]
    if degree == 2:
        terms.extend((values[:, left] * values[:, right])[:, None] for left in range(values.shape[1]) for right in range(left, values.shape[1]))
    result = np.concatenate(terms, axis=1)
    return result[0] if single else result


def expanded_size(degree: int) -> int:
    return len(FEATURE_NAMES) if degree == 1 else len(FEATURE_NAMES) + len(FEATURE_NAMES) * (len(FEATURE_NAMES) + 1) // 2


def sigmoid(value: np.ndarray) -> np.ndarray:
    clipped = np.clip(np.asarray(value, dtype=float), -700, 700)
    return 1.0 / (1.0 + np.exp(-clipped))


@dataclass(frozen=True, slots=True)
class PhysicalOutcomeModel:
    degree: int
    ridge: float
    contact_threshold: float
    impulse_scale_n_s: float
    maximum_action_speed_m_s: float
    mean: np.ndarray
    scale: np.ndarray
    continuous_weights: np.ndarray
    contact_weights: np.ndarray

    def __post_init__(self) -> None:
        size = expanded_size(self.degree)
        if (
            not math.isfinite(self.ridge) or self.ridge <= 0
            or not math.isfinite(self.contact_threshold) or not 0 < self.contact_threshold < 1
            or not math.isfinite(self.impulse_scale_n_s) or self.impulse_scale_n_s <= 0
            or not math.isfinite(self.maximum_action_speed_m_s) or self.maximum_action_speed_m_s <= 0
            or self.mean.shape != (size,) or self.scale.shape != (size,)
            or self.continuous_weights.shape != (size + 1, 2) or self.contact_weights.shape != (size + 1,)
            or not all(np.isfinite(value).all() for value in (self.mean, self.scale, self.continuous_weights, self.contact_weights))
            or np.any(self.scale <= 0)
        ):
            raise ContractValidationError("physical outcome checkpoint is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-physical-outcome-model/1.0",
            "feature_names": list(FEATURE_NAMES), "outputs": ["displacement_x_m", "contact_probability", "normal_impulse_n_s"],
            "degree": self.degree, "ridge": self.ridge, "contact_threshold": self.contact_threshold,
            "impulse_scale_n_s": self.impulse_scale_n_s, "maximum_action_speed_m_s": self.maximum_action_speed_m_s,
            "mean": self.mean.tolist(), "scale": self.scale.tolist(),
            "continuous_weights": self.continuous_weights.tolist(), "contact_weights": self.contact_weights.tolist(),
        }


def fit(inputs: Sequence[Mapping[str, Any]], displacement_x_m: Sequence[float], contact: Sequence[bool], impulse_n_s: Sequence[float], *, degree: int, ridge: float, contact_threshold: float, impulse_scale_n_s: float, maximum_action_speed_m_s: float) -> PhysicalOutcomeModel:
    raw = np.stack([validate_input(payload, maximum_action_speed_m_s) for payload in inputs])
    dx = np.asarray(displacement_x_m, dtype=float); labels = np.asarray(contact, dtype=float); impulse = np.asarray(impulse_n_s, dtype=float)
    if any(value.shape != (len(raw),) or not np.isfinite(value).all() for value in (dx, labels, impulse)) or np.any((labels != 0) & (labels != 1)) or not labels.any() or labels.all() or np.any(impulse < 0) or not math.isfinite(ridge) or ridge <= 0:
        raise ContractValidationError("physical outcome training targets are invalid")
    features = expand(raw, degree); mean = features.mean(0); scale = features.std(0); scale[scale < 1e-12] = 1.0
    design = np.column_stack((np.ones(len(features)), (features - mean) / scale))
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    continuous_target = np.column_stack((dx, np.log1p(impulse / impulse_scale_n_s)))
    continuous_weights = np.linalg.solve(design.T @ design + penalty, design.T @ continuous_target)
    contact_weights = np.zeros(design.shape[1])
    for _ in range(100):
        probability = sigmoid(design @ contact_weights); curvature = np.maximum(probability * (1 - probability), 1e-8)
        step = np.linalg.solve(design.T @ (curvature[:, None] * design) + penalty, design.T @ (probability - labels) + penalty @ contact_weights)
        contact_weights -= step
        if np.linalg.norm(step) < 1e-10:
            break
    return PhysicalOutcomeModel(int(degree), float(ridge), float(contact_threshold), float(impulse_scale_n_s), float(maximum_action_speed_m_s), mean, scale, continuous_weights, contact_weights)


def predict(model: PhysicalOutcomeModel, inputs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    raw = np.stack([validate_input(payload, model.maximum_action_speed_m_s) for payload in inputs])
    features = expand(raw, model.degree); design = np.column_stack((np.ones(len(features)), (features - model.mean) / model.scale))
    continuous = design @ model.continuous_weights
    probability = sigmoid(design @ model.contact_weights)
    impulse = np.maximum(0.0, model.impulse_scale_n_s * np.expm1(np.clip(continuous[:, 1], -50, 20)))
    if not np.isfinite(continuous[:, 0]).all() or not np.isfinite(probability).all() or not np.isfinite(impulse).all():
        raise ContractValidationError("physical outcome prediction is invalid")
    return [{"displacement_x_m": float(dx), "contact_probability": float(p), "force_contact": bool(p >= model.contact_threshold), "normal_impulse_n_s": float(j)} for dx, p, j in zip(continuous[:, 0], probability, impulse)]


def from_dict(payload: Mapping[str, Any]) -> PhysicalOutcomeModel:
    fields = {"schema_version", "feature_names", "outputs", "degree", "ridge", "contact_threshold", "impulse_scale_n_s", "maximum_action_speed_m_s", "mean", "scale", "continuous_weights", "contact_weights"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-physical-outcome-model/1.0" or tuple(payload.get("feature_names", ())) != FEATURE_NAMES or payload.get("outputs") != ["displacement_x_m", "contact_probability", "normal_impulse_n_s"]:
        raise ContractValidationError("physical outcome checkpoint fields differ")
    return PhysicalOutcomeModel(int(payload["degree"]), float(payload["ridge"]), float(payload["contact_threshold"]), float(payload["impulse_scale_n_s"]), float(payload["maximum_action_speed_m_s"]), np.asarray(payload["mean"], dtype=float), np.asarray(payload["scale"], dtype=float), np.asarray(payload["continuous_weights"], dtype=float), np.asarray(payload["contact_weights"], dtype=float))


__all__ = ["FEATURE_NAMES", "PhysicalOutcomeModel", "fit", "from_dict", "predict", "validate_input"]
