"""Independent in-memory verification of a Round 678 protected result.

This implementation does not call the evaluator. It recomputes episode-level
decisions, summaries, pairwise differences, and the complete result identity
from the one already-open in-memory outcome object.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from src.round678_comparison_providers import PROVIDERS, TASKS
from src.round678_protected_comparison_custody import canonical_id


class Round678ResultVerificationError(ValueError):
    """Raised when protected result inputs are structurally unverifiable."""


def _wilson(correct: int, total: int, z: float = 1.959963984540054) -> float:
    if total <= 0:
        return 0.0
    p = correct / total
    denominator = 1.0 + z * z / total
    center = p + z * z / (2.0 * total)
    radius = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total))
    return float((center - radius) / denominator)


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    attempted = [row for row in rows if row["selected_candidate_index"] is not None]
    correct = sum(bool(row["correct"]) for row in rows)
    advantages = [row["selected_advantage"] for row in attempted]
    successes = [row["selected_success"] for row in rows if row["selected_success"] is not None]
    return {
        "episode_count": total,
        "attempted_count": len(attempted),
        "correct_count": correct,
        "action_selection_accuracy": correct / total,
        "conditional_accuracy_when_not_abstaining": correct / len(attempted) if attempted else 0.0,
        "mean_true_selected_action_advantage": float(np.mean(advantages)) if advantages else 0.0,
        "selected_success_observation_count": len(successes),
        "selected_task_success_rate_when_available": float(np.mean(successes)) if successes else None,
        "wilson_95_percent_lower_bound": _wilson(correct, total),
        "abstention_rate": sum(row["selected_candidate_index"] is None for row in rows) / total,
        "invalid_output_rate": sum(row["abstention_reason"] == "invalid_candidate_scores" for row in rows) / total,
        "timeout_rate": sum(row["abstention_reason"] == "timeout" for row in rows) / total,
        "mean_inference_wall_time_ns": float(np.mean([row["wall_time_ns"] for row in rows])),
        "mean_model_calls_per_decision": float(np.mean([row["model_calls"] for row in rows])),
        "mean_candidate_state_evaluations_per_decision": float(np.mean([row["candidate_state_evaluations"] for row in rows])),
    }


def verify_protected_result(
    manifest: dict[str, Any],
    input_custody: dict[str, Any],
    choice_freeze: dict[str, Any],
    choices: list[dict[str, Any]],
    outcomes: dict[str, Any],
    receipt: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    episodes = manifest.get("episodes")
    if not isinstance(episodes, list) or not isinstance(choices, list) or not isinstance(outcomes.get("episodes"), list):
        raise Round678ResultVerificationError("verification inputs are malformed")
    request_by_episode = {row["episode_identity"]: row["request_sha256"] for row in episodes}
    task_by_episode = {row["episode_identity"]: row["task_id"] for row in episodes}
    ordered_choices = sorted(choices, key=lambda row: (row["episode_identity"], PROVIDERS.index(row["provider_id"])))
    outcome_rows = outcomes["episodes"]
    outcome_by_episode = {row["episode_identity"]: row for row in outcome_rows}
    if len(request_by_episode) != len(episodes) or len(outcome_by_episode) != len(episodes):
        raise Round678ResultVerificationError("episode identities are duplicated or incomplete")
    evaluated = []
    outcome_lineage_valid = True
    for choice in ordered_choices:
        outcome = outcome_by_episode.get(choice["episode_identity"])
        if outcome is None or outcome.get("request_sha256") != request_by_episode.get(choice["episode_identity"]):
            outcome_lineage_valid = False
            continue
        utilities = np.asarray(outcome.get("candidate_utilities"), dtype=np.float64)
        if utilities.shape != (8,) or not np.isfinite(utilities).all():
            raise Round678ResultVerificationError("outcome utilities differ")
        successes = outcome.get("candidate_successes")
        if successes is not None and (not isinstance(successes, list) or len(successes) != 8 or any(type(value) is not bool for value in successes)):
            raise Round678ResultVerificationError("outcome successes differ")
        selected = choice["selected_candidate_index"]
        maximum = np.max(utilities)
        winners = np.flatnonzero(utilities == maximum)
        advantage = None if selected is None else float(utilities[selected] - np.max(np.delete(utilities, selected)))
        evaluated.append({
            **choice,
            "task_id": task_by_episode[choice["episode_identity"]],
            "correct": bool(selected is not None and len(winners) == 1 and selected == int(winners[0])),
            "selected_advantage": advantage,
            "selected_success": None if selected is None or successes is None else successes[selected],
        })
    summaries = {
        provider: {
            "pooled": _summary([row for row in evaluated if row["provider_id"] == provider]),
            "by_task": {task: _summary([row for row in evaluated if row["provider_id"] == provider and row["task_id"] == task]) for task in TASKS},
        }
        for provider in PROVIDERS
    }
    paired = {}
    for left_index, left in enumerate(PROVIDERS):
        for right in PROVIDERS[left_index + 1:]:
            left_rows = {row["episode_identity"]: row for row in evaluated if row["provider_id"] == left}
            right_rows = {row["episode_identity"]: row for row in evaluated if row["provider_id"] == right}
            keys = sorted(set(left_rows) & set(right_rows))
            accuracy = [float(left_rows[key]["correct"]) - float(right_rows[key]["correct"]) for key in keys]
            advantages = [left_rows[key]["selected_advantage"] - right_rows[key]["selected_advantage"] for key in keys if left_rows[key]["selected_advantage"] is not None and right_rows[key]["selected_advantage"] is not None]
            paired[f"{left}__minus__{right}"] = {
                "mean_episode_accuracy_difference": float(np.mean(accuracy)),
                "mean_episode_selected_advantage_difference": float(np.mean(advantages)) if advantages else 0.0,
                "paired_advantage_episode_count": len(advantages),
            }
    expected = {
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
    expected["result_id"] = canonical_id(expected)
    expected_pairs = {(episode["episode_identity"], provider) for episode in episodes for provider in PROVIDERS}
    observed_pairs = {(row["episode_identity"], row["provider_id"]) for row in choices}
    checks = {
        "result_identity_exact": result.get("result_id") == canonical_id({key: value for key, value in result.items() if key != "result_id"}),
        "input_custody_and_receipt_bound": result.get("input_custody_id") == input_custody.get("custody_id") and result.get("receipt_id") == receipt.get("receipt_id"),
        "choice_freeze_identity_exact": choice_freeze.get("choice_freeze_id") == canonical_id({key: value for key, value in choice_freeze.items() if key != "choice_freeze_id"}),
        "choice_commitment_exact": choice_freeze.get("choices_commitment") == canonical_id(ordered_choices),
        "exact_episode_provider_population": observed_pairs == expected_pairs and len(choices) == len(expected_pairs),
        "outcome_lineage_complete": outcome_lineage_valid and len(evaluated) == len(expected_pairs),
        "all_four_system_summaries_recomputed": result.get("system_summaries") == summaries,
        "all_six_pairs_recomputed": len(paired) == 6 and result.get("paired_differences") == paired,
        "success_metrics_reported": all("selected_task_success_rate_when_available" in summaries[provider]["pooled"] for provider in PROVIDERS),
        "resource_inventory_commitment_exact": choice_freeze.get("provider_resource_inventory_commitment") == canonical_id(choice_freeze.get("provider_resource_inventory")) and result.get("provider_resource_inventory") == choice_freeze.get("provider_resource_inventory"),
        "one_open_zero_retry": result.get("protected_outcome_open_count") == 1 and result.get("retry_authorized") is False,
        "no_aggregate_winner": result.get("single_aggregate_winner_score_reported") is False,
        "complete_result_recomputed_exact": result == expected,
    }
    verification = {
        "schema": "worldmodel.round678.protected-comparison-result-verification.v1",
        "round": 678,
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "protected_result_id": result.get("result_id"),
        "episode_count": len(episodes),
        "choice_count": len(choices),
        "protected_outcome_open_count": 1,
        "additional_outcome_file_read_count": 0,
        "retry_authorized": False,
        "claim_boundary": "Independent in-memory verification of the same simulator result; no additional outcome open or hardware, safety, deployment, or physical-execution claim.",
    }
    verification["verification_id"] = canonical_id(verification)
    return verification


__all__ = ["Round678ResultVerificationError", "verify_protected_result"]
