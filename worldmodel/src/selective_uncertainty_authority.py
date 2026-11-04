"""Reflection-invariant source-support authority for bounded uncertainty."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence

import numpy as np

from .bounded_conditional_uncertainty import (
    BoundedConditionalUncertainty,
    bound_features,
    from_dict as uncertainty_from_dict,
)
from .contracts import ContractValidationError


def finite_sample_threshold(values: Sequence[float], quantile: float) -> float:
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or len(array) == 0 or not np.isfinite(array).all() or np.any(array < 0) or not 0 < quantile < 1:
        raise ContractValidationError("selective support calibration differs")
    rank = min(len(array), max(1, math.ceil((len(array) + 1) * quantile)))
    return float(np.sort(array)[rank - 1])


@dataclass(frozen=True, slots=True)
class SelectiveUncertaintyAuthority:
    uncertainty_model: BoundedConditionalUncertainty
    support_threshold: float
    support_quantile: float
    calibration_cases: int

    def __post_init__(self) -> None:
        if not isinstance(self.uncertainty_model, BoundedConditionalUncertainty) or not math.isfinite(self.support_threshold) or self.support_threshold < 0 or not 0 < self.support_quantile < 1 or self.calibration_cases <= 0:
            raise ContractValidationError("selective uncertainty authority differs")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-selective-uncertainty-authority/1.0",
            "uncertainty_model": self.uncertainty_model.to_dict(),
            "support_metric": "standardized_nearest_radial_center_distance",
            "support_threshold": self.support_threshold,
            "support_quantile": self.support_quantile,
            "calibration_cases": self.calibration_cases,
            "calibration_role": "disjoint_source_support_authority",
            "outside_support_behavior": "abstain",
        }


def calibrate(model: BoundedConditionalUncertainty, calibration_features: Sequence[Sequence[float]], quantile: float) -> SelectiveUncertaintyAuthority:
    dummy = np.zeros((len(calibration_features), 5), dtype=float)
    _, _, _, _, distance = bound_features(model, calibration_features, dummy)
    return SelectiveUncertaintyAuthority(model, finite_sample_threshold(distance, quantile), float(quantile), len(distance))


def decide(authority: SelectiveUncertaintyAuthority, features: Sequence[Sequence[float]], points: Sequence[Sequence[float]]):
    point, low, high, radii, distance = bound_features(authority.uncertainty_model, features, points)
    authorized = distance <= authority.support_threshold + 1e-15
    return authorized, point, low, high, radii, distance


def from_dict(value: Mapping[str, Any]) -> SelectiveUncertaintyAuthority:
    fields = {"schema_version", "uncertainty_model", "support_metric", "support_threshold", "support_quantile", "calibration_cases", "calibration_role", "outside_support_behavior"}
    if not isinstance(value, Mapping) or set(value) != fields or value.get("schema_version") != "worldmodel-selective-uncertainty-authority/1.0" or value.get("support_metric") != "standardized_nearest_radial_center_distance" or value.get("calibration_role") != "disjoint_source_support_authority" or value.get("outside_support_behavior") != "abstain":
        raise ContractValidationError("selective uncertainty schema differs")
    return SelectiveUncertaintyAuthority(uncertainty_from_dict(value["uncertainty_model"]), float(value["support_threshold"]), float(value["support_quantile"]), int(value["calibration_cases"]))


__all__ = ["SelectiveUncertaintyAuthority", "calibrate", "decide", "finite_sample_threshold", "from_dict"]
