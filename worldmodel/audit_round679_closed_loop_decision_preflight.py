"""Audit the Round 679 three-task development closed-loop report."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


def canonical_id(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main() -> None:
    root = Path(__file__).resolve().parent
    report_path = root / "build-round679-core-simulation/development-closed-loop.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    unsigned = {key: value for key, value in report.items() if key != "report_id"}
    traces = [row for episode in report.get("episodes", []) for row in episode.get("trace", [])]
    checks = {
        "schema_and_round": report.get("schema") == "worldmodel.round679.development-closed-loop-decision-report.v1" and report.get("round") == 679,
        "development_claim_boundary": report.get("status") == "development_evidence_not_protected_acceptance",
        "report_identity": report.get("report_id") == canonical_id(unsigned),
        "three_tasks_present": report.get("task_count") == 3 and {row.get("task") for row in report.get("episodes", [])} == {"PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"},
        "three_episodes_present": report.get("episode_count") == 3 and len(report.get("episodes", [])) == 3,
        "nine_decisions_present": report.get("decision_count") == 9 and len(traces) == 9,
        "all_decisions_pre_outcome": report.get("all_decisions_pre_outcome") is True and all(row.get("decision_frozen_before_environment_step") is True for row in traces),
        "all_permutation_checks": report.get("all_permutation_checks_passed") is True and all(row.get("permutation_check", {}).get("consistent") is True for row in traces),
        "permutation_error_within_frozen_tolerance": all(float(row["permutation_check"]["maximum_score_error"]) <= 1e-4 for row in traces),
        "finite_eight_candidate_scores": all(len(row.get("candidate_scores", [])) == 8 and np.isfinite(row["candidate_scores"]).all() for row in traces),
        "finite_eight_candidate_uncertainties": all(len(row.get("candidate_uncertainty", [])) == 8 and np.isfinite(row["candidate_uncertainty"]).all() and np.min(row["candidate_uncertainty"]) >= 0 for row in traces),
        "valid_selected_indices": all(isinstance(row.get("selected_candidate_index"), int) and 0 <= row["selected_candidate_index"] < 8 for row in traces),
        "counterfactuals_postfreeze_only": report.get("all_counterfactuals_opened_after_decision_freeze") is True and all(row.get("counterfactual_outcomes_opened_after_decision_freeze") is True for row in traces),
        "eight_counterfactual_outcomes_per_decision": all(len(row.get("true_candidate_utilities", [])) == 8 and len(row.get("candidate_rewards_after_freeze", [])) == 8 and len(row.get("candidate_successes_after_freeze", [])) == 8 for row in traces),
        "counterfactual_reset_within_tolerance": all(float(row.get("maximum_counterfactual_reset_error", 1)) <= 1e-6 and float(row.get("live_restore_error_after_counterfactuals", 1)) <= 1e-6 for row in traces),
        "selected_live_branch_reproduced": all(float(row.get("selected_branch_live_maximum_abs_error", 1)) <= 1e-5 for row in traces),
        "decision_quality_metrics_finite": all(np.isfinite([row.get("selected_true_advantage"), row.get("selected_oracle_regret")]).all() for row in traces) and np.isfinite([report.get("matched_oracle_decision_accuracy"), report.get("mean_selected_true_advantage"), report.get("mean_selected_oracle_regret")]).all(),
        "all_actions_changed_state": report.get("all_executed_actions_changed_state") is True and all(row.get("state_changed") is True and row.get("state_before_sha256") != row.get("state_after_sha256") for row in traces),
        "action_diversity_reported": isinstance(report.get("episodes_with_multiple_selected_actions"), int) and all(row.get("distinct_selected_action_count", 0) >= 1 for row in report.get("episodes", [])),
        "no_hardware_or_visual_generation": report.get("hardware_dispatch_count") == 0 and report.get("image_video_or_3d_generation_used") is False,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {
        "schema": "worldmodel.round679.closed-loop-decision-preflight-audit.v1",
        "round": 679,
        "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "report_id": report.get("report_id"),
        "report_sha256": hashlib.sha256(report_path.read_bytes()).hexdigest(),
        "capability_preflight_verdict": "positive" if report.get("matched_oracle_decision_accuracy", 0) > 0.125 and report.get("mean_selected_true_advantage", 0) > 0 and report.get("episodes_with_multiple_selected_actions") == report.get("episode_count") else "negative",
        "claim_boundary": "development execution proves the loop and custody invariants run; decision-quality metrics are diagnostic and do not satisfy the frozen 90-episode G4 acceptance gate",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    output = root / "build-round679-core-simulation/development-closed-loop-audit.json"
    output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("status", "checks_passed", "checks_total", "report_id", "evidence_id")}, indent=2))
    if evidence["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
