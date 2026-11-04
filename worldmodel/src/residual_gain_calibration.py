"""Strict scalar calibration of a goal-independent physical residual model."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence, Any

import numpy as np

from .contracts import ContractValidationError
from .nonlinear_contact_geometry import (
    NonlinearContactGeometry,
    from_dict as inner_from_dict,
    residual,
)
from .quantity_specific_terminal_outcome import predict as base_predict


@dataclass(frozen=True, slots=True)
class ResidualGainCalibration:
    """A physical model whose learned residual is scaled by one fixed gain."""

    gain: float
    model: NonlinearContactGeometry

    def __post_init__(self) -> None:
        if not math.isfinite(self.gain) or self.gain <= 0:
            raise ContractValidationError("residual gain differs")
        if not isinstance(self.model, NonlinearContactGeometry):
            raise ContractValidationError("residual gain inner model differs")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-residual-gain-calibration/1.0",
            "gain": self.gain,
            "model": self.model.to_dict(),
        }


def predict(
    model: ResidualGainCalibration, payloads: Sequence[Mapping[str, Any]]
) -> np.ndarray:
    if not payloads:
        raise ContractValidationError("residual gain inference is empty")
    values = base_predict(model.model.base_model, payloads)
    values += model.gain * residual(model.model, payloads)
    values[:, 4] = np.maximum(0.0, values[:, 4])
    if not np.isfinite(values).all():
        raise ContractValidationError("residual gain prediction is invalid")
    return values


def from_dict(value: Mapping[str, Any]) -> ResidualGainCalibration:
    fields = {"schema_version", "gain", "model"}
    if (
        not isinstance(value, Mapping)
        or set(value) != fields
        or value.get("schema_version")
        != "worldmodel-residual-gain-calibration/1.0"
    ):
        raise ContractValidationError("residual gain schema differs")
    return ResidualGainCalibration(float(value["gain"]), inner_from_dict(value["model"]))


__all__ = ["ResidualGainCalibration", "from_dict", "predict"]
