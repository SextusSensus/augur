"""Episode-bootstrap uncertainty, conformal calibration, and rollouts."""

from __future__ import annotations

import math
import random
import json
from dataclasses import dataclass, replace
from typing import Any, Sequence
from pathlib import Path

import numpy as np

from .contracts import ContractValidationError, Entity, State
from .datasets import ReplayDataset, Trajectory, TrajectoryStep
from .grounding import Quantity
from .learning import (
    FEATURE_NAMES,
    ResidualDynamicsModel,
    _action_vector,
    _position,
    feature_vector,
    fit_residual_dynamics_steps,
)


@dataclass(frozen=True, slots=True)
class DistributionShiftDetector:
    mean: np.ndarray
    scale: np.ndarray
    inverse_covariance: np.ndarray
    threshold: float

    @classmethod
    def fit(
        cls,
        train_steps: Sequence[TrajectoryStep],
        validation_steps: Sequence[TrajectoryStep],
        *,
        quantile: float = 0.99,
        covariance_shrinkage: float = 0.1,
    ) -> "DistributionShiftDetector":
        if not 0.5 < quantile < 1.0:
            raise ContractValidationError("shift quantile must be in (0.5, 1)")
        train = np.stack([feature_vector(step) for step in train_steps])
        mean = train.mean(axis=0)
        scale = train.std(axis=0)
        scale = np.where(scale < 1e-12, 1.0, scale)
        normalized = (train - mean) / scale
        covariance = np.cov(normalized, rowvar=False)
        covariance = (1.0 - covariance_shrinkage) * covariance + covariance_shrinkage * np.eye(covariance.shape[0])
        inverse = np.linalg.pinv(covariance)
        provisional = cls(mean=mean, scale=scale, inverse_covariance=inverse, threshold=1.0)
        validation_scores = sorted(provisional.score(step) for step in validation_steps)
        index = min(len(validation_scores) - 1, math.ceil(quantile * len(validation_scores)) - 1)
        return replace(provisional, threshold=max(validation_scores[index], 1e-6))

    def score_features(self, features: np.ndarray) -> float:
        centered = (features - self.mean) / self.scale
        squared = float(centered @ self.inverse_covariance @ centered)
        return math.sqrt(max(0.0, squared / len(FEATURE_NAMES)))

    def score(self, step: TrajectoryStep) -> float:
        return self.score_features(feature_vector(step))

    def is_shifted(self, step: TrajectoryStep) -> bool:
        return self.score(step) > self.threshold


@dataclass(frozen=True, slots=True)
class CalibratedPrediction:
    mean_position_m: tuple[float, float]
    member_positions_m: tuple[tuple[float, float], ...]
    raw_epistemic_std_m: float
    interval_radius_m: float
    ood_score: float
    ood_threshold: float
    shifted: bool


@dataclass(frozen=True, slots=True)
class RolloutPoint:
    episode_id: str
    task_family: str
    horizon: int
    mean_position_m: tuple[float, float]
    true_position_m: tuple[float, float]
    error_m: float
    raw_epistemic_std_m: float
    interval_radius_m: float
    covered: bool
    ood_score: float


