"""Cross-embodiment benchmark, learned transfer model, and process adapter."""

from __future__ import annotations

import json
import math
import random
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .benchmarks import (
    _action,
    _action_dt,
    _distance,
    _entity_position,
    _observation,
    _quantity,
    _state,
    _toward,
)
from .contracts import ContractValidationError, Outcome, State, TaskStatus
from .datasets import (
    DATASET_SCHEMA_VERSION,
    DatasetManifest,
    EmbodimentDescription,
    ReplayDataset,
    Trajectory,
    TrajectoryStep,
    deterministic_episode_split,
    records_sha256,
)
from .grounding import Dimension, Quantity
from .learning import FEATURE_NAMES, FeatureNormalizer, _action_vector, _position, feature_vector, residual_target


TRANSFER_BENCHMARK_VERSION = "0.2.0"
TRANSFER_FEATURE_NAMES = FEATURE_NAMES + (
    "actuator_gain",
    "payload_ratio",
    "gain_command_dx_m",
    "gain_command_dy_m",
    "push_payload_command_dx_m",
    "push_payload_command_dy_m",
    "push_gain_payload_command_dx_m",
    "push_gain_payload_command_dy_m",
)


@dataclass(frozen=True, slots=True)
class EmbodimentFamilySpec:
    embodiment_id: str
    actuator_gain: float
    payload_ratio: float
    contact_efficiency_center: float
    contact_efficiency_half_range: float = 0.04

    def __post_init__(self) -> None:
        if not self.embodiment_id or not all(
            math.isfinite(value) and value > 0
            for value in (
                self.actuator_gain,
                self.payload_ratio,
                self.contact_efficiency_center,
                self.contact_efficiency_half_range,
            )
        ):
            raise ContractValidationError("embodiment family specification is invalid")
        if self.contact_efficiency_center + self.contact_efficiency_half_range > 1.0:
            raise ContractValidationError("contact efficiency must remain at most one")


DEFAULT_EMBODIMENT_FAMILIES = (
    EmbodimentFamilySpec("source-light", 1.05, 0.50, 0.86),
    EmbodimentFamilySpec("source-medium", 0.90, 1.00, 0.72),
    EmbodimentFamilySpec("target-heavy", 0.75, 1.50, 0.58),
)


def _transfer_embodiment(task_family: str, spec: EmbodimentFamilySpec) -> EmbodimentDescription:
    return EmbodimentDescription(
        embodiment_id=spec.embodiment_id,
        family="planar-point-robot",
        degrees_of_freedom=2,
        control_modes=("cartesian_velocity",),
        control_frequency_hz=10.0,
        action_frame="world",
        metadata={
            "task_family": task_family,
            "actuator_gain": spec.actuator_gain,
            "payload_ratio": spec.payload_ratio,
            "benchmark_version": TRANSFER_BENCHMARK_VERSION,
            "known_parameter_semantics": ["actuator_gain", "payload_ratio"],
        },
    )


