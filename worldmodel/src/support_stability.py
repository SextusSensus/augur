"""Source-only robust scale and topological persistence selection."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .causal_transport import COORDINATES
from .contracts import ContractValidationError
from .sealed_evaluation import canonical

ROW_KEYS = {"context_id", "session_id", "context"}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _finite(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ContractValidationError(f"{label} must be finite numeric")
    return float(value)


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _distance(left: tuple[float, ...], right: tuple[float, ...], scales: tuple[float, ...]) -> float:
    return math.sqrt(sum(((a - b) / scale) ** 2 for a, b, scale in zip(left, right, scales)))


def _component_count(vectors: list[tuple[float, ...]], scales: tuple[float, ...], radius: float) -> int:
    labels = [-1] * len(vectors)
    components = 0
    for start in range(len(vectors)):
        if labels[start] >= 0:
            continue
        labels[start] = components
        stack = [start]
        while stack:
            current = stack.pop()
            for other in range(len(vectors)):
                if labels[other] < 0 and _distance(vectors[current], vectors[other], scales) <= radius:
                    labels[other] = components
                    stack.append(other)
        components += 1
    return components


def select_parameters(
    source_rows: Sequence[Mapping],
    source_dataset_sha256: str,
    radius_grid: Sequence[float],
    *,
    minimum_neighbors: int = 4,
    minimum_sessions: int = 4,
) -> dict:
    if not _hex(source_dataset_sha256, 64) or not isinstance(source_rows, Sequence) or isinstance(source_rows, (str, bytes)) or len(source_rows) < 120:
        raise ContractValidationError("stability source dataset is invalid")
    if hashlib.sha256(canonical(source_rows)).hexdigest() != source_dataset_sha256:
        raise ContractValidationError("stability source dataset identity differs")
    if not isinstance(radius_grid, Sequence) or isinstance(radius_grid, (str, bytes)) or len(radius_grid) < 5:
        raise ContractValidationError("radius grid is too small")
    grid = [_finite(value, "radius grid value") for value in radius_grid]
    if any(value <= 0.0 for value in grid) or grid != sorted(set(grid)):
        raise ContractValidationError("radius grid must be strictly increasing and positive")
    if isinstance(minimum_neighbors, bool) or not isinstance(minimum_neighbors, int) or minimum_neighbors < 4:
        raise ContractValidationError("minimum neighbors must be at least four")
    if isinstance(minimum_sessions, bool) or not isinstance(minimum_sessions, int) or minimum_sessions < 3:
        raise ContractValidationError("minimum sessions must be at least three")

    sessions = defaultdict(list)
    seen = set()
    vectors = []
    for row in source_rows:
        if not isinstance(row, Mapping) or set(row) != ROW_KEYS:
            raise ContractValidationError("stability source row schema is invalid")
        if not _hex(row["context_id"], 16) or row["context_id"] in seen or not isinstance(row["session_id"], str) or not row["session_id"]:
            raise ContractValidationError("stability source identity is invalid")
        seen.add(row["context_id"])
        context = row["context"]
        if not isinstance(context, Mapping) or set(context) != set(COORDINATES):
            raise ContractValidationError("stability context coordinates differ")
        vector = tuple(_finite(context[name], name) for name in COORDINATES)
        if any(value < 0.0 for value in vector):
            raise ContractValidationError("stability coordinates must be nonnegative")
        vectors.append(vector)
        sessions[row["session_id"]].append(vector)
    if len(sessions) < minimum_sessions or min(map(len, sessions.values())) < 20:
        raise ContractValidationError("insufficient populated source sessions")

    session_iqrs = defaultdict(list)
    for session_vectors in sessions.values():
        for index, name in enumerate(COORDINATES):
            values = [vector[index] for vector in session_vectors]
            spread = _quantile(values, 0.75) - _quantile(values, 0.25)
            if spread <= 0.0:
                raise ContractValidationError("session coordinate spread is degenerate")
            session_iqrs[name].append(spread)
    scale_map = {name: _quantile(session_iqrs[name], 0.5) for name in COORDINATES}
    scales = tuple(scale_map[name] for name in COORDINATES)

    session_names = sorted(sessions)
    grid_audit = []
    stable = []
    for radius in grid:
        full_count = _component_count(vectors, scales, radius)
        fold_counts = []
        for held_out in session_names:
            fold_vectors = [
                vector for session, members in sessions.items() if session != held_out for vector in members
            ]
            fold_counts.append(_component_count(fold_vectors, scales, radius))
        is_stable = full_count >= 2 and all(count == full_count for count in fold_counts)
        grid_audit.append({"radius": radius, "full_components": full_count, "leave_one_session_out_components": fold_counts, "stable": is_stable})
        stable.append(is_stable)

    plateaus = []
    index = 0
    while index < len(grid):
        if not stable[index]:
            index += 1
            continue
        count = grid_audit[index]["full_components"]
        end = index
        while end + 1 < len(grid) and stable[end + 1] and grid_audit[end + 1]["full_components"] == count:
            end += 1
        if end > index:
            plateaus.append((math.log(grid[end] / grid[index]), index, end, count))
        index = end + 1
    if not plateaus:
        raise ContractValidationError("no persistent nontrivial topology plateau exists")
    _, start, end, component_count = max(plateaus, key=lambda item: (item[0], item[2] - item[1], -item[1]))
    midpoint = (math.log(grid[start]) + math.log(grid[end])) / 2.0
    selected_index = min(range(start, end + 1), key=lambda i: (abs(math.log(grid[i]) - midpoint), i))
    connectivity_radius = grid[selected_index]

    kth_distances = []
    for point_index, vector in enumerate(vectors):
        distances = sorted(
            _distance(vector, other, scales) for other_index, other in enumerate(vectors) if other_index != point_index
        )
        kth_distances.append(distances[minimum_neighbors - 1])
    support_radius = 1.05 * max(kth_distances)
    selection = {
        "schema_version": "worldmodel-source-only-topology-stability/1.0",
        "source_dataset_sha256": source_dataset_sha256,
        "sessions": session_names,
        "source_records": len(source_rows),
        "coordinate_scales": scale_map,
        "radius_grid": grid,
        "grid_audit": grid_audit,
        "selected_plateau": {"start_radius": grid[start], "end_radius": grid[end], "components": component_count},
        "connectivity_radius": connectivity_radius,
        "support_radius": support_radius,
        "minimum_neighbors": minimum_neighbors,
        "query_records_read": 0,
        "target_labels_read": 0,
        "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False},
    }
    selection["selection_id"] = _identity(selection, "selection_id")
    return selection


def activate(*_):
    raise ContractValidationError("topology stability selection cannot authorize activation")


__all__ = ["activate", "select_parameters"]
