"""Deterministic structured-state reach and push benchmark families."""

from __future__ import annotations

import math
import random
from dataclasses import replace
from typing import Any, Callable, Mapping, Sequence

from .contracts import (
    Action,
    Constraint,
    ConstraintKind,
    Entity,
    Observation,
    Outcome,
    State,
    TaskStatus,
    Uncertainty,
    UncertaintyKind,
)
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


BENCHMARK_VERSION = "0.1.0"


def _quantity(name: str, value: float | tuple[float, float], unit: str, dimension: Dimension, *, frame: str | None = None) -> Quantity:
    return Quantity(name=name, value=value, unit=unit, dimension=dimension, frame=frame)


def _distance(left: tuple[float, float], right: tuple[float, float]) -> float:
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(left, right, strict=True)))


def _entity_position(state: State, entity_id: str) -> tuple[float, float]:
    entity = next(item for item in state.entities if item.entity_id == entity_id)
    quantity = entity.properties["position"]
    assert isinstance(quantity, Quantity)
    value = quantity.si_value()
    assert isinstance(value, tuple) and len(value) == 2
    return (value[0], value[1])


def _action_velocity(action: Action) -> tuple[float, float]:
    quantity = action.parameters["velocity"]
    assert isinstance(quantity, Quantity)
    value = quantity.si_value()
    assert isinstance(value, tuple) and len(value) == 2
    return (value[0], value[1])


def _action_dt(action: Action) -> float:
    quantity = action.parameters["duration"]
    assert isinstance(quantity, Quantity)
    value = quantity.si_value()
    assert isinstance(value, float)
    return value


def _workspace_constraint() -> Constraint:
    return Constraint(
        constraint_id="workspace",
        kind=ConstraintKind.SAFETY,
        description="All benchmark positions remain inside the world-frame workspace.",
        parameters={
            "constraint_type": "workspace_box",
            "minimum": _quantity("minimum", (-1.0, -1.0), "m", Dimension.LENGTH, frame="world"),
            "maximum": _quantity("maximum", (1.0, 1.0), "m", Dimension.LENGTH, frame="world"),
        },
    )


def _embodiment(task_family: str) -> EmbodimentDescription:
    return EmbodimentDescription(
        embodiment_id=f"planar-{task_family}-v1",
        family="planar-point-robot",
        degrees_of_freedom=2,
        control_modes=("cartesian_velocity",),
        control_frequency_hz=10.0,
        action_frame="world",
        metadata={"workspace_unit": "m", "benchmark_version": BENCHMARK_VERSION},
    )


def _state(episode_id: str, step: int, task_family: str, actor_position: tuple[float, float], object_position: tuple[float, float] | None, timestamp: float) -> State:
    actor = Entity(
        entity_id="robot",
        entity_type="planar_robot",
        properties={"position": _quantity("robot_position", actor_position, "m", Dimension.LENGTH, frame="world")},
        capabilities=("cartesian_velocity", task_family),
    )
    entities = [actor]
    if object_position is not None:
        entities.append(
            Entity(
                entity_id="object",
                entity_type="rigid_block",
                properties={"position": _quantity("object_position", object_position, "m", Dimension.LENGTH, frame="world")},
            )
        )
    return State(
        state_id=f"{episode_id}:state:{step}",
        timestamp=timestamp,
        entities=tuple(entities),
        relations=(),
        quantities={"control_period": _quantity("control_period", 0.1, "s", Dimension.TIME)},
        constraints=(_workspace_constraint(),),
        actor_ids=("robot",),
        provenance=("worldmodel.synthetic-benchmark",),
    )


def _observation(state: State, episode_index: int, step: int, rng: random.Random) -> Observation:
    source_kind = "physical" if episode_index % 2 == 0 else "virtual"
    noisy = episode_index % 5 == 0
    masked = episode_index % 7 == 0 and step == 0
    quantities: dict[str, Any] = {}
    uncertainties: tuple[Uncertainty, ...] = ()
    missing_fields: tuple[str, ...] = ()
    confidence = 1.0
    controlled_id = "object" if any(entity.entity_id == "object" for entity in state.entities) else "robot"
    observed_entities: list[Entity] = []
    for entity in state.entities:
        properties = dict(entity.properties)
        position = properties.get("position")
        if noisy and isinstance(position, Quantity):
            value = position.si_value()
            assert isinstance(value, tuple)
            properties["position"] = _quantity(
                position.name,
                (value[0] + rng.gauss(0.0, 0.005), value[1] + rng.gauss(0.0, 0.005)),
                "m",
                Dimension.LENGTH,
                frame="world",
            )
        if masked and entity.entity_id == controlled_id:
            properties.pop("position", None)
        observed_entities.append(replace(entity, properties=properties))
    if masked:
        missing_fields = (f"entities.{controlled_id}.position",)
        confidence = 0.55
        uncertainties = (
            Uncertainty(
                kind=UncertaintyKind.MISSING,
                target=f"entities.{controlled_id}.position",
                confidence=confidence,
                description="Controlled entity position intentionally masked for partial-observation coverage.",
                source="synthetic-mask",
            ),
        )
    if noisy:
        confidence = min(confidence, 0.85)
        quantities["sensor_noise_std"] = _quantity("sensor_noise_std", 0.005, "m", Dimension.LENGTH)
    quantities["noise_draw"] = rng.gauss(0.0, 0.005) if noisy else 0.0
    return Observation(
        observation_id=f"{state.state_id}:observation",
        source=f"synthetic-{source_kind}-adapter",
        timestamp=state.timestamp,
        entities=tuple(observed_entities),
        quantities=quantities,
        confidence=confidence,
        missing_fields=missing_fields,
        uncertainties=uncertainties,
        adapter_metadata={"source_kind": source_kind, "frame": "world", "length_unit": "m"},
    )