@dataclass(frozen=True, slots=True)
class CalibratedDynamicsEnsemble:
    members: tuple[ResidualDynamicsModel, ...]
    detector: DistributionShiftDetector
    process_scale_by_task_m: dict[str, float]
    conformal_multiplier: float
    target_coverage: float
    dataset_sha256: str

    @property
    def parameter_count(self) -> int:
        return sum(member.parameter_count for member in self.members)

    def _distribution(
        self, step: TrajectoryStep, *, horizon: int = 1, member_states: Sequence[State] | None = None
    ) -> CalibratedPrediction:
        if horizon <= 0:
            raise ContractValidationError("horizon must be positive")
        if member_states is None:
            member_positions = tuple(member.predict_position(step) for member in self.members)
            detector_step = step
        else:
            if len(member_states) != len(self.members):
                raise ContractValidationError("member state count must match ensemble")
            member_positions = tuple(
                member.predict_position(replace(step, prior_state=state))
                for member, state in zip(self.members, member_states, strict=True)
            )
            detector_step = replace(step, prior_state=_mean_state(member_states, step))
        array = np.asarray(member_positions)
        mean = array.mean(axis=0)
        coordinate_variance = array.var(axis=0, ddof=1) if len(array) > 1 else np.zeros(2)
        epistemic_std = math.sqrt(float(coordinate_variance.sum()))
        task = "push" if step.action.verb == "push_velocity" else "reach"
        process = self.process_scale_by_task_m[task]
        base_radius = math.sqrt(epistemic_std**2 + horizon * process**2)
        score = self.detector.score(detector_step)
        inflation = max(1.0, score / self.detector.threshold)
        radius = self.conformal_multiplier * base_radius * inflation
        return CalibratedPrediction(
            mean_position_m=(float(mean[0]), float(mean[1])),
            member_positions_m=member_positions,
            raw_epistemic_std_m=epistemic_std,
            interval_radius_m=radius,
            ood_score=score,
            ood_threshold=self.detector.threshold,
            shifted=score > self.detector.threshold,
        )

    def predict(self, step: TrajectoryStep) -> CalibratedPrediction:
        return self._distribution(step)

    def rollout(self, trajectory: Trajectory) -> tuple[RolloutPoint, ...]:
        member_states = [trajectory.steps[0].prior_state for _ in self.members]
        points: list[RolloutPoint] = []
        for horizon, step in enumerate(trajectory.steps, start=1):
            distribution = self._distribution(step, horizon=horizon, member_states=member_states)
            member_states = [
                _advance_state(state, step, position, suffix=f"member-{index}-h{horizon}")
                for index, (state, position) in enumerate(
                    zip(member_states, distribution.member_positions_m, strict=True)
                )
            ]
            target_id = "object" if trajectory.task_family == "push" else "robot"
            true_position = _position(step.next_state, target_id)
            error = math.dist(distribution.mean_position_m, true_position)
            points.append(
                RolloutPoint(
                    episode_id=trajectory.episode_id,
                    task_family=trajectory.task_family,
                    horizon=horizon,
                    mean_position_m=distribution.mean_position_m,
                    true_position_m=true_position,
                    error_m=error,
                    raw_epistemic_std_m=distribution.raw_epistemic_std_m,
                    interval_radius_m=distribution.interval_radius_m,
                    covered=error <= distribution.interval_radius_m,
                    ood_score=distribution.ood_score,
                )
            )
        return tuple(points)


def _replace_position(entity: Entity, position: tuple[float, float]) -> Entity:
    quantity = entity.properties.get("position")
    if not isinstance(quantity, Quantity):
        raise ContractValidationError("rollout entity lacks typed position")
    return replace(entity, properties={**entity.properties, "position": replace(quantity, value=position)})


def _advance_state(state: State, step: TrajectoryStep, controlled_position: tuple[float, float], *, suffix: str) -> State:
    velocity, duration = _action_vector(step.action)
    task = "push" if step.action.verb == "push_velocity" else "reach"
    entities: list[Entity] = []
    for entity in state.entities:
        if task == "reach" and entity.entity_id == "robot":
            entities.append(_replace_position(entity, controlled_position))
        elif task == "push" and entity.entity_id == "object":
            entities.append(_replace_position(entity, controlled_position))
        elif task == "push" and entity.entity_id == "robot":
            robot = _position(state, "robot")
            entities.append(_replace_position(entity, (robot[0] + velocity[0] * duration, robot[1] + velocity[1] * duration)))
        else:
            entities.append(entity)
    return replace(
        state,
        state_id=f"{state.state_id}:rollout:{suffix}",
        timestamp=state.timestamp + duration,
        entities=tuple(entities),
        provenance=state.provenance + ("learned-autoregressive-rollout",),
    )


def _mean_state(states: Sequence[State], step: TrajectoryStep) -> State:
    reference = states[0]
    entities: list[Entity] = []
    for entity in reference.entities:
        positions = np.asarray([_position(state, entity.entity_id) for state in states])
        mean = positions.mean(axis=0)
        entities.append(_replace_position(entity, (float(mean[0]), float(mean[1]))))
    return replace(reference, state_id=f"{reference.state_id}:ensemble-mean", entities=tuple(entities))


def _bootstrap_models(
    replay: ReplayDataset, *, member_count: int, ridge_lambda: float, seed: int
) -> tuple[ResidualDynamicsModel, ...]:
    if member_count < 3:
        raise ContractValidationError("at least three ensemble members are required")
    train_trajectories = replay.trajectories("train")
    by_task = {
        task: [trajectory for trajectory in train_trajectories if trajectory.task_family == task]
        for task in ("reach", "push")
    }
    models: list[ResidualDynamicsModel] = []
    for member_index in range(member_count):
        rng = random.Random(seed + member_index)
        sampled: list[Trajectory] = []
        for trajectories in by_task.values():
            sampled.extend(rng.choice(trajectories) for _ in range(len(trajectories)))
        steps = tuple(step for trajectory in sampled for step in trajectory.steps)
        models.append(
            fit_residual_dynamics_steps(
                steps,
                ridge_lambda=ridge_lambda,
                dataset_sha256=replay.manifest.record_sha256,
            )
        )
    return tuple(models)


