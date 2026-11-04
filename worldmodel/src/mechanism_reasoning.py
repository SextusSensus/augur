"""Structured PyBullet mechanism episodes and context-conditioned endpoint models."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError


@dataclass(frozen=True, slots=True)
class MechanismRegime:
    name: str
    object_mass_kg: float = 0.22
    lateral_friction: float = 0.55
    linear_damping: float = 0.72
    robot_radius_m: float = 0.04
    object_radius_m: float = 0.04
    command_latency_substeps: int = 0
    actuator_gain: float = 1.0

    def __post_init__(self) -> None:
        values = (
            self.object_mass_kg, self.lateral_friction, self.linear_damping,
            self.robot_radius_m, self.object_radius_m, self.actuator_gain,
        )
        if not self.name or not all(math.isfinite(value) for value in values):
            raise ContractValidationError("mechanism regime has invalid identity or numerics")
        if not 0.001 <= self.object_mass_kg <= 20 or not 0 <= self.lateral_friction <= 5:
            raise ContractValidationError("mechanism mass or friction is outside the bridge contract")
        if not 0 <= self.linear_damping <= 1 or not 0.005 <= min(self.robot_radius_m, self.object_radius_m) <= max(self.robot_radius_m, self.object_radius_m) <= 0.2:
            raise ContractValidationError("mechanism damping or radius is outside the bridge contract")
        if isinstance(self.command_latency_substeps, bool) or not isinstance(self.command_latency_substeps, int) or not 0 <= self.command_latency_substeps <= 120:
            raise ContractValidationError("mechanism latency is outside the bridge contract")
        if not 0.05 <= self.actuator_gain <= 3:
            raise ContractValidationError("mechanism actuator gain is outside the bridge contract")

    def init_fields(self) -> dict[str, Any]:
        return {
            "object_mass_kg": self.object_mass_kg,
            "lateral_friction": self.lateral_friction,
            "linear_damping": self.linear_damping,
            "robot_radius_m": self.robot_radius_m,
            "object_radius_m": self.object_radius_m,
            "command_latency_substeps": self.command_latency_substeps,
            "actuator_gain": self.actuator_gain,
        }

    def descriptor(self) -> np.ndarray:
        return np.asarray((
            self.object_mass_kg, self.lateral_friction, self.linear_damping,
            self.robot_radius_m, self.object_radius_m,
            float(self.command_latency_substeps), self.actuator_gain,
        ), dtype=np.float64)


@dataclass(frozen=True, slots=True)
class MechanismEpisode:
    episode_id: str
    seed: int
    regime: str
    robot_states: np.ndarray
    object_states: np.ndarray
    actions: np.ndarray
    context_steps: int
    object_radius_m: float
    descriptor: np.ndarray

    @property
    def initial_agent(self) -> np.ndarray:
        return self.robot_states[self.context_steps]

    @property
    def initial_environment(self) -> np.ndarray:
        return boundary_keypoints(self.object_states[self.context_steps], self.object_radius_m)

    @property
    def future_actions(self) -> np.ndarray:
        return self.actions[self.context_steps:]

    @property
    def target_environment(self) -> np.ndarray:
        return boundary_keypoints(self.object_states[-1], self.object_radius_m)


@dataclass(frozen=True, slots=True)
class MechanismBatch:
    episode_id: np.ndarray
    initial_agent: np.ndarray
    initial_environment: np.ndarray
    actions: np.ndarray
    context: np.ndarray
    descriptor: np.ndarray
    target_environment: np.ndarray

    @property
    def horizon(self) -> int:
        return self.actions.shape[1]


@dataclass(frozen=True, slots=True)
class MechanismModel:
    mode: str
    horizon: int
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray
    gram_inverse: np.ndarray

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-mechanism-endpoint/1.0",
            "mode": self.mode, "horizon": self.horizon, "ridge": self.ridge,
            "mean": self.mean.tolist(), "scale": self.scale.tolist(),
            "weights": self.weights.tolist(),
            "gram_inverse": self.gram_inverse.tolist(),
        }


class RawBridgeClient:
    def __init__(self, script: Path) -> None:
        if not script.is_file():
            raise ContractValidationError("PyBullet bridge script does not exist")
        self.process = subprocess.Popen(
            [sys.executable, str(script.resolve())], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1,
        )

    def request(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if self.process.stdin is None or self.process.stdout is None:
            raise ContractValidationError("PyBullet bridge streams are unavailable")
        self.process.stdin.write(json.dumps(dict(payload), allow_nan=False) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            error = self.process.stderr.read() if self.process.stderr else ""
            raise ContractValidationError(f"PyBullet bridge terminated: {error.strip()}")
        try:
            response = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ContractValidationError("PyBullet bridge returned malformed JSON") from exc
        if not isinstance(response, dict) or response.get("ok") is not True:
            raise ContractValidationError(f"PyBullet bridge refused request: {response}")
        return response

    def close(self) -> None:
        if self.process.poll() is None:
            try:
                self.request({"op": "shutdown"})
            finally:
                self.process.wait(timeout=10)


def boundary_keypoints(center: np.ndarray, radius: float) -> np.ndarray:
    center = np.asarray(center, dtype=np.float64)
    if center.shape != (2,) or not np.isfinite(center).all() or not math.isfinite(radius) or radius <= 0:
        raise ContractValidationError("object boundary requires a finite 2-D center and positive radius")
    angles = np.arange(8, dtype=np.float64) * (2 * np.pi / 8)
    points = center + radius * np.column_stack((np.cos(angles), np.sin(angles)))
    return points.reshape(16)


def episode_commands(seed: int, *, context_steps: int, horizon: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if context_steps != 4 or horizon != 8:
        raise ContractValidationError("Round 26 freezes four context and eight forecast steps")
    rng = np.random.default_rng(seed)
    y = float(rng.uniform(-0.12, 0.12))
    robot = np.asarray((-0.13, y + rng.uniform(-0.006, 0.006)), dtype=np.float64)
    object_position = np.asarray((0.0, y), dtype=np.float64)
    commands = np.zeros((context_steps + horizon, 2), dtype=np.float64)
    commands[:context_steps, 0] = np.asarray((0.35, 0.35, 0.45, 0.45))
    commands[:context_steps, 1] = np.asarray((0.0, -0.03, 0.03, 0.0))
    commands[context_steps:, 0] = rng.uniform(0.28, 0.62, size=horizon)
    commands[context_steps:, 1] = rng.uniform(-0.16, 0.16, size=horizon)
    return robot, object_position, commands


def simulate_episode(
    client: RawBridgeClient,
    *, episode_id: str,
    seed: int,
    regime: MechanismRegime,
    context_steps: int = 4,
    horizon: int = 8,
    duration_s: float = 0.1,
) -> MechanismEpisode:
    robot, object_position, commands = episode_commands(seed, context_steps=context_steps, horizon=horizon)
    initialized = client.request({
        "op": "init", "task_family": "push", "robot_position_m": robot.tolist(),
        "object_position_m": object_position.tolist(), "workspace_bounds_m": [[-1.0, -1.0], [1.0, 1.0]],
        "max_speed_m_s": 1.2, **regime.init_fields(),
    })
    if initialized.get("engine") != "PyBullet":
        raise ContractValidationError("mechanism episode requires the PyBullet engine")
    robots, objects = [robot.copy()], [object_position.copy()]
    for command in commands:
        response = client.request({"op": "step", "velocity_m_s": command.tolist(), "duration_s": duration_s})
        if response.get("status") != "ok" or response.get("engine") != "PyBullet":
            raise ContractValidationError("PyBullet mechanism step did not return a valid target")
        state = response.get("state")
        try:
            next_robot = np.asarray(state["robot_position_m"], dtype=np.float64)
            next_object = np.asarray(state["object_position_m"], dtype=np.float64)
        except (KeyError, TypeError, ValueError) as exc:
            raise ContractValidationError("PyBullet mechanism response is malformed") from exc
        if next_robot.shape != (2,) or next_object.shape != (2,) or not np.isfinite(next_robot).all() or not np.isfinite(next_object).all():
            raise ContractValidationError("PyBullet mechanism response contains invalid state")
        robots.append(next_robot); objects.append(next_object)
    return MechanismEpisode(
        episode_id, seed, regime.name, np.stack(robots), np.stack(objects), commands,
        context_steps, regime.object_radius_m, regime.descriptor(),
    )


def context_features(episode: MechanismEpisode) -> np.ndarray:
    steps = episode.context_steps
    robot_delta = np.diff(episode.robot_states[:steps + 1], axis=0)
    object_delta = np.diff(episode.object_states[:steps + 1], axis=0)
    commanded = episode.actions[:steps] * 0.1
    command_norm = np.linalg.norm(commanded, axis=1)
    robot_norm = np.linalg.norm(robot_delta, axis=1)
    object_norm = np.linalg.norm(object_delta, axis=1)
    separation = np.linalg.norm(episode.robot_states[:steps + 1] - episode.object_states[:steps + 1], axis=1)
    contact = separation[:-1] <= (episode.object_radius_m + 0.04 + 1e-9)
    return np.asarray((
        np.mean(robot_norm / np.maximum(command_norm, 1e-9)),
        np.std(robot_norm / np.maximum(command_norm, 1e-9)),
        np.mean(object_norm), np.max(object_norm), np.sum(object_norm),
        np.mean(object_norm / np.maximum(robot_norm, 1e-9)),
        float(np.sum(contact)), float(np.argmin(separation)),
        float(np.min(separation)), float(separation[-1]),
        *robot_delta.reshape(-1), *object_delta.reshape(-1),
    ), dtype=np.float64)


def make_batch(episodes: Sequence[MechanismEpisode]) -> MechanismBatch:
    if not episodes:
        raise ContractValidationError("mechanism batch requires episodes")
    horizon = len(episodes[0].future_actions)
    if any(len(episode.future_actions) != horizon for episode in episodes):
        raise ContractValidationError("mechanism episodes mix horizons")
    batch = MechanismBatch(
        np.asarray([episode.episode_id for episode in episodes]),
        np.stack([episode.initial_agent for episode in episodes]),
        np.stack([episode.initial_environment for episode in episodes]),
        np.stack([episode.future_actions for episode in episodes]),
        np.stack([context_features(episode) for episode in episodes]),
        np.stack([episode.descriptor for episode in episodes]),
        np.stack([episode.target_environment for episode in episodes]),
    )
    for value in (batch.initial_agent, batch.initial_environment, batch.actions, batch.context, batch.descriptor, batch.target_environment):
        if not np.isfinite(value).all():
            raise ContractValidationError("mechanism batch contains non-finite values")
    return batch


def model_features(batch: MechanismBatch, mode: str) -> np.ndarray:
    return prediction_features(batch_input(batch, mode), mode=mode, horizon=batch.horizon)


def batch_input(batch: MechanismBatch, mode: str) -> dict[str, np.ndarray]:
    if mode not in {"ablated", "context", "oracle"}:
        raise ContractValidationError("unknown mechanism model mode")
    result = {
        "initial_agent": batch.initial_agent.copy(),
        "initial_environment": batch.initial_environment.copy(),
        "actions": batch.actions.copy(),
    }
    if mode == "context":
        result["context"] = batch.context.copy()
    elif mode == "oracle":
        result["descriptor"] = batch.descriptor.copy()
    return result


def prediction_features(payload: Mapping[str, Any], *, mode: str, horizon: int) -> np.ndarray:
    if mode not in {"ablated", "context", "oracle"}:
        raise ContractValidationError("unknown mechanism model mode")
    required = {"initial_agent", "initial_environment", "actions"}
    if mode == "context": required.add("context")
    if mode == "oracle": required.add("descriptor")
    if not isinstance(payload, Mapping) or set(payload) != required:
        raise ContractValidationError(f"mechanism {mode} input fields must be exactly {sorted(required)}")
    agent = np.asarray(payload["initial_agent"], dtype=np.float64)
    environment = np.asarray(payload["initial_environment"], dtype=np.float64)
    actions = np.asarray(payload["actions"], dtype=np.float64)
    count = len(agent) if agent.ndim == 2 else -1
    if agent.shape != (count, 2) or environment.shape != (count, 16) or actions.shape != (count, horizon, 2):
        raise ContractValidationError("mechanism input shapes or horizon differ")
    values = [agent, environment, actions]
    keypoints = environment.reshape(-1, 8, 2)
    relative = keypoints - agent[:, None, :]
    parts = [environment, agent, relative.reshape(-1, 16), actions.reshape(count, -1)]
    if mode == "context":
        context = np.asarray(payload["context"], dtype=np.float64)
        if context.shape != (count, 26):
            raise ContractValidationError("mechanism context shape differs")
        values.append(context); parts.append(context)
    elif mode == "oracle":
        descriptor = np.asarray(payload["descriptor"], dtype=np.float64)
        if descriptor.shape != (count, 7):
            raise ContractValidationError("mechanism descriptor shape differs")
        values.append(descriptor); parts.append(descriptor)
    if not all(np.isfinite(value).all() for value in values):
        raise ContractValidationError("mechanism inference inputs must be finite")
    return np.column_stack(parts)


def fit_model(batch: MechanismBatch, *, mode: str, ridge: float) -> MechanismModel:
    if not math.isfinite(ridge) or ridge < 0:
        raise ContractValidationError("mechanism ridge must be finite and nonnegative")
    features = model_features(batch, mode)
    target = batch.target_environment - batch.initial_environment
    mean, scale = features.mean(axis=0), features.std(axis=0)
    scale[scale < 1e-12] = 1.0
    design = np.column_stack((np.ones(len(features)), (features - mean) / scale))
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    gram = design.T @ design + penalty
    gram_inverse = np.linalg.inv(gram)
    weights = gram_inverse @ design.T @ target
    return MechanismModel(mode, batch.horizon, float(ridge), mean, scale, weights, gram_inverse)


def predict(model: MechanismModel, batch: MechanismBatch) -> np.ndarray:
    return predict_payload(model, batch_input(batch, model.mode))


def predict_payload(model: MechanismModel, payload: Mapping[str, Any]) -> np.ndarray:
    features = prediction_features(payload, mode=model.mode, horizon=model.horizon)
    initial_environment = np.asarray(payload["initial_environment"], dtype=np.float64)
    if features.shape[1] != len(model.mean):
        raise ContractValidationError("mechanism model feature schema differs")
    design = np.column_stack((np.ones(len(features)), (features - model.mean) / model.scale))
    result = initial_environment + design @ model.weights
    if not np.isfinite(result).all():
        raise ContractValidationError("mechanism prediction is non-finite")
    return result


def leverage_scale(model: MechanismModel, batch: MechanismBatch) -> np.ndarray:
    if batch.horizon != model.horizon:
        raise ContractValidationError("mechanism leverage and batch horizons differ")
    features = model_features(batch, model.mode)
    design = np.column_stack((np.ones(len(features)), (features - model.mean) / model.scale))
    values = np.sqrt(np.maximum(1.0, 1.0 + np.einsum("ij,jk,ik->i", design, model.gram_inverse, design)))
    if not np.isfinite(values).all():
        raise ContractValidationError("mechanism leverage is non-finite")
    return values


def select_model(
    fit: MechanismBatch, selection: MechanismBatch, *, mode: str,
    ridge_candidates: Sequence[float],
) -> tuple[MechanismModel, list[dict[str, float]]]:
    trace, models = [], []
    for value in ridge_candidates:
        model = fit_model(fit, mode=mode, ridge=float(value))
        prediction = predict(model, selection)
        error = float(np.sqrt(np.mean(np.square(prediction - selection.target_environment))))
        trace.append({"ridge": float(value), "rmse_m": error}); models.append(model)
    index = min(range(len(trace)), key=lambda i: (trace[i]["rmse_m"], trace[i]["ridge"]))
    return models[index], trace


def metrics(model: MechanismModel, batch: MechanismBatch) -> dict[str, Any]:
    prediction = predict(model, batch)
    error = prediction - batch.target_environment
    dynamic = np.linalg.norm(batch.target_environment - batch.initial_environment, axis=1) > 1e-8
    return {
        "episodes": len(batch.episode_id), "dynamic_episodes": int(dynamic.sum()),
        "endpoint_rmse_m": float(np.sqrt(np.mean(np.square(error)))),
        "dynamic_endpoint_rmse_m": float(np.sqrt(np.mean(np.square(error[dynamic])))) if dynamic.any() else None,
    }


__all__ = [
    "MechanismBatch", "MechanismEpisode", "MechanismModel", "MechanismRegime",
    "RawBridgeClient", "batch_input", "boundary_keypoints", "context_features", "episode_commands",
    "fit_model", "leverage_scale", "make_batch", "metrics", "model_features", "predict", "select_model",
    "predict_payload", "prediction_features", "simulate_episode",
]
