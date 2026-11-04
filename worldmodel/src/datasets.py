"""Versioned trajectory, manifest, split, and replay substrate.

The records deliberately retain canonical contracts and scientific provenance.
Tensorization belongs to a later training adapter; this module is the source of
semantic truth for datasets used by the world-action core.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .contracts import (
    Action,
    Constraint,
    Contract,
    ContractValidationError,
    Observation,
    Outcome,
    State,
    TaskStatus,
    _jsonable,
    _require_mapping,
    _require_nonnegative,
    _require_probability,
    _require_text,
)
from .grounding import Dimension, Quantity


DATASET_SCHEMA_VERSION = "1.0"
SPLIT_NAMES = ("train", "validation", "test")


@dataclass(frozen=True, slots=True)
class EmbodimentDescription(Contract):
    embodiment_id: str
    family: str
    degrees_of_freedom: int
    control_modes: tuple[str, ...]
    control_frequency_hz: float
    action_frame: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        super(EmbodimentDescription, self).__post_init__()
        _require_text(self.embodiment_id, "embodiment_id")
        _require_text(self.family, "family")
        if isinstance(self.degrees_of_freedom, bool) or self.degrees_of_freedom <= 0:
            raise ContractValidationError("degrees_of_freedom must be a positive integer")
        if not self.control_modes:
            raise ContractValidationError("control_modes must not be empty")
        for mode in self.control_modes:
            _require_text(mode, "control mode")
        _require_nonnegative(self.control_frequency_hz, "control_frequency_hz")
        if self.control_frequency_hz == 0:
            raise ContractValidationError("control_frequency_hz must be positive")
        _require_text(self.action_frame, "action_frame")
        _require_mapping(self.metadata, "metadata")
        _jsonable(self.metadata, "metadata")


@dataclass(frozen=True, slots=True)
class TrajectoryStep(Contract):
    episode_id: str
    step_index: int
    observation: Observation
    prior_state: State
    action: Action
    embodiment: EmbodimentDescription
    goal: Mapping[str, Any]
    next_state: State
    reward: float
    outcome: Outcome
    terminal: bool
    observation_mask: Mapping[str, bool]
    quality_flags: tuple[str, ...]
    execution_metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        super(TrajectoryStep, self).__post_init__()
        _require_text(self.episode_id, "episode_id")
        if isinstance(self.step_index, bool) or not isinstance(self.step_index, int) or self.step_index < 0:
            raise ContractValidationError("step_index must be a non-negative integer")
        if not isinstance(self.observation, Observation):
            raise ContractValidationError("observation must be an Observation")
        if not isinstance(self.prior_state, State) or not isinstance(self.next_state, State):
            raise ContractValidationError("prior_state and next_state must be State contracts")
        if not isinstance(self.action, Action):
            raise ContractValidationError("action must be an Action")
        if not isinstance(self.embodiment, EmbodimentDescription):
            raise ContractValidationError("embodiment must be an EmbodimentDescription")
        if not isinstance(self.outcome, Outcome):
            raise ContractValidationError("outcome must be an Outcome")
        if self.next_state.timestamp <= self.prior_state.timestamp:
            raise ContractValidationError("next_state timestamp must advance")
        if self.observation.timestamp != self.prior_state.timestamp:
            raise ContractValidationError("observation and prior_state timestamps must match")
        if self.outcome.resulting_state != self.next_state:
            raise ContractValidationError("outcome resulting_state must equal next_state")
        if self.action.actor_id not in self.prior_state.actor_ids:
            raise ContractValidationError("action actor must exist in prior_state")
        entity_ids = {entity.entity_id for entity in self.prior_state.entities}
        if any(target not in entity_ids for target in self.action.target_ids):
            raise ContractValidationError("action target must exist in prior_state")
        velocity = self.action.parameters.get("velocity")
        duration = self.action.parameters.get("duration")
        if not isinstance(velocity, Quantity) or velocity.dimension is not Dimension.VELOCITY:
            raise ContractValidationError("trajectory action velocity must be a typed velocity Quantity")
        if velocity.frame != self.embodiment.action_frame:
            raise ContractValidationError("action velocity frame must match the embodiment action frame")
        if not isinstance(duration, Quantity) or duration.dimension is not Dimension.TIME or duration.is_vector:
            raise ContractValidationError("trajectory action duration must be a scalar time Quantity")
        for state in (self.prior_state, self.next_state):
            for entity in state.entities:
                position = entity.properties.get("position")
                if position is not None and (
                    not isinstance(position, Quantity)
                    or position.dimension is not Dimension.LENGTH
                    or position.frame != self.embodiment.action_frame
                ):
                    raise ContractValidationError("entity positions must be length Quantities in the action frame")
        adapter_frame = self.observation.adapter_metadata.get("frame")
        if adapter_frame is not None and adapter_frame != self.embodiment.action_frame:
            raise ContractValidationError("observation frame must match the embodiment action frame")
        _require_mapping(self.goal, "goal")
        if not self.goal:
            raise ContractValidationError("goal must not be empty")
        _jsonable(self.goal, "goal")
        if isinstance(self.reward, bool) or not isinstance(self.reward, (int, float)):
            raise ContractValidationError("reward must be numeric")
        _require_mapping(self.observation_mask, "observation_mask")
        if any(not isinstance(value, bool) for value in self.observation_mask.values()):
            raise ContractValidationError("observation_mask values must be boolean")
        for flag in self.quality_flags:
            _require_text(flag, "quality flag")
        _require_mapping(self.execution_metadata, "execution_metadata")
        required = {"source_kind", "software_version", "configuration_id", "random_seed", "control_dt_s"}
        missing = required - set(self.execution_metadata)
        if missing:
            raise ContractValidationError(f"execution_metadata missing {sorted(missing)}")
        _jsonable(self.execution_metadata, "execution_metadata")
        dt = self.execution_metadata["control_dt_s"]
        _require_nonnegative(dt, "control_dt_s")
        if dt == 0 or abs((self.next_state.timestamp - self.prior_state.timestamp) - dt) > 1e-9:
            raise ContractValidationError("control_dt_s must equal the state time increment")
        if self.terminal != (self.outcome.task_status is not TaskStatus.INCOMPLETE):
            raise ContractValidationError("terminal must agree with outcome task_status")


@dataclass(frozen=True, slots=True)
class Trajectory(Contract):
    episode_id: str
    task_family: str
    steps: tuple[TrajectoryStep, ...]

    def __post_init__(self) -> None:
        super(Trajectory, self).__post_init__()
        _require_text(self.episode_id, "episode_id")
        _require_text(self.task_family, "task_family")
        if not self.steps:
            raise ContractValidationError("trajectory must contain steps")
        if any(step.episode_id != self.episode_id for step in self.steps):
            raise ContractValidationError("all steps must belong to the trajectory episode")
        if tuple(step.step_index for step in self.steps) != tuple(range(len(self.steps))):
            raise ContractValidationError("step indices must be contiguous and zero based")
        if any(left.next_state != right.prior_state for left, right in zip(self.steps, self.steps[1:])):
            raise ContractValidationError("trajectory state continuity is broken")
        if any(step.terminal for step in self.steps[:-1]):
            raise ContractValidationError("only the final step may be terminal")


@dataclass(frozen=True, slots=True)
class DatasetManifest(Contract):
    dataset_id: str
    dataset_version: str
    schema_id: str
    generator: str
    generator_version: str
    random_seed: int
    episode_ids: tuple[str, ...]
    split_episode_ids: Mapping[str, tuple[str, ...]]
    task_counts: Mapping[str, int]
    record_sha256: str
    license: str
    limitations: tuple[str, ...]

    def __post_init__(self) -> None:
        super(DatasetManifest, self).__post_init__()
        object.__setattr__(self, "episode_ids", tuple(self.episode_ids))
        object.__setattr__(
            self,
            "split_episode_ids",
            {name: tuple(values) for name, values in self.split_episode_ids.items()},
        )
        object.__setattr__(self, "limitations", tuple(self.limitations))
        for value, name in ((self.dataset_id, "dataset_id"), (self.dataset_version, "dataset_version"),
                            (self.schema_id, "schema_id"), (self.generator, "generator"),
                            (self.generator_version, "generator_version"), (self.license, "license")):
            _require_text(value, name)
        if not self.episode_ids or len(set(self.episode_ids)) != len(self.episode_ids):
            raise ContractValidationError("episode_ids must be non-empty and unique")
        if set(self.split_episode_ids) != set(SPLIT_NAMES):
            raise ContractValidationError(f"split names must be {SPLIT_NAMES}")
        flattened = [episode for split in SPLIT_NAMES for episode in self.split_episode_ids[split]]
        if len(flattened) != len(set(flattened)):
            raise ContractValidationError("episodes must not leak across splits")
        if set(flattened) != set(self.episode_ids):
            raise ContractValidationError("split episodes must exactly cover the dataset")
        if any(not self.split_episode_ids[name] for name in SPLIT_NAMES):
            raise ContractValidationError("every split must contain at least one episode")
        if len(self.record_sha256) != 64:
            raise ContractValidationError("record_sha256 must be a SHA-256 hex digest")
        int(self.record_sha256, 16)
        if not self.task_counts or any(count <= 0 for count in self.task_counts.values()):
            raise ContractValidationError("task_counts must be positive")


def deterministic_episode_split(
    episode_ids: Sequence[str], *, seed: int, ratios: tuple[float, float, float] = (0.7, 0.15, 0.15)
) -> dict[str, tuple[str, ...]]:
    """Split whole episodes reproducibly, preventing temporal transition leakage."""
    if len(episode_ids) < 3 or len(set(episode_ids)) != len(episode_ids):
        raise ContractValidationError("at least three unique episodes are required")
    if len(ratios) != 3 or any(ratio <= 0 for ratio in ratios) or abs(sum(ratios) - 1.0) > 1e-9:
        raise ContractValidationError("split ratios must be three positive values summing to one")
    ordered = sorted(episode_ids)
    random.Random(seed).shuffle(ordered)
    n = len(ordered)
    train_end = max(1, min(n - 2, round(n * ratios[0])))
    validation_end = max(train_end + 1, min(n - 1, train_end + round(n * ratios[1])))
    return {
        "train": tuple(sorted(ordered[:train_end])),
        "validation": tuple(sorted(ordered[train_end:validation_end])),
        "test": tuple(sorted(ordered[validation_end:])),
    }


def canonical_records_json(trajectories: Sequence[Trajectory]) -> str:
    return json.dumps([trajectory.to_dict() for trajectory in trajectories], sort_keys=True, separators=(",", ":"))


def records_sha256(trajectories: Sequence[Trajectory]) -> str:
    return hashlib.sha256(canonical_records_json(trajectories).encode("utf-8")).hexdigest()


class ReplayDataset:
    """Immutable, split-aware view over validated trajectory records."""

    def __init__(self, trajectories: Sequence[Trajectory], manifest: DatasetManifest) -> None:
        self._trajectories = tuple(trajectories)
        self.manifest = manifest
        identifiers = tuple(trajectory.episode_id for trajectory in self._trajectories)
        if identifiers != manifest.episode_ids:
            raise ContractValidationError("manifest episode order does not match records")
        if records_sha256(self._trajectories) != manifest.record_sha256:
            raise ContractValidationError("dataset records fail manifest checksum")

    def trajectories(self, split: str) -> tuple[Trajectory, ...]:
        if split not in SPLIT_NAMES:
            raise ContractValidationError(f"unknown split {split!r}")
        selected = set(self.manifest.split_episode_ids[split])
        return tuple(item for item in self._trajectories if item.episode_id in selected)

    def steps(self, split: str, *, task_family: str | None = None) -> tuple[TrajectoryStep, ...]:
        return tuple(
            step
            for trajectory in self.trajectories(split)
            if task_family is None or trajectory.task_family == task_family
            for step in trajectory.steps
        )

    def sample(self, split: str, count: int, *, seed: int) -> tuple[TrajectoryStep, ...]:
        population = self.steps(split)
        if count <= 0 or count > len(population):
            raise ContractValidationError("sample count must be within the split size")
        return tuple(random.Random(seed).sample(population, count))


def save_dataset(directory: Path, trajectories: Sequence[Trajectory], manifest: DatasetManifest) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "records.json").write_text(
        json.dumps([item.to_dict() for item in trajectories], indent=2) + "\n", encoding="utf-8"
    )
    (directory / "manifest.json").write_text(json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")


def load_dataset(directory: Path) -> ReplayDataset:
    records = json.loads((directory / "records.json").read_text(encoding="utf-8"))
    manifest_payload = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    trajectories = tuple(Trajectory.from_dict(item) for item in records)
    manifest = DatasetManifest.from_dict(manifest_payload)
    return ReplayDataset(trajectories, manifest)
