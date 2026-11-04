from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id


def main() -> None:
    root = Path(__file__).resolve().parent
    path = root / "build-round680-decision-head-evaluation/live-bound-preflight.json"
    report = json.loads(path.read_text(encoding="utf-8")); unsigned = {k: v for k, v in report.items() if k != "report_id"}
    traces = [row for episode in report["episodes"] for row in episode["trace"]]
    checks = {
        "schema_and_development_boundary": report.get("schema") == "worldmodel.round679.development-closed-loop-decision-report.v1" and report.get("campaign_role") == "development" and report.get("status") == "development_evidence_not_protected_acceptance",
        "report_identity": report.get("report_id") == canonical_id(unsigned),
        "integrated_artifact_bound": report.get("model") == "round680_integrated_dynamics_and_shared_value_head" and report.get("model_artifact_id") == "83208f32f73f9e1a9181b6ccf8e17da8698a0c942278c0b6f2e220640a0ca440",
        "three_tasks": report.get("task_count") == report.get("episode_count") == 3,
        "nine_decisions": report.get("decision_count") == len(traces) == 9,
        "preoutcome_choices": report.get("all_decisions_pre_outcome") is True,
        "postfreeze_counterfactuals": report.get("all_counterfactuals_opened_after_decision_freeze") is True,
        "permutation_invariance": report.get("all_permutation_checks_passed") is True and max(row["permutation_check"]["maximum_score_error"] for row in traces) <= 1e-6,
        "causal_replay_exact": max(row["maximum_counterfactual_reset_error"] for row in traces) == 0.0 and max(row["live_restore_error_after_counterfactuals"] for row in traces) == 0.0,
        "live_branch_exact": max(row["selected_branch_live_maximum_abs_error"] for row in traces) == 0.0,
        "epsilon_optimal": report.get("epsilon_optimal_decision_rate") == 1.0,
        "positive_advantage": report.get("mean_selected_true_advantage") > 0.0,
        "regret_bounded": report.get("mean_selected_oracle_regret") <= 0.005,
        "all_episodes_nonconstant": report.get("episodes_with_multiple_selected_actions") == 3,
        "finite_outputs": all(np.isfinite(row["candidate_scores"]).all() and np.isfinite(row["candidate_uncertainty"]).all() for row in traces),
        "fresh_and_hardware_unopened": report.get("fresh_g4_episode_count") == 0 and report.get("hardware_dispatch_count") == 0,
    }
    checks = {k: bool(v) for k, v in checks.items()}
    evidence = {"schema": "worldmodel.round680.live-integrated-binding-preflight-verification.v1", "round": 680, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "report_id": report["report_id"], "claim_boundary": "development live-binding evidence only; fresh G4 remains unopened"}
    evidence["evidence_id"] = canonical_id(evidence)
    (path.parent / "live-bound-preflight-verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ("status", "checks_passed", "checks_total", "evidence_id")}, indent=2))
    if evidence["status"] != "passed": raise SystemExit(1)


if __name__ == "__main__": main()