def _action(episode_id: str, step: int, velocity: tuple[float, float], task_family: str) -> Action:
    targets = ("robot",) if task_family == "reach" else ("object",)
    return Action(
        action_id=f"{episode_id}:action:{step}",
        actor_id="robot",
        verb="cartesian_velocity" if task_family == "reach" else "push_velocity",
        target_ids=targets,
        parameters={
            "velocity": _quantity("command_velocity", velocity, "m/s", Dimension.VELOCITY, frame="world"),
            "duration": _quantity("duration", 0.1, "s", Dimension.TIME),
        },
    )


def _toward(origin: tuple[float, float], target: tuple[float, float], speed: float) -> tuple[float, float]:
    delta = (target[0] - origin[0], target[1] - origin[1])
    norm = _distance(origin, target)
    if norm == 0:
        return (0.0, 0.0)
    return (speed * delta[0] / norm, speed * delta[1] / norm)


def generate_benchmark(*, episodes_per_task: int = 18, horizon: int = 12, seed: int = 703) -> tuple[tuple[Trajectory, ...], DatasetManifest]:
    """Generate deterministic interventions across reach and contact-rich push."""
    if episodes_per_task < 3 or horizon < 2:
        raise ValueError("benchmark requires at least three episodes per task and horizon >= 2")
    trajectories: list[Trajectory] = []
    for task_family in ("reach", "push"):
        for episode_index in range(episodes_per_task):
            episode_seed = seed * 100_000 + (0 if task_family == "reach" else 50_000) + episode_index
            rng = random.Random(episode_seed)
            episode_id = f"{task_family}-{episode_index:04d}"
            robot_position = (rng.uniform(-0.6, -0.2), rng.uniform(-0.35, 0.35))
            object_position = None if task_family == "reach" else (robot_position[0] + rng.uniform(0.02, 0.07), robot_position[1] + rng.uniform(-0.025, 0.025))
            controlled = robot_position if task_family == "reach" else object_position
            assert controlled is not None
            target = (rng.uniform(0.2, 0.65), rng.uniform(-0.35, 0.35))
            contact_efficiency = rng.uniform(0.60, 0.92)
            state = _state(episode_id, 0, task_family, robot_position, object_position, 0.0)
            steps: list[TrajectoryStep] = []
            for step_index in range(horizon):
                controlled = _entity_position(state, "robot" if task_family == "reach" else "object")
                nominal_speed = rng.uniform(0.35, 0.8)
                velocity = _toward(controlled, target, nominal_speed)
                # Interventions ensure action diversity rather than passive demonstrations.
                if step_index % 4 == 3:
                    velocity = (velocity[0] + rng.uniform(-0.25, 0.25), velocity[1] + rng.uniform(-0.25, 0.25))
                action = _action(episode_id, step_index, velocity, task_family)
                dt = _action_dt(action)
                displacement = (velocity[0] * dt, velocity[1] * dt)
                old_robot = _entity_position(state, "robot")
                new_robot = (old_robot[0] + displacement[0], old_robot[1] + displacement[1])
                new_object = object_position
                if task_family == "push":
                    assert object_position is not None
                    in_contact = _distance(old_robot, object_position) <= 0.08
                    if in_contact:
                        new_object = (
                            object_position[0] + displacement[0] * contact_efficiency,
                            object_position[1] + displacement[1] * contact_efficiency,
                        )
                    object_position = new_object
                next_state = _state(episode_id, step_index + 1, task_family, new_robot, new_object, state.timestamp + dt)
                next_controlled = _entity_position(next_state, "robot" if task_family == "reach" else "object")
                distance = _distance(next_controlled, target)
                reached = distance <= 0.045
                final = reached or step_index == horizon - 1
                status = TaskStatus.COMPLETE if reached else (TaskStatus.FAILED if final else TaskStatus.INCOMPLETE)
                outcome = Outcome(
                    outcome_id=f"{episode_id}:outcome:{step_index}",
                    resulting_state=next_state,
                    task_status=status,
                    prediction_error={},
                    safety_status=TaskStatus.COMPLETE,
                    uncertainties=(),
                    lessons=("synthetic deterministic ground truth",),
                )
                observation = _observation(state, episode_index, step_index, rng)
                step = TrajectoryStep(
                    episode_id=episode_id,
                    step_index=step_index,
                    observation=observation,
                    prior_state=state,
                    action=action,
                    embodiment=_embodiment(task_family),
                    goal={"target_position": _quantity("target_position", target, "m", Dimension.LENGTH, frame="world")},
                    next_state=next_state,
                    reward=-distance,
                    outcome=outcome,
                    terminal=final,
                    observation_mask={"robot_position": True, "object_position": task_family == "push", "target_position": not bool(observation.missing_fields)},
                    quality_flags=tuple(flag for flag, enabled in (("partial_observation", bool(observation.missing_fields)), ("noisy_observation", episode_index % 5 == 0), ("intervention", step_index % 4 == 3)) if enabled),
                    execution_metadata={
                        "source_kind": observation.adapter_metadata["source_kind"],
                        "software_version": BENCHMARK_VERSION,
                        "configuration_id": f"{task_family}-planar-v1",
                        "random_seed": episode_seed,
                        "control_dt_s": dt,
                        "contact_efficiency": contact_efficiency if task_family == "push" else None,
                        "calibration_id": "synthetic-exact-v1",
                    },
                )
                steps.append(step)
                state = next_state
                if final:
                    break
            trajectories.append(Trajectory(episode_id=episode_id, task_family=task_family, steps=tuple(steps)))

    trajectories.sort(key=lambda item: item.episode_id)
    episode_ids = tuple(item.episode_id for item in trajectories)
    task_splits = {
        task: deterministic_episode_split(
            tuple(item.episode_id for item in trajectories if item.task_family == task),
            seed=seed + offset,
        )
        for task, offset in (("reach", 0), ("push", 1))
    }
    splits = {
        split: tuple(sorted(task_splits["reach"][split] + task_splits["push"][split]))
        for split in ("train", "validation", "test")
    }
    task_counts = {task: sum(item.task_family == task for item in trajectories) for task in ("reach", "push")}
    manifest = DatasetManifest(
        dataset_id="worldmodel-planar-reach-push",
        dataset_version="0.1.0",
        schema_id=f"worldmodel-trajectory/{DATASET_SCHEMA_VERSION}",
        generator="worldmodel.src.benchmarks.generate_benchmark",
        generator_version=BENCHMARK_VERSION,
        random_seed=seed,
        episode_ids=episode_ids,
        split_episode_ids=splits,
        task_counts=task_counts,
        record_sha256=records_sha256(trajectories),
        license="CC-BY-4.0",
        limitations=(
            "Synthetic planar point dynamics only.",
            "Push contact uses a scalar hidden efficiency, not rigid-body dynamics.",
            "This dataset cannot establish real-robot or sim-to-real performance.",
        ),
    )
    return tuple(trajectories), manifest


