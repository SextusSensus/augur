"""Goal-external ranking over calibrated closed inertial rollouts."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

from .calibrated_inertial_transition import CalibratedInertialTransition
from .closed_calibrated_inertial_rollout import rollout
from .contracts import ContractValidationError
from .terminal_program_objective import TerminalProgramObjective


@dataclass(frozen=True, slots=True)
class CalibratedInertialDecision:
    sequence_id: str
    first_actions: tuple[str, ...]
    scores: tuple[tuple[str, float], ...]
    predicted_displacement_m: tuple[float, float]
    predicted_velocity_m_s: tuple[float, float]
    predicted_impulse_n_s: float


def rank_candidates(
    model: CalibratedInertialTransition,
    sequences: Mapping[str, Sequence[str]],
    action_order: Sequence[str],
    action_vectors: Mapping[str, Sequence[float]],
    robot_object_relative_m: Sequence[float],
    object_velocity_m_s: Sequence[float],
    episode_latent: Sequence[float],
    objective: TerminalProgramObjective,
    prefix_length: int,
) -> CalibratedInertialDecision:
    """Rank full programs; the goal-dependent objective stays outside the model."""
    if (
        len(sequences) != 12 or not 1 <= prefix_length <= 4
        or any(len(actions) != 10 for actions in sequences.values())
    ):
        raise ContractValidationError("calibrated inertial candidate library differs")
    outcomes = {}
    scores = []
    for identifier in sorted(sequences):
        boundaries = rollout(
            model, sequences[identifier], action_order, action_vectors,
            robot_object_relative_m, object_velocity_m_s, episode_latent,
        )
        terminal = boundaries[-1]
        score = objective.cost(
            [0.0, 0.0],
            {
                "object_position_m": terminal.displacement_m,
                "object_velocity_m_s": terminal.velocity_m_s,
            },
            terminal.cumulative_impulse_n_s,
        )
        if not math.isfinite(score):
            raise ContractValidationError("calibrated inertial candidate score is invalid")
        outcomes[identifier] = terminal
        scores.append((identifier, float(score)))
    ordered = tuple(sorted(scores, key=lambda item: (item[1], item[0])))
    selected = ordered[0][0]
    terminal = outcomes[selected]
    return CalibratedInertialDecision(
        selected,
        tuple(sequences[selected][:prefix_length]),
        ordered,
        terminal.displacement_m,
        terminal.velocity_m_s,
        terminal.cumulative_impulse_n_s,
    )


__all__ = ["CalibratedInertialDecision", "rank_candidates"]
