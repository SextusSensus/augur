"""One-open authorization and metric core for the Round 678 comparison.

Authorization is consumed to an exclusive receipt before a caller may read an
outcome artifact. Metric evaluation is pure and independently reproducible.
This module does not execute providers, train models, or dispatch hardware.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.round678_comparison_providers import PROVIDERS, TASKS
from src.round678_protected_comparison_custody import Round678CustodyError, canonical_id


class Round678EvaluationError(ValueError):
    """Raised before authorization or evaluation invariants can be violated."""


def _hex64(value: object) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    try:
        int(value, 16)
    except ValueError:
        return False
    return True


def consume_outcome_authorization(
    authorization: dict[str, Any],
    receipt_path: Path,
    *,
    campaign_sha256: str,
    evaluator_sha256: str,
    evaluation_core_sha256: str,
    independent_verifier_sha256: str,
    input_custody_id: str,
    choice_freeze_id: str,
    outcome_custody_id: str,
) -> dict[str, Any]:
    """Atomically consume one exact authorization before any outcome read."""
    expected = {
        "campaign_sha256": campaign_sha256,
        "evaluator_sha256": evaluator_sha256,
        "evaluation_core_sha256": evaluation_core_sha256,
        "independent_verifier_sha256": independent_verifier_sha256,
        "input_custody_id": input_custody_id,
        "choice_freeze_id": choice_freeze_id,
        "outcome_custody_id": outcome_custody_id,
    }
    if authorization.get("schema") != "worldmodel.round678.protected-comparison-authorization.v1" or authorization.get("round") != 678:
        raise Round678EvaluationError("authorization schema or round differs")
    if authorization.get("authorized") is not True or authorization.get("single_use") is not True:
        raise Round678EvaluationError("explicit single-use authorization is absent")
    if authorization.get("maximum_outcome_open_count") != 1 or authorization.get("retry_authorized") is not False:
        raise Round678EvaluationError("authorization is not one-open zero-retry")
    if any(authorization.get(key) != value for key, value in expected.items()):
        raise Round678EvaluationError("authorization bindings differ")
    if not all(isinstance(authorization.get(key), str) and authorization[key] for key in ("authorized_by", "authorization_nonce")):
        raise Round678EvaluationError("operator identity or nonce is absent")
    authorization_id = authorization.get("authorization_id")
    unsigned = {key: value for key, value in authorization.items() if key != "authorization_id"}
    if authorization_id != canonical_id(unsigned):
        raise Round678EvaluationError("authorization identity differs")
    receipt = {
        "schema": "worldmodel.round678.protected-comparison-consumption-receipt.v1",
        "round": 678,
        "authorization_id": authorization_id,
        **expected,
        "consumed": True,
        "consumed_before_first_outcome_read": True,
        "outcome_open_budget": 1,
        "retry_authorized": False,
    }
    receipt["receipt_id"] = canonical_id(receipt)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with receipt_path.open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, indent=2)
            stream.write("\n")
    except FileExistsError as exc:
        raise Round678EvaluationError("authorization was already consumed") from exc
    return receipt


def validate_outcome_custody(
    custody: dict[str, Any],
    *,
    input_custody_id: str,
    choice_freeze_id: str,
    episode_count: int,
) -> dict[str, Any]:
    """Validate metadata only; this function never opens outcome bytes."""
    if custody.get("schema") != "worldmodel.round678.protected-outcome-custody.v1" or custody.get("round") != 678:
        raise Round678EvaluationError("outcome custody schema or round differs")
    if custody.get("input_custody_id") != input_custody_id or custody.get("choice_freeze_id") != choice_freeze_id or custody.get("episode_count") != episode_count:
        raise Round678EvaluationError("outcome custody experiment bindings differ")
    if not _hex64(custody.get("protected_outcome_sha256")) or not isinstance(custody.get("protected_outcome_path"), str) or not custody["protected_outcome_path"]:
        raise Round678EvaluationError("outcome artifact commitment is incomplete")
    if custody.get("held_separately_until_choice_freeze") is not True or custody.get("open_count") != 0 or custody.get("retry_authorized") is not False:
        raise Round678EvaluationError("outcome custody is not unopened and zero-retry")
    if not isinstance(custody.get("custodian_identity"), str) or not custody["custodian_identity"]:
        raise Round678EvaluationError("outcome custodian identity is absent")
    if custody.get("outcome_custody_id") != canonical_id({key: value for key, value in custody.items() if key != "outcome_custody_id"}):
        raise Round678EvaluationError("outcome custody identity differs")
    return custody


def read_authorized_outcome_once(path: Path, custody: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]:
    """Perform the sole outcome-byte read after receipt consumption."""
    if receipt.get("consumed_before_first_outcome_read") is not True or receipt.get("outcome_custody_id") != custody.get("outcome_custody_id"):
        raise Round678EvaluationError("pre-open receipt does not bind outcome custody")
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != custody["protected_outcome_sha256"]:
        raise Round678EvaluationError("opened outcome bytes differ from custody commitment")
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Round678EvaluationError("opened outcome artifact is not valid JSON") from exc
    if not isinstance(value, dict):
        raise Round678EvaluationError("opened outcome artifact must be an object")
    return value


def wilson_lower(correct: int, total: int, z: float = 1.959963984540054) -> float:
    if total <= 0:
        return 0.0
    p = correct / total
    denominator = 1.0 + z * z / total
    center = p + z * z / (2.0 * total)
    radius = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total))
    return float((center - radius) / denominator)


def _provider_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    attempted = [row for row in rows if row["selected_candidate_index"] is not None]
    correct = sum(bool(row["correct"]) for row in rows)
    advantages = [row["selected_advantage"] for row in attempted]
    success_rows = [row["selected_success"] for row in rows if row["selected_success"] is not None]
    return {
        "episode_count": total,
        "attempted_count": len(attempted),
        "correct_count": correct,
        "action_selection_accuracy": correct / total,
        "conditional_accuracy_when_not_abstaining": (correct / len(attempted)) if attempted else 0.0,
        "mean_true_selected_action_advantage": float(np.mean(advantages)) if advantages else 0.0,
        "selected_success_observation_count": len(success_rows),
        "selected_task_success_rate_when_available": float(np.mean(success_rows)) if success_rows else None,
        "wilson_95_percent_lower_bound": wilson_lower(correct, total),
        "abstention_rate": sum(row["selected_candidate_index"] is None for row in rows) / total,
        "invalid_output_rate": sum(row["abstention_reason"] == "invalid_candidate_scores" for row in rows) / total,
        "timeout_rate": sum(row["abstention_reason"] == "timeout" for row in rows) / total,
        "mean_inference_wall_time_ns": float(np.mean([row["wall_time_ns"] for row in rows])),
        "mean_model_calls_per_decision": float(np.mean([row["model_calls"] for row in rows])),
        "mean_candidate_state_evaluations_per_decision": float(np.mean([row["candidate_state_evaluations"] for row in rows])),
    }


def evaluate_opened_outcomes(
    input_manifest: dict[str, Any],
    input_custody: dict[str, Any],
    choice_freeze: dict[str, Any],
    choices: list[dict[str, Any]],
    outcome_package: dict[str, Any],
    receipt: dict[str, Any],
) -> dict[str, Any]:
    """Validate one opened package and compute every preregistered system result."""
    if receipt.get("consumed_before_first_outcome_read") is not True or receipt.get("retry_authorized") is not False:
        raise Round678EvaluationError("valid pre-open receipt is required")
    if receipt.get("input_custody_id") != input_custody.get("custody_id") or receipt.get("choice_freeze_id") != choice_freeze.get("choice_freeze_id"):
        raise Round678EvaluationError("receipt does not bind the input and choices")
    if choice_freeze.get("protected_outcome_open_count_at_freeze") != 0 or not choice_freeze.get("all_four_systems_complete"):
        raise Round678EvaluationError("choices were not completely frozen before open")
    ordered_choices = sorted(choices, key=lambda row: (row["episode_identity"], PROVIDERS.index(row["provider_id"])))
    if len(ordered_choices) != choice_freeze.get("choice_count") or canonical_id(ordered_choices) != choice_freeze.get("choices_commitment"):
        raise Round678EvaluationError("choice bytes differ from the frozen commitment")
    if outcome_package.get("schema") != "worldmodel.round678.opened-candidate-outcomes.v1" or outcome_package.get("round") != 678:
        raise Round678EvaluationError("outcome schema or round differs")
    episodes = input_manifest["episodes"]
    request_by_episode = {row["episode_identity"]: row["request_sha256"] for row in episodes}
    task_by_episode = {row["episode_identity"]: row["task_id"] for row in episodes}
    outcomes = outcome_package.get("episodes")
    if not isinstance(outcomes, list) or len(outcomes) != len(episodes):
        raise Round678EvaluationError("outcomes must cover every episode exactly once")
    outcome_by_episode: dict[str, dict[str, Any]] = {}
    for row in outcomes:
        identity = row.get("episode_identity")
        if identity not in request_by_episode or identity in outcome_by_episode or row.get("request_sha256") != request_by_episode.get(identity):
            raise Round678EvaluationError("outcome identity or request lineage differs")
        utilities = np.asarray(row.get("candidate_utilities"), dtype=np.float64)
        if utilities.shape != (8,) or not np.isfinite(utilities).all():
            raise Round678EvaluationError("candidate utilities must be eight finite values")
        successes = row.get("candidate_successes")
        if successes is not None and (not isinstance(successes, list) or len(successes) != 8 or any(type(value) is not bool for value in successes)):
            raise Round678EvaluationError("candidate successes must be null or eight booleans")
        outcome_by_episode[identity] = {"utilities": utilities, "successes": successes}
    evaluated: list[dict[str, Any]] = []
    for choice in ordered_choices:
        outcome = outcome_by_episode[choice["episode_identity"]]
        selected = choice["selected_candidate_index"]
        best = int(np.argmax(outcome["utilities"]))
        tied_best = int(np.sum(outcome["utilities"] == outcome["utilities"][best])) > 1
        advantage = None if selected is None else float(outcome["utilities"][selected] - np.max(np.delete(outcome["utilities"], selected)))
        evaluated.append({
            **choice,
            "task_id": task_by_episode[choice["episode_identity"]],
            "correct": bool(selected is not None and not tied_best and selected == best),
            "selected_advantage": advantage,
            "selected_success": None if selected is None or outcome["successes"] is None else outcome["successes"][selected],
        })
    summaries = {
        provider: {
            "pooled": _provider_summary([row for row in evaluated if row["provider_id"] == provider]),
            "by_task": {task: _provider_summary([row for row in evaluated if row["provider_id"] == provider and row["task_id"] == task]) for task in TASKS},
        }
        for provider in PROVIDERS
    }
    paired = {}
    for left_index, left in enumerate(PROVIDERS):
        for right in PROVIDERS[left_index + 1:]:
            left_rows = {row["episode_identity"]: row for row in evaluated if row["provider_id"] == left}
            right_rows = {row["episode_identity"]: row for row in evaluated if row["provider_id"] == right}
            accuracy_differences = [float(left_rows[key]["correct"]) - float(right_rows[key]["correct"]) for key in sorted(left_rows)]
            paired_advantages = [
                left_rows[key]["selected_advantage"] - right_rows[key]["selected_advantage"]
                for key in sorted(left_rows)
                if left_rows[key]["selected_advantage"] is not None and right_rows[key]["selected_advantage"] is not None
            ]
            paired[f"{left}__minus__{right}"] = {
                "mean_episode_accuracy_difference": float(np.mean(accuracy_differences)),
                "mean_episode_selected_advantage_difference": float(np.mean(paired_advantages)) if paired_advantages else 0.0,
                "paired_advantage_episode_count": len(paired_advantages),
            }
    result = {
        "schema": "worldmodel.round678.protected-comparison-result.v1",
        "round": 678,
        "receipt_id": receipt["receipt_id"],
        "input_custody_id": input_custody["custody_id"],
        "choice_freeze_id": choice_freeze["choice_freeze_id"],
        "outcome_custody_id": receipt["outcome_custody_id"],
        "episode_count": len(episodes),
        "provider_ids": list(PROVIDERS),
        "system_summaries": summaries,
        "paired_differences": paired,
        "provider_resource_inventory": choice_freeze["provider_resource_inventory"],
        "provider_resource_inventory_commitment": choice_freeze["provider_resource_inventory_commitment"],
        "all_four_systems_reported": True,
        "single_aggregate_winner_score_reported": False,
        "retry_authorized": False,
        "protected_outcome_open_count": 1,
        "claim_boundary": "Fresh same-simulator comparison only; no hardware, unseen-task, safety, deployment, or physical-execution claim.",
    }
    result["result_id"] = canonical_id(result)
    return result


__all__ = [
    "Round678EvaluationError", "consume_outcome_authorization",
    "evaluate_opened_outcomes", "read_authorized_outcome_once",
    "validate_outcome_custody", "wilson_lower",
]
