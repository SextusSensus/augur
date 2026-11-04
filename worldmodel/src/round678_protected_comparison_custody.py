"""Fail-closed custody primitives for the Round 678 protected comparison.

The functions in this module may validate current-state request packages and
freeze already-produced provider choices. They never load candidate outcomes,
execute providers, create optimizers, train models, or dispatch hardware.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from src.round678_comparison_providers import PROVIDERS, TASKS


class Round678CustodyError(ValueError):
    """Raised before a malformed or prematurely opened package is accepted."""


FORBIDDEN_OUTCOME_KEYS = {
    "next_state", "successor_state", "candidate_outcomes", "outcome_path",
    "reward", "rewards", "success", "successes", "correct_candidate_index",
    "selected_action_outcome", "protected_result",
}

REQUEST_ARRAY_SHAPES = {
    "state": (4, 31),
    "node_feature_mask": (4, 31),
    "edge_index": (2, 12),
    "edge_features": (12, 6),
    "previous_action": (8,),
    "candidate_actions": (8, 8),
    "task_geometry": (6,),
    "task_geometry_mask": (6,),
}


def canonical_id(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _hex64(value: object) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    try:
        int(value, 16)
    except ValueError:
        return False
    return True


def _reject_outcome_keys(value: Any, location: str = "manifest") -> None:
    if isinstance(value, dict):
        collisions = FORBIDDEN_OUTCOME_KEYS.intersection(value)
        if collisions:
            raise Round678CustodyError(f"protected outcome field appears in {location}: {sorted(collisions)}")
        for key, item in value.items():
            _reject_outcome_keys(item, f"{location}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_outcome_keys(item, f"{location}[{index}]")


def validate_fresh_input_package(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Validate and content-bind a fresh, outcome-free input package."""
    _reject_outcome_keys(manifest)
    if manifest.get("schema") != "worldmodel.round678.fresh-comparison-inputs.v1" or manifest.get("round") != 678:
        raise Round678CustodyError("fresh input schema or round differs")
    if manifest.get("role") != "protected_comparison" or manifest.get("round676_overlap_count") != 0:
        raise Round678CustodyError("source is not a zero-overlap protected comparison package")
    if not _hex64(manifest.get("source_revision_sha256")):
        raise Round678CustodyError("source revision commitment is missing")
    episodes = manifest.get("episodes")
    if not isinstance(episodes, list) or len(episodes) < 90 or manifest.get("episode_count") != len(episodes):
        raise Round678CustodyError("at least 90 explicitly counted episodes are required")
    identities: set[str] = set()
    task_counts: Counter[str] = Counter()
    request_hashes: list[str] = []
    for row in episodes:
        if not isinstance(row, dict):
            raise Round678CustodyError("episode row must be an object")
        identity, task = row.get("episode_identity"), row.get("task_id")
        if not isinstance(identity, str) or not identity or identity in identities:
            raise Round678CustodyError("episode identities must be nonempty and unique")
        if task not in TASKS:
            raise Round678CustodyError("episode task is unsupported")
        if not isinstance(row.get("reset_identity"), str) or not row["reset_identity"]:
            raise Round678CustodyError("reset identity is required")
        request_path = root / str(row.get("request_path", ""))
        if not request_path.is_file() or not _hex64(row.get("request_sha256")) or sha256(request_path) != row["request_sha256"]:
            raise Round678CustodyError("request artifact commitment differs")
        with np.load(request_path, allow_pickle=False) as request:
            if set(request.files) != set(REQUEST_ARRAY_SHAPES) | {"task_id", "embodiment_id"}:
                raise Round678CustodyError("request fields differ from the equal-information contract")
            for key, shape in REQUEST_ARRAY_SHAPES.items():
                if request[key].shape != shape:
                    raise Round678CustodyError(f"request {key} shape differs")
                if key not in {"node_feature_mask", "task_geometry_mask"} and not np.isfinite(request[key]).all():
                    raise Round678CustodyError(f"request {key} contains nonfinite values")
            if request["node_feature_mask"].dtype != np.bool_ or request["task_geometry_mask"].dtype != np.bool_:
                raise Round678CustodyError("request masks must be boolean")
            if str(request["task_id"].item()) != task or int(request["embodiment_id"].item()) != 0:
                raise Round678CustodyError("request identity differs from manifest")
        identities.add(identity)
        task_counts[task] += 1
        request_hashes.append(row["request_sha256"])
    if any(task_counts[task] < 30 for task in TASKS):
        raise Round678CustodyError("each task requires at least 30 fresh episodes")
    bound = {
        "schema": "worldmodel.round678.fresh-comparison-input-custody.v1",
        "round": 678,
        "source_revision": manifest.get("source_revision"),
        "source_revision_sha256": manifest["source_revision_sha256"],
        "episode_count": len(episodes),
        "task_counts": {task: task_counts[task] for task in TASKS},
        "episode_identities_commitment": canonical_id(sorted(identities)),
        "ordered_request_hashes_commitment": canonical_id(request_hashes),
        "outcome_fields_present": False,
        "round676_overlap_count": 0,
        "protected_outcome_open_count": 0,
    }
    bound["custody_id"] = canonical_id(bound)
    return bound


