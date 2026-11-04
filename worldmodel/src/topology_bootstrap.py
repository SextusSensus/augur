"""Deterministic source-session cluster bootstrap for topology parameters."""
from __future__ import annotations

import hashlib
import math
import random
from collections import Counter, defaultdict
from typing import Mapping, Sequence

from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .support_stability import select_parameters


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _interval(values: list[float], confidence: float) -> list[float]:
    tail = (1.0 - confidence) / 2.0
    return [_quantile(values, tail), _quantile(values, 1.0 - tail)]


def bootstrap_uncertainty(
    baseline_selection: Mapping,
    source_rows: Sequence[Mapping],
    source_dataset_sha256: str,
    radius_grid: Sequence[float],
    *,
    replicates: int = 32,
    seed: int = 194,
    confidence: float = 0.95,
) -> dict:
    if not isinstance(baseline_selection, Mapping) or baseline_selection.get("schema_version") != "worldmodel-source-only-topology-stability/1.0":
        raise ContractValidationError("baseline topology selection schema is invalid")
    if baseline_selection.get("selection_id") != _identity(baseline_selection, "selection_id"):
        raise ContractValidationError("baseline topology selection identity differs")
    if not _hex(source_dataset_sha256, 64) or hashlib.sha256(canonical(source_rows)).hexdigest() != source_dataset_sha256:
        raise ContractValidationError("bootstrap source dataset identity differs")
    if baseline_selection.get("source_dataset_sha256") != source_dataset_sha256:
        raise ContractValidationError("bootstrap source and baseline are misbound")
    if isinstance(replicates, bool) or not isinstance(replicates, int) or not 32 <= replicates <= 256:
        raise ContractValidationError("bootstrap replicates must be in [32, 256]")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ContractValidationError("bootstrap seed is invalid")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0.80 <= confidence < 1.0:
        raise ContractValidationError("bootstrap confidence is invalid")
    recomputed = select_parameters(
        source_rows, source_dataset_sha256, radius_grid,
        minimum_neighbors=baseline_selection["minimum_neighbors"],
    )
    if recomputed != baseline_selection:
        raise ContractValidationError("baseline selection does not reproduce from source")

    by_session = defaultdict(list)
    for row in source_rows:
        by_session[row["session_id"]].append(row)
    session_ids = sorted(by_session)
    rng = random.Random(seed)
    successful = []
    failures = []
    for replicate in range(replicates):
        draws = [rng.choice(session_ids) for _ in session_ids]
        sampled = []
        for slot, source_session in enumerate(draws):
            for record_index, row in enumerate(by_session[source_session]):
                token = f"bootstrap:{replicate}:{slot}:{row['context_id']}:{record_index}"
                sampled.append({
                    "context_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                    "session_id": f"bootstrap-slot-{slot}",
                    "context": dict(row["context"]),
                })
        sampled_sha = hashlib.sha256(canonical(sampled)).hexdigest()
        try:
            selection = select_parameters(
                sampled, sampled_sha, radius_grid,
                minimum_neighbors=baseline_selection["minimum_neighbors"],
            )
            successful.append(selection)
        except ContractValidationError as exc:
            failures.append({"replicate": replicate, "reason": str(exc)})

    if not successful:
        raise ContractValidationError("every cluster-bootstrap replicate failed")
    continuous = {
        name: [selection["coordinate_scales"][name] for selection in successful]
        for name in baseline_selection["coordinate_scales"]
    }
    continuous["connectivity_radius"] = [selection["connectivity_radius"] for selection in successful]
    continuous["support_radius"] = [selection["support_radius"] for selection in successful]
    intervals = {name: _interval(values, float(confidence)) for name, values in continuous.items()}
    baseline_values = dict(baseline_selection["coordinate_scales"])
    baseline_values["connectivity_radius"] = baseline_selection["connectivity_radius"]
    baseline_values["support_radius"] = baseline_selection["support_radius"]
    baseline_inside = {
        name: intervals[name][0] <= value <= intervals[name][1]
        for name, value in baseline_values.items()
    }
    baseline_components = baseline_selection["selected_plateau"]["components"]
    component_counts = [selection["selected_plateau"]["components"] for selection in successful]
    success_frequency = len(successful) / replicates
    topology_recovery_frequency = sum(value == baseline_components for value in component_counts) / replicates
    qualified = success_frequency >= 0.90 and topology_recovery_frequency >= 0.90 and all(baseline_inside.values())
    report = {
        "schema_version": "worldmodel-session-cluster-bootstrap-topology/1.0",
        "baseline_selection_id": baseline_selection["selection_id"],
        "source_dataset_sha256": source_dataset_sha256,
        "resampling_unit": "source_session",
        "replicates": replicates,
        "seed": seed,
        "confidence": float(confidence),
        "successful_replicates": len(successful),
        "failed_replicates": failures,
        "selection_success_frequency": success_frequency,
        "baseline_components": baseline_components,
        "component_count_distribution": {str(key): value for key, value in sorted(Counter(component_counts).items())},
        "topology_recovery_frequency": topology_recovery_frequency,
        "parameter_intervals": intervals,
        "baseline_inside_intervals": baseline_inside,
        "query_records_read": 0,
        "target_labels_read": 0,
        "qualified_for_analytical_stability_only": qualified,
        "blockers": [] if qualified else ["bootstrap_stability_gate_failed"],
        "authority": {"runtime_active": False, "activation_authorized": False, "command_executed": False, "hardware_approved": False},
    }
    report["bootstrap_id"] = _identity(report, "bootstrap_id")
    return report


def activate(*_):
    raise ContractValidationError("bootstrap uncertainty cannot authorize activation")


__all__ = ["activate", "bootstrap_uncertainty"]
