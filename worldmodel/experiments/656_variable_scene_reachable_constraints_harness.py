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

from src.variable_scene_reachable_constraints import VariableSceneReachableConstraintsError, compile_variable_scene_reachable_constraints
from src.variable_scene_reasoning_contract import canonical

G6_EVIDENCE = ROOT / "data/round-656-heldout-relation-affordance-composition-evidence.json"
G6_RESULT = ROOT / "data/round-656-heldout-relation-affordance-composition.json"
SCENES = ROOT / "data/round-656-heldout-variable-scene-generalization.json"
POLICY = ROOT / "specs/round656_gate7_variable_scene_reachable_constraint_policy.json"
FAMILIES = ["entity_completeness", "finite_interval", "collision_clearance", "capability", "effect_semantics"]


def build(g6_evidence: Path = G6_EVIDENCE, g6_result: Path = G6_RESULT, scenes: Path = SCENES, policy: Path = POLICY) -> dict:
    return compile_variable_scene_reachable_constraints(g6_evidence, g6_result, scenes, policy)


def main() -> int:
    inputs = (G6_EVIDENCE, G6_RESULT, SCENES, POLICY)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    branches, domains = result["branches"], result["domains"]
    verdicts = [verdict for domain in domains for verdict in domain["constraint_verdicts"]]
    pair_checks = [pair for verdict in verdicts if verdict["constraint_family"] == "collision_clearance" for pair in verdict["witness"]["pair_checks"]]
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate6_lineage_is_exact_and_self_verified", result["round_656_gate6_evidence_identity"] == "df25abb733699d35598da6b47a3787f69dc4af90ece6cf313e1ac0b9525a21f6" and result["round_656_gate6_receipt_id"] == "68e5794ef2e8e98275f987b8ad8d93b146b031c954e28bf7794a4a8fb15144ae")
    check("exact_twelve_entity_heldout_scene_is_propagated", result["scene_id"] == "heldout-crowded-aisle-402" and result["scene_state_identity"] == "b4ce1c71ddaed3acba92fe3403fc1844d0c5d3751e8906d6cabab7264c28414b" and all(branch["all_entities_jointly_present"] for branch in branches))
    check("only_two_certified_available_affordances_receive_rollouts", {branch["affordance_id"] for branch in branches} == {"pass-person-c", "observe-door-d"} and result["excluded_affordances"] == {"lift-parcel-d": "unavailable", "place-parcel-d": "unresolved", "support-parcel-d": "unavailable"})
    check("three_person_motion_modes_and_one_observation_hold_are_retained", {branch["mode_id"] for branch in branches} == {"person-lower-vx", "person-mid-vx", "person-upper-vx", "observation-hold"})
    check("all_four_branches_cover_three_slices_and_two_tubes", len(branches) == 4 and all(len(branch["time_slices"]) == 3 and len(branch["tube_segments"]) == 2 for branch in branches))
    check("twenty_domains_and_one_hundred_family_verdicts_all_pass", result["status"] == "all_variable_scene_branches_universally_constrained" and result["counts"] == {"reachable_action_count": 2, "excluded_action_count": 3, "branch_count": 4, "time_slice_count": 12, "tube_count": 8, "domain_count": 20, "family_verdict_count": 100, "pass_count": 100, "fail_count": 0, "unresolved_count": 0} and result["all_universal_constraints_pass"])
    check("every_domain_has_each_constraint_family_once_in_frozen_order", all([verdict["constraint_family"] for verdict in domain["constraint_verdicts"]] == FAMILIES and domain["all_constraints_pass"] for domain in domains))
    check("all_slices_and_tube_hulls_retain_every_entity", all(next(verdict for verdict in domain["constraint_verdicts"] if verdict["constraint_family"] == "entity_completeness")["witness"] == {"expected": 12, "observed": 12} for domain in domains))
    check("all_720_position_interval_bounds_are_finite_and_noninverted", sum(next(verdict for verdict in domain["constraint_verdicts"] if verdict["constraint_family"] == "finite_interval")["witness"]["interval_count"] for domain in domains) == 720 and all(next(verdict for verdict in domain["constraint_verdicts"] if verdict["constraint_family"] == "finite_interval")["witness"]["all_finite_noninverted"] for domain in domains))
    minimum_clearance = min(pair["clearance_lower_bound_m"] for pair in pair_checks)
    check("all_forty_forbidden_pair_checks_exceed_five_centimeters", len(pair_checks) == 40 and minimum_clearance > 0.338 and all(pair["verdict"] == "pass" and pair["clearance_lower_bound_m"] >= pair["required_clearance_m"] == 0.05 for pair in pair_checks))
    pass_terminal = [branch["time_slices"][-1]["effect_state"]["base_progress_interval_m"] for branch in branches if branch["affordance_id"] == "pass-person-c"]
    check("pass_effect_propagates_shared_action_interval_across_all_motion_modes", pass_terminal == [[0.075, 0.125]] * 3 and all(branch["time_slices"][-1]["effect_state"]["clearance_preserved"] for branch in branches if branch["affordance_id"] == "pass-person-c"))
    observe = next(branch for branch in branches if branch["affordance_id"] == "observe-door-d")
    check("observe_effect_refines_belief_without_mutating_physical_door_state", not observe["time_slices"][0]["effect_state"]["door_belief_refined"] and all(row["effect_state"]["door_belief_refined"] and not row["effect_state"]["physical_door_state_mutated"] for row in observe["time_slices"][1:]))
    check("all_nested_and_set_identities_are_canonical", all(verdict["constraint_verdict_identity"] == hashlib.sha256(canonical({key: value for key, value in verdict.items() if key != "constraint_verdict_identity"})).hexdigest() for verdict in verdicts) and all(domain["domain_identity"] == hashlib.sha256(canonical({key: value for key, value in domain.items() if key != "domain_identity"})).hexdigest() for domain in domains) and result["variable_scene_reachable_constraint_receipt_id"] == hashlib.sha256(canonical({key: value for key, value in result.items() if key != "variable_scene_reachable_constraint_receipt_id"})).hexdigest())

    with tempfile.TemporaryDirectory(prefix="wm656-g7-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_variable_scene_reachable_constraints.py"), "--gate6-evidence", str(G6_EVIDENCE), "--gate6-result", str(G6_RESULT), "--heldout-scenes", str(SCENES), "--policy", str(POLICY), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("variable_scene_reachable_constraint_receipt_id") == result["variable_scene_reachable_constraint_receipt_id"] == build()["variable_scene_reachable_constraint_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        refused = []
        mutations = (
            (G6_EVIDENCE, "g6_evidence", lambda value: value.__setitem__("evidence_identity", "0" * 64)),
            (G6_RESULT, "g6_result", lambda value: value["affordance_certificates"][1].__setitem__("disposition", "unavailable")),
            (SCENES, "scenes", lambda value: value["scenes"][1]["entities"].pop()),
            (POLICY, "policy", lambda value: value["time_grid_s"].append(0.75)),
            (POLICY, "policy", lambda value: value["eligible_affordances"].append("place-parcel-d")),
            (POLICY, "policy", lambda value: value["forbidden_collision_pairs"].pop()),
            (POLICY, "policy", lambda value: value["expected_counts"].__setitem__("pass_count", 1)),
            (POLICY, "policy", lambda value: value["resource_bounds"].__setitem__("maximum_domains", 1)),
        )
        for index, (source, argument, mutation) in enumerate(mutations):
            value = copy.deepcopy(json.loads(source.read_text()))
            mutation(value)
            path = directory / f"attack-{index}.json"
            path.write_bytes(canonical(value))
            kwargs = {argument: path}
            try:
                build(**kwargs)
                refused.append(False)
            except (VariableSceneReachableConstraintsError, ValueError, OSError, KeyError):
                refused.append(True)
        check("lineage_disposition_scene_grid_action_collision_count_and_resource_attacks_fail_closed", all(refused))
    check("reachable_constraints_remain_unselected_untrained_nonsafety_and_nondispatching", result["joint_reachable_consequence_execution_performed"] and result["constraint_evaluation_executed"] and not result["learned_prediction_claimed"] and not any(result[key] for key in ("action_selection_executed", "proposal_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "independent_safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round656.variable-scene-reachable-constraints-evidence.v1", "round": 656, "gate": 7, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round_656_gate6_evidence_identity": result["round_656_gate6_evidence_identity"], "round_656_gate6_receipt_id": result["round_656_gate6_receipt_id"], "scene_state_identity": result["scene_state_identity"], "variable_scene_reachable_constraint_receipt_id": result["variable_scene_reachable_constraint_receipt_id"], "counts": result["counts"], "minimum_forbidden_pair_clearance_m": minimum_clearance, "all_universal_constraints_pass": result["all_universal_constraints_pass"], "joint_reachable_consequence_execution_performed": True, "constraint_evaluation_executed": True, "action_selection_executed": False, "proposal_emitted": False, "repository_fixture_only": True, "learned_prediction_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "independent_safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-variable-scene-reachable-constraints-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
