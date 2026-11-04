"""Scalar calibration of only the learned inertial-transition correction."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence
import numpy as np

from .contracts import ContractValidationError
from .inertial_phase_transition import (
    InertialPhaseTransition,
    from_dict as transition_from_dict,
    inertial_baseline,
    predict as transition_predict,
)


@dataclass(frozen=True, slots=True)
class CalibratedInertialTransition:
    gain: float
    model: InertialPhaseTransition

    def __post_init__(self) -> None:
        if not math.isfinite(self.gain) or self.gain <= 0 or not isinstance(self.model, InertialPhaseTransition):
            raise ContractValidationError("calibrated inertial transition differs")

    @property
    def duration_s(self) -> float:
        return self.model.duration_s

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-calibrated-inertial-transition/1.0", "gain": self.gain, "model": self.model.to_dict()}


def predict(model: CalibratedInertialTransition, payloads: Sequence[Mapping[str, Any]]) -> np.ndarray:
    if not payloads:
        raise ContractValidationError("calibrated inertial inference is empty")
    baseline = inertial_baseline(payloads, model.model.duration_s)
    learned = transition_predict(model.model, payloads)
    values = baseline + model.gain * (learned - baseline)
    values[:, 4] = np.maximum(0.0, values[:, 4])
    if not np.isfinite(values).all():
        raise ContractValidationError("calibrated inertial prediction is invalid")
    return values


def from_dict(value: Mapping[str, Any]) -> CalibratedInertialTransition:
    if not isinstance(value, Mapping) or set(value) != {"schema_version", "gain", "model"} or value.get("schema_version") != "worldmodel-calibrated-inertial-transition/1.0":
        raise ContractValidationError("calibrated inertial schema differs")
    return CalibratedInertialTransition(float(value["gain"]), transition_from_dict(value["model"]))


__all__ = ["CalibratedInertialTransition", "from_dict", "predict"]
