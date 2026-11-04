"""Goal-external ranking of physical-model candidate outcomes."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
import math
import numpy as np

from .contracts import ContractValidationError
from .residual_gain_calibration import ResidualGainCalibration, predict
from .terminal_program_objective import TerminalProgramObjective


@dataclass(frozen=True, slots=True)
class PhysicalRankingDecision:
    sequence_id: str
    first_actions: tuple[str, ...]
    scores: tuple[tuple[str, float], ...]
    predicted_outcome: tuple[float, float, float, float, float]


def rank_physical_candidates(
    model: ResidualGainCalibration,
    sequences: Mapping[str, Sequence[str]],
    action_order: Sequence[str],
    action_vectors: Mapping[str, Sequence[float]],
    robot_object_relative_m: Sequence[float],
    object_velocity_m_s: Sequence[float],
    episode_latent: Sequence[float],
    objective: TerminalProgramObjective,
    prefix_length: int,
    prediction_horizon: int = 4,
) -> PhysicalRankingDecision:
    """Rank physical predictions; the objective is never passed to the model."""
    if (
        len(sequences) != 12
        or len(action_order) != 7
        or len(set(action_order)) != 7
        or set(action_vectors) != set(action_order)
        or not 1 <= prefix_length <= prediction_horizon <= 10
    ):
        raise ContractValidationError("physical candidate library differs")
    if any(
        len(sequence) != 10 or any(action not in action_order for action in sequence)
        for sequence in sequences.values()
    ):
        raise ContractValidationError("physical candidate program differs")
    relative = np.asarray(robot_object_relative_m, float)
    velocity = np.asarray(object_velocity_m_s, float)
    latent = np.asarray(episode_latent, float)
    vectors = np.asarray([action_vectors[action] for action in action_order], float)
    if (
        relative.shape != (2,)
        or velocity.shape != (2,)
        or latent.shape != (16,)
        or vectors.shape != (7, 2)
        or not np.isfinite(np.r_[relative, velocity, latent, vectors.ravel()]).all()
    ):
        raise ContractValidationError("physical candidate state differs")
    eye = np.eye(len(action_order))
    index = {action: position for position, action in enumerate(action_order)}
    identifiers = sorted(sequences)
    payloads = []
    for identifier in identifiers:
        actions = tuple(sequences[identifier][:prediction_horizon])
        padded = actions + ("idle",) * (10 - len(actions))
        payloads.append({
            "robot_object_relative_m": relative.tolist(),
            "object_velocity_m_s": velocity.tolist(),
            "progress": 0.0,
            "ordered_actions": [eye[index[action]].tolist() for action in padded],
            "episode_latent": latent.tolist(),
        })
    outcomes = predict(model, payloads)
    scores = []
    for identifier, outcome in zip(identifiers, outcomes):
        terminal = {
            "object_position_m": outcome[:2],
            "object_velocity_m_s": outcome[2:4],
        }
        score = objective.cost([0.0, 0.0], terminal, float(outcome[4]))
        if not math.isfinite(score):
            raise ContractValidationError("physical candidate score is invalid")
        scores.append((identifier, score))
    ordered = sorted(scores, key=lambda item: (item[1], item[0]))
    selected = ordered[0][0]
    selected_index = identifiers.index(selected)
    return PhysicalRankingDecision(
        selected,
        tuple(sequences[selected][:prefix_length]),
        tuple((identifier, float(score)) for identifier, score in ordered),
        tuple(float(value) for value in outcomes[selected_index]),
    )


__all__ = ["PhysicalRankingDecision", "rank_physical_candidates"]
