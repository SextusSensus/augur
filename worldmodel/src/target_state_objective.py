"""Dimensioned terminal-displacement objectives for physical decisions."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError

EQUATION = "-abs(dx-target)/error_scale-overshoot_weight*max(dx-target,0)/overshoot_scale-contact_weight*C-impulse_weight*J/impulse_scale-action_weight*speed/action_speed_scale"
UNITS = {"dx": "m", "target": "m", "error_scale": "m", "overshoot_scale": "m", "contact": "binary", "impulse": "N*s", "action_speed": "m/s", "utility": "dimensionless"}


@dataclass(frozen=True, slots=True)
class TargetStateObjective:
    authority_evidence_sha256: str
    target_displacement_m: float
    error_scale_m: float
    overshoot_scale_m: float
    impulse_scale_n_s: float
    action_speed_scale_m_s: float
    overshoot_weight: float
    contact_weight: float
    impulse_weight: float
    action_weight: float

    def __post_init__(self) -> None:
        positive = (self.error_scale_m, self.overshoot_scale_m, self.impulse_scale_n_s, self.action_speed_scale_m_s)
        weights = (self.overshoot_weight, self.contact_weight, self.impulse_weight, self.action_weight)
        if (
            len(self.authority_evidence_sha256) != 64
            or any(character not in "0123456789abcdef" for character in self.authority_evidence_sha256)
            or not math.isfinite(self.target_displacement_m)
            or self.target_displacement_m < 0
            or any(not math.isfinite(value) or value <= 0 for value in positive)
            or any(not math.isfinite(value) or value < 0 for value in weights)
        ):
            raise ContractValidationError("target-state objective is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-target-state-objective/1.0",
            "authority_evidence_sha256": self.authority_evidence_sha256,
            "direction": "higher_is_better", "tie_break": "lexicographic_action_name",
            "equation": EQUATION, "units": dict(UNITS),
            "target_displacement_m": self.target_displacement_m,
            "error_scale_m": self.error_scale_m, "overshoot_scale_m": self.overshoot_scale_m,
            "impulse_scale_n_s": self.impulse_scale_n_s,
            "action_speed_scale_m_s": self.action_speed_scale_m_s,
            "overshoot_weight": self.overshoot_weight, "contact_weight": self.contact_weight,
            "impulse_weight": self.impulse_weight, "action_weight": self.action_weight,
        }


@dataclass(frozen=True, slots=True)
class TargetObjectiveSuite:
    authority_evidence_sha256: str
    goals: Mapping[str, TargetStateObjective]

    def __post_init__(self) -> None:
        if (
            len(self.authority_evidence_sha256) != 64 or not self.goals
            or any(not isinstance(name, str) or not name or objective.authority_evidence_sha256 != self.authority_evidence_sha256 for name, objective in self.goals.items())
        ):
            raise ContractValidationError("target objective suite is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-target-objective-suite/1.0", "authority_evidence_sha256": self.authority_evidence_sha256, "goals": {name: objective.to_dict() for name, objective in sorted(self.goals.items())}}


def utility(dx_m: float, contact: float, impulse_n_s: float, action_vector_m_s: Sequence[float], objective: TargetStateObjective) -> float:
    values = (float(dx_m), float(contact), float(impulse_n_s))
    action = np.asarray(action_vector_m_s, dtype=float)
    if not all(math.isfinite(value) for value in values) or values[1] not in (0.0, 1.0) or values[2] < 0 or action.shape != (2,) or not np.isfinite(action).all():
        raise ContractValidationError("target-state outcome is invalid")
    error = values[0] - objective.target_displacement_m
    return float(
        -abs(error) / objective.error_scale_m
        - objective.overshoot_weight * max(error, 0.0) / objective.overshoot_scale_m
        - objective.contact_weight * values[1]
        - objective.impulse_weight * values[2] / objective.impulse_scale_n_s
        - objective.action_weight * np.linalg.norm(action) / objective.action_speed_scale_m_s
    )


def from_dict(payload: Mapping[str, Any]) -> TargetStateObjective:
    fields = {"schema_version", "authority_evidence_sha256", "direction", "tie_break", "equation", "units", "target_displacement_m", "error_scale_m", "overshoot_scale_m", "impulse_scale_n_s", "action_speed_scale_m_s", "overshoot_weight", "contact_weight", "impulse_weight", "action_weight"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-target-state-objective/1.0" or payload.get("direction") != "higher_is_better" or payload.get("tie_break") != "lexicographic_action_name" or payload.get("equation") != EQUATION or payload.get("units") != UNITS:
        raise ContractValidationError("target-state objective fields differ")
    return TargetStateObjective(str(payload["authority_evidence_sha256"]), *(float(payload[name]) for name in ("target_displacement_m", "error_scale_m", "overshoot_scale_m", "impulse_scale_n_s", "action_speed_scale_m_s", "overshoot_weight", "contact_weight", "impulse_weight", "action_weight")))


def suite_from_dict(payload: Mapping[str, Any]) -> TargetObjectiveSuite:
    if not isinstance(payload, Mapping) or set(payload) != {"schema_version", "authority_evidence_sha256", "goals"} or payload.get("schema_version") != "worldmodel-target-objective-suite/1.0" or not isinstance(payload.get("goals"), Mapping):
        raise ContractValidationError("target objective suite fields differ")
    return TargetObjectiveSuite(str(payload["authority_evidence_sha256"]), {str(name): from_dict(objective) for name, objective in payload["goals"].items()})


__all__ = ["EQUATION", "UNITS", "TargetObjectiveSuite", "TargetStateObjective", "from_dict", "suite_from_dict", "utility"]
