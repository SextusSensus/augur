"""Source-only support and required-output contract for recursive planning."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .physical_outcome_model import FEATURE_NAMES, validate_input

REQUIRED_RECURSIVE_OUTPUTS = ("object_position_x", "object_position_y", "object_velocity_x", "object_velocity_y", "force_contact", "normal_impulse")


@dataclass(frozen=True, slots=True)
class RecursiveSupportContract:
    authority_checkpoint_sha256: str
    expansion_fraction: float
    constant_tolerance: float
    source_minimum: np.ndarray
    source_maximum: np.ndarray

    def __post_init__(self) -> None:
        size = len(FEATURE_NAMES)
        if len(self.authority_checkpoint_sha256) != 64 or any(character not in "0123456789abcdef" for character in self.authority_checkpoint_sha256) or not math.isfinite(self.expansion_fraction) or self.expansion_fraction < 0 or not math.isfinite(self.constant_tolerance) or self.constant_tolerance <= 0 or self.source_minimum.shape != (size,) or self.source_maximum.shape != (size,) or not np.isfinite(self.source_minimum).all() or not np.isfinite(self.source_maximum).all() or np.any(self.source_maximum < self.source_minimum):
            raise ContractValidationError("recursive support contract is invalid")

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        span = self.source_maximum - self.source_minimum
        margin = np.where(span > 1e-12, self.expansion_fraction * span, self.constant_tolerance)
        return self.source_minimum - margin, self.source_maximum + margin

    def to_dict(self) -> dict[str, Any]:
        lower, upper = self.bounds()
        return {"schema_version": "worldmodel-recursive-support/1.0", "authority_checkpoint_sha256": self.authority_checkpoint_sha256, "feature_names": list(FEATURE_NAMES), "expansion_fraction": self.expansion_fraction, "constant_tolerance": self.constant_tolerance, "source_minimum": self.source_minimum.tolist(), "source_maximum": self.source_maximum.tolist(), "lower_bound": lower.tolist(), "upper_bound": upper.tolist(), "required_recursive_outputs": list(REQUIRED_RECURSIVE_OUTPUTS)}


def fit_support(inputs: Sequence[Mapping[str, Any]], *, authority_checkpoint_sha256: str, expansion_fraction: float, constant_tolerance: float) -> RecursiveSupportContract:
    if not inputs:
        raise ContractValidationError("recursive support source is empty")
    values = np.stack([validate_input(payload) for payload in inputs])
    return RecursiveSupportContract(authority_checkpoint_sha256, float(expansion_fraction), float(constant_tolerance), values.min(0), values.max(0))


def classify(contract: RecursiveSupportContract, payload: Mapping[str, Any]) -> dict[str, Any]:
    values = validate_input(payload); lower, upper = contract.bounds(); violations = [FEATURE_NAMES[index] for index in range(len(values)) if values[index] < lower[index] or values[index] > upper[index]]
    return {"supported": not violations, "reason": "supported" if not violations else "outside_source_support", "violating_features": violations}


def require_supported(contract: RecursiveSupportContract, payload: Mapping[str, Any]) -> np.ndarray:
    result = classify(contract, payload)
    if not result["supported"]:
        raise ContractValidationError("recursive input is outside source support")
    return validate_input(payload)


def from_dict(payload: Mapping[str, Any]) -> RecursiveSupportContract:
    fields = {"schema_version", "authority_checkpoint_sha256", "feature_names", "expansion_fraction", "constant_tolerance", "source_minimum", "source_maximum", "lower_bound", "upper_bound", "required_recursive_outputs"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-recursive-support/1.0" or tuple(payload.get("feature_names", ())) != FEATURE_NAMES or tuple(payload.get("required_recursive_outputs", ())) != REQUIRED_RECURSIVE_OUTPUTS:
        raise ContractValidationError("recursive support fields differ")
    contract = RecursiveSupportContract(str(payload["authority_checkpoint_sha256"]), float(payload["expansion_fraction"]), float(payload["constant_tolerance"]), np.asarray(payload["source_minimum"], dtype=float), np.asarray(payload["source_maximum"], dtype=float)); lower, upper = contract.bounds()
    if not np.array_equal(lower, np.asarray(payload["lower_bound"], dtype=float)) or not np.array_equal(upper, np.asarray(payload["upper_bound"], dtype=float)):
        raise ContractValidationError("recursive support derived bounds differ")
    return contract


__all__ = ["REQUIRED_RECURSIVE_OUTPUTS", "RecursiveSupportContract", "classify", "fit_support", "from_dict", "require_supported"]