def persistence_baseline(step: TrajectoryStep) -> tuple[float, float]:
    target_id = "robot" if step.action.verb == "cartesian_velocity" else "object"
    return _entity_position(step.prior_state, target_id)


def analytical_baseline(step: TrajectoryStep) -> tuple[float, float]:
    """Kinematic prior; push deliberately assumes unit contact efficiency."""
    target_id = "robot" if step.action.verb == "cartesian_velocity" else "object"
    position = _entity_position(step.prior_state, target_id)
    velocity = _action_velocity(step.action)
    dt = _action_dt(step.action)
    return (position[0] + velocity[0] * dt, position[1] + velocity[1] * dt)


def evaluate_position_baseline(
    replay: ReplayDataset,
    split: str,
    predictor: Callable[[TrajectoryStep], tuple[float, float]],
) -> dict[str, Any]:
    errors: list[float] = []
    by_task: dict[str, list[float]] = {"reach": [], "push": []}
    for trajectory in replay.trajectories(split):
        target_id = "robot" if trajectory.task_family == "reach" else "object"
        for step in trajectory.steps:
            error = _distance(predictor(step), _entity_position(step.next_state, target_id))
            errors.append(error)
            by_task[trajectory.task_family].append(error)
    return {
        "split": split,
        "step_count": len(errors),
        "rmse_m": math.sqrt(sum(error * error for error in errors) / len(errors)),
        "mae_m": sum(errors) / len(errors),
        "task_rmse_m": {
            task: math.sqrt(sum(error * error for error in values) / len(values))
            for task, values in by_task.items() if values
        },
    }