def generate_transfer_benchmark(
    *,
    families: Sequence[EmbodimentFamilySpec] = DEFAULT_EMBODIMENT_FAMILIES,
    episodes_per_task: int = 18,
    horizon: int = 12,
    seed: int = 1103,
) -> tuple[tuple[Trajectory, ...], DatasetManifest]:
    if len(families) < 3 or episodes_per_task < 3 or horizon < 2:
        raise ContractValidationError("transfer benchmark needs three families, three episodes per task, and horizon >= 2")
    if len({spec.embodiment_id for spec in families}) != len(families):
        raise ContractValidationError("embodiment identifiers must be unique")
    trajectories: list[Trajectory] = []
    for family_index, spec in enumerate(families):
        for task_family in ("reach", "push"):
            for episode_index in range(episodes_per_task):
                episode_seed = seed * 1_000_000 + family_index * 100_000 + (0 if task_family == "reach" else 50_000) + episode_index
                rng = random.Random(episode_seed)
                episode_id = f"{spec.embodiment_id}-{task_family}-{episode_index:04d}"
                robot_position = (rng.uniform(-0.6, -0.2), rng.uniform(-0.35, 0.35))
                object_position = None if task_family == "reach" else (
                    robot_position[0] + rng.uniform(0.02, 0.07),
                    robot_position[1] + rng.uniform(-0.025, 0.025),
                )
                controlled = robot_position if task_family == "reach" else object_position
                assert controlled is not None
                target = (rng.uniform(0.2, 0.65), rng.uniform(-0.35, 0.35))
                contact_efficiency = rng.uniform(
                    spec.contact_efficiency_center - spec.contact_efficiency_half_range,
                    spec.contact_efficiency_center + spec.contact_efficiency_half_range,
                )
                state = _state(episode_id, 0, task_family, robot_position, object_position, 0.0)
                steps: list[TrajectoryStep] = []
                for step_index in range(horizon):
                    controlled = _entity_position(state, "robot" if task_family == "reach" else "object")
                    velocity = _toward(controlled, target, rng.uniform(0.35, 0.8))
                    if step_index % 4 == 3:
                        velocity = (
                            velocity[0] + rng.uniform(-0.25, 0.25),
                            velocity[1] + rng.uniform(-0.25, 0.25),
                        )
                    action = _action(episode_id, step_index, velocity, task_family)
                    duration = _action_dt(action)
                    displacement = (
                        velocity[0] * duration * spec.actuator_gain,
                        velocity[1] * duration * spec.actuator_gain,
                    )
                    old_robot = _entity_position(state, "robot")
                    new_robot = (old_robot[0] + displacement[0], old_robot[1] + displacement[1])
                    new_object = object_position
                    if task_family == "push":
                        assert object_position is not None
                        if _distance(old_robot, object_position) <= 0.08:
                            new_object = (
                                object_position[0] + displacement[0] * contact_efficiency,
                                object_position[1] + displacement[1] * contact_efficiency,
                            )
                        object_position = new_object
                    next_state = _state(
                        episode_id,
                        step_index + 1,
                        task_family,
                        new_robot,
                        new_object,
                        state.timestamp + duration,
                    )
                    next_controlled = _entity_position(
                        next_state, "robot" if task_family == "reach" else "object"
                    )
                    distance = _distance(next_controlled, target)
                    reached = distance <= 0.045
                    final = reached or step_index == horizon - 1
                    status = TaskStatus.COMPLETE if reached else (
                        TaskStatus.FAILED if final else TaskStatus.INCOMPLETE
                    )
                    outcome = Outcome(
                        outcome_id=f"{episode_id}:outcome:{step_index}",
                        resulting_state=next_state,
                        task_status=status,
                        prediction_error={},
                        safety_status=TaskStatus.COMPLETE,
                        uncertainties=(),
                        lessons=("cross-embodiment synthetic ground truth",),
                    )
                    observation = _observation(state, episode_index, step_index, rng)
                    step = TrajectoryStep(
                        episode_id=episode_id,
                        step_index=step_index,
                        observation=observation,
                        prior_state=state,
                        action=action,
                        embodiment=_transfer_embodiment(task_family, spec),
                        goal={
                            "target_position": _quantity(
                                "target_position", target, "m", Dimension.LENGTH, frame="world"
                            )
                        },
                        next_state=next_state,
                        reward=-distance,
                        outcome=outcome,
                        terminal=final,
                        observation_mask={
                            "robot_position": True,
                            "object_position": task_family == "push",
                            "target_position": not bool(observation.missing_fields),
                        },
                        quality_flags=tuple(
                            flag
                            for flag, enabled in (
                                ("partial_observation", bool(observation.missing_fields)),
                                ("noisy_observation", episode_index % 5 == 0),
                                ("intervention", step_index % 4 == 3),
                                ("cross_embodiment", True),
                            )
                            if enabled
                        ),
                        execution_metadata={
                            "source_kind": observation.adapter_metadata["source_kind"],
                            "software_version": TRANSFER_BENCHMARK_VERSION,
                            "configuration_id": f"{spec.embodiment_id}-{task_family}-v1",
                            "random_seed": episode_seed,
                            "control_dt_s": duration,
                            "contact_efficiency": contact_efficiency if task_family == "push" else None,
                            "actuator_gain_ground_truth": spec.actuator_gain,
                            "calibration_id": "cross-embodiment-synthetic-v1",
                        },
                    )
                    steps.append(step)
                    state = next_state
                    if final:
                        break
                trajectories.append(
                    Trajectory(
                        episode_id=episode_id,
                        task_family=task_family,
                        steps=tuple(steps),
                    )
                )
    trajectories.sort(key=lambda item: item.episode_id)
    split_parts: dict[str, list[str]] = {name: [] for name in ("train", "validation", "test")}
    for family_index, spec in enumerate(families):
        for task_index, task in enumerate(("reach", "push")):
            identifiers = tuple(
                trajectory.episode_id
                for trajectory in trajectories
                if trajectory.steps[0].embodiment.embodiment_id == spec.embodiment_id
                and trajectory.task_family == task
            )
            split = deterministic_episode_split(
                identifiers,
                seed=seed + family_index * 10 + task_index,
            )
            for name, values in split.items():
                split_parts[name].extend(values)
    splits = {name: tuple(sorted(values)) for name, values in split_parts.items()}
    episode_ids = tuple(trajectory.episode_id for trajectory in trajectories)
    task_counts = {
        f"{spec.embodiment_id}/{task}": sum(
            trajectory.task_family == task
            and trajectory.steps[0].embodiment.embodiment_id == spec.embodiment_id
            for trajectory in trajectories
        )
        for spec in families
        for task in ("reach", "push")
    }
    manifest = DatasetManifest(
        dataset_id="worldmodel-cross-embodiment-planar",
        dataset_version=TRANSFER_BENCHMARK_VERSION,
        schema_id=f"worldmodel-trajectory/{DATASET_SCHEMA_VERSION}",
        generator="worldmodel.src.transfer.generate_transfer_benchmark",
        generator_version=TRANSFER_BENCHMARK_VERSION,
        random_seed=seed,
        episode_ids=episode_ids,
        split_episode_ids=splits,
        task_counts=task_counts,
        record_sha256=records_sha256(trajectories),
        license="CC-BY-4.0",
        limitations=(
            "Synthetic planar embodiment families only.",
            "Known embodiment descriptors follow a designed linear relation to dynamics.",
            "External process adapter is not a third-party simulator or real hardware.",
        ),
    )
    return tuple(trajectories), manifest


