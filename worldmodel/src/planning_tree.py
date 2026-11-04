"""Contracts and cumulative utility for finite-horizon physical action trees."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .target_state_objective import TargetStateObjective


@dataclass(frozen=True, slots=True)
class PlanningTransition:
    action: str
    action_vector_m_s: np.ndarray
    object_displacement_x_m: float
    force_contact: bool
    normal_impulse_n_s: float

    def __post_init__(self) -> None:
        if (
            not self.action or self.action_vector_m_s.shape != (2,) or not np.isfinite(self.action_vector_m_s).all()
            or not math.isfinite(self.object_displacement_x_m)
            or not isinstance(self.force_contact, (bool, np.bool_))
            or not math.isfinite(self.normal_impulse_n_s) or self.normal_impulse_n_s < 0
        ):
            raise ContractValidationError("planning transition is invalid")


def cumulative_utility(transitions: Sequence[PlanningTransition], objective: TargetStateObjective) -> float:
    if not transitions:
        raise ContractValidationError("planning sequence is empty")
    displacement = sum(row.object_displacement_x_m for row in transitions)
    error = displacement - objective.target_displacement_m
    contact_count = sum(bool(row.force_contact) for row in transitions)
    impulse = sum(row.normal_impulse_n_s for row in transitions)
    effort = sum(float(np.linalg.norm(row.action_vector_m_s)) / objective.action_speed_scale_m_s for row in transitions)
    result = (
        -abs(error) / objective.error_scale_m
        - objective.overshoot_weight * max(error, 0.0) / objective.overshoot_scale_m
        - objective.contact_weight * contact_count
        - objective.impulse_weight * impulse / objective.impulse_scale_n_s
        - objective.action_weight * effort
    )
    if not math.isfinite(result):
        raise ContractValidationError("planning utility is nonfinite")
    return float(result)


def validate_history(history: Sequence[str], actions: Mapping[str, Sequence[float]], horizon: int) -> tuple[str, ...]:
    if isinstance(history, (str, bytes)) or not isinstance(history, Sequence) or not isinstance(horizon, int) or horizon <= 0 or len(history) >= horizon or any(action not in actions for action in history):
        raise ContractValidationError("planning history is invalid")
    return tuple(history)


__all__ = ["PlanningTransition", "cumulative_utility", "validate_history"]
