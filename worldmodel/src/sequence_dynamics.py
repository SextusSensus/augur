"""Autoregressive structured-state rollouts over declared future actions."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .lerobot_adapter import VectorTransitions
from .vector_dynamics import VectorDynamicsModel, canonical_json, fit_vector_model


@dataclass(frozen=True, slots=True)
class AgentDynamicsModel:
    use_action: bool
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray

    def predict(self, agent: np.ndarray, action: np.ndarray) -> np.ndarray:
        features = agent_features(agent, action, self.use_action)
        design = np.column_stack((np.ones(len(agent)), (features - self.mean) / self.scale))
        return agent + design @ self.weights

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-agent-dynamics/1.0",
            "model_family": "standardized-residual-ridge",
            "use_action": self.use_action,
            "ridge": self.ridge,
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "weights": self.weights.tolist(),
        }


@dataclass(frozen=True, slots=True)
class RolloutBatch:
    episode: np.ndarray
    start_frame: np.ndarray
    actions: np.ndarray
    true_agent: np.ndarray
    true_environment: np.ndarray

    @property
    def horizon(self) -> int:
        return self.actions.shape[1]

    def input_only(self) -> dict[str, np.ndarray]:
        return {
            "initial_agent": self.true_agent[:, 0].copy(),
            "initial_environment": self.true_environment[:, 0].copy(),
            "actions": self.actions.copy(),
        }


def agent_features(agent: np.ndarray, action: np.ndarray, use_action: bool) -> np.ndarray:
    parts = [agent]
    if use_action:
        delta = action - agent
        parts.extend((action, delta, np.linalg.norm(delta, axis=1, keepdims=True)))
    return np.column_stack(parts)


def fit_agent_model(transitions: VectorTransitions, *, use_action: bool, ridge: float) -> AgentDynamicsModel:
    if not np.isfinite(ridge) or ridge < 0:
        raise ContractValidationError("ridge must be finite and nonnegative")
    x = agent_features(transitions.agent, transitions.action, use_action)
    target = transitions.next_agent - transitions.agent
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-12] = 1.0
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))
    penalty = np.eye(design.shape[1]) * ridge
    penalty[0, 0] = 0.0
    weights = np.linalg.solve(design.T @ design + penalty, design.T @ target)
    return AgentDynamicsModel(use_action, float(ridge), mean, scale, weights)


def build_windows(transitions: VectorTransitions, horizon: int) -> RolloutBatch:
    if not isinstance(horizon, int) or horizon <= 0:
        raise ContractValidationError("rollout horizon must be a positive integer")
    count = len(transitions.agent)
    expected_shapes = {
        "agent": (count, 2), "next_agent": (count, 2),
        "environment": (count, 16), "next_environment": (count, 16),
        "action": (count, 2),
    }
    for name, shape in expected_shapes.items():
        value = getattr(transitions, name)
        if value.shape != shape or not np.isfinite(value).all():
            raise ContractValidationError(f"transition {name} has invalid shape or values")
    episodes: list[int] = []
    starts: list[int] = []
    actions: list[np.ndarray] = []
    agents: list[np.ndarray] = []
    environments: list[np.ndarray] = []
    for episode in np.unique(transitions.episode):
        indices = np.flatnonzero(transitions.episode == episode)
        order = indices[np.argsort(transitions.frame[indices])]
        if len(order) == 0:
            continue
        frames = transitions.frame[order]
        if not np.array_equal(frames, np.arange(len(frames))):
            raise ContractValidationError("transition frames must be contiguous from zero")
        if len(order) > 1:
            if not np.array_equal(transitions.next_agent[order[:-1]], transitions.agent[order[1:]]):
                raise ContractValidationError("next-agent continuity is broken")
            if not np.array_equal(transitions.next_environment[order[:-1]], transitions.environment[order[1:]]):
                raise ContractValidationError("next-environment continuity is broken")
        agent_states = np.vstack((transitions.agent[order], transitions.next_agent[order[-1]]))
        environment_states = np.vstack((transitions.environment[order], transitions.next_environment[order[-1]]))
        for start in range(0, len(order) - horizon + 1):
            selection = order[start:start + horizon]
            episodes.append(int(episode)); starts.append(start)
            actions.append(transitions.action[selection])
            agents.append(agent_states[start:start + horizon + 1])
            environments.append(environment_states[start:start + horizon + 1])
    if not actions:
        raise ContractValidationError("no complete rollout windows exist at requested horizon")
    return RolloutBatch(
        np.asarray(episodes, dtype=np.int64), np.asarray(starts, dtype=np.int64),
        np.stack(actions), np.stack(agents), np.stack(environments),
    )


def validate_rollout_input(payload: Mapping[str, Any], horizon: int) -> dict[str, np.ndarray]:
    if not isinstance(payload, Mapping) or set(payload) != {"initial_agent", "initial_environment", "actions"}:
        raise ContractValidationError("rollout input may contain only initial_agent, initial_environment, and actions")
    agent = np.asarray(payload["initial_agent"], dtype=np.float64)
    environment = np.asarray(payload["initial_environment"], dtype=np.float64)
    actions = np.asarray(payload["actions"], dtype=np.float64)
    if agent.ndim != 2 or agent.shape[1] != 2 or environment.shape != (len(agent), 16) or actions.shape != (len(agent), horizon, 2):
        raise ContractValidationError("rollout input dimensions or horizon do not match")
    if not np.isfinite(agent).all() or not np.isfinite(environment).all() or not np.isfinite(actions).all():
        raise ContractValidationError("rollout input must be finite")
    return {"initial_agent": agent, "initial_environment": environment, "actions": actions}


def _transition_batch(agent: np.ndarray, environment: np.ndarray, action: np.ndarray) -> VectorTransitions:
    count = len(agent)
    return VectorTransitions(
        agent, environment, action, agent.copy(), environment.copy(),
        np.zeros(count, dtype=np.int64), np.zeros(count, dtype=np.int64),
        np.zeros(count), np.full(count, "rollout", dtype="U10"),
    )


def rollout(
    payload: Mapping[str, Any], horizon: int,
    environment_model: VectorDynamicsModel, agent_model: AgentDynamicsModel,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    values = validate_rollout_input(payload, horizon)
    agent, environment, actions = values["initial_agent"], values["initial_environment"], values["actions"]
    agents, environments = [agent.copy()], [environment.copy()]
    for step in range(horizon):
        action = actions[:, step]
        next_environment = environment_model.predict(_transition_batch(agent, environment, action))
        next_agent = agent_model.predict(agent, action)
        if not np.isfinite(next_agent).all() or not np.isfinite(next_environment).all():
            raise ContractValidationError("autoregressive rollout produced non-finite state")
        agent, environment = next_agent, next_environment
        agents.append(agent.copy()); environments.append(environment.copy())
    audit = {
        "input_fields": sorted(values),
        "future_observation_reads": 0,
        "target_state_available_to_rollout": False,
        "steps": horizon,
    }
    return np.stack(agents, axis=1), np.stack(environments, axis=1), audit


def rollout_metrics(batch: RolloutBatch, predicted_agent: np.ndarray, predicted_environment: np.ndarray) -> dict[str, Any]:
    if predicted_agent.shape != batch.true_agent.shape or predicted_environment.shape != batch.true_environment.shape:
        raise ContractValidationError("prediction and target rollout shapes differ")
    endpoint_delta = np.linalg.norm(batch.true_environment[:, -1] - batch.true_environment[:, 0], axis=1)
    dynamic = endpoint_delta > 1e-6
    if not dynamic.any():
        raise ContractValidationError("dynamic endpoint subset is empty")
    endpoint_environment_error = predicted_environment[:, -1] - batch.true_environment[:, -1]
    return {
        "windows": len(batch.episode),
        "episodes": len(np.unique(batch.episode)),
        "dynamic_windows": int(dynamic.sum()),
        "agent_endpoint_rmse_native": float(np.sqrt(np.mean(np.square(predicted_agent[:, -1] - batch.true_agent[:, -1])))),
        "environment_endpoint_rmse_native": float(np.sqrt(np.mean(np.square(endpoint_environment_error)))),
        "dynamic_environment_endpoint_rmse_native": float(np.sqrt(np.mean(np.square(endpoint_environment_error[dynamic])))),
        "environment_all_steps_rmse_native": float(np.sqrt(np.mean(np.square(predicted_environment[:, 1:] - batch.true_environment[:, 1:])))),
    }


def persistence_rollout(batch: RolloutBatch) -> tuple[np.ndarray, np.ndarray]:
    return (
        np.repeat(batch.true_agent[:, :1], batch.horizon + 1, axis=1),
        np.repeat(batch.true_environment[:, :1], batch.horizon + 1, axis=1),
    )


def teacher_forced_rollout(
    batch: RolloutBatch,
    environment_model: VectorDynamicsModel,
    agent_model: AgentDynamicsModel,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Diagnostic predictions using actual state at each step; never autoregressive."""
    agents = [batch.true_agent[:, 0]]
    environments = [batch.true_environment[:, 0]]
    for step in range(batch.horizon):
        actual_agent = batch.true_agent[:, step]
        actual_environment = batch.true_environment[:, step]
        action = batch.actions[:, step]
        environments.append(environment_model.predict(_transition_batch(actual_agent, actual_environment, action)))
        agents.append(agent_model.predict(actual_agent, action))
    return np.stack(agents, axis=1), np.stack(environments, axis=1), {
        "mode": "teacher-forced-diagnostic",
        "future_observation_reads": batch.horizon * 2,
        "eligible_as_autoregressive_evidence": False,
    }


