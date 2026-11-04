from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_action_causal_discrimination.json"
PREDECESSOR_PATH = ROOT / "build-round675-evaluation" / "protected-result-verification.json"
ROLE_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "round676-preregistration-audit-attempt-2.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 preregistration audit is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    predecessor = json.loads(PREDECESSOR_PATH.read_text(encoding="utf-8"))
    checks = {
        "predecessor_verified_rejection": predecessor["passed"] is True and predecessor["protected_experiment_verdict"] == "rejected" and predecessor["failed_gates"] == ["action_identification_mean_true_advantage"],
        "predecessor_identity_bound": spec["predecessor"]["protected_result_id"] == predecessor["protected_result_id"] and spec["predecessor"]["protected_verification_evidence_id"] == predecessor["evidence_id"],
        "single_testable_hypothesis": "matched-action ranking loss" in spec["hypothesis"] and "without degrading" in spec["hypothesis"],
        "falsification_conjunctive": "Reject if any" in spec["falsification"] and spec["retained_acceptance"]["conjunctive"] is True,
        "fresh_roles_required": spec["fresh_role_assignment"]["exclude_all_round675_assigned_episode_ids"] is True and spec["governance"]["round675_protected_roles_may_not_be_reopened"] is True,
        "role_counts_exact": list(spec["fresh_role_assignment"]["per_task_counts"].values()) == [40, 10, 10, 10, 10] and spec["fresh_role_assignment"]["total_all_tasks"] == 240,
        "assignment_outcome_blind": spec["fresh_role_assignment"]["input_fields"] == ["env_id", "episode_id"] and spec["fresh_role_assignment"]["outcome_reward_success_terminal_and_hdf5_fields_forbidden"] is True,
        "same_state_candidate_scoring": "true observed next-state delta" in spec["training_objective"]["candidate_score"],
        "eight_candidates": spec["training_objective"]["ranking_candidate_count"] == 8 and spec["retained_acceptance"]["matched_action_candidate_count"] == 8,
        "train_only_hard_negatives": "development-train" in spec["training_objective"]["candidate_set"] and spec["training_objective"]["ranking_target_or_candidate_outcomes_from_protected_roles_forbidden"] is True,
        "negative_targets_forbidden": spec["training_objective"]["negative_transition_targets_used"] is False,
        "base_objective_retained": "unchanged Round 675" in spec["training_objective"]["base_objective"],
        "architecture_unchanged": spec["training_objective"]["architecture_change"].startswith("none"),
        "ablations_complete": len(spec["required_ablations"]) == 8 and all(task in " ".join(spec["required_ablations"]) for task in ["PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"]),
        "all_prior_gates_retained": spec["retained_acceptance"]["all_round675_twelve_gates_retained"] is True and spec["retained_acceptance"]["threshold_rules_unchanged"] is True,
        "causal_gate_strengthened": spec["retained_acceptance"]["matched_action_mean_true_advantage_strictly_positive"] is True and spec["retained_acceptance"]["primary_vs_base_no_ranking_mean_advantage_strictly_greater"] is True,
        "zero_authority": all(spec["governance"][key] is False for key in ["training_authorized", "calibration_authorized", "protected_evaluation_authorized", "progress_increase_authorized"]),
        "forbidden_claims_complete": all(term in spec["claims_forbidden"] for term in ["real hardware competence", "raw perception competence", "independent safety validation", "deployment approval", "physical execution authority"]),
        "role_commitment_absent_at_audit": not ROLE_PATH.exists(),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "pre_role_preregistration_audit",
        "attempt": 2,
        "supersedes_failed_audit_evidence_id": "7ab84988e5b0ca31b740c36061dd36ecb5469a9ad3cc9cb98627b782b40684c8",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "spec_sha256": hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest(),
        "role_commitment_present": False,
        "hdf5_opened": False,
        "new_episode_values_opened": False,
        "training_started": False,
        "claim_boundary": "Preregistration only; no role identities, HDF5 values, training, calibration, protected evaluation, capability, or product progress claim.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "spec_sha256", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
