"""Outcome-blind, one-use choice execution for the Round 678 comparison."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, PROVIDERS, ProviderResult
from src.round678_protected_comparison_custody import (
    Round678CustodyError,
    canonical_id,
    freeze_four_system_choices,
)


class Round678ChoiceExecutionError(ValueError):
    """Raised before unauthorized, repeated, or malformed choice execution."""


def consume_choice_authorization(
    authorization: dict[str, Any],
    receipt_path: Path,
    *,
    runner_sha256: str,
    choice_core_sha256: str,
    provider_bundle_sha256: str,
    completion_id: str,
    input_manifest_sha256: str,
    input_custody_id: str,
    episode_count: int,
) -> dict[str, Any]:
    expected = {
        "runner_sha256": runner_sha256,
        "choice_core_sha256": choice_core_sha256,
        "provider_bundle_sha256": provider_bundle_sha256,
        "completion_id": completion_id,
        "input_manifest_sha256": input_manifest_sha256,
        "input_custody_id": input_custody_id,
        "episode_count": episode_count,
    }
    if authorization.get("schema") != "worldmodel.round678.four-system-choice-authorization.v1" or authorization.get("round") != 678:
        raise Round678ChoiceExecutionError("choice authorization schema or round differs")
    if authorization.get("authorized") is not True or authorization.get("single_use") is not True or authorization.get("retry_authorized") is not False:
        raise Round678ChoiceExecutionError("explicit one-use zero-retry choice authorization is absent")
    if authorization.get("protected_outcome_open_authorized") is not False or authorization.get("hardware_dispatch_authorized") is not False:
        raise Round678ChoiceExecutionError("choice authorization crosses an outcome or hardware boundary")
    if any(authorization.get(key) != value for key, value in expected.items()):
        raise Round678ChoiceExecutionError("choice authorization bindings differ")
    if not all(isinstance(authorization.get(key), str) and authorization[key] for key in ("authorized_by", "authorization_nonce")):
        raise Round678ChoiceExecutionError("choice operator identity or nonce is absent")
    authorization_id = authorization.get("authorization_id")
    if authorization_id != canonical_id({key: value for key, value in authorization.items() if key != "authorization_id"}):
        raise Round678ChoiceExecutionError("choice authorization identity differs")
    receipt = {
        "schema": "worldmodel.round678.four-system-choice-consumption-receipt.v1",
        "round": 678,
        "authorization_id": authorization_id,
        **expected,
        "consumed_before_provider_loading_or_execution": True,
        "provider_execution_budget": len(PROVIDERS) * episode_count,
        "protected_outcome_open_authorized": False,
        "hardware_dispatch_authorized": False,
        "retry_authorized": False,
    }
    receipt["receipt_id"] = canonical_id(receipt)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with receipt_path.open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, indent=2)
            stream.write("\n")
    except FileExistsError as exc:
        raise Round678ChoiceExecutionError("choice authorization was already consumed") from exc
    return receipt


def load_comparison_request(package_root: Path, episode: dict[str, Any]) -> ComparisonRequest:
    path = Path(package_root) / episode["request_path"]
    with np.load(path, allow_pickle=False) as source:
        return ComparisonRequest(
            state=source["state"].copy(), node_feature_mask=source["node_feature_mask"].copy(),
            edge_index=source["edge_index"].copy(), edge_features=source["edge_features"].copy(),
            task_id=str(source["task_id"].item()), embodiment_id=int(source["embodiment_id"].item()),
            previous_action=source["previous_action"].copy(), candidate_actions=source["candidate_actions"].copy(),
            task_geometry=source["task_geometry"].copy(), task_geometry_mask=source["task_geometry_mask"].copy(),
        )


def score_commitment(scores: np.ndarray) -> str:
    values = np.asarray(scores, dtype="<f8")
    if values.shape != (8,):
        raise Round678ChoiceExecutionError("provider score shape differs")
    return hashlib.sha256(values.tobytes()).hexdigest()


def execute_and_freeze_choices(
    package_root: Path,
    input_manifest: dict[str, Any],
    input_custody: dict[str, Any],
    providers: dict[str, Any],
    provider_artifacts: dict[str, str | dict[str, str]],
    provider_resources: dict[str, dict[str, Any]],
    receipt: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if list(providers) != list(PROVIDERS):
        raise Round678ChoiceExecutionError("provider order or inventory differs")
    if set(provider_artifacts) != set(PROVIDERS):
        raise Round678ChoiceExecutionError("provider artifact inventory differs")
    required_resources = {"trainable_parameter_count", "optimizer_steps", "examples_consumed", "accelerator_time_seconds", "peak_memory_bytes", "terminal_checkpoint_bytes", "resource_scope"}
    if set(provider_resources) != set(PROVIDERS) or any(not required_resources.issubset(row) for row in provider_resources.values()):
        raise Round678ChoiceExecutionError("provider resource inventory differs")
    if receipt.get("consumed_before_provider_loading_or_execution") is not True or receipt.get("input_custody_id") != input_custody.get("custody_id"):
        raise Round678ChoiceExecutionError("valid pre-execution receipt is absent")
    episodes = input_manifest["episodes"]
    if receipt.get("episode_count") != len(episodes) or receipt.get("provider_execution_budget") != len(PROVIDERS) * len(episodes):
        raise Round678ChoiceExecutionError("choice execution budget differs")
    choices: list[dict[str, Any]] = []
    execution_count = 0
    for episode in episodes:
        request = load_comparison_request(package_root, episode)
        for provider_id in PROVIDERS:
            result: ProviderResult = providers[provider_id].score(request)
            if result.provider_id != provider_id:
                raise Round678ChoiceExecutionError("provider result identity differs")
            artifact = provider_artifacts[provider_id]
            if isinstance(artifact, dict):
                artifact = artifact.get(request.task_id)
            if not isinstance(artifact, str) or len(artifact) != 64:
                raise Round678ChoiceExecutionError("provider artifact commitment differs")
            choices.append({
                "episode_identity": episode["episode_identity"],
                "provider_id": provider_id,
                "request_sha256": episode["request_sha256"],
                "provider_artifact_sha256": artifact,
                "candidate_scores_commitment": score_commitment(result.candidate_scores),
                "selected_candidate_index": result.selected_candidate_index,
                "abstention_reason": result.abstention_reason,
                "wall_time_ns": result.wall_time_ns,
                "model_calls": result.model_calls,
                "candidate_state_evaluations": result.candidate_state_evaluations,
            })
            execution_count += 1
    if execution_count != receipt["provider_execution_budget"]:
        raise Round678ChoiceExecutionError("provider execution count differs")
    freeze = freeze_four_system_choices(input_custody, input_manifest, choices)
    freeze["choice_authorization_id"] = receipt["authorization_id"]
    freeze["choice_receipt_id"] = receipt["receipt_id"]
    freeze["provider_execution_count"] = execution_count
    freeze["provider_resource_inventory"] = provider_resources
    freeze["provider_resource_inventory_commitment"] = canonical_id(provider_resources)
    freeze["choice_freeze_id"] = canonical_id({key: value for key, value in freeze.items() if key != "choice_freeze_id"})
    return choices, freeze


__all__ = [
    "Round678ChoiceExecutionError", "consume_choice_authorization",
    "execute_and_freeze_choices", "load_comparison_request", "score_commitment",
]
