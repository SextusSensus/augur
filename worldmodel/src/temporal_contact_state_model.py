"""Observable one-transition memory for contact-conditioned physical prediction."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .interaction_regime_model import InteractionRouter, route, router_from_dict
from .physical_outcome_model import FEATURE_NAMES, validate_input

TEMPORAL_NAMES = (
    "history_initialized",
    "prior_action_velocity_x_m_s", "prior_action_velocity_y_m_s",
    "prior_object_displacement_x_m", "prior_object_displacement_y_m",
    "prior_object_velocity_change_x_m_s", "prior_object_velocity_change_y_m_s",
    "prior_force_contact", "prior_normal_impulse_n_s",
)
ALL_FEATURE_NAMES = FEATURE_NAMES + TEMPORAL_NAMES
BASE_FIELDS = {"robot_position_m", "object_position_m", "object_velocity_m_s", "action_velocity_m_s", "duration_s"}
TEMPORAL_FIELDS = {"history_initialized", "prior_action_velocity_m_s", "prior_object_displacement_m", "prior_object_velocity_change_m_s", "prior_force_contact", "prior_normal_impulse_n_s"}


def base_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    return {name: payload[name] for name in BASE_FIELDS}


def validate_temporal_input(payload: Mapping[str, Any], maximum_speed: float = 1.5) -> np.ndarray:
    if not isinstance(payload, Mapping) or set(payload) != BASE_FIELDS | TEMPORAL_FIELDS:
        raise ContractValidationError("temporal transition fields differ")
    base = validate_input(base_payload(payload), maximum_speed)
    initialized = payload["history_initialized"]
    contact = payload["prior_force_contact"]
    if type(initialized) is not bool or type(contact) is not bool:
        raise ContractValidationError("temporal flags must be boolean")
    try:
        action = np.asarray(payload["prior_action_velocity_m_s"], dtype=float)
        displacement = np.asarray(payload["prior_object_displacement_m"], dtype=float)
        velocity_change = np.asarray(payload["prior_object_velocity_change_m_s"], dtype=float)
        impulse = float(payload["prior_normal_impulse_n_s"])
    except (TypeError, ValueError, OverflowError) as exc:
        raise ContractValidationError("temporal quantities are invalid") from exc
    if action.shape != (2,) or displacement.shape != (2,) or velocity_change.shape != (2,) or not np.isfinite(np.r_[action, displacement, velocity_change, impulse]).all() or np.linalg.norm(action) > maximum_speed + 1e-12 or impulse < 0:
        raise ContractValidationError("temporal quantities are invalid")
    if not initialized and (np.any(action != 0) or np.any(displacement != 0) or np.any(velocity_change != 0) or contact or impulse != 0):
        raise ContractValidationError("uninitialized temporal state must be zero")
    return np.r_[base, float(initialized), action, displacement, velocity_change, float(contact), impulse]


def expand(raw: np.ndarray, degree: int) -> np.ndarray:
    values = np.asarray(raw, dtype=float)
    if values.ndim != 2 or values.shape[1] != len(ALL_FEATURE_NAMES) or not np.isfinite(values).all() or degree not in {1, 2}:
        raise ContractValidationError("temporal feature expansion is invalid")
    if degree == 1:
        return values
    return np.column_stack([values] + [values[:, i] * values[:, j] for i in range(values.shape[1]) for j in range(i, values.shape[1])])


def expanded_size(degree: int) -> int:
    n = len(ALL_FEATURE_NAMES)
    if degree not in {1, 2}:
        raise ContractValidationError("temporal polynomial degree is invalid")
    return n if degree == 1 else n + n * (n + 1) // 2


@dataclass(frozen=True, slots=True)
class TemporalHead:
    name: str
    degree: int
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray
    threshold: float | None = None

    def __post_init__(self) -> None:
        outputs = 2 if self.name in {"position", "velocity"} else 1
        size = expanded_size(self.degree)
        if self.name not in {"position", "velocity", "impulse", "contact"} or not math.isfinite(self.ridge) or self.ridge <= 0 or self.mean.shape != (size,) or self.scale.shape != (size,) or self.weights.shape != (size + 1, outputs) or np.any(self.scale <= 0) or not all(np.isfinite(x).all() for x in (self.mean, self.scale, self.weights)):
            raise ContractValidationError("temporal head is invalid")
        if (self.name == "contact") != (self.threshold is not None) or self.threshold is not None and (not math.isfinite(self.threshold) or not 0 < self.threshold < 1):
            raise ContractValidationError("temporal contact threshold is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-temporal-head/1.0", "name": self.name, "feature_names": list(ALL_FEATURE_NAMES), "degree": self.degree, "ridge": self.ridge, "threshold": self.threshold, "mean": self.mean.tolist(), "scale": self.scale.tolist(), "weights": self.weights.tolist()}


def _design(inputs: Sequence[Mapping[str, Any]], degree: int, row_weights: Sequence[float], maximum_speed: float):
    raw = np.stack([validate_temporal_input(x, maximum_speed) for x in inputs]); weights = np.asarray(row_weights, dtype=float)
    if weights.shape != (len(raw),) or not np.isfinite(weights).all() or np.any(weights <= 0):
        raise ContractValidationError("temporal row weights are invalid")
    weights /= weights.mean(); features = expand(raw, degree); mean = np.average(features, axis=0, weights=weights); scale = np.sqrt(np.average((features - mean) ** 2, axis=0, weights=weights)); scale[scale < 1e-12] = 1.0
    return raw, np.column_stack((np.ones(len(raw)), (features - mean) / scale)), weights, mean, scale


def fit_head(name: str, inputs: Sequence[Mapping[str, Any]], targets, row_weights: Sequence[float], *, degree: int, ridge: float, maximum_speed: float, threshold: float | None = None) -> TemporalHead:
    raw, design, weights, mean, scale = _design(inputs, degree, row_weights, maximum_speed); target = np.asarray(targets, dtype=float)
    if target.ndim == 1: target = target[:, None]
    if target.shape[0] != len(raw) or not np.isfinite(target).all(): raise ContractValidationError("temporal targets are invalid")
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0
    if name == "contact":
        if target.shape[1] != 1 or not np.any(target == 0) or not np.any(target == 1): raise ContractValidationError("temporal contact labels are invalid")
        coef = np.zeros(design.shape[1]); y = target[:, 0]
        for _ in range(100):
            p = 1 / (1 + np.exp(-np.clip(design @ coef, -60, 60))); curvature = np.maximum(p * (1 - p), 1e-8); step = np.linalg.solve(design.T @ ((weights * curvature)[:, None] * design) + penalty, design.T @ (weights * (p - y)) + penalty @ coef); coef -= step
            if np.linalg.norm(step) < 1e-10: break
        solution = coef[:, None]
    else:
        solution = np.linalg.solve(design.T @ (weights[:, None] * design) + penalty, design.T @ (weights[:, None] * target))
    return TemporalHead(name, degree, ridge, mean, scale, solution, threshold)


def _predict_head(head: TemporalHead, raw: np.ndarray) -> np.ndarray:
    return np.column_stack((np.ones(len(raw)), (expand(raw, head.degree) - head.mean) / head.scale)) @ head.weights


@dataclass(frozen=True, slots=True)
class TemporalContactStateModel:
    router: InteractionRouter
    impulse_scale_n_s: float
    maximum_action_speed_m_s: float
    heads: Mapping[str, Mapping[str, TemporalHead]]

    def __post_init__(self) -> None:
        if set(self.heads) != {"lateral_clear", "overlap", "separating", "closing", "separated_nonclosing"} or any(set(x) != {"position", "velocity", "impulse", "contact"} for x in self.heads.values()) or self.impulse_scale_n_s <= 0 or self.maximum_action_speed_m_s <= 0:
            raise ContractValidationError("temporal model routing map is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-temporal-contact-state-model/1.0", "feature_names": list(ALL_FEATURE_NAMES), "router": self.router.to_dict(), "impulse_scale_n_s": self.impulse_scale_n_s, "maximum_action_speed_m_s": self.maximum_action_speed_m_s, "heads": {r: {n: h.to_dict() for n, h in sorted(v.items())} for r, v in sorted(self.heads.items())}}


def predict(model: TemporalContactStateModel, inputs: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    outputs=[]; routes=[]
    for payload in inputs:
        raw = validate_temporal_input(payload, model.maximum_action_speed_m_s)[None, :]; regime = route(model.router, base_payload(payload)); heads=model.heads[regime]
        position = raw[0, 2:4] + _predict_head(heads["position"], raw)[0]; velocity=_predict_head(heads["velocity"], raw)[0]; logj=float(_predict_head(heads["impulse"], raw)[0,0]); impulse=max(0.0, model.impulse_scale_n_s * math.expm1(max(-50, min(20, logj)))); probability=float(1/(1+math.exp(-max(-60,min(60,float(_predict_head(heads["contact"], raw)[0,0]))))))
        outputs.append({"next_object_position_m": position.tolist(), "next_object_velocity_m_s": velocity.tolist(), "contact_probability": probability, "force_contact": probability >= float(heads["contact"].threshold), "normal_impulse_n_s": impulse}); routes.append(regime)
    return outputs, routes


def head_from_dict(x: Mapping[str, Any]) -> TemporalHead:
    if not isinstance(x, Mapping) or set(x) != {"schema_version","name","feature_names","degree","ridge","threshold","mean","scale","weights"} or x.get("schema_version") != "worldmodel-temporal-head/1.0" or tuple(x.get("feature_names",())) != ALL_FEATURE_NAMES: raise ContractValidationError("temporal head fields differ")
    return TemporalHead(str(x["name"]), int(x["degree"]), float(x["ridge"]), np.asarray(x["mean"],float), np.asarray(x["scale"],float), np.asarray(x["weights"],float), None if x["threshold"] is None else float(x["threshold"]))


def from_dict(x: Mapping[str, Any]) -> TemporalContactStateModel:
    if not isinstance(x, Mapping) or set(x) != {"schema_version","feature_names","router","impulse_scale_n_s","maximum_action_speed_m_s","heads"} or x.get("schema_version") != "worldmodel-temporal-contact-state-model/1.0" or tuple(x.get("feature_names",())) != ALL_FEATURE_NAMES or not isinstance(x.get("heads"),Mapping): raise ContractValidationError("temporal checkpoint fields differ")
    return TemporalContactStateModel(router_from_dict(x["router"]), float(x["impulse_scale_n_s"]), float(x["maximum_action_speed_m_s"]), {r:{n:head_from_dict(h) for n,h in v.items()} for r,v in x["heads"].items()})


__all__ = ["ALL_FEATURE_NAMES", "TemporalContactStateModel", "TemporalHead", "base_payload", "fit_head", "from_dict", "predict", "validate_temporal_input"]