def _process_scales(models: Sequence[ResidualDynamicsModel], steps: Sequence[TrajectoryStep]) -> dict[str, float]:
    errors: dict[str, list[float]] = {"reach": [], "push": []}
    for step in steps:
        positions = np.asarray([model.predict_position(step) for model in models])
        mean = positions.mean(axis=0)
        task = "push" if step.action.verb == "push_velocity" else "reach"
        target_id = "object" if task == "push" else "robot"
        errors[task].append(math.dist(mean, _position(step.next_state, target_id)))
    return {
        task: max(1e-6, math.sqrt(sum(error * error for error in values) / len(values)))
        for task, values in errors.items()
    }


def _conformal_quantile(values: Sequence[float], coverage: float) -> float:
    if not values or not 0.5 < coverage < 1.0:
        raise ContractValidationError("conformal calibration requires values and coverage in (0.5, 1)")
    ordered = sorted(values)
    rank = min(len(ordered), math.ceil((len(ordered) + 1) * coverage))
    return max(1.0, ordered[rank - 1])


def train_calibrated_ensemble(
    replay: ReplayDataset,
    *,
    ridge_lambda: float,
    member_count: int = 9,
    seed: int = 9001,
    target_coverage: float = 0.9,
) -> CalibratedDynamicsEnsemble:
    """Fit bootstrap members on train and conformal scale on validation."""
    models = _bootstrap_models(replay, member_count=member_count, ridge_lambda=ridge_lambda, seed=seed)
    process_scales = _process_scales(models, replay.steps("train"))
    detector = DistributionShiftDetector.fit(replay.steps("train"), replay.steps("validation"))
    provisional = CalibratedDynamicsEnsemble(
        members=models,
        detector=detector,
        process_scale_by_task_m=process_scales,
        conformal_multiplier=1.0,
        target_coverage=target_coverage,
        dataset_sha256=replay.manifest.record_sha256,
    )
    ratios: list[float] = []
    for trajectory in replay.trajectories("validation"):
        for point in provisional.rollout(trajectory):
            task_scale = process_scales[point.task_family]
            base = math.sqrt(point.raw_epistemic_std_m**2 + point.horizon * task_scale**2)
            ratios.append(point.error_m / max(base, 1e-12))
    multiplier = _conformal_quantile(ratios, target_coverage)
    return replace(provisional, conformal_multiplier=multiplier)


def evaluate_rollouts(
    ensemble: CalibratedDynamicsEnsemble, trajectories: Sequence[Trajectory]
) -> dict[str, Any]:
    points = [point for trajectory in trajectories for point in ensemble.rollout(trajectory)]
    horizons = sorted({point.horizon for point in points})
    by_horizon: dict[str, dict[str, float | int]] = {}
    for horizon in horizons:
        selected = [point for point in points if point.horizon == horizon]
        by_horizon[str(horizon)] = {
            "count": len(selected),
            "rmse_m": math.sqrt(sum(point.error_m**2 for point in selected) / len(selected)),
            "coverage": sum(point.covered for point in selected) / len(selected),
            "mean_interval_radius_m": sum(point.interval_radius_m for point in selected) / len(selected),
            "mean_epistemic_std_m": sum(point.raw_epistemic_std_m for point in selected) / len(selected),
        }
    return {
        "point_count": len(points),
        "overall_rmse_m": math.sqrt(sum(point.error_m**2 for point in points) / len(points)),
        "overall_coverage": sum(point.covered for point in points) / len(points),
        "mean_interval_radius_m": sum(point.interval_radius_m for point in points) / len(points),
        "by_horizon": by_horizon,
    }


