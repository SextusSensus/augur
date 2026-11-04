"""Context-conditioned structured mechanism forecasting over the Round 27 substrate."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .mechanism_substrate import SubstrateClient, SubstrateParameters, trial_commands


@dataclass(frozen=True, slots=True)
class ContextMechanismEpisode:
    episode_id: str
    seed: int
    role: str
    regime: str
    initial_state: np.ndarray
    context: np.ndarray
    future_commands: np.ndarray
    descriptor: np.ndarray
    target_state: np.ndarray
    future_contact: bool
    future_impulse_n_s: float


@dataclass(frozen=True, slots=True)
class ContextMechanismBatch:
    episode_id: np.ndarray
    initial_state: np.ndarray
    context: np.ndarray
    future_commands: np.ndarray
    descriptor: np.ndarray
    target_state: np.ndarray
    future_contact: np.ndarray
    future_impulse_n_s: np.ndarray

    @property
    def horizon(self) -> int:
        return self.future_commands.shape[1]


@dataclass(frozen=True, slots=True)
class ContextMechanismModel:
    mode: str
    horizon: int
    ridge: float
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray
    gram_inverse: np.ndarray
    target_scale: np.ndarray

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-context-mechanism/1.0",
            "mode": self.mode, "horizon": self.horizon, "ridge": self.ridge,
            "mean": self.mean.tolist(), "scale": self.scale.tolist(),
            "weights": self.weights.tolist(), "gram_inverse": self.gram_inverse.tolist(),
            "target_scale": self.target_scale.tolist(),
        }


def source_parameters(index: int) -> SubstrateParameters:
    friction = (0.30, 0.55, 0.80)[index % 3]
    stiffness = (4_000.0, 10_000.0, 20_000.0)[(index // 3) % 3]
    side = (0.07, 0.08, 0.09)[(index // 9) % 3]
    latency = (0, 6, 12)[(index // 27) % 3]
    gain = (0.85, 1.0, 1.15)[(index // 81) % 3]
    return SubstrateParameters(
        f"source-{index:04d}", lateral_friction=friction,
        contact_stiffness_n_m=stiffness, object_side_m=side,
        command_latency_substeps=latency, actuator_gain=gain,
    )


def heldout_parameters() -> dict[str, SubstrateParameters]:
    return {
        "friction_low": SubstrateParameters("friction_low", lateral_friction=0.10),
        "friction_high": SubstrateParameters("friction_high", lateral_friction=1.10),
        "compliance_soft": SubstrateParameters("compliance_soft", contact_stiffness_n_m=1_500.0),
        "compliance_stiff": SubstrateParameters("compliance_stiff", contact_stiffness_n_m=40_000.0),
        "geometry_small": SubstrateParameters("geometry_small", object_side_m=0.06),
        "geometry_large": SubstrateParameters("geometry_large", object_side_m=0.11),
        "latency_high": SubstrateParameters("latency_high", command_latency_substeps=18),
        "gain_low": SubstrateParameters("gain_low", actuator_gain=0.70),
        "gain_high": SubstrateParameters("gain_high", actuator_gain=1.25),
        "composite_low": SubstrateParameters("composite_low", lateral_friction=0.10, contact_stiffness_n_m=1_500.0, object_side_m=0.06, command_latency_substeps=18, actuator_gain=0.70),
        "composite_high": SubstrateParameters("composite_high", lateral_friction=1.10, contact_stiffness_n_m=40_000.0, object_side_m=0.11, command_latency_substeps=18, actuator_gain=1.25),
    }


def future_commands(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed + 800_000)
    commands = np.zeros((8, 2), dtype=np.float64)
    commands[:3, 0] = rng.uniform(0.35, 0.75, size=3)
    commands[:3, 1] = rng.uniform(-0.18, 0.18, size=3)
    commands[3:5, 0] = rng.uniform(-0.35, -0.10, size=2)
    commands[3:5, 1] = rng.uniform(-0.12, 0.12, size=2)
    commands[5:7, 0] = rng.uniform(0.15, 0.45, size=2)
    commands[5:7, 1] = rng.uniform(-0.20, 0.20, size=2)
    return commands


def _phase_features(phase: Mapping[str, Any]) -> np.ndarray:
    contact = phase["contact"]
    state = phase["state"]
    command = phase["command"]
    onset = -1.0 if contact["first_contact_substep"] is None else float(contact["first_contact_substep"])
    return np.asarray((
        *state["robot_position_m"], *state["object_position_m"],
        *state["object_linear_velocity_m_s"][:2], state["object_angular_velocity_rad_s"][2],
        *command["commanded_displacement_m"], *command["realized_displacement_m"],
        float(contact["occurred"]), onset, float(contact["contact_substeps"]),
        contact["peak_normal_force_n"], contact["normal_impulse_n_s"],
        contact["maximum_penetration_m"], phase["kinetic_energy_j"],
    ), dtype=np.float64)


def _descriptor(parameters: SubstrateParameters) -> np.ndarray:
    return np.asarray((
        parameters.lateral_friction, parameters.contact_stiffness_n_m,
        parameters.object_side_m, float(parameters.command_latency_substeps),
        parameters.actuator_gain,
    ), dtype=np.float64)


def simulate_context_episode(
    client: SubstrateClient, *, episode_id: str, seed: int, role: str,
    parameters: SubstrateParameters,
) -> ContextMechanismEpisode:
    rng = np.random.default_rng(seed)
    object_position = [0.0, float(rng.uniform(-0.01, 0.01))]
    robot_position = [-0.25, object_position[1]]
    client.request({
        "op": "init", "robot_position_m": robot_position,
        "object_position_m": object_position, **parameters.payload(),
        "max_speed_m_s": 1.5, "workspace_half_extent_m": 2.0,
    })
    context_phases = []
    for _, velocity, duration in trial_commands(seed):
        context_phases.append(client.request({"op": "step", "velocity_m_s": list(velocity), "duration_s": duration}))
    last = context_phases[-1]["state"]
    initial_state = np.asarray((
        *last["robot_position_m"], *last["object_position_m"],
        *last["object_linear_velocity_m_s"][:2], last["object_angular_velocity_rad_s"][2],
    ), dtype=np.float64)
    commands = future_commands(seed)
    future_phases = [
        client.request({"op": "step", "velocity_m_s": command.tolist(), "duration_s": 0.1})
        for command in commands
    ]
    target = future_phases[-1]["state"]
    target_state = np.asarray((
        *target["object_position_m"], *target["object_linear_velocity_m_s"][:2],
    ), dtype=np.float64)
    episode = ContextMechanismEpisode(
        episode_id, seed, role, parameters.name, initial_state,
        np.concatenate([_phase_features(phase) for phase in context_phases]),
        commands, _descriptor(parameters), target_state,
        any(phase["contact"]["occurred"] for phase in future_phases),
        float(sum(phase["contact"]["normal_impulse_n_s"] for phase in future_phases)),
    )
    values = (episode.initial_state, episode.context, episode.future_commands, episode.descriptor, episode.target_state)
    if not all(np.isfinite(value).all() for value in values) or episode.context.shape != (72,):
        raise ContractValidationError("context mechanism episode has invalid structured values")
    if not math.isfinite(episode.future_impulse_n_s) or episode.future_impulse_n_s < 0:
        raise ContractValidationError("context mechanism episode has invalid future impulse")
    return episode


def make_batch(episodes: Sequence[ContextMechanismEpisode]) -> ContextMechanismBatch:
    if not episodes:
        raise ContractValidationError("context mechanism batch requires episodes")
    result = ContextMechanismBatch(
        np.asarray([item.episode_id for item in episodes]),
        np.stack([item.initial_state for item in episodes]),
        np.stack([item.context for item in episodes]),
        np.stack([item.future_commands for item in episodes]),
        np.stack([item.descriptor for item in episodes]),
        np.stack([item.target_state for item in episodes]),
        np.asarray([item.future_contact for item in episodes], dtype=bool),
        np.asarray([item.future_impulse_n_s for item in episodes], dtype=np.float64),
    )
    return result


def batch_input(batch: ContextMechanismBatch, mode: str) -> dict[str, np.ndarray]:
    result = {"initial_state": batch.initial_state.copy(), "future_commands": batch.future_commands.copy()}
    if mode == "context": result["context"] = batch.context.copy()
    elif mode == "oracle": result["descriptor"] = batch.descriptor.copy()
    elif mode != "ablated": raise ContractValidationError("unknown context mechanism mode")
    return result


def prediction_features(payload: Mapping[str, Any], *, mode: str, horizon: int) -> np.ndarray:
    required = {"initial_state", "future_commands"}
    if mode == "context": required.add("context")
    elif mode == "oracle": required.add("descriptor")
    elif mode != "ablated": raise ContractValidationError("unknown context mechanism mode")
    if not isinstance(payload, Mapping) or set(payload) != required:
        raise ContractValidationError(f"{mode} inference fields must be exactly {sorted(required)}")
    initial = np.asarray(payload["initial_state"], dtype=np.float64)
    commands = np.asarray(payload["future_commands"], dtype=np.float64)
    count = len(initial) if initial.ndim == 2 else -1
    if initial.shape != (count, 7) or commands.shape != (count, horizon, 2):
        raise ContractValidationError("context mechanism input shapes or horizon differ")
    parts, values = [initial, commands.reshape(count, -1)], [initial, commands]
    if mode == "context":
        context = np.asarray(payload["context"], dtype=np.float64)
        if context.shape != (count, 72): raise ContractValidationError("diagnostic context shape differs")
        phases = context.reshape(count, 4, 18)
        occurred = phases[:, :, 11]
        if not np.all((occurred == 0.0) | (occurred == 1.0)):
            raise ContractValidationError("contact occurrence must be exactly zero or one")
        if np.any(phases[:, :, 12] < -1.0) or np.any(phases[:, :, 13:] < 0.0):
            raise ContractValidationError("contact onset, duration, force, impulse, penetration, and energy must be nonnegative")
        parts.append(context); values.append(context)
    elif mode == "oracle":
        descriptor = np.asarray(payload["descriptor"], dtype=np.float64)
        if descriptor.shape != (count, 5): raise ContractValidationError("oracle descriptor shape differs")
        parts.append(descriptor); values.append(descriptor)
    if not all(np.isfinite(value).all() for value in values):
        raise ContractValidationError("context mechanism inference must be finite")
    return np.column_stack(parts)


def _baseline(initial: np.ndarray) -> np.ndarray:
    return initial[:, 2:6]


def fit_model(batch: ContextMechanismBatch, *, mode: str, ridge: float) -> ContextMechanismModel:
    if not math.isfinite(ridge) or ridge < 0: raise ContractValidationError("ridge must be finite and nonnegative")
    features = prediction_features(batch_input(batch, mode), mode=mode, horizon=batch.horizon)
    target = batch.target_state - _baseline(batch.initial_state)
    mean, scale = features.mean(axis=0), features.std(axis=0); scale[scale < 1e-12] = 1.0
    target_scale = target.std(axis=0); target_scale[target_scale < 1e-9] = 1.0
    design = np.column_stack((np.ones(len(features)), (features - mean) / scale))
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    gram = design.T @ design + penalty; inverse = np.linalg.inv(gram)
    weights = inverse @ design.T @ target
    return ContextMechanismModel(mode, batch.horizon, float(ridge), mean, scale, weights, inverse, target_scale)


def predict_payload(model: ContextMechanismModel, payload: Mapping[str, Any]) -> np.ndarray:
    features = prediction_features(payload, mode=model.mode, horizon=model.horizon)
    initial = np.asarray(payload["initial_state"], dtype=np.float64)
    design = np.column_stack((np.ones(len(features)), (features - model.mean) / model.scale))
    result = _baseline(initial) + design @ model.weights
    if not np.isfinite(result).all(): raise ContractValidationError("context mechanism prediction is non-finite")
    return result


def predict(model: ContextMechanismModel, batch: ContextMechanismBatch) -> np.ndarray:
    return predict_payload(model, batch_input(batch, model.mode))


def leverage(model: ContextMechanismModel, batch: ContextMechanismBatch) -> np.ndarray:
    return leverage_payload(model, batch_input(batch, model.mode))


def leverage_payload(model: ContextMechanismModel, payload: Mapping[str, Any]) -> np.ndarray:
    features = prediction_features(payload, mode=model.mode, horizon=model.horizon)
    design = np.column_stack((np.ones(len(features)), (features - model.mean) / model.scale))
    values = np.sqrt(np.maximum(1.0, 1.0 + np.einsum("ij,jk,ik->i", design, model.gram_inverse, design)))
    if not np.isfinite(values).all():
        raise ContractValidationError("context mechanism leverage is non-finite")
    return values


def model_from_dict(payload: Mapping[str, Any]) -> ContextMechanismModel:
    required = {"schema_version", "mode", "horizon", "ridge", "mean", "scale", "weights", "gram_inverse", "target_scale"}
    if not isinstance(payload, Mapping) or set(payload) != required or payload.get("schema_version") != "worldmodel-context-mechanism/1.0":
        raise ContractValidationError("context mechanism checkpoint schema differs")
    model = ContextMechanismModel(
        str(payload["mode"]), int(payload["horizon"]), float(payload["ridge"]),
        np.asarray(payload["mean"], dtype=np.float64), np.asarray(payload["scale"], dtype=np.float64),
        np.asarray(payload["weights"], dtype=np.float64), np.asarray(payload["gram_inverse"], dtype=np.float64),
        np.asarray(payload["target_scale"], dtype=np.float64),
    )
    dimension = len(model.mean)
    if model.mode not in {"context", "ablated", "oracle"} or model.horizon <= 0 or model.scale.shape != (dimension,) or model.weights.shape != (dimension + 1, 4) or model.gram_inverse.shape != (dimension + 1, dimension + 1) or model.target_scale.shape != (4,):
        raise ContractValidationError("context mechanism checkpoint dimensions differ")
    values = (model.mean, model.scale, model.weights, model.gram_inverse, model.target_scale)
    if not all(np.isfinite(value).all() for value in values) or np.any(model.scale <= 0) or np.any(model.target_scale <= 0) or not math.isfinite(model.ridge) or model.ridge < 0:
        raise ContractValidationError("context mechanism checkpoint numerics are invalid")
    return model


def metrics(model: ContextMechanismModel, batch: ContextMechanismBatch) -> dict[str, Any]:
    error = predict(model, batch) - batch.target_state
    return {
        "episodes": len(batch.episode_id),
        "position_rmse_m": float(np.sqrt(np.mean(np.square(error[:, :2])))),
        "velocity_rmse_m_s": float(np.sqrt(np.mean(np.square(error[:, 2:])))),
        "future_contact_rate": float(np.mean(batch.future_contact)),
        "mean_future_impulse_n_s": float(np.mean(batch.future_impulse_n_s)),
    }


def select_model(fit: ContextMechanismBatch, selection: ContextMechanismBatch, *, mode: str, candidates: Sequence[float]) -> tuple[ContextMechanismModel, list[dict[str, float]]]:
    models, trace = [], []
    for ridge in candidates:
        model = fit_model(fit, mode=mode, ridge=float(ridge)); row = metrics(model, selection)
        models.append(model); trace.append({"ridge": float(ridge), **row})
    index = min(range(len(models)), key=lambda i: (trace[i]["position_rmse_m"], trace[i]["velocity_rmse_m_s"], trace[i]["ridge"]))
    return models[index], trace


__all__ = [
    "ContextMechanismBatch", "ContextMechanismEpisode", "ContextMechanismModel",
    "batch_input", "future_commands", "heldout_parameters", "leverage", "leverage_payload", "make_batch",
    "metrics", "model_from_dict", "predict", "predict_payload", "prediction_features", "select_model",
    "simulate_context_episode", "source_parameters",
]
