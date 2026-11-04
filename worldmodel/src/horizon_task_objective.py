"""Dimensioned task semantics for finite-horizon physical trajectories."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError

EQUATION = "-abs(D_H-target)/error_scale-overshoot_weight*max(D_H-target,0)/overshoot_scale-terminal_velocity_weight*abs(v_H-target_velocity)/velocity_scale-progress_weight*sum(abs(D_t-(t/H)*target))/progress_scale-contact_weight*sum(C_t)-impulse_weight*sum(J_t)/impulse_scale-action_weight*sum(speed_t/action_speed_scale)"
UNITS = {"cumulative_displacement": "m", "target_displacement": "m", "terminal_velocity": "m/s", "target_terminal_velocity": "m/s", "error_scale": "m", "overshoot_scale": "m", "velocity_scale": "m/s", "progress_scale": "m", "contact": "binary", "impulse": "N*s", "action_speed": "m/s", "utility": "dimensionless"}


@dataclass(frozen=True, slots=True)
class HorizonTaskObjective:
    authority_evidence_sha256: str
    horizon: int
    target_displacement_m: float
    target_terminal_velocity_m_s: float
    error_scale_m: float
    overshoot_scale_m: float
    velocity_scale_m_s: float
    progress_scale_m: float
    impulse_scale_n_s: float
    action_speed_scale_m_s: float
    overshoot_weight: float
    terminal_velocity_weight: float
    progress_weight: float
    contact_weight: float
    impulse_weight: float
    action_weight: float

    def __post_init__(self) -> None:
        scales = (self.error_scale_m, self.overshoot_scale_m, self.velocity_scale_m_s, self.progress_scale_m, self.impulse_scale_n_s, self.action_speed_scale_m_s)
        weights = (self.overshoot_weight, self.terminal_velocity_weight, self.progress_weight, self.contact_weight, self.impulse_weight, self.action_weight)
        if len(self.authority_evidence_sha256) != 64 or any(character not in "0123456789abcdef" for character in self.authority_evidence_sha256) or not isinstance(self.horizon, int) or self.horizon <= 0 or not math.isfinite(self.target_displacement_m) or self.target_displacement_m < 0 or not math.isfinite(self.target_terminal_velocity_m_s) or any(not math.isfinite(value) or value <= 0 for value in scales) or any(not math.isfinite(value) or value < 0 for value in weights):
            raise ContractValidationError("horizon task objective is invalid")

    def to_dict(self) -> dict[str, Any]:
        names = ("target_displacement_m", "target_terminal_velocity_m_s", "error_scale_m", "overshoot_scale_m", "velocity_scale_m_s", "progress_scale_m", "impulse_scale_n_s", "action_speed_scale_m_s", "overshoot_weight", "terminal_velocity_weight", "progress_weight", "contact_weight", "impulse_weight", "action_weight")
        return {"schema_version": "worldmodel-horizon-task-objective/1.0", "authority_evidence_sha256": self.authority_evidence_sha256, "horizon": self.horizon, "direction": "higher_is_better", "tie_break": "lexicographic_action_tuple", "equation": EQUATION, "units": dict(UNITS), **{name: getattr(self, name) for name in names}}


@dataclass(frozen=True, slots=True)
class HorizonTaskSuite:
    authority_evidence_sha256: str
    horizon: int
    tasks: Mapping[str, HorizonTaskObjective]

    def __post_init__(self) -> None:
        if not self.tasks or any(not name or task.authority_evidence_sha256 != self.authority_evidence_sha256 or task.horizon != self.horizon for name, task in self.tasks.items()):
            raise ContractValidationError("horizon task suite is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-horizon-task-suite/1.0", "authority_evidence_sha256": self.authority_evidence_sha256, "horizon": self.horizon, "tasks": {name: task.to_dict() for name, task in sorted(self.tasks.items())}}


def utility(cumulative_displacement_m: Sequence[float], terminal_velocity_m_s: float, contacts: Sequence[bool], impulses_n_s: Sequence[float], action_vectors_m_s: Sequence[Sequence[float]], objective: HorizonTaskObjective) -> float:
    displacement = np.asarray(cumulative_displacement_m, dtype=float); contact = np.asarray(contacts, dtype=float); impulse = np.asarray(impulses_n_s, dtype=float); actions = np.asarray(action_vectors_m_s, dtype=float)
    horizon = objective.horizon
    if displacement.shape != (horizon,) or contact.shape != (horizon,) or impulse.shape != (horizon,) or actions.shape != (horizon, 2) or not all(np.isfinite(value).all() for value in (displacement, contact, impulse, actions)) or np.any((contact != 0) & (contact != 1)) or np.any(impulse < 0) or not math.isfinite(terminal_velocity_m_s):
        raise ContractValidationError("horizon trajectory is invalid")
    error = displacement[-1] - objective.target_displacement_m
    scheduled = np.arange(1, horizon + 1, dtype=float) / horizon * objective.target_displacement_m
    result = -abs(error) / objective.error_scale_m - objective.overshoot_weight * max(error, 0.0) / objective.overshoot_scale_m - objective.terminal_velocity_weight * abs(float(terminal_velocity_m_s) - objective.target_terminal_velocity_m_s) / objective.velocity_scale_m_s - objective.progress_weight * float(np.sum(np.abs(displacement - scheduled))) / objective.progress_scale_m - objective.contact_weight * float(contact.sum()) - objective.impulse_weight * float(impulse.sum()) / objective.impulse_scale_n_s - objective.action_weight * float(np.linalg.norm(actions, axis=1).sum()) / objective.action_speed_scale_m_s
    if not math.isfinite(result):
        raise ContractValidationError("horizon utility is nonfinite")
    return float(result)


def select_sequence(candidates: Sequence[Mapping[str, Any]], horizon: int) -> list[str]:
    if not candidates or not isinstance(horizon, int) or horizon <= 0:
        raise ContractValidationError("horizon candidates are invalid")
    sequences = []
    for candidate in candidates:
        if not isinstance(candidate, Mapping) or set(candidate) != {"sequence", "utility"} or not isinstance(candidate["sequence"], list) or len(candidate["sequence"]) != horizon or any(not isinstance(action, str) or not action for action in candidate["sequence"]) or not math.isfinite(float(candidate["utility"])):
            raise ContractValidationError("horizon candidate fields differ")
        sequences.append(tuple(candidate["sequence"]))
    if len(set(sequences)) != len(sequences):
        raise ContractValidationError("horizon candidate sequence is duplicated")
    return list(min(candidates, key=lambda row: (-float(row["utility"]), tuple(row["sequence"])))["sequence"])


def objective_from_dict(payload: Mapping[str, Any]) -> HorizonTaskObjective:
    names = ("target_displacement_m", "target_terminal_velocity_m_s", "error_scale_m", "overshoot_scale_m", "velocity_scale_m_s", "progress_scale_m", "impulse_scale_n_s", "action_speed_scale_m_s", "overshoot_weight", "terminal_velocity_weight", "progress_weight", "contact_weight", "impulse_weight", "action_weight")
    fields = {"schema_version", "authority_evidence_sha256", "horizon", "direction", "tie_break", "equation", "units", *names}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-horizon-task-objective/1.0" or payload.get("direction") != "higher_is_better" or payload.get("tie_break") != "lexicographic_action_tuple" or payload.get("equation") != EQUATION or payload.get("units") != UNITS:
        raise ContractValidationError("horizon objective fields differ")
    return HorizonTaskObjective(str(payload["authority_evidence_sha256"]), int(payload["horizon"]), *(float(payload[name]) for name in names))


def suite_from_dict(payload: Mapping[str, Any]) -> HorizonTaskSuite:
    if not isinstance(payload, Mapping) or set(payload) != {"schema_version", "authority_evidence_sha256", "horizon", "tasks"} or payload.get("schema_version") != "worldmodel-horizon-task-suite/1.0" or not isinstance(payload.get("tasks"), Mapping):
        raise ContractValidationError("horizon suite fields differ")
    return HorizonTaskSuite(str(payload["authority_evidence_sha256"]), int(payload["horizon"]), {str(name): objective_from_dict(task) for name, task in payload["tasks"].items()})


__all__ = ["EQUATION", "UNITS", "HorizonTaskObjective", "HorizonTaskSuite", "objective_from_dict", "select_sequence", "suite_from_dict", "utility"]
