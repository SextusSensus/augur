"""Simulator-free evaluation of Round 669's precommitted protected choices."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from .variable_scene_reasoning_contract import canonical


class ProtectedDecisionEvaluationError(ValueError):
    pass


def _valid_evidence(value: dict[str, Any]) -> bool:
    body = dict(value)
    identity = body.pop("evidence_identity", None)
    return identity == hashlib.sha256(canonical(body)).hexdigest()


def _metrics(choice: np.ndarray, distance: np.ndarray, success: np.ndarray,
             violation: np.ndarray, oracle_distance: np.ndarray) -> dict[str, float]:
    rows = np.arange(len(choice))
    abstain = choice < 0
    safe_choice = np.maximum(choice, 0)
    selected_distance = distance[rows, safe_choice].astype(float)
    selected_success = success[rows, safe_choice].astype(bool)
    selected_violation = violation[rows, safe_choice].astype(bool)
    selected_distance[abstain] = np.inf
    selected_success[abstain] = False
    selected_violation[abstain] = False
    return {
        "mean_goal_distance_metres": float(np.mean(selected_distance)),
        "success_rate": float(np.mean(selected_success)),
        "constraint_violation_rate": float(np.mean(selected_violation)),
        "mean_regret_metres": float(np.mean(selected_distance - oracle_distance)),
        "abstention_fraction": float(np.mean(abstain)),
    }


def execute(authorization_path: Path, preregistration_path: Path, gate9_path: Path,
            oracle_path: Path, inputs_path: Path, choices_path: Path,
            outcomes_path: Path, output_path: Path) -> dict[str, Any]:
    authorization = json.loads(authorization_path.read_text())
    prereg = json.loads(preregistration_path.read_text())
    gate9 = json.loads(gate9_path.read_text())
    oracle = json.loads(oracle_path.read_text())
    if not _valid_evidence(authorization) or authorization.get("status") != "pass":
        raise ProtectedDecisionEvaluationError("evaluation authorization differs")
    if authorization.get("evaluator_source_sha256") != hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise ProtectedDecisionEvaluationError("evaluator source differs")
    if gate9.get("choices_frozen_before_decision_outcomes") is not True:
        raise ProtectedDecisionEvaluationError("choices were not frozen")
    if oracle.get("simulator_outcome_count") != 4096 or oracle.get("maximum_input_replay_abs_error") != 0.0:
        raise ProtectedDecisionEvaluationError("protected oracle differs")
    with np.load(inputs_path, allow_pickle=False) as data:
        inputs = {name: data[name] for name in data.files}
    with np.load(choices_path, allow_pickle=False) as data:
        choices = {name: data[name] for name in data.files}
    with np.load(outcomes_path, allow_pickle=False) as data:
        outcomes = {name: data[name] for name in data.files}
    decision_mask = inputs["role_code"] > 0
    roles = inputs["role_code"][decision_mask]
    candidate_actions = inputs["candidate_action_sequences"][decision_mask]
    state = inputs["decision_state"][decision_mask]
    goal = inputs["goal"][decision_mask]
    if not np.array_equal(inputs["episode_seed"][decision_mask], outcomes["episode_seed"]):
        raise ProtectedDecisionEvaluationError("outcome alignment differs")
    distance = outcomes["goal_distance"]
    success = outcomes["success"]
    violation = outcomes["constraint_violation"]
    oracle_choice = np.argmin(distance + violation.astype(float), axis=1)
    oracle_distance = distance[np.arange(256), oracle_choice]
    action_sum = candidate_actions.sum(axis=2)
    rollout_distance = np.linalg.norm(
        (state[:, None, 3:6] + action_sum)[:, :, :2] - goal[:, None, :2], axis=2
    )
    rollout_choice = np.argmin(rollout_distance, axis=1)
    random_choice = np.asarray([
        np.random.default_rng(669600 + int(i)).integers(0, 16) for i in range(72, 328)
    ], dtype=np.int64)
    selectors = {
        "hybrid": choices["hybrid_choice"][decision_mask],
        "learned_ensemble": choices["ensemble_choice"][decision_mask],
        "analytic": choices["analytic_choice"][decision_mask],
        "rollout_distance": rollout_choice,
        "random": random_choice,
        "oracle": oracle_choice,
    }
    names = {1: "nominal_decision_heldout", 2: "latent_shift_decision_heldout", 3: "stress"}
    role_results: dict[str, Any] = {}
    for code, name in names.items():
        mask = roles == code
        role_oracle = oracle_distance[mask]
        role_results[name] = {
            selector: _metrics(choice[mask], distance[mask], success[mask], violation[mask], role_oracle)
            for selector, choice in selectors.items()
        }
        modes = choices["planning_mode"][decision_mask][mask]
        role_results[name]["planning_utilization"] = {
            "learned_fraction": float(np.mean(modes == 0)),
            "analytic_fallback_fraction": float(np.mean(modes == 1)),
            "abstention_fraction": float(np.mean(modes == 2)),
        }
    req = prereg["protected_acceptance"]
    n = role_results["nominal_decision_heldout"]
    l = role_results["latent_shift_decision_heldout"]
    s = role_results["stress"]
    def ratio(a: float, b: float) -> float:
        return float(a / max(b, 1e-12))
    criteria = {
        "calibration_trajectory_coverage": gate9["calibration"]["empirical_trajectory_coverage"] >= req["calibration_trajectory_coverage_min"],
        "nominal_distance_ratio": ratio(n["hybrid"]["mean_goal_distance_metres"], n["analytic"]["mean_goal_distance_metres"]) <= req["nominal_hybrid_mean_distance_ratio_vs_analytic_max"],
        "nominal_success_advantage": n["hybrid"]["success_rate"] - n["analytic"]["success_rate"] >= req["nominal_hybrid_success_rate_advantage_min"],
        "nominal_regret_ratio": ratio(n["hybrid"]["mean_regret_metres"], n["analytic"]["mean_regret_metres"]) <= req["nominal_hybrid_regret_ratio_vs_analytic_max"],
        "nominal_learned_utilization": n["planning_utilization"]["learned_fraction"] >= req["nominal_learned_utilization_min"],
        "latent_shift_distance_ratio": ratio(l["hybrid"]["mean_goal_distance_metres"], l["analytic"]["mean_goal_distance_metres"]) <= req["latent_shift_hybrid_mean_distance_ratio_vs_analytic_max"],
        "latent_shift_success_advantage": l["hybrid"]["success_rate"] - l["analytic"]["success_rate"] >= req["latent_shift_hybrid_success_rate_advantage_min"],
        "latent_shift_learned_utilization": l["planning_utilization"]["learned_fraction"] >= req["latent_shift_learned_utilization_min"],
        "stress_distance_ratio": ratio(s["hybrid"]["mean_goal_distance_metres"], s["analytic"]["mean_goal_distance_metres"]) <= req["stress_hybrid_mean_distance_ratio_vs_analytic_max"],
        "stress_fallback_or_abstention": s["planning_utilization"]["analytic_fallback_fraction"] + s["planning_utilization"]["abstention_fraction"] >= req["stress_fallback_or_abstention_fraction_min"],
        "all_roles_constraint_excess": all(role_results[name]["hybrid"]["constraint_violation_rate"] - role_results[name]["analytic"]["constraint_violation_rate"] <= req["all_roles_constraint_violation_maximum_excess_vs_analytic"] for name in names.values()),
        "uncertainty_error_spearman": gate9["calibration"]["selected_error_uncertainty_spearman"] >= req["uncertainty_error_spearman_min"],
    }
    passed = sum(bool(value) for value in criteria.values())
    accepted = passed == len(criteria)
    result = {
        "schema": "worldmodel.round669.protected-decision-evaluation.v1",
        "round": 669,
        "gate": 11,
        "status": "accepted" if accepted else "rejected_preserved",
        "authorization_evidence_identity": authorization["evidence_identity"],
        "calibrated_planning_gate_receipt_id": gate9["calibrated_planning_gate_receipt_id"],
        "protected_decision_oracle_receipt_id": oracle["protected_decision_oracle_receipt_id"],
        "role_results": role_results,
        "acceptance_criteria": criteria,
        "criteria_passed": passed,
        "criteria_total": len(criteria),
        "learned_claim_authorized": accepted,
        "authorized_claim": prereg["claim_boundary"]["passing_claim"] if accepted else None,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["protected_decision_evaluation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    output_path.write_bytes(canonical(result))
    return result


__all__ = ["ProtectedDecisionEvaluationError", "execute"]
