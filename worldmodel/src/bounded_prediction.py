"""Fail-closed physical-envelope and source-support forecast dispatcher."""

from __future__ import annotations

import math
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Mapping

import numpy as np

from .context_mechanism_model import ContextMechanismModel, leverage_payload, predict_payload
from .contracts import ContractValidationError


STATUSES = {
    "model_dispatched", "abstained_support", "abstained_physics", "refused_invalid",
}


@dataclass(frozen=True, slots=True)
class PredictionEnvelope:
    workspace_min_m: float
    workspace_max_m: float
    maximum_displacement_m: float
    maximum_speed_m_s: float

    def __post_init__(self) -> None:
        values = (self.workspace_min_m, self.workspace_max_m, self.maximum_displacement_m, self.maximum_speed_m_s)
        if not all(math.isfinite(value) for value in values) or self.workspace_min_m >= self.workspace_max_m or min(self.maximum_displacement_m, self.maximum_speed_m_s) <= 0:
            raise ContractValidationError("prediction envelope is invalid")

    def to_dict(self) -> dict[str, float]:
        return {
            "workspace_min_m": self.workspace_min_m,
            "workspace_max_m": self.workspace_max_m,
            "maximum_displacement_m": self.maximum_displacement_m,
            "maximum_speed_m_s": self.maximum_speed_m_s,
        }


@dataclass(frozen=True, slots=True)
class DispatchDecision:
    status: str
    reasons: tuple[str, ...]
    leverage: float
    leverage_threshold: float
    output: np.ndarray
    raw_prediction: np.ndarray
    fallback: np.ndarray

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ContractValidationError("unknown bounded-prediction status")
        arrays = (self.output, self.raw_prediction, self.fallback)
        if any(value.shape != (4,) or not np.isfinite(value).all() for value in arrays):
            raise ContractValidationError("bounded-prediction decision arrays are invalid")
        if not math.isfinite(self.leverage) or self.leverage < 0 or not math.isfinite(self.leverage_threshold) or self.leverage_threshold <= 0:
            raise ContractValidationError("bounded-prediction decision leverage is invalid")
        if self.status == "model_dispatched" and not np.array_equal(self.output, self.raw_prediction):
            raise ContractValidationError("model-dispatched output must equal raw prediction")
        if self.status.startswith("abstained_") and not np.array_equal(self.output, self.fallback):
            raise ContractValidationError("abstained output must equal fallback")

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status, "reasons": list(self.reasons),
            "leverage": self.leverage, "leverage_threshold": self.leverage_threshold,
            "output": self.output.tolist(), "raw_prediction": self.raw_prediction.tolist(),
            "fallback": self.fallback.tolist(),
        }


def source_leverage_threshold(values: np.ndarray, *, quantile: float) -> float:
    values = np.asarray(values, dtype=np.float64)
    if values.ndim != 1 or len(values) == 0 or not np.isfinite(values).all() or np.any(values < 0):
        raise ContractValidationError("source leverage values are invalid")
    if not math.isfinite(quantile) or not 0 < quantile < 1:
        raise ContractValidationError("leverage quantile must be strictly between zero and one")
    threshold = float(np.quantile(values, quantile, method="higher"))
    if threshold <= 0:
        raise ContractValidationError("source leverage threshold must be positive")
    return threshold


def model_sha256(model: ContextMechanismModel) -> str:
    encoded = (json.dumps(model.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    return hashlib.sha256(encoded).hexdigest()


def require_model_identity(model: ContextMechanismModel, expected_sha256: str) -> None:
    if not isinstance(expected_sha256, str) or len(expected_sha256) != 64 or model_sha256(model) != expected_sha256:
        raise ContractValidationError("bounded dispatcher model identity differs")


def physics_reasons(raw: np.ndarray, initial_state: np.ndarray, envelope: PredictionEnvelope) -> tuple[str, ...]:
    raw = np.asarray(raw, dtype=np.float64); initial_state = np.asarray(initial_state, dtype=np.float64)
    if raw.shape != (4,) or initial_state.shape != (7,) or not np.isfinite(raw).all() or not np.isfinite(initial_state).all():
        raise ContractValidationError("physics-envelope inputs must be finite structured states")
    reasons = []
    if np.any(raw[:2] < envelope.workspace_min_m) or np.any(raw[:2] > envelope.workspace_max_m):
        reasons.append("workspace")
    if np.linalg.norm(raw[:2] - initial_state[2:4]) > envelope.maximum_displacement_m:
        reasons.append("displacement")
    if np.linalg.norm(raw[2:]) > envelope.maximum_speed_m_s:
        reasons.append("speed")
    return tuple(reasons)


def dispatch_one(
    model: ContextMechanismModel,
    payload: Mapping[str, Any],
    *,
    leverage_threshold: float,
    envelope: PredictionEnvelope,
) -> DispatchDecision:
    if not math.isfinite(leverage_threshold) or leverage_threshold <= 0:
        raise ContractValidationError("dispatch leverage threshold is invalid")
    prediction = predict_payload(model, payload)
    leverage = leverage_payload(model, payload)
    if len(prediction) != 1 or leverage.shape != (1,):
        raise ContractValidationError("dispatch accepts exactly one forecast at a time")
    initial = np.asarray(payload["initial_state"], dtype=np.float64)
    if initial.shape != (1, 7):
        raise ContractValidationError("dispatch initial state shape differs")
    raw = prediction[0]
    fallback = initial[0, 2:6].copy()
    reasons = physics_reasons(raw, initial[0], envelope)
    if reasons:
        status = "abstained_physics"
    elif leverage[0] > leverage_threshold:
        status = "abstained_support"; reasons = ("source_support",)
    else:
        status = "model_dispatched"; reasons = ()
    output = raw.copy() if status == "model_dispatched" else fallback.copy()
    return DispatchDecision(status, reasons, float(leverage[0]), float(leverage_threshold), output, raw.copy(), fallback)


def validate_decision_payload(payload: Mapping[str, Any]) -> None:
    required = {"status", "reasons", "leverage", "leverage_threshold", "output", "raw_prediction", "fallback"}
    if not isinstance(payload, Mapping) or set(payload) != required:
        raise ContractValidationError("dispatch decision fields differ")
    DispatchDecision(
        str(payload["status"]), tuple(str(value) for value in payload["reasons"]),
        float(payload["leverage"]), float(payload["leverage_threshold"]),
        np.asarray(payload["output"], dtype=np.float64),
        np.asarray(payload["raw_prediction"], dtype=np.float64),
        np.asarray(payload["fallback"], dtype=np.float64),
    )


__all__ = [
    "DispatchDecision", "PredictionEnvelope", "STATUSES", "dispatch_one",
    "model_sha256", "physics_reasons", "require_model_identity",
    "source_leverage_threshold", "validate_decision_payload",
]
