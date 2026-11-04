"""Strict, reasoning-only adapter for pinned LeRobot vector trajectories."""

from __future__ import annotations

import hashlib
import math
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from .contracts import ContractValidationError


REQUIRED_COLUMNS = (
    "observation.state",
    "observation.environment_state",
    "action",
    "episode_index",
    "frame_index",
    "timestamp",
    "next.reward",
    "next.done",
    "next.success",
    "index",
    "task_index",
)


@dataclass(frozen=True, slots=True)
class ExternalSource:
    dataset_id: str
    revision: str
    relative_path: str
    url: str
    sha256: str
    license: str
    expected_bytes: int
    expected_episodes: int
    expected_frames: int
    fps: float


@dataclass(frozen=True, slots=True)
class VectorTransitions:
    agent: np.ndarray
    environment: np.ndarray
    action: np.ndarray
    next_agent: np.ndarray
    next_environment: np.ndarray
    episode: np.ndarray
    frame: np.ndarray
    timestamp: np.ndarray
    split: np.ndarray

    def subset(self, name: str) -> "VectorTransitions":
        mask = self.split == name
        return VectorTransitions(
            *(getattr(self, field)[mask] for field in (
                "agent", "environment", "action", "next_agent", "next_environment",
                "episode", "frame", "timestamp", "split"
            ))
        )


def validate_split_episode_ids(split_episode_ids: Mapping[str, list[int]], expected: set[int]) -> None:
    if set(split_episode_ids) != {"train", "validation", "test"}:
        raise ContractValidationError("episode splits must be train, validation, and test")
    sets = {name: set(values) for name, values in split_episode_ids.items()}
    if any(sets[a] & sets[b] for a, b in (
        ("train", "validation"), ("train", "test"), ("validation", "test")
    )):
        raise ContractValidationError("episode split leakage detected")
    if set().union(*sets.values()) != expected:
        raise ContractValidationError("episode splits must cover every episode exactly once")


def source_from_config(payload: Mapping[str, Any]) -> ExternalSource:
    required = {field.name for field in ExternalSource.__dataclass_fields__.values()}
    if set(payload) != required:
        raise ContractValidationError(
            f"external source fields must be exactly {sorted(required)}"
        )
    source = ExternalSource(**payload)
    for name in ("dataset_id", "revision", "relative_path", "url", "sha256", "license"):
        value = getattr(source, name)
        if not isinstance(value, str) or not value.strip():
            raise ContractValidationError(f"source.{name} must be non-empty")
    if source.license != "Apache-2.0":
        raise ContractValidationError("source license must match the declared Apache-2.0 license")
    if len(source.sha256) != 64 or any(c not in "0123456789abcdef" for c in source.sha256):
        raise ContractValidationError("source sha256 must be lowercase hexadecimal")
    if min(source.expected_bytes, source.expected_episodes, source.expected_frames) <= 0:
        raise ContractValidationError("source expected counts must be positive")
    if source.fps != 10.0:
        raise ContractValidationError("this pinned adapter requires the declared 10 Hz source")
    return source


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def acquire_source(source: ExternalSource, cache_path: Path) -> Path:
    """Download only when absent, then enforce pinned size and content identity."""
    cache_path = cache_path.resolve()
    if not cache_path.exists():
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = cache_path.with_suffix(cache_path.suffix + ".partial")
        try:
            urllib.request.urlretrieve(source.url, temporary)
            temporary.replace(cache_path)
        finally:
            if temporary.exists():
                temporary.unlink()
    if cache_path.stat().st_size != source.expected_bytes:
        raise ContractValidationError("external source byte size does not match pinned provenance")
    if sha256_file(cache_path) != source.sha256:
        raise ContractValidationError("external source checksum does not match pinned provenance")
    return cache_path


def _read_parquet(path: Path) -> dict[str, list[Any]]:
    try:
        import pyarrow.parquet as parquet
    except ImportError as exc:  # pragma: no cover - environment-specific refusal
        raise ContractValidationError(
            "Parquet onboarding requires the optional dependency pyarrow>=21"
        ) from exc
    table = parquet.read_table(path)
    if tuple(table.column_names) != REQUIRED_COLUMNS:
        raise ContractValidationError("external dataset columns or order do not match the pinned schema")
    return {name: table[name].to_pylist() for name in REQUIRED_COLUMNS}


def _matrix(values: list[Any], width: int, label: str) -> np.ndarray:
    if any(not isinstance(row, list) or len(row) != width for row in values):
        raise ContractValidationError(f"{label} must contain length-{width} vectors")
    try:
        result = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ContractValidationError(f"{label} must be numeric") from exc
    if result.shape != (len(values), width) or not np.isfinite(result).all():
        raise ContractValidationError(f"{label} must contain only finite vectors")
    return result


