from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

GATE3 = ROOT / "data/round-669-train-only-decision-dataset-evidence.json"
PREREG = ROOT / "specs/round669_gate4_train_only_value_cross_validation_preregistration.json"
GATE3_ID = "b02e190cc97b78cd3a770ecd94783527c13da3d2d9cf6639df9fcf593f244895"


def main() -> int:
    gate3 = json.loads(GATE3.read_text()); prereg = json.loads(PREREG.read_text())
    body = dict(gate3); identity = body.pop("evidence_identity")
    evaluation, features, models, loss, selection = (prereg[name] for name in ("evaluation", "candidate_features", "models", "loss", "selection"))
    checks = []
    def check(name: str, value: bool) -> None: checks.append({"name": name, "passed": bool(value)})
    check("gate3_lineage_is_exact", identity == GATE3_ID == hashlib.sha256(canonical(body)).hexdigest())
    check("decision_dataset_lineage_is_exact", prereg["decision_dataset_receipt_id"] == gate3["decision_dataset_receipt_id"])
    check("cross_validation_is_episode_grouped_and_outcome_blind", "five-fold episode-grouped" in evaluation["protocol"] and evaluation["selection_is_outcome_blind_within_each_validation_fold"])
    check("failure_blocks_protected_assignment", evaluation["failed_result_blocks_protected_seed_assignment"])
    check("common_features_are_candidate_conditioned", len(features["common"]) == 8 and "candidate index" in features["common"][2])
    check("history_and_state_ablation_are_matched", "four by twenty-eight" in features["history_conditioned_addition"] and "no history" in features["state_only_ablation"])
    check("latent_friction_is_excluded", features["latent_friction_value_is_never_an_input"])
    check("two_families_and_ten_fold_models_are_exact", len(models["families"]) == 2 and models["fold_models_per_family"] == 5)
    check("probabilistic_multitask_heads_are_complete", len(models["heads"]) == 5 and "log variance" in models["heads"][1])
    check("optimizer_budget_is_exact", models["optimizer_steps_per_fold_model"] == 600 and models["runtime_optimizer_step_total"] == 6000)
    check("ten_distinct_seeds_are_frozen", len(set(models["seeds"]["history"] + models["seeds"]["state_only"])) == 10)
    check("proper_ranking_and_context_losses_are_weighted", len(loss) == 6 and all(loss[name] > 0 for name in ("Gaussian terminal-distance NLL", "binary success log loss", "binary constraint log loss", "pairwise logistic preference", "context-regime cross entropy")))
    check("four_required_baseline_selectors_are_defined", all(name in selection for name in ("analytic_selector", "rollout_distance_selector", "random_selector", "state_only_selector")))
    check("nine_metrics_and_six_requirements_are_frozen", len(prereg["reported_metrics"]) == 9 and len(prereg["qualification_requirements"]) == 6)
    check("full_replay_and_no_retry_are_required", prereg["artifact_policy"]["byte_identical_full_training_replay_required"] and prereg["artifact_policy"]["no_checkpoint_selection_or_retry"])
    check("protected_hardware_and_deployment_authority_are_absent", not any(prereg["claim_boundary"].values()))
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round669.train-only-value-cross-validation-preregistration-evidence.v1","round":669,"gate":4,"stage":"preregistration","status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"preregistration_sha256":hashlib.sha256(PREREG.read_bytes()).hexdigest(),"optimizer_steps_authorized":6000,"training_performed":False,"protected_roles_assigned":False,"protected_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT / "data/round-669-train-only-value-cross-validation-preregistration-evidence.json").write_bytes(canonical(evidence)); assert len(checks) == passed == 16, json.dumps(evidence, indent=2); print(json.dumps(evidence, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
