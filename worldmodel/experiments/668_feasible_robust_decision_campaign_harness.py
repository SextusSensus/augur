from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

SPEC = ROOT / "specs/round668_gate1_feasible_robust_decision_campaign.json"
PREDECESSOR = ROOT / "data/round-667-completion-seal-evidence.json"
EXPECTED_PREDECESSOR = "cb199cf25ceeaf6b856848fce8087694aeba7c887901c335103cee07b915528c"


def main() -> int:
    spec = json.loads(SPEC.read_text())
    predecessor = json.loads(PREDECESSOR.read_text())
    checks = []
    def check(name, value): checks.append({"name": name, "passed": bool(value)})
    body = dict(predecessor); identity = body.pop("evidence_identity")
    feasibility = spec["train_only_feasibility_gate"]
    roles = spec["protected_roles_after_feasibility"]
    check("round667_predecessor_is_exact", identity == EXPECTED_PREDECESSOR == hashlib.sha256(canonical(body)).hexdigest())
    check("negative_predecessor_is_preserved", predecessor["scientific_verdict"] == "sealed_valid_negative_prediction_and_decision_experiment")
    check("same_campaign_retry_is_forbidden", spec["round667_findings_preserved"]["same_campaign_retry_forbidden"])
    check("problem_is_physical_prediction_and_decision", "physical model" in spec["problem_statement"] and "action selection" in spec["problem_statement"])
    check("visual_generation_is_out_of_scope", set(spec["nonvisual_contract"]["excluded_modalities"]) == {"image", "video", "rendered 3D world"})
    check("state_action_contact_goal_inputs_are_typed", all(any(term in item for item in spec["nonvisual_contract"]["inputs"]) for term in ("entity", "robot", "contact", "goal", "action", "horizon")))
    check("probabilistic_rollout_and_decision_outputs_are_required", len(spec["nonvisual_contract"]["outputs"]) == 7)
    check("feasibility_precedes_protected_assignment", feasibility["must_precede_protected_seed_assignment"])
    check("feasibility_population_and_candidates_are_substantial", feasibility["minimum_scene_count"] >= 64 and feasibility["minimum_candidates_per_scene"] >= 16)
    check("longer_horizons_are_frozen", feasibility["candidate_horizon_steps"] == [20, 40, 80])
    check("feasibility_requires_success_and_failure_diversity", feasibility["required_oracle_success_rate"] >= .5 and feasibility["required_scenes_with_success_and_failure_candidates_fraction"] >= .75)
    check("feasibility_requires_metric_separation", feasibility["required_median_best_worst_goal_distance_gap_m"] >= .08 and feasibility["required_median_oracle_random_regret_m"] >= .03)
    check("failed_feasibility_cannot_open_protected_roles", "do not assign or generate protected roles" in feasibility["failure_action"])
    check("model_and_uncertainty_ablation_family_is_complete", len(spec["model_family"]["required_ablations"]) == 6 and "heteroscedastic" in spec["model_family"]["uncertainty"] and "conformal" in spec["model_family"]["uncertainty"])
    check("future_roles_are_disjoint_and_closed", sum(roles[name] for name in ("train", "calibration", "prediction_heldout", "decision_heldout", "stress")) == 576 and roles["disjoint"] and roles["targets_closed_until_authorized_evaluation"])
    check("claim_boundary_withholds_hardware_safety_and_deployment", all(any(term in claim for claim in spec["claim_boundary"]["not_claimed"]) for term in ("real-hardware", "safety", "deployment", "physical execution")))
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round668.feasible-robust-decision-campaign-evidence.v1","round":668,"gate":1,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"predecessor_seal":EXPECTED_PREDECESSOR,"protected_roles_assigned":False,"protected_targets_materialized":False,"training_performed":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-668-feasible-robust-decision-campaign-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0

if __name__ == "__main__": raise SystemExit(main())