def build_transitions(
    columns: Mapping[str, list[Any]],
    *,
    expected_frames: int,
    expected_episodes: int,
    fps: float,
) -> tuple[VectorTransitions, dict[str, Any]]:
    if tuple(columns) != REQUIRED_COLUMNS:
        raise ContractValidationError("columns do not match the pinned LeRobot schema")
    lengths = {len(value) for value in columns.values()}
    if lengths != {expected_frames}:
        raise ContractValidationError("column lengths do not match expected frame count")
    agent = _matrix(columns["observation.state"], 2, "observation.state")
    environment = _matrix(columns["observation.environment_state"], 16, "observation.environment_state")
    action = _matrix(columns["action"], 2, "action")
    episode = np.asarray(columns["episode_index"], dtype=np.int64)
    frame = np.asarray(columns["frame_index"], dtype=np.int64)
    timestamp = np.asarray(columns["timestamp"], dtype=np.float64)
    reward = np.asarray(columns["next.reward"], dtype=np.float64)
    task = np.asarray(columns["task_index"], dtype=np.int64)
    if not np.isfinite(timestamp).all() or not np.isfinite(reward).all():
        raise ContractValidationError("timestamps and rewards must be finite")
    episodes = np.unique(episode)
    if len(episodes) != expected_episodes or not np.array_equal(episodes, np.arange(expected_episodes)):
        raise ContractValidationError("episode identifiers must be contiguous and match provenance")
    if set(np.unique(task)) != {0}:
        raise ContractValidationError("pinned source must contain exactly task_index 0")
    boundaries = np.flatnonzero(episode[1:] != episode[:-1]) + 1
    starts = np.r_[0, boundaries]
    ends = np.r_[boundaries, len(episode)]
    tolerance = 2e-5
    for start, end in zip(starts, ends):
        count = end - start
        if not np.array_equal(frame[start:end], np.arange(count)):
            raise ContractValidationError("frame_index must be contiguous within every episode")
        expected_time = np.arange(count, dtype=np.float64) / fps
        if not np.allclose(timestamp[start:end], expected_time, atol=tolerance, rtol=0.0):
            raise ContractValidationError("timestamp must be continuous at the declared frame rate")
    train_end = int(len(episodes) * 0.70)
    validation_end = int(len(episodes) * 0.85)
    episode_split = {
        int(identifier): ("train" if i < train_end else "validation" if i < validation_end else "test")
        for i, identifier in enumerate(episodes)
    }
    keep = episode[1:] == episode[:-1]
    current_indices = np.flatnonzero(keep)
    next_indices = current_indices + 1
    split = np.asarray([episode_split[int(value)] for value in episode[current_indices]], dtype="U10")
    result = VectorTransitions(
        agent[current_indices], environment[current_indices], action[current_indices],
        agent[next_indices], environment[next_indices], episode[current_indices], frame[current_indices],
        timestamp[current_indices], split,
    )
    split_episode_ids = {
        name: [identifier for identifier, assigned in episode_split.items() if assigned == name]
        for name in ("train", "validation", "test")
    }
    validate_split_episode_ids(split_episode_ids, {int(value) for value in episodes})
    dynamic = np.linalg.norm(result.next_environment - result.environment, axis=1) > 1e-6
    report = {
        "frames": len(episode),
        "episodes": len(episodes),
        "transitions": len(result.episode),
        "split_episode_counts": {key: len(value) for key, value in split_episode_ids.items()},
        "split_transition_counts": {name: int(np.sum(split == name)) for name in split_episode_ids},
        "dynamic_transition_counts": {
            name: int(np.sum(dynamic & (split == name))) for name in split_episode_ids
        },
        "visual_fields_read": [],
        "coordinate_semantics": "source-native ordered 2-D keypoints; no SI-unit claim",
    }
    return result, report


def load_pinned_transitions(source: ExternalSource, cache_path: Path) -> tuple[VectorTransitions, dict[str, Any]]:
    path = acquire_source(source, cache_path)
    transitions, report = build_transitions(
        _read_parquet(path), expected_frames=source.expected_frames,
        expected_episodes=source.expected_episodes, fps=source.fps,
    )
    return transitions, {
        **report,
        "dataset_id": source.dataset_id,
        "revision": source.revision,
        "relative_path": source.relative_path,
        "license": source.license,
        "source_sha256": sha256_file(path),
        "source_bytes": path.stat().st_size,
    }


__all__ = [
    "ExternalSource", "REQUIRED_COLUMNS", "VectorTransitions", "acquire_source",
    "build_transitions", "load_pinned_transitions", "sha256_file", "source_from_config",
    "validate_split_episode_ids",
]