def transfer_feature_vector(step: TrajectoryStep, *, conditioned: bool = True) -> np.ndarray:
    base = feature_vector(step)
    if not conditioned:
        return base
    metadata = step.embodiment.metadata
    gain = metadata.get("actuator_gain")
    payload = metadata.get("payload_ratio")
    if not isinstance(gain, (int, float)) or not isinstance(payload, (int, float)):
        raise ContractValidationError("embodiment actuator_gain and payload_ratio must be numeric")
    velocity, duration = _action_vector(step.action)
    command = (velocity[0] * duration, velocity[1] * duration)
    is_push = float(step.action.verb == "push_velocity")
    additions = np.asarray(
        (
            gain,
            payload,
            gain * command[0],
            gain * command[1],
            is_push * payload * command[0],
            is_push * payload * command[1],
            is_push * gain * payload * command[0],
            is_push * gain * payload * command[1],
        ),
        dtype=np.float64,
    )
    return np.concatenate((base, additions))


@dataclass(frozen=True, slots=True)
class EmbodimentResidualModel:
    weights: np.ndarray
    intercept: np.ndarray
    normalizer: FeatureNormalizer
    ridge_lambda: float
    conditioned: bool
    dataset_sha256: str

    @property
    def parameter_count(self) -> int:
        return int(self.weights.size + self.intercept.size)

    @property
    def feature_names(self) -> tuple[str, ...]:
        return TRANSFER_FEATURE_NAMES if self.conditioned else FEATURE_NAMES

    def predict_position(self, step: TrajectoryStep) -> tuple[float, float]:
        target_id = "object" if step.action.verb == "push_velocity" else "robot"
        current = np.asarray(_position(step.prior_state, target_id))
        velocity, duration = _action_vector(step.action)
        analytical = current + np.asarray(velocity) * duration
        features = transfer_feature_vector(step, conditioned=self.conditioned)
        residual = self.normalizer.transform(features) @ self.weights + self.intercept
        prediction = analytical + residual
        return (float(prediction[0]), float(prediction[1]))

    def to_checkpoint(self, *, training: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "model_type": "embodiment_conditioned_residual_ridge",
            "schema_version": "1.0",
            "conditioned": self.conditioned,
            "dataset_sha256": self.dataset_sha256,
            "ridge_lambda": self.ridge_lambda,
            "feature_names": list(self.feature_names),
            "parameter_count": self.parameter_count,
            "normalizer": {
                "mean": self.normalizer.mean.tolist(),
                "scale": self.normalizer.scale.tolist(),
            },
            "weights": self.weights.tolist(),
            "intercept": self.intercept.tolist(),
            "training": dict(training),
        }