def evaluate_rollout_baseline(
    trajectories: Sequence[Trajectory], *, mode: str
) -> dict[str, Any]:
    """Evaluate persistence or open-loop analytical displacement over horizons."""
    if mode not in {"persistence", "analytical"}:
        raise ContractValidationError("rollout baseline mode must be persistence or analytical")
    errors_by_horizon: dict[int, list[float]] = {}
    all_errors: list[float] = []
    for trajectory in trajectories:
        target_id = "object" if trajectory.task_family == "push" else "robot"
        initial = _position(trajectory.steps[0].prior_state, target_id)
        prediction = initial
        for horizon, step in enumerate(trajectory.steps, start=1):
            if mode == "analytical":
                velocity, duration = _action_vector(step.action)
                prediction = (
                    prediction[0] + velocity[0] * duration,
                    prediction[1] + velocity[1] * duration,
                )
            error = math.dist(prediction, _position(step.next_state, target_id))
            errors_by_horizon.setdefault(horizon, []).append(error)
            all_errors.append(error)
    return {
        "mode": mode,
        "point_count": len(all_errors),
        "overall_rmse_m": math.sqrt(sum(error**2 for error in all_errors) / len(all_errors)),
        "by_horizon_rmse_m": {
            str(horizon): math.sqrt(sum(error**2 for error in values) / len(values))
            for horizon, values in sorted(errors_by_horizon.items())
        },
    }


def save_ensemble_checkpoint(
    path: Path,
    ensemble: CalibratedDynamicsEnsemble,
    *,
    training: dict[str, Any],
) -> None:
    payload = {
        "model_type": "calibrated_bootstrap_residual_ensemble",
        "schema_version": "1.0",
        "dataset_sha256": ensemble.dataset_sha256,
        "target_coverage": ensemble.target_coverage,
        "conformal_multiplier": ensemble.conformal_multiplier,
        "process_scale_by_task_m": ensemble.process_scale_by_task_m,
        "parameter_count": ensemble.parameter_count,
        "detector": {
            "mean": ensemble.detector.mean.tolist(),
            "scale": ensemble.detector.scale.tolist(),
            "inverse_covariance": ensemble.detector.inverse_covariance.tolist(),
            "threshold": ensemble.detector.threshold,
        },
        "members": [member.to_checkpoint(training={}) for member in ensemble.members],
        "training": training,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def load_ensemble_checkpoint(
    path: Path, *, expected_dataset_sha256: str | None = None
) -> CalibratedDynamicsEnsemble:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("model_type") != "calibrated_bootstrap_residual_ensemble":
        raise ContractValidationError("unsupported ensemble checkpoint model_type")
    dataset_sha256 = str(payload.get("dataset_sha256", ""))
    if expected_dataset_sha256 is not None and dataset_sha256 != expected_dataset_sha256:
        raise ContractValidationError("ensemble checkpoint dataset lineage mismatch")
    members = tuple(
        ResidualDynamicsModel.from_checkpoint(member) for member in payload.get("members", ())
    )
    if len(members) < 3 or any(member.dataset_sha256 != dataset_sha256 for member in members):
        raise ContractValidationError("ensemble members are missing or have inconsistent lineage")
    detector_payload = payload.get("detector")
    if not isinstance(detector_payload, dict):
        raise ContractValidationError("ensemble shift detector is missing")
    detector = DistributionShiftDetector(
        mean=np.asarray(detector_payload["mean"], dtype=np.float64),
        scale=np.asarray(detector_payload["scale"], dtype=np.float64),
        inverse_covariance=np.asarray(detector_payload["inverse_covariance"], dtype=np.float64),
        threshold=float(detector_payload["threshold"]),
    )
    dimension = len(FEATURE_NAMES)
    if (
        detector.mean.shape != (dimension,)
        or detector.scale.shape != (dimension,)
        or detector.inverse_covariance.shape != (dimension, dimension)
        or not np.isfinite(detector.mean).all()
        or not np.isfinite(detector.scale).all()
        or not np.isfinite(detector.inverse_covariance).all()
        or np.any(detector.scale <= 0)
        or not math.isfinite(detector.threshold)
        or detector.threshold <= 0
    ):
        raise ContractValidationError("ensemble shift detector is numerically invalid")
    process_scales = {
        str(task): float(value)
        for task, value in payload.get("process_scale_by_task_m", {}).items()
    }
    if set(process_scales) != {"reach", "push"} or any(
        not math.isfinite(value) or value <= 0 for value in process_scales.values()
    ):
        raise ContractValidationError("ensemble process scales are invalid")
    multiplier = float(payload.get("conformal_multiplier", 0.0))
    coverage = float(payload.get("target_coverage", 0.0))
    if not math.isfinite(multiplier) or multiplier < 1 or not 0.5 < coverage < 1.0:
        raise ContractValidationError("ensemble calibration parameters are invalid")
    return CalibratedDynamicsEnsemble(
        members=members,
        detector=detector,
        process_scale_by_task_m=process_scales,
        conformal_multiplier=multiplier,
        target_coverage=coverage,
        dataset_sha256=dataset_sha256,
    )
