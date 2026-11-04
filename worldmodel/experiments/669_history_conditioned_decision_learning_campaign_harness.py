from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

SPEC = ROOT / "specs/round669_gate1_history_conditioned_decision_learning.json"
PREDECESSOR = ROOT / "data/round-668-completion-seal-evidence.json"
EXPECTED_PREDECESSOR = "19ef34b64365964180ad756278e8f62954f70ea974725a9557986e1831c5d174"


def main() -> int:
    spec = json.loads(SPEC.read_text())
    predecessor = json.loads(PREDECESSOR.read_text())
    checks = []

    def check(name: str, value: bool) -> None:
        checks.append({"name": name, "passed": bool(value)})

    body = dict(predecessor)
    identity = body.pop("evidence_identity")
    result = spec["preserved_round668_result"]
    contract = spec["nonvisual_contract"]
    requirements = spec["train_only_requirements"]
    leakage = spec["leakage_policy"]
    check("round668_predecessor_is_exact", identity == EXPECTED_PREDECESSOR == hashlib.sha256(canonical(body)).hexdigest())
    check("negative_prediction_and_decision_result_is_preserved", result["prediction_criteria"] == [10, 17] and result["decision_criteria"] == [1, 6])
    check("decision_failure_and_analytic_signal_are_preserved", result["vector_success_rate"] == 0 and result["analytic_success_rate"] > .60)
    check("latent_shift_coverage_failure_is_preserved", result["stress_trajectory_coverage"] < .30)
    check("four_causal_failure_mechanisms_are_frozen", len(spec["causal_diagnosis"]) == 4)
    check("history_identification_hypothesis_is_explicit", "history identifies latent physical context" in spec["hypotheses"][0])
    check("decision_aware_training_hypothesis_is_explicit", "candidate outcomes" in spec["hypotheses"][1] and "pairwise" in spec["hypotheses"][1])
    check("planning_level_fallback_hypothesis_is_explicit", all(term in spec["hypotheses"][2] for term in ("planning-level", "analytic fallback", "abstention")))
    check("history_contract_is_typed_and_masked", len(contract["history_inputs"]) == 5 and "observation masks" in contract["history_inputs"])
    check("decision_contract_contains_context_goal_candidates_and_limits", len(contract["decision_inputs"]) == 5)
    check("probabilistic_value_risk_and_fallback_outputs_are_required", len(contract["outputs"]) == 7)
    check("visual_generation_is_out_of_scope", set(contract["excluded_modalities"]) == {"image", "video", "rendered 3D world"})
    check("train_only_identification_and_ablation_are_required", requirements["history_lengths"] == [0, 4, 8, 16] and requirements["state_only_context_ablation_required"])
    check("decision_learning_baselines_and_safety_are_required", all(requirements[key] for key in ("candidate_outcomes_are_train_role_only", "episode_grouped_cross_validation", "rollout_distance_selector_baseline_required", "analytic_selector_baseline_required", "random_selector_baseline_required", "constraint_noninferiority_required")))
    check("opened_round668_evidence_cannot_leak", leakage["round668_opened_targets_forbidden"] and leakage["round668_opened_outcomes_forbidden"] and leakage["protected_roles_unassigned_at_gate1"] and leakage["protected_outcomes_absent_at_gate1"])
    check("hardware_safety_deployment_and_execution_are_withheld", all(any(term in claim for claim in spec["claim_boundary"]["not_claimed"]) for term in ("real-hardware", "safety", "deployment", "physical execution")))
    passed = sum(row["passed"] for row in checks)
    evidence = {
        "schema": "worldmodel.round669.history-conditioned-decision-learning-campaign-evidence.v1",
        "round": 669,
        "gate": 1,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "predecessor_seal": EXPECTED_PREDECESSOR,
        "protected_roles_assigned": False,
        "protected_outcomes_materialized": False,
        "training_performed": False,
        "learned_claim_authorized": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-669-history-conditioned-decision-learning-campaign-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