def fit_embodiment_model(
    steps: Sequence[TrajectoryStep],
    *,
    ridge_lambda: float,
    conditioned: bool,
    dataset_sha256: str,
) -> EmbodimentResidualModel:
    if not steps or ridge_lambda < 0 or not math.isfinite(ridge_lambda):
        raise ContractValidationError("transfer training sample or ridge lambda is invalid")
    features = np.stack(
        [transfer_feature_vector(step, conditioned=conditioned) for step in steps]
    )
    targets = np.stack([residual_target(step) for step in steps])
    normalizer = FeatureNormalizer.fit(features)
    normalized = normalizer.transform(features)
    augmented = np.column_stack((np.ones(len(normalized)), normalized))
    penalty = np.eye(augmented.shape[1]) * ridge_lambda
    penalty[0, 0] = 0.0
    coefficients = np.linalg.pinv(augmented.T @ augmented + penalty) @ (
        augmented.T @ targets
    )
    return EmbodimentResidualModel(
        weights=coefficients[1:],
        intercept=coefficients[0],
        normalizer=normalizer,
        ridge_lambda=ridge_lambda,
        conditioned=conditioned,
        dataset_sha256=dataset_sha256,
    )


def evaluate_embodiment_model(
    model: EmbodimentResidualModel, steps: Sequence[TrajectoryStep]
) -> dict[str, Any]:
    errors: list[float] = []
    by_task: dict[str, list[float]] = {"reach": [], "push": []}
    for step in steps:
        task = "push" if step.action.verb == "push_velocity" else "reach"
        target_id = "object" if task == "push" else "robot"
        error = math.dist(model.predict_position(step), _position(step.next_state, target_id))
        errors.append(error)
        by_task[task].append(error)
    return {
        "step_count": len(errors),
        "rmse_m": math.sqrt(sum(error**2 for error in errors) / len(errors)),
        "mae_m": sum(errors) / len(errors),
        "task_rmse_m": {
            task: math.sqrt(sum(error**2 for error in values) / len(values))
            for task, values in by_task.items()
            if values
        },
    }


def select_embodiment_model(
    train_steps: Sequence[TrajectoryStep],
    validation_steps: Sequence[TrajectoryStep],
    *,
    conditioned: bool,
    dataset_sha256: str,
    ridge_candidates: Sequence[float],
) -> tuple[EmbodimentResidualModel, tuple[dict[str, float], ...]]:
    candidates: list[EmbodimentResidualModel] = []
    trace: list[dict[str, float]] = []
    for ridge_lambda in ridge_candidates:
        model = fit_embodiment_model(
            train_steps,
            ridge_lambda=ridge_lambda,
            conditioned=conditioned,
            dataset_sha256=dataset_sha256,
        )
        validation = evaluate_embodiment_model(model, validation_steps)
        candidates.append(model)
        trace.append(
            {
                "ridge_lambda": ridge_lambda,
                "validation_rmse_m": validation["rmse_m"],
            }
        )
    selected_index = min(
        range(len(candidates)),
        key=lambda index: (
            trace[index]["validation_rmse_m"],
            trace[index]["ridge_lambda"],
        ),
    )
    return candidates[selected_index], tuple(trace)


def steps_for(
    replay: ReplayDataset,
    split: str,
    embodiment_ids: Sequence[str],
) -> tuple[TrajectoryStep, ...]:
    selected = set(embodiment_ids)
    return tuple(
        step
        for step in replay.steps(split)
        if step.embodiment.embodiment_id in selected
    )


def save_embodiment_checkpoint(
    path: Path,
    model: EmbodimentResidualModel,
    *,
    training: Mapping[str, Any],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(model.to_checkpoint(training=training), indent=2) + "\n",
        encoding="utf-8",
    )


def load_embodiment_checkpoint(
    path: Path,
    *,
    expected_dataset_sha256: str | None = None,
) -> EmbodimentResidualModel:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("model_type") != "embodiment_conditioned_residual_ridge":
        raise ContractValidationError("unsupported transfer checkpoint model_type")
    conditioned = bool(payload.get("conditioned"))
    expected_features = TRANSFER_FEATURE_NAMES if conditioned else FEATURE_NAMES
    if tuple(payload.get("feature_names", ())) != expected_features:
        raise ContractValidationError("transfer checkpoint feature schema mismatch")
    dataset_sha256 = str(payload.get("dataset_sha256", ""))
    if expected_dataset_sha256 is not None and dataset_sha256 != expected_dataset_sha256:
        raise ContractValidationError("transfer checkpoint dataset lineage mismatch")
    normalizer_payload = payload.get("normalizer")
    if not isinstance(normalizer_payload, Mapping):
        raise ContractValidationError("transfer checkpoint normalizer is missing")
    model = EmbodimentResidualModel(
        weights=np.asarray(payload["weights"], dtype=np.float64),
        intercept=np.asarray(payload["intercept"], dtype=np.float64),
        normalizer=FeatureNormalizer(
            mean=np.asarray(normalizer_payload["mean"], dtype=np.float64),
            scale=np.asarray(normalizer_payload["scale"], dtype=np.float64),
        ),
        ridge_lambda=float(payload["ridge_lambda"]),
        conditioned=conditioned,
        dataset_sha256=dataset_sha256,
    )
    dimension = len(expected_features)
    if (
        model.weights.shape != (dimension, 2)
        or model.intercept.shape != (2,)
        or model.normalizer.mean.shape != (dimension,)
        or model.normalizer.scale.shape != (dimension,)
        or not np.isfinite(model.weights).all()
        or not np.isfinite(model.intercept).all()
        or not np.isfinite(model.normalizer.mean).all()
        or not np.isfinite(model.normalizer.scale).all()
        or np.any(model.normalizer.scale <= 0)
        or not math.isfinite(model.ridge_lambda)
        or model.ridge_lambda < 0
        or len(dataset_sha256) != 64
    ):
        raise ContractValidationError("transfer checkpoint shape or numerics are invalid")
    try:
        int(dataset_sha256, 16)
    except ValueError as error:
        raise ContractValidationError("transfer checkpoint dataset hash is invalid") from error
    return model


