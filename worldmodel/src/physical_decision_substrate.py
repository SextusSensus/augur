"""Validated contracts for matched physical decision interventions."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

import numpy as np

from .contracts import ContractValidationError


@dataclass(frozen=True, slots=True)
class DecisionContext:
    context_id: str
    role: str
    friction: float
    surface_gap_m: float
    lateral_offset_m: float

    def __post_init__(self) -> None:
        values = (self.friction, self.surface_gap_m, self.lateral_offset_m)
        if (
            not self.context_id
            or self.role not in {"calibration", "interpolation_test"}
            or not all(math.isfinite(value) for value in values)
            or not 0.0 <= self.friction <= 5.0
            or not 0.0 <= self.surface_gap_m <= 0.20
            or abs(self.lateral_offset_m) > 0.20
        ):
            raise ContractValidationError("physical decision context is invalid")


@dataclass(frozen=True, slots=True)
class DecisionAction:
    name: str
    velocity_m_s: np.ndarray
    duration_s: float
    maximum_speed_m_s: float

    def __post_init__(self) -> None:
        if (
            not self.name
            or self.velocity_m_s.shape != (2,)
            or not np.isfinite(self.velocity_m_s).all()
            or not math.isfinite(self.duration_s)
            or self.duration_s <= 0.0
            or not math.isfinite(self.maximum_speed_m_s)
            or self.maximum_speed_m_s <= 0.0
            or np.linalg.norm(self.velocity_m_s) > self.maximum_speed_m_s + 1e-12
        ):
            raise ContractValidationError("physical decision action is invalid")


@dataclass(frozen=True, slots=True)
class DecisionOutcome:
    initial_object_position_m: np.ndarray
    final_object_position_m: np.ndarray
    force_contact: bool
    normal_impulse_n_s: float
    maximum_kinetic_energy_j: float

    def __post_init__(self) -> None:
        if (
            self.initial_object_position_m.shape != (2,)
            or self.final_object_position_m.shape != (2,)
            or not np.isfinite(self.initial_object_position_m).all()
            or not np.isfinite(self.final_object_position_m).all()
            or not isinstance(self.force_contact, (bool, np.bool_))
            or not math.isfinite(self.normal_impulse_n_s)
            or self.normal_impulse_n_s < 0.0
            or not math.isfinite(self.maximum_kinetic_energy_j)
            or self.maximum_kinetic_energy_j < 0.0
        ):
            raise ContractValidationError("physical decision outcome is invalid")

    @property
    def displacement_x_m(self) -> float:
        return float(self.final_object_position_m[0] - self.initial_object_position_m[0])

    def signature(self) -> tuple[bool, float, float]:
        return (
            bool(self.force_contact),
            round(self.displacement_x_m, 6),
            round(float(self.normal_impulse_n_s), 6),
        )


def context_from_dict(payload: Mapping[str, Any]) -> DecisionContext:
    fields = {"context_id", "role", "friction", "surface_gap_m", "lateral_offset_m"}
    if not isinstance(payload, Mapping) or set(payload) != fields:
        raise ContractValidationError("physical decision context fields differ")
    return DecisionContext(
        str(payload["context_id"]), str(payload["role"]), float(payload["friction"]),
        float(payload["surface_gap_m"]), float(payload["lateral_offset_m"]),
    )


def deployable_input(payload: Mapping[str, Any]) -> np.ndarray:
    fields = {"robot_position_m", "object_position_m", "object_velocity_m_s", "action_velocity_m_s", "duration_s"}
    if not isinstance(payload, Mapping) or set(payload) != fields:
        raise ContractValidationError("physical decision model input fields differ")
    vectors = [np.asarray(payload[key], dtype=float) for key in fields if key.endswith("_m") or key.endswith("_m_s")]
    duration = float(payload["duration_s"])
    if any(value.shape != (2,) or not np.isfinite(value).all() for value in vectors) or not math.isfinite(duration) or duration <= 0:
        raise ContractValidationError("physical decision model input is invalid")
    return np.concatenate((*vectors, np.asarray([duration], dtype=float)))


__all__ = ["DecisionAction", "DecisionContext", "DecisionOutcome", "context_from_dict", "deployable_input"]