def select_models(
    train: VectorTransitions, validation: VectorTransitions,
    *, use_action: bool, ridge_candidates: Sequence[float], selection_horizon: int,
) -> tuple[VectorDynamicsModel, AgentDynamicsModel, list[dict[str, Any]]]:
    batch = build_windows(validation, selection_horizon)
    models = []
    trace = []
    for environment_ridge in ridge_candidates:
        environment_model = fit_vector_model(train, use_action=use_action, ridge=float(environment_ridge))
        for agent_ridge in ridge_candidates:
            agent_model = fit_agent_model(train, use_action=use_action, ridge=float(agent_ridge))
            predicted_agent, predicted_environment, _ = rollout(batch.input_only(), batch.horizon, environment_model, agent_model)
            metrics = rollout_metrics(batch, predicted_agent, predicted_environment)
            row = {
                "environment_ridge": float(environment_ridge), "agent_ridge": float(agent_ridge),
                "dynamic_environment_endpoint_rmse_native": metrics["dynamic_environment_endpoint_rmse_native"],
                "environment_endpoint_rmse_native": metrics["environment_endpoint_rmse_native"],
                "agent_endpoint_rmse_native": metrics["agent_endpoint_rmse_native"],
            }
            trace.append(row); models.append((environment_model, agent_model))
    index = min(range(len(trace)), key=lambda i: (
        trace[i]["dynamic_environment_endpoint_rmse_native"],
        trace[i]["environment_endpoint_rmse_native"],
        trace[i]["agent_endpoint_rmse_native"],
        trace[i]["environment_ridge"], trace[i]["agent_ridge"],
    ))
    return *models[index], trace


def model_pair_payload(environment_model: VectorDynamicsModel, agent_model: AgentDynamicsModel) -> dict[str, Any]:
    payload = {
        "schema_version": "worldmodel-sequence-dynamics/1.0",
        "environment_model": environment_model.to_dict(),
        "agent_model": agent_model.to_dict(),
    }
    return {**payload, "sha256": hashlib.sha256(canonical_json(payload)).hexdigest()}


__all__ = [
    "AgentDynamicsModel", "RolloutBatch", "build_windows", "fit_agent_model",
    "model_pair_payload", "persistence_rollout", "rollout", "rollout_metrics",
    "select_models", "teacher_forced_rollout", "validate_rollout_input",
]