class ExternalSimulatorAdapter:
    """JSON-lines adapter to a process-isolated reference simulator."""

    def __init__(self, script_path: Path) -> None:
        self.script_path = script_path.resolve()
        if not self.script_path.is_file():
            raise ContractValidationError("external simulator script does not exist")
        self._process: subprocess.Popen[str] | None = None
        self._state_template: State | None = None
        self._task_family: str | None = None

    def start(self, step: TrajectoryStep) -> dict[str, Any]:
        if self._process is not None:
            raise ContractValidationError("external simulator is already running")
        self._process = subprocess.Popen(
            [sys.executable, str(self.script_path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._state_template = step.prior_state
        self._task_family = "push" if step.action.verb == "push_velocity" else "reach"
        payload = {
            "op": "init",
            "task_family": self._task_family,
            "robot_position_m": _position(step.prior_state, "robot"),
            "object_position_m": (
                _position(step.prior_state, "object")
                if self._task_family == "push"
                else None
            ),
            "actuator_gain": step.embodiment.metadata["actuator_gain"],
            "contact_efficiency": step.execution_metadata["contact_efficiency"],
            "workspace_bounds_m": [[-1.0, -1.0], [1.0, 1.0]],
            # The benchmark's intervention steps perturb a nominal 0.8 m/s
            # command, so the boundary must admit the generated 1.2 m/s envelope.
            "max_speed_m_s": 1.2,
        }
        return self._request(payload)

    def step(self, action: Any) -> State:
        if self._process is None or self._state_template is None or self._task_family is None:
            raise ContractValidationError("external simulator is not initialized")
        velocity, duration = _action_vector(action)
        response = self._request(
            {
                "op": "step",
                "velocity_m_s": velocity,
                "duration_s": duration,
            }
        )
        if response.get("status") == "unsafe":
            reason = response.get("reason", "unspecified")
            raise ContractValidationError(f"external simulator rejected unsafe action: {reason}")
        positions = response["state"]
        entities = []
        for entity in self._state_template.entities:
            position = positions.get(f"{entity.entity_id}_position_m")
            if position is None:
                entities.append(entity)
                continue
            quantity = entity.properties["position"]
            entities.append(
                replace(
                    entity,
                    properties={
                        **entity.properties,
                        "position": replace(quantity, value=tuple(position)),
                    },
                )
            )
        self._state_template = replace(
            self._state_template,
            state_id=f"{self._state_template.state_id}:external:{response['step_index']}",
            timestamp=float(response["time_s"]),
            entities=tuple(entities),
            provenance=self._state_template.provenance + ("external-json-simulator",),
        )
        return self._state_template

    def close(self) -> None:
        if self._process is None:
            return
        try:
            self._request({"op": "shutdown"})
        finally:
            self._process.wait(timeout=5)
            self._process = None

    def _request(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if self._process is None or self._process.stdin is None or self._process.stdout is None:
            raise ContractValidationError("external simulator process is unavailable")
        self._process.stdin.write(json.dumps(payload) + "\n")
        self._process.stdin.flush()
        line = self._process.stdout.readline()
        if not line:
            stderr = self._process.stderr.read() if self._process.stderr is not None else ""
            raise ContractValidationError(f"external simulator terminated: {stderr.strip()}")
        response = json.loads(line)
        if not isinstance(response, dict) or response.get("ok") is not True:
            raise ContractValidationError(f"external simulator error: {response}")
        return response
