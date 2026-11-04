from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

GATE2 = ROOT / "data/round-669-train-only-context-identification-evidence.json"
POLICY = ROOT / "specs/round669_gate3_train_only_decision_dataset_policy.json"
EXECUTOR = ROOT / "src/train_only_decision_dataset.py"
GATE2_ID = "a9f080ec988c167a77ba1bdb879691f890d4ccbf3587119f317ea4b4fa9cdad3"


def main() -> int:
    gate2 = json.loads(GATE2.read_text())
    policy = json.loads(POLICY.read_text())
    body = dict(gate2); identity = body.pop("evidence_identity")
    population = policy["scene_population"]
    probe = policy["history_probe"]
    branches = policy["candidate_branches"]
    supervision = policy["supervision"]
    validation = policy["train_only_cross_validation"]
    checks = []

    def check(name: str, value: bool) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("gate2_lineage_is_exact", identity == GATE2_ID == hashlib.sha256(canonical(body)).hexdigest())
    check("gate2_context_identification_is_qualified", gate2["status"] == "pass" and gate2["checks_passed"] == 16)
    check("population_is_train_only_and_substantial", policy["role"] == "development_training_only" and population["scene_count"] == 192)
    check("three_regimes_are_balanced", population["scenes_per_regime"] * len(population["friction_regimes"]) == population["scene_count"])
    check("folds_are_episode_grouped", population["episode_grouped_fold_count"] == 5 and "scene index" in population["fold_assignment"])
    check("history_is_observed_before_branching", probe["steps"] == 4 and probe["history_is_observed_before_candidate_branching"])
    check("latent_parameter_is_not_an_input", probe["latent_parameter_excluded_from_model_input"])
    check("candidate_population_is_exact", branches["candidate_count"] == 16 and branches["horizon_steps"] == 80 and branches["outcome_count"] == 3072)
    check("counterfactuals_share_the_same_saved_state", branches["same_saved_state_for_every_candidate"])
    check("direct_outcome_targets_are_complete", len(supervision["per_candidate_targets"]) == 5 and supervision["all_unambiguous_pairs_materialized"])
    check("success_and_pairwise_margins_are_frozen", supervision["success_goal_distance_metres"] == .04 and supervision["pairwise_preference_margin_metres"] == .005)
    check("models_include_required_ablations_and_baselines", set(validation["models"]) == {"history-conditioned candidate value", "state-only candidate value", "rollout-distance selector", "analytic selector", "random selector"})
    check("proper_outcome_and_ranking_losses_are_frozen", len(validation["proper_losses"]) == 3 and "pairwise" in validation["ranking_loss"])
    check("six_conjunctive_requirements_are_frozen", len(validation["requirements"]) == 6 and validation["all_requirements_conjunctive"])
    check("opened_round668_data_is_excluded_and_protected_roles_absent", not policy["protection"]["round668_targets_or_outcomes_reused"] and not any(policy["protection"][name] for name in ("protected_roles_assigned", "protected_targets_materialized", "protected_outcomes_materialized")))
    check("no_hardware_deployment_or_execution_authority", not any(policy["claim_boundary"].values()))
    passed = sum(row["passed"] for row in checks)
    evidence = {
        "schema": "worldmodel.round669.train-only-decision-dataset-policy-evidence.v1",
        "round": 669, "gate": 3, "stage": "policy_freeze",
        "status": "pass" if passed == 16 else "fail", "checks": checks,
        "checks_passed": passed, "checks_total": 16,
        "policy_sha256": hashlib.sha256(POLICY.read_bytes()).hexdigest(),
        "executor_source_sha256": hashlib.sha256(EXECUTOR.read_bytes()).hexdigest(),
        "train_only_simulator_outcomes_generated": 0,
        "protected_roles_assigned": False, "protected_outcomes_materialized": False,
        "learned_claim_authorized": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-669-train-only-decision-dataset-policy-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
