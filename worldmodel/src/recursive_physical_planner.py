"""Recursive composition of bounded physical predictions over action programs."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
import numpy as np

from .contracts import ContractValidationError
from .residual_gain_calibration import ResidualGainCalibration, predict
from .terminal_program_objective import TerminalProgramObjective


@dataclass(frozen=True, slots=True)
class RecursiveOutcome:
    displacement_m: tuple[float, float]
    velocity_m_s: tuple[float, float]
    cumulative_impulse_n_s: float
    chunks: int


@dataclass(frozen=True, slots=True)
class RecursiveRankingDecision:
    sequence_id: str
    first_actions: tuple[str, ...]
    scores: tuple[tuple[str, float], ...]
    predicted_outcome: RecursiveOutcome


def recursive_outcome(
    model: ResidualGainCalibration,
    actions: Sequence[str],
    action_order: Sequence[str],
    action_vectors: Mapping[str, Sequence[float]],
    robot_object_relative_m: Sequence[float],
    object_velocity_m_s: Sequence[float],
    episode_latent: Sequence[float],
    duration_s: float,
    chunk_horizon: int = 4,
) -> RecursiveOutcome:
    if (
        not actions or len(actions) > 10 or not 1 <= chunk_horizon <= 4
        or len(action_order) != 7 or len(set(action_order)) != 7
        or set(action_vectors) != set(action_order)
        or any(action not in action_order for action in actions)
    ):
        raise ContractValidationError("recursive physical program differs")
    relative = np.asarray(robot_object_relative_m, float)
    velocity = np.asarray(object_velocity_m_s, float)
    latent = np.asarray(episode_latent, float)
    vectors = {key: np.asarray(value, float) for key, value in action_vectors.items()}
    if (
        relative.shape != (2,) or velocity.shape != (2,) or latent.shape != (16,)
        or any(value.shape != (2,) for value in vectors.values())
        or not np.isfinite(np.r_[relative, velocity, latent, duration_s]).all()
        or duration_s <= 0
    ):
        raise ContractValidationError("recursive physical state differs")
    eye = np.eye(len(action_order))
    index = {action: position for position, action in enumerate(action_order)}
    displacement = np.zeros(2)
    impulse = 0.0
    chunks = 0
    for start in range(0, len(actions), chunk_horizon):
        chunk = tuple(actions[start:start + chunk_horizon])
        padded = chunk + ("idle",) * (10 - len(chunk))
        payload = {
            "robot_object_relative_m": relative.tolist(),
            "object_velocity_m_s": velocity.tolist(), "progress": 0.0,
            "ordered_actions": [eye[index[action]].tolist() for action in padded],
            "episode_latent": latent.tolist(),
        }
        outcome = predict(model, [payload])[0]
        object_delta = outcome[:2]
        robot_delta = sum((vectors[action] * duration_s for action in chunk), np.zeros(2))
        relative = relative + robot_delta - object_delta
        displacement += object_delta
        velocity = outcome[2:4]
        impulse += float(outcome[4])
        chunks += 1
    if not np.isfinite(np.r_[relative, displacement, velocity, impulse]).all() or impulse < 0:
        raise ContractValidationError("recursive physical outcome is invalid")
    return RecursiveOutcome(
        tuple(float(value) for value in displacement),
        tuple(float(value) for value in velocity), float(impulse), chunks,
    )


def rank_recursive_candidates(
    model: ResidualGainCalibration,
    sequences: Mapping[str, Sequence[str]],
    action_order: Sequence[str],
    action_vectors: Mapping[str, Sequence[float]],
    robot_object_relative_m: Sequence[float],
    object_velocity_m_s: Sequence[float],
    episode_latent: Sequence[float],
    objective: TerminalProgramObjective,
    prefix_length: int,
    remaining_actions: int,
    duration_s: float,
    chunk_horizon: int = 4,
) -> RecursiveRankingDecision:
    if (
        len(sequences) != 12 or not 1 <= prefix_length <= remaining_actions <= 10
        or any(len(sequence) != 10 for sequence in sequences.values())
    ):
        raise ContractValidationError("recursive candidate library differs")
    outcomes, scores = {}, []
    for identifier in sorted(sequences):
        outcome = recursive_outcome(
            model, sequences[identifier][:remaining_actions], action_order,
            action_vectors, robot_object_relative_m, object_velocity_m_s,
            episode_latent, duration_s, chunk_horizon,
        )
        terminal = {
            "object_position_m": outcome.displacement_m,
            "object_velocity_m_s": outcome.velocity_m_s,
        }
        score = objective.cost([0.0, 0.0], terminal, outcome.cumulative_impulse_n_s)
        outcomes[identifier] = outcome
        scores.append((identifier, float(score)))
    ordered = sorted(scores, key=lambda item: (item[1], item[0]))
    selected = ordered[0][0]
    return RecursiveRankingDecision(
        selected, tuple(sequences[selected][:prefix_length]), tuple(ordered),
        outcomes[selected],
    )


__all__ = [
    "RecursiveOutcome", "RecursiveRankingDecision", "rank_recursive_candidates",
    "recursive_outcome",
]
