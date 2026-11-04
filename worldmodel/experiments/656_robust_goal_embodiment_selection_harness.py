from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.robust_goal_embodiment_selection import RobustGoalEmbodimentSelectionError, compile_robust_goal_embodiment_selection
from src.variable_scene_reasoning_contract import canonical

G7_EVIDENCE = ROOT / "data/round-656-variable-scene-reachable-constraints-evidence.json"
REACHABLE = ROOT / "data/round-656-variable-scene-reachable-constraints.json"
POLICY = ROOT / "specs/round656_gate8_robust_goal_embodiment_selection_policy.json"


def build(g7_evidence: Path = G7_EVIDENCE, reachable: Path = REACHABLE, policy: Path = POLICY) -> dict:
    return compile_robust_goal_embodiment_selection(g7_evidence, reachable, policy)


def main() -> int:
    inputs = (G7_EVIDENCE, REACHABLE, POLICY)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    policy = json.loads(POLICY.read_text())
    goals = {item["goal_id"]: item for item in result["goal_results"]}
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate7_evidence_reachable_constraints_and_scene_lineage_are_exact", result["round_656_gate7_evidence_identity"] == "bd0e0a9622361c89ebc7c794866e714c5344cd666a9dff833b56b2e4f01854f2" and result["round_656_gate7_receipt_id"] == "90e1f797a203fa2e511205cf0c941bdf4ae1a712b1583c7a135a5e18c15c625c" and result["scene_state_identity"] == "b4ce1c71ddaed3acba92fe3403fc1844d0c5d3751e8906d6cabab7264c28414b")
    check("two_explicit_goal_contexts_are_evaluated", set(goals) == {"advance-through-aisle", "resolve-door-state"} and result["counts"]["goal_count"] == 2)
    check("physical_robot_and_virtual_embodiment_are_both_bound", result["embodiment_ids"] == ["warehouse-mobile-manipulator", "virtual-experience-agent"] and result["counts"]["embodiment_count"] == 2)
    check("both_available_candidates_are_scored_for_every_goal", all({row["affordance_id"] for row in goal["rankings"]} == {"pass-person-c", "observe-door-d"} for goal in goals.values()) and result["counts"]["candidate_count_per_goal"] == 2)
    check("three_excluded_affordances_never_enter_ranking", result["excluded_affordances"] == {"lift-parcel-d": "unavailable", "place-parcel-d": "unresolved", "support-parcel-d": "unavailable"} and all(not ({row["affordance_id"] for row in goal["rankings"]} & set(result["excluded_affordances"])) for goal in goals.values()))
    scenario_scores = [scenario for goal in goals.values() for ranking in goal["rankings"] for scenario in ranking["scenario_scores"]]
    check("all_eight_goal_candidate_embodiment_scenarios_are_scored", len(scenario_scores) == result["counts"]["scenario_score_count"] == 8 and {row["embodiment_kind"] for row in scenario_scores} == {"physical_robot", "virtual_embodiment"})
    check("every_candidate_scores_all_retained_physical_branches", all(row["all_branches_scored"] and row["all_embodiments_supported"] for goal in goals.values() for row in goal["rankings"]) and {scenario["retained_branch_count"] for goal in goals.values() for row in goal["rankings"] if row["affordance_id"] == "pass-person-c" for scenario in row["scenario_scores"]} == {3} and {scenario["retained_branch_count"] for goal in goals.values() for row in goal["rankings"] if row["affordance_id"] == "observe-door-d" for scenario in row["scenario_scores"]} == {1})
    check("objective_weights_are_positive_and_normalized", math.isclose(sum(policy["objective_weights"].values()), 1.0, abs_tol=1e-15) and all(value > 0.0 for value in policy["objective_weights"].values()) and all(list(row["objective_intervals"]) == ["goal_loss", "risk_loss", "uncertainty_loss", "effort_loss"] for row in scenario_scores))
    check("goal_loss_changes_with_goal_not_action_name_preference", all(next(row for row in goals["advance-through-aisle"]["rankings"] if row["affordance_id"] == action)["goal_achieved"] == (action == "pass-person-c") for action in ("pass-person-c", "observe-door-d")) and all(next(row for row in goals["resolve-door-state"]["rankings"] if row["affordance_id"] == action)["goal_achieved"] == (action == "observe-door-d") for action in ("pass-person-c", "observe-door-d")))
    check("risk_uses_worst_universal_clearance_and_uncertainty_uses_widest_branch", all(row["minimum_forbidden_pair_clearance_m"] >= 0.338 and row["maximum_terminal_width_m"] > 0.0 for goal in goals.values() for row in goal["rankings"]) and all(math.isclose(scenario["objective_intervals"]["risk_loss"][1], 0.05 / (row["minimum_forbidden_pair_clearance_m"] + 0.05), abs_tol=1e-15) and math.isclose(scenario["objective_intervals"]["uncertainty_loss"][1], row["maximum_terminal_width_m"] / 5.0, abs_tol=1e-15) for goal in goals.values() for row in goal["rankings"] for scenario in row["scenario_scores"]))
    check("embodiment_specific_effort_intervals_are_preserved", {tuple(scenario["objective_intervals"]["effort_loss"]) for scenario in scenario_scores} == {(0.30, 0.50), (0.05, 0.10), (0.10, 0.20), (0.02, 0.05)})
    check("both_goals_robustly_select_their_distinct_goal_achieving_action", goals["advance-through-aisle"]["selected_affordance_id"] == "pass-person-c" and goals["advance-through-aisle"]["runner_up_affordance_id"] == "observe-door-d" and goals["advance-through-aisle"]["robust_dominance_margin"] > 0.559 and goals["advance-through-aisle"]["required_margin"] == 0.05 and goals["resolve-door-state"]["selected_affordance_id"] == "observe-door-d" and goals["resolve-door-state"]["runner_up_affordance_id"] == "pass-person-c" and goals["resolve-door-state"]["robust_dominance_margin"] > 0.612 and result["counts"]["selection_count"] == 2 and result["counts"]["abstention_count"] == 0)
    check("scenario_ranking_goal_and_set_identities_are_canonical", all(scenario["scenario_score_identity"] == hashlib.sha256(canonical({key: value for key, value in scenario.items() if key != "scenario_score_identity"})).hexdigest() for scenario in scenario_scores) and all(row["ranking_identity"] == hashlib.sha256(canonical({key: value for key, value in row.items() if key != "ranking_identity"})).hexdigest() for goal in goals.values() for row in goal["rankings"]) and all(goal["goal_selection_identity"] == hashlib.sha256(canonical({key: value for key, value in goal.items() if key != "goal_selection_identity"})).hexdigest() for goal in goals.values()) and result["robust_goal_embodiment_selection_receipt_id"] == hashlib.sha256(canonical({key: value for key, value in result.items() if key != "robust_goal_embodiment_selection_receipt_id"})).hexdigest())

    with tempfile.TemporaryDirectory(prefix="wm656-g8-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_robust_goal_embodiment_selection.py"), "--gate7-evidence", str(G7_EVIDENCE), "--reachable-constraints", str(REACHABLE), "--policy", str(POLICY), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("robust_goal_embodiment_selection_receipt_id") == result["robust_goal_embodiment_selection_receipt_id"] == build()["robust_goal_embodiment_selection_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        refused = []
        mutations = (
            (G7_EVIDENCE, "g7_evidence", lambda value: value.__setitem__("evidence_identity", "0" * 64)),
            (REACHABLE, "reachable", lambda value: value["domains"][0].__setitem__("all_constraints_pass", False)),
            (REACHABLE, "reachable", lambda value: value["branches"].pop()),
            (POLICY, "policy", lambda value: value["goal_contexts"].pop()),
            (POLICY, "policy", lambda value: value["embodiment_profiles"][0]["supported_affordances"].pop()),
            (POLICY, "policy", lambda value: value["objective_weights"].__setitem__("goal_loss", 0.0)),
            (POLICY, "policy", lambda value: value["selection"].__setitem__("robust_dominance_margin", -1.0)),
            (POLICY, "policy", lambda value: value["claim_policy"].__setitem__("selection_is_advisory_not_proposal", False)),
        )
        for index, (source, argument, mutation) in enumerate(mutations):
            value = copy.deepcopy(json.loads(source.read_text()))
            mutation(value)
            path = directory / f"attack-{index}.json"
            path.write_bytes(canonical(value))
            try:
                build(**{argument: path})
                refused.append(False)
            except (RobustGoalEmbodimentSelectionError, ValueError, OSError, KeyError):
                refused.append(True)
        check("lineage_constraint_branch_goal_embodiment_weight_margin_and_claim_attacks_fail_closed", all(refused))
    check("selection_remains_advisory_untrained_nonsafety_unproposed_and_nondispatching", result["action_selection_executed"] and not result["learned_policy_claimed"] and not any(result[key] for key in ("proposal_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "independent_safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round656.robust-goal-embodiment-selection-evidence.v1", "round": 656, "gate": 8, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round_656_gate7_evidence_identity": result["round_656_gate7_evidence_identity"], "round_656_gate7_receipt_id": result["round_656_gate7_receipt_id"], "scene_state_identity": result["scene_state_identity"], "robust_goal_embodiment_selection_receipt_id": result["robust_goal_embodiment_selection_receipt_id"], "counts": result["counts"], "selected_affordances": {goal_id: value["selected_affordance_id"] for goal_id, value in goals.items()}, "robust_dominance_margins": {goal_id: value["robust_dominance_margin"] for goal_id, value in goals.items()}, "action_selection_executed": True, "proposal_emitted": False, "repository_fixture_only": True, "learned_policy_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "independent_safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-robust-goal-embodiment-selection-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
