"""Complete action-conditioned physical transition model for recursive state."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .physical_outcome_model import FEATURE_NAMES, expand, expanded_size, sigmoid, validate_input

OUTPUT_NAMES = ("next_object_position_x", "next_object_position_y", "next_object_velocity_x", "next_object_velocity_y", "contact_probability", "force_contact", "normal_impulse")


@dataclass(frozen=True, slots=True)
class SequentialTransitionModel:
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
        if not math.isfinite(self.ridge) or self.ridge <= 0 or not math.isfinite(self.contact_threshold) or not 0 < self.contact_threshold < 1 or not math.isfinite(self.impulse_scale_n_s) or self.impulse_scale_n_s <= 0 or not math.isfinite(self.maximum_action_speed_m_s) or self.maximum_action_speed_m_s <= 0 or self.mean.shape != (size,) or self.scale.shape != (size,) or self.continuous_weights.shape != (size + 1, 5) or self.contact_weights.shape != (size + 1,) or not all(np.isfinite(value).all() for value in (self.mean, self.scale, self.continuous_weights, self.contact_weights)) or np.any(self.scale <= 0):
            raise ContractValidationError("sequential transition checkpoint is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-sequential-transition-model/1.0", "feature_names": list(FEATURE_NAMES), "output_names": list(OUTPUT_NAMES), "degree": self.degree, "ridge": self.ridge, "contact_threshold": self.contact_threshold, "impulse_scale_n_s": self.impulse_scale_n_s, "maximum_action_speed_m_s": self.maximum_action_speed_m_s, "mean": self.mean.tolist(), "scale": self.scale.tolist(), "continuous_weights": self.continuous_weights.tolist(), "contact_weights": self.contact_weights.tolist()}


def fit(inputs: Sequence[Mapping[str, Any]], next_positions_m: Sequence[Sequence[float]], next_velocities_m_s: Sequence[Sequence[float]], contacts: Sequence[bool], impulses_n_s: Sequence[float], *, degree: int, ridge: float, contact_threshold: float, impulse_scale_n_s: float, maximum_action_speed_m_s: float) -> SequentialTransitionModel:
    raw = np.stack([validate_input(payload, maximum_action_speed_m_s) for payload in inputs]); positions = np.asarray(next_positions_m, dtype=float); velocities = np.asarray(next_velocities_m_s, dtype=float); labels = np.asarray(contacts, dtype=float); impulses = np.asarray(impulses_n_s, dtype=float)
    if positions.shape != (len(raw), 2) or velocities.shape != (len(raw), 2) or labels.shape != (len(raw),) or impulses.shape != (len(raw),) or not all(np.isfinite(value).all() for value in (positions, velocities, labels, impulses)) or np.any((labels != 0) & (labels != 1)) or not labels.any() or labels.all() or np.any(impulses < 0) or not math.isfinite(ridge) or ridge <= 0:
        raise ContractValidationError("sequential transition training data is invalid")
    features = expand(raw, degree); mean = features.mean(0); scale = features.std(0); scale[scale < 1e-12] = 1.0; design = np.column_stack((np.ones(len(features)), (features - mean) / scale)); penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    targets = np.column_stack((positions - raw[:, 2:4], velocities, np.log1p(impulses / impulse_scale_n_s))); continuous_weights = np.linalg.solve(design.T @ design + penalty, design.T @ targets); contact_weights = np.zeros(design.shape[1])
    for _ in range(100):
        probability = sigmoid(design @ contact_weights); curvature = np.maximum(probability * (1 - probability), 1e-8); step = np.linalg.solve(design.T @ (curvature[:, None] * design) + penalty, design.T @ (probability - labels) + penalty @ contact_weights); contact_weights -= step
        if np.linalg.norm(step) < 1e-10:
            break
    return SequentialTransitionModel(int(degree), float(ridge), float(contact_threshold), float(impulse_scale_n_s), float(maximum_action_speed_m_s), mean, scale, continuous_weights, contact_weights)


def predict(model: SequentialTransitionModel, inputs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    raw = np.stack([validate_input(payload, model.maximum_action_speed_m_s) for payload in inputs]); features = expand(raw, model.degree); design = np.column_stack((np.ones(len(features)), (features - model.mean) / model.scale)); continuous = design @ model.continuous_weights; probability = sigmoid(design @ model.contact_weights); positions = raw[:, 2:4] + continuous[:, :2]; impulse = np.maximum(0.0, model.impulse_scale_n_s * np.expm1(np.clip(continuous[:, 4], -50, 20)))
    if not all(np.isfinite(value).all() for value in (positions, continuous[:, 2:4], probability, impulse)):
        raise ContractValidationError("sequential transition prediction is invalid")
    return [{"next_object_position_m": position.tolist(), "next_object_velocity_m_s": velocity.tolist(), "contact_probability": float(p), "force_contact": bool(p >= model.contact_threshold), "normal_impulse_n_s": float(j)} for position, velocity, p, j in zip(positions, continuous[:, 2:4], probability, impulse)]


def from_dict(payload: Mapping[str, Any]) -> SequentialTransitionModel:
    fields = {"schema_version", "feature_names", "output_names", "degree", "ridge", "contact_threshold", "impulse_scale_n_s", "maximum_action_speed_m_s", "mean", "scale", "continuous_weights", "contact_weights"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-sequential-transition-model/1.0" or tuple(payload.get("feature_names", ())) != FEATURE_NAMES or tuple(payload.get("output_names", ())) != OUTPUT_NAMES:
        raise ContractValidationError("sequential transition checkpoint fields differ")
    return SequentialTransitionModel(int(payload["degree"]), float(payload["ridge"]), float(payload["contact_threshold"]), float(payload["impulse_scale_n_s"]), float(payload["maximum_action_speed_m_s"]), np.asarray(payload["mean"], dtype=float), np.asarray(payload["scale"], dtype=float), np.asarray(payload["continuous_weights"], dtype=float), np.asarray(payload["contact_weights"], dtype=float))


__all__ = ["OUTPUT_NAMES", "SequentialTransitionModel", "fit", "from_dict", "predict"]
