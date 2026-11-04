"""Closed composition of the accepted inertial phase transition."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
import numpy as np

from .contracts import ContractValidationError
from .inertial_phase_transition import InertialPhaseTransition, predict


@dataclass(frozen=True, slots=True)
class ClosedInertialBoundary:
    terminal_depth: int
    displacement_m: tuple[float, float]
    velocity_m_s: tuple[float, float]
    cumulative_impulse_n_s: float
    robot_object_relative_m: tuple[float, float]


def rollout(
    model: InertialPhaseTransition,
    actions: Sequence[str],
    action_order: Sequence[str],
    action_vectors: Mapping[str, Sequence[float]],
    robot_object_relative_m: Sequence[float],
    object_velocity_m_s: Sequence[float],
    episode_latent: Sequence[float],
    boundaries: Sequence[int] = (4, 8, 10),
) -> tuple[ClosedInertialBoundary, ...]:
    if (
        len(actions) != 10 or len(action_order) != 7 or len(set(action_order)) != 7
        or set(action_vectors) != set(action_order)
        or any(action not in action_order for action in actions)
        or tuple(boundaries) != (4, 8, 10)
    ):
        raise ContractValidationError("closed inertial program differs")
    relative = np.asarray(robot_object_relative_m, float)
    velocity = np.asarray(object_velocity_m_s, float)
    latent = np.asarray(episode_latent, float)
    vectors = {key: np.asarray(value, float) for key, value in action_vectors.items()}
    if (
        relative.shape != (2,) or velocity.shape != (2,) or latent.shape != (16,)
        or any(value.shape != (2,) for value in vectors.values())
        or not np.isfinite(np.r_[relative, velocity, latent]).all()
    ):
        raise ContractValidationError("closed inertial state differs")
    eye = np.eye(len(action_order)); index = {action: i for i, action in enumerate(action_order)}
    displacement = np.zeros(2); impulse = 0.0; result = []
    for start, terminal in zip((0, 4, 8), boundaries):
        chunk = tuple(actions[start:terminal]); padded = chunk + ("idle",) * (10 - len(chunk))
        payload = {
            "robot_object_relative_m": relative.tolist(),
            "object_velocity_m_s": velocity.tolist(), "progress": start / 10.0,
            "ordered_actions": [eye[index[action]].tolist() for action in padded],
            "episode_latent": latent.tolist(), "valid_chunk_length": len(chunk),
        }
        outcome = predict(model, [payload])[0]
        object_delta = outcome[:2]
        robot_delta = sum((vectors[action] * model.duration_s for action in chunk), np.zeros(2))
        relative = relative + robot_delta - object_delta
        displacement += object_delta; velocity = outcome[2:4]; impulse += float(outcome[4])
        if not np.isfinite(np.r_[relative, displacement, velocity, impulse]).all() or impulse < 0:
            raise ContractValidationError("closed inertial boundary is invalid")
        result.append(ClosedInertialBoundary(
            terminal, tuple(float(value) for value in displacement),
            tuple(float(value) for value in velocity), float(impulse),
            tuple(float(value) for value in relative),
        ))
    return tuple(result)


__all__ = ["ClosedInertialBoundary", "rollout"]
