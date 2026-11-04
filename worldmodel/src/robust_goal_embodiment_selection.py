from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE7_EVIDENCE = "bd0e0a9622361c89ebc7c794866e714c5344cd666a9dff833b56b2e4f01854f2"
GATE7_RECEIPT = "90e1f797a203fa2e511205cf0c941bdf4ae1a712b1583c7a135a5e18c15c625c"
POLICY_SHA256 = "580a3c9b5c44a430f0b3d0d718126289525b2220978db1886c9d3fcfe1467948"


class RobustGoalEmbodimentSelectionError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise RobustGoalEmbodimentSelectionError("JSON input differs") from error
    if not isinstance(value, dict):
        raise RobustGoalEmbodimentSelectionError("JSON root differs")
    return value


def _identity(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _self_valid(value: dict[str, Any], key: str) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    return stored == _identity(unsigned)


def compile_robust_goal_embodiment_selection(gate7_evidence_path: Path, reachable_constraints_path: Path, policy_path: Path) -> dict[str, Any]:
    evidence = _load(gate7_evidence_path)
    if not (evidence.get("schema") == "worldmodel.round656.variable-scene-reachable-constraints-evidence.v1" and evidence.get("status") == "pass" and evidence.get("evidence_identity") == GATE7_EVIDENCE and evidence.get("variable_scene_reachable_constraint_receipt_id") == GATE7_RECEIPT and evidence.get("physical_execution_authorized") is False and _self_valid(evidence, "evidence_identity")):
        raise RobustGoalEmbodimentSelectionError("Gate 7 evidence differs")
    reachable = _load(reachable_constraints_path)
    if not (reachable.get("schema") == "worldmodel.round656.variable-scene-reachable-constraint-set.v1" and reachable.get("status") == "all_variable_scene_branches_universally_constrained" and reachable.get("variable_scene_reachable_constraint_receipt_id") == GATE7_RECEIPT and reachable.get("all_universal_constraints_pass") is True and reachable.get("physical_execution_authorized") is False and _self_valid(reachable, "variable_scene_reachable_constraint_receipt_id")):
        raise RobustGoalEmbodimentSelectionError("Gate 7 reachable constraints differ")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise RobustGoalEmbodimentSelectionError("frozen Gate 8 policy differs")
    policy = _load(policy_path)
    if policy.get("round_656_gate7_evidence_identity") != GATE7_EVIDENCE or policy.get("round_656_gate7_receipt_id") != GATE7_RECEIPT or policy.get("status") != "frozen-before-execution":
        raise RobustGoalEmbodimentSelectionError("Gate 8 policy differs")
    goals, embodiments = policy["goal_contexts"], policy["embodiment_profiles"]
    bounds = policy["resource_bounds"]
    if len(goals) > bounds["maximum_goals"] or len(embodiments) > bounds["maximum_embodiments"]:
        raise RobustGoalEmbodimentSelectionError("resource budget exhausted")
    weights = policy["objective_weights"]
    if not math.isclose(sum(weights.values()), 1.0, abs_tol=1e-15) or any(value <= 0.0 for value in weights.values()):
        raise RobustGoalEmbodimentSelectionError("objective weights differ")
    branches_by_action: dict[str, list[dict[str, Any]]] = {}
    for branch in reachable["branches"]:
        branches_by_action.setdefault(branch["affordance_id"], []).append(branch)
    candidates = sorted(branches_by_action)
    if len(candidates) > bounds["maximum_candidates"] or candidates != ["observe-door-d", "pass-person-c"]:
        raise RobustGoalEmbodimentSelectionError("candidate set differs")
    if any(candidate not in embodiment["supported_affordances"] or candidate not in embodiment["effort_intervals"] for embodiment in embodiments for candidate in candidates):
        raise RobustGoalEmbodimentSelectionError("embodiment support differs")
    domains_by_action = {candidate: [domain for domain in reachable["domains"] if domain["affordance_id"] == candidate] for candidate in candidates}
    if any(not domains_by_action[candidate] or any(not domain["all_constraints_pass"] for domain in domains_by_action[candidate]) for candidate in candidates):
        raise RobustGoalEmbodimentSelectionError("constraint eligibility differs")
    normalization = policy["normalization"]
    goal_results = []
    scenario_score_count = 0
    for goal in goals:
        rankings = []
        for candidate in candidates:
            clearances = [pair["clearance_lower_bound_m"] for domain in domains_by_action[candidate] for verdict in domain["constraint_verdicts"] if verdict["constraint_family"] == "collision_clearance" for pair in verdict["witness"]["pair_checks"]]
            minimum_clearance = min(clearances)
            risk_upper = min(normalization["maximum_term"], normalization["clearance_reference_m"] / (minimum_clearance + normalization["clearance_reference_m"]))
            branch_widths = []
            for branch in branches_by_action[candidate]:
                terminal = branch["time_slices"][-1]
                branch_widths.append(sum(interval[1] - interval[0] for entity in terminal["entities"] for interval in entity["position_intervals_m"]))
            uncertainty_upper = min(normalization["maximum_term"], max(branch_widths) / normalization["terminal_width_reference_m"])
            desired = goal["desired_effect"]
            achieves = (candidate == "pass-person-c" and desired == "base_progresses") or (candidate == "observe-door-d" and desired == "door_belief_refined")
            scenario_scores = []
            for embodiment in embodiments:
                effort = embodiment["effort_intervals"][candidate]
                terms = {"goal_loss": [0.0, 0.0] if achieves else [1.0, 1.0], "risk_loss": [0.0, risk_upper], "uncertainty_loss": [0.0, uncertainty_upper], "effort_loss": [effort[0] / normalization["effort_reference"], effort[1] / normalization["effort_reference"]]}
                score = [sum(weights[name] * terms[name][side] for name in weights) for side in (0, 1)]
                row = {"embodiment_id": embodiment["embodiment_id"], "embodiment_kind": embodiment["kind"], "objective_intervals": terms, "weighted_score_interval": score, "retained_branch_count": len(branches_by_action[candidate])}
                row["scenario_score_identity"] = _identity(row)
                scenario_scores.append(row)
                scenario_score_count += 1
            robust_interval = [min(row["weighted_score_interval"][0] for row in scenario_scores), max(row["weighted_score_interval"][1] for row in scenario_scores)]
            ranking = {"affordance_id": candidate, "goal_achieved": achieves, "minimum_forbidden_pair_clearance_m": minimum_clearance, "maximum_terminal_width_m": max(branch_widths), "scenario_scores": scenario_scores, "robust_score_interval": robust_interval, "all_branches_scored": all(row["retained_branch_count"] == len(branches_by_action[candidate]) for row in scenario_scores), "all_embodiments_supported": True}
            ranking["ranking_identity"] = _identity(ranking)
            rankings.append(ranking)
        rankings.sort(key=lambda row: (row["robust_score_interval"][1], row["robust_score_interval"][0], row["affordance_id"]))
        winner, runner = rankings
        dominance = runner["robust_score_interval"][0] - winner["robust_score_interval"][1]
        selected = winner["affordance_id"] if dominance >= policy["selection"]["robust_dominance_margin"] else None
        goal_result = {"goal_id": goal["goal_id"], "desired_effect": goal["desired_effect"], "rankings": rankings, "selected_affordance_id": selected, "runner_up_affordance_id": runner["affordance_id"], "robust_dominance_margin": dominance, "required_margin": policy["selection"]["robust_dominance_margin"], "status": "robust_action_selected" if selected else "abstain_insufficient_margin"}
        goal_result["goal_selection_identity"] = _identity(goal_result)
        goal_results.append(goal_result)
    counts = {"goal_count": len(goals), "embodiment_count": len(embodiments), "candidate_count_per_goal": len(candidates), "scenario_score_count": scenario_score_count, "selection_count": sum(item["selected_affordance_id"] is not None for item in goal_results), "abstention_count": sum(item["selected_affordance_id"] is None for item in goal_results)}
    if counts != policy["expected_counts"] or any(item["selected_affordance_id"] != goal["expected_selection"] for item, goal in zip(goal_results, goals)):
        raise RobustGoalEmbodimentSelectionError("selection result differs")
    result: dict[str, Any] = {"schema": "worldmodel.round656.robust-goal-embodiment-selection.v1", "status": "all_goals_robustly_selected_across_embodiments", "round_656_gate7_evidence_identity": evidence["evidence_identity"], "round_656_gate7_receipt_id": reachable["variable_scene_reachable_constraint_receipt_id"], "scene_state_identity": reachable["scene_state_identity"], "embodiment_ids": [item["embodiment_id"] for item in embodiments], "goal_results": goal_results, "excluded_affordances": reachable["excluded_affordances"], "counts": counts, "action_selection_executed": True, "proposal_emitted": False, "repository_fixture_only": True, "learned_policy_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "independent_safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["robust_goal_embodiment_selection_receipt_id"] = _identity(result)
    return result