def freeze_four_system_choices(
    input_custody: dict[str, Any],
    input_manifest: dict[str, Any],
    choices: list[dict[str, Any]],
) -> dict[str, Any]:
    """Bind one selection or abstention for every provider and episode."""
    if input_custody.get("protected_outcome_open_count") != 0 or input_custody.get("outcome_fields_present") is not False:
        raise Round678CustodyError("input custody is not unopened")
    episodes = input_manifest["episodes"]
    expected = {(row["episode_identity"], provider) for row in episodes for provider in PROVIDERS}
    observed: set[tuple[str, str]] = set()
    normalized: list[dict[str, Any]] = []
    request_by_episode = {row["episode_identity"]: row["request_sha256"] for row in episodes}
    for row in choices:
        key = (row.get("episode_identity"), row.get("provider_id"))
        if key not in expected or key in observed:
            raise Round678CustodyError("choice identity is unexpected or duplicated")
        if row.get("request_sha256") != request_by_episode[key[0]]:
            raise Round678CustodyError("choice request lineage differs")
        if not _hex64(row.get("provider_artifact_sha256")) or not _hex64(row.get("candidate_scores_commitment")):
            raise Round678CustodyError("choice artifact or score commitment is missing")
        selected, reason = row.get("selected_candidate_index"), row.get("abstention_reason")
        if selected is None:
            if not isinstance(reason, str) or not reason:
                raise Round678CustodyError("abstention reason is required")
        elif not isinstance(selected, int) or isinstance(selected, bool) or not 0 <= selected < 8 or reason is not None:
            raise Round678CustodyError("selection must be index 0..7 with null abstention reason")
        for field in ("wall_time_ns", "model_calls", "candidate_state_evaluations"):
            if not isinstance(row.get(field), int) or isinstance(row[field], bool) or row[field] < 0:
                raise Round678CustodyError(f"choice {field} must be a nonnegative integer")
        observed.add(key)
        normalized.append(dict(row))
    if observed != expected or len(choices) != len(expected):
        raise Round678CustodyError("all four systems must freeze exactly one choice per episode")
    normalized.sort(key=lambda row: (row["episode_identity"], PROVIDERS.index(row["provider_id"])))
    freeze = {
        "schema": "worldmodel.round678.four-system-choice-freeze.v1",
        "round": 678,
        "input_custody_id": input_custody["custody_id"],
        "episode_count": len(episodes),
        "provider_ids": list(PROVIDERS),
        "choice_count": len(normalized),
        "choices_commitment": canonical_id(normalized),
        "all_four_systems_complete": True,
        "protected_outcome_open_count_at_freeze": 0,
        "postfreeze_mutation_allowed": False,
        "retry_authorized": False,
    }
    freeze["choice_freeze_id"] = canonical_id(freeze)
    return freeze


__all__ = [
    "FORBIDDEN_OUTCOME_KEYS", "REQUEST_ARRAY_SHAPES", "Round678CustodyError",
    "canonical_id", "freeze_four_system_choices", "sha256",
    "validate_fresh_input_package",
]
