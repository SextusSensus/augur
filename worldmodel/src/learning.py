"""First learned action-conditioned dynamics model.

Round 08 uses a compact ridge-regression residual over an analytical kinematic
prior.  It is deliberately small and inspectable: model capacity should grow
only after held-out evidence justifies it.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import Action, ContractValidationError, State
from .datasets import ReplayDataset, TrajectoryStep
from .grounding import Dimension, Quantity


MODEL_SCHEMA_VERSION = "1.0"
FEATURE_NAMES = (
    "is_push",
    "robot_x_m",
    "robot_y_m",
    "controlled_x_m",
    "controlled_y_m",
    "velocity_x_m_s",
    "velocity_y_m_s",
    "duration_s",
    "command_dx_m",
    "command_dy_m",
    "contact_distance_m",
    "in_contact",
    "push_command_dx_m",
    "push_command_dy_m",
    "push_contact_command_dx_m",
    "push_contact_command_dy_m",
)
FORBIDDEN_INPUT_FIELDS = (
    "contact_efficiency",
    "next_state",
    "outcome",
    "reward",
    "prediction_error",
)


def _position(state: State, entity_id: str) -> tuple[float, float]:
    try:
        entity = next(item for item in state.entities if item.entity_id == entity_id)
    except StopIteration as error:
        raise ContractValidationError(f"state lacks entity {entity_id!r}") from error
    quantity = entity.properties.get("position")
    if not isinstance(quantity, Quantity) or quantity.dimension is not Dimension.LENGTH:
        raise ContractValidationError(f"{entity_id} position must be a length Quantity")
    if quantity.frame != "world":
        raise ContractValidationError(f"{entity_id} position must use world frame")
    value = quantity.si_value()
    if not isinstance(value, tuple) or len(value) != 2:
        raise ContractValidationError(f"{entity_id} position must be a 2-vector")
    return (value[0], value[1])


def _action_vector(action: Action) -> tuple[tuple[float, float], float]:
    velocity = action.parameters.get("velocity")
    duration = action.parameters.get("duration")
    if not isinstance(velocity, Quantity) or velocity.dimension is not Dimension.VELOCITY:
        raise ContractValidationError("action velocity must be a velocity Quantity")
    if not isinstance(duration, Quantity) or duration.dimension is not Dimension.TIME:
        raise ContractValidationError("action duration must be a time Quantity")
    velocity_si = velocity.si_value()
    duration_si = duration.si_value()
    if not isinstance(velocity_si, tuple) or len(velocity_si) != 2 or not isinstance(duration_si, float):
        raise ContractValidationError("model supports 2D velocity and scalar duration")
    return (velocity_si[0], velocity_si[1]), duration_si


def feature_vector(step: TrajectoryStep, *, action: Action | None = None) -> np.ndarray:
    """Tensorize only permitted current-state/action fields.

    The generator's hidden contact efficiency lives in execution metadata and
    is intentionally never read here.
    """
    current_action = step.action if action is None else action
    is_push = float(step.action.verb == "push_velocity")
    robot = _position(step.prior_state, "robot")
    controlled = _position(step.prior_state, "object") if is_push else robot
    velocity, duration = _action_vector(current_action)
    command = (velocity[0] * duration, velocity[1] * duration)
    contact_distance = math.dist(robot, controlled) if is_push else 0.0
    in_contact = float(bool(is_push and contact_distance <= 0.08))
    values = (
        is_push,
        robot[0],
        robot[1],
        controlled[0],
        controlled[1],
        velocity[0],
        velocity[1],
        duration,
        command[0],
        command[1],
        contact_distance,
        in_contact,
        is_push * command[0],
        is_push * command[1],
        is_push * in_contact * command[0],
        is_push * in_contact * command[1],
    )
    return np.asarray(values, dtype=np.float64)


def residual_target(step: TrajectoryStep) -> np.ndarray:
    is_push = step.action.verb == "push_velocity"
    entity_id = "object" if is_push else "robot"
    current = _position(step.prior_state, entity_id)
    actual = _position(step.next_state, entity_id)
    velocity, duration = _action_vector(step.action)
    analytical = np.asarray((current[0] + velocity[0] * duration, current[1] + velocity[1] * duration))
    return np.asarray(actual, dtype=np.float64) - analytical


@dataclass(frozen=True, slots=True)
class FeatureNormalizer:
    mean: np.ndarray
    scale: np.ndarray

    @classmethod
    def fit(cls, features: np.ndarray) -> "FeatureNormalizer":
        mean = features.mean(axis=0)
        scale = features.std(axis=0)
        scale = np.where(scale < 1e-12, 1.0, scale)
        return cls(mean=mean, scale=scale)

    def transform(self, features: np.ndarray) -> np.ndarray:
        return (features - self.mean) / self.scale


@dataclass(frozen=True, slots=True)
class ResidualDynamicsModel:
    weights: np.ndarray
    intercept: np.ndarray
    normalizer: FeatureNormalizer
    ridge_lambda: float
    dataset_sha256: str
    feature_names: tuple[str, ...] = FEATURE_NAMES
    schema_version: str = MODEL_SCHEMA_VERSION

    @property
    def parameter_count(self) -> int:
        return int(self.weights.size + self.intercept.size)

    def predict_position(self, step: TrajectoryStep, *, action: Action | None = None) -> tuple[float, float]:
        current_action = step.action if action is None else action
        is_push = step.action.verb == "push_velocity"
        entity_id = "object" if is_push else "robot"
        current = np.asarray(_position(step.prior_state, entity_id))
        velocity, duration = _action_vector(current_action)
        prior_prediction = current + np.asarray(velocity) * duration
        features = feature_vector(step, action=current_action)
        residual = self.normalizer.transform(features) @ self.weights + self.intercept
        prediction = prior_prediction + residual
        return (float(prediction[0]), float(prediction[1]))

    def to_checkpoint(self, *, training: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "model_type": "physics_residual_ridge",
            "schema_version": self.schema_version,
            "dataset_sha256": self.dataset_sha256,
            "feature_names": list(self.feature_names),
            "forbidden_input_fields": list(FORBIDDEN_INPUT_FIELDS),
            "ridge_lambda": self.ridge_lambda,
            "parameter_count": self.parameter_count,
            "normalizer": {"mean": self.normalizer.mean.tolist(), "scale": self.normalizer.scale.tolist()},
            "weights": self.weights.tolist(),
            "intercept": self.intercept.tolist(),
            "training": dict(training),
        }

    @classmethod
    def from_checkpoint(cls, payload: Mapping[str, Any]) -> "ResidualDynamicsModel":
        if payload.get("model_type") != "physics_residual_ridge":
            raise ContractValidationError("unsupported checkpoint model_type")
        if tuple(payload.get("feature_names", ())) != FEATURE_NAMES:
            raise ContractValidationError("checkpoint feature schema mismatch")
        normalizer = payload.get("normalizer")
        if not isinstance(normalizer, Mapping):
            raise ContractValidationError("checkpoint normalizer is missing")
        model = cls(
            weights=np.asarray(payload["weights"], dtype=np.float64),
            intercept=np.asarray(payload["intercept"], dtype=np.float64),
            normalizer=FeatureNormalizer(
                mean=np.asarray(normalizer["mean"], dtype=np.float64),
                scale=np.asarray(normalizer["scale"], dtype=np.float64),
            ),
            ridge_lambda=float(payload["ridge_lambda"]),
            dataset_sha256=str(payload["dataset_sha256"]),
        )
        if model.weights.shape != (len(FEATURE_NAMES), 2) or model.intercept.shape != (2,):
            raise ContractValidationError("checkpoint parameter shape mismatch")
        if (
            not np.isfinite(model.weights).all()
            or not np.isfinite(model.intercept).all()
            or not np.isfinite(model.normalizer.mean).all()
            or not np.isfinite(model.normalizer.scale).all()
            or np.any(model.normalizer.scale <= 0)
            or not math.isfinite(model.ridge_lambda)
            or model.ridge_lambda < 0
        ):
            raise ContractValidationError("checkpoint contains invalid numerical values")
        if len(model.dataset_sha256) != 64:
            raise ContractValidationError("checkpoint dataset_sha256 is invalid")
        try:
            int(model.dataset_sha256, 16)
        except ValueError as error:
            raise ContractValidationError("checkpoint dataset_sha256 is invalid") from error
        return model


@dataclass(frozen=True, slots=True)
class TrainingResult:
    model: ResidualDynamicsModel
    selection_trace: tuple[dict[str, float], ...]
    selected_validation_rmse_m: float
    train_rmse_m: float
    wall_time_s: float
    train_episode_ids: tuple[str, ...]
    validation_episode_ids: tuple[str, ...]
    test_episode_ids_used: tuple[str, ...] = ()


def _design(steps: Sequence[TrajectoryStep]) -> tuple[np.ndarray, np.ndarray]:
    return np.stack([feature_vector(step) for step in steps]), np.stack([residual_target(step) for step in steps])


def _fit_ridge(features: np.ndarray, targets: np.ndarray, normalizer: FeatureNormalizer, ridge_lambda: float, dataset_sha256: str) -> ResidualDynamicsModel:
    normalized = normalizer.transform(features)
    augmented = np.column_stack((np.ones(len(normalized)), normalized))
    penalty = np.eye(augmented.shape[1]) * ridge_lambda
    penalty[0, 0] = 0.0
    coefficients = np.linalg.solve(augmented.T @ augmented + penalty, augmented.T @ targets)
    return ResidualDynamicsModel(
        weights=coefficients[1:],
        intercept=coefficients[0],
        normalizer=normalizer,
        ridge_lambda=ridge_lambda,
        dataset_sha256=dataset_sha256,
    )


def fit_residual_dynamics_steps(
    steps: Sequence[TrajectoryStep], *, ridge_lambda: float, dataset_sha256: str
) -> ResidualDynamicsModel:
    """Fit a fixed-hyperparameter model to an explicit training-only sample."""
    if not steps:
        raise ContractValidationError("training steps must not be empty")
    if ridge_lambda < 0 or not math.isfinite(ridge_lambda):
        raise ContractValidationError("ridge_lambda must be finite and non-negative")
    features, targets = _design(steps)
    return _fit_ridge(
        features,
        targets,
        FeatureNormalizer.fit(features),
        ridge_lambda,
        dataset_sha256,
    )


def evaluate_learned_model(model: ResidualDynamicsModel, steps: Sequence[TrajectoryStep]) -> dict[str, Any]:
    errors: list[float] = []
    task_errors: dict[str, list[float]] = {"reach": [], "push": []}
    for step in steps:
        task = "push" if step.action.verb == "push_velocity" else "reach"
        entity_id = "object" if task == "push" else "robot"
        error = math.dist(model.predict_position(step), _position(step.next_state, entity_id))
        errors.append(error)
        task_errors[task].append(error)
    return {
        "step_count": len(errors),
        "rmse_m": math.sqrt(sum(error * error for error in errors) / len(errors)),
        "mae_m": sum(errors) / len(errors),
        "task_rmse_m": {
            task: math.sqrt(sum(error * error for error in values) / len(values))
            for task, values in task_errors.items() if values
        },
    }


def train_residual_dynamics(
    replay: ReplayDataset,
    *,
    ridge_candidates: Sequence[float] = (0.0, 1e-6, 1e-4, 1e-2, 1e-1, 1.0),
) -> TrainingResult:
    """Train on train only and select regularization on validation only."""
    if not ridge_candidates:
        raise ContractValidationError("at least one ridge candidate is required")
    start = time.perf_counter()
    train_steps = replay.steps("train")
    validation_steps = replay.steps("validation")
    train_features, train_targets = _design(train_steps)
    normalizer = FeatureNormalizer.fit(train_features)
    trace: list[dict[str, float]] = []
    candidates: list[ResidualDynamicsModel] = []
    for ridge_lambda in ridge_candidates:
        if ridge_lambda < 0 or not math.isfinite(ridge_lambda):
            raise ContractValidationError("ridge candidates must be finite and non-negative")
        model = _fit_ridge(train_features, train_targets, normalizer, ridge_lambda, replay.manifest.record_sha256)
        validation = evaluate_learned_model(model, validation_steps)
        trace.append({"ridge_lambda": float(ridge_lambda), "validation_rmse_m": validation["rmse_m"]})
        candidates.append(model)
    best_index = min(range(len(candidates)), key=lambda index: (trace[index]["validation_rmse_m"], trace[index]["ridge_lambda"]))
    selected = candidates[best_index]
    train_metrics = evaluate_learned_model(selected, train_steps)
    return TrainingResult(
        model=selected,
        selection_trace=tuple(trace),
        selected_validation_rmse_m=trace[best_index]["validation_rmse_m"],
        train_rmse_m=train_metrics["rmse_m"],
        wall_time_s=time.perf_counter() - start,
        train_episode_ids=replay.manifest.split_episode_ids["train"],
        validation_episode_ids=replay.manifest.split_episode_ids["validation"],
    )


def save_checkpoint(path: Path, model: ResidualDynamicsModel, *, training: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(model.to_checkpoint(training=training), indent=2) + "\n", encoding="utf-8")


def load_checkpoint(path: Path, *, expected_dataset_sha256: str | None = None) -> ResidualDynamicsModel:
    payload = json.loads(path.read_text(encoding="utf-8"))
    model = ResidualDynamicsModel.from_checkpoint(payload)
    if expected_dataset_sha256 is not None and model.dataset_sha256 != expected_dataset_sha256:
        raise ContractValidationError("checkpoint dataset lineage mismatch")
    return model
