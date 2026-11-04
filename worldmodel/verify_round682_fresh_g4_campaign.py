from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    path = root / "build-round682-fresh-g4/fresh-g4-campaign.json"
    report = json.loads(path.read_text(encoding="utf-8")); unsigned = {k: v for k, v in report.items() if k != "report_id"}
    episodes = report.get("episodes", []); traces = [row for episode in episodes for row in episode.get("trace", [])]
    regrets = np.asarray([row["selected_oracle_regret"] for row in traces], dtype=np.float64)
    advantages = np.asarray([row["selected_true_advantage"] for row in traces], dtype=np.float64)
    expected_seeds = {*(range(682000, 682030)), *(range(692000, 692030)), *(range(702000, 702030))}
    tasks = ("PickCube-v1", "PushCube-v1", "PegInsertionSide-v1")
    task_metrics = {}
    for task in tasks:
        rows = [row for episode in episodes if episode["task"] == task for row in episode["trace"]]
        task_regret = np.asarray([row["selected_oracle_regret"] for row in rows], dtype=np.float64)
        task_advantage = np.asarray([row["selected_true_advantage"] for row in rows], dtype=np.float64)
        task_metrics[task] = {"decision_count": len(rows), "epsilon_optimal_rate": float(np.mean(task_regret <= 0.005)), "mean_selected_true_advantage": float(np.mean(task_advantage)), "mean_selected_oracle_regret": float(np.mean(task_regret))}
    acceptance = {
        "complete_90_episode_inventory": len(episodes) == 90 and {episode["seed"] for episode in episodes} == expected_seeds,
        "pooled_epsilon_optimal_rate_at_least_0_95": float(np.mean(regrets <= 0.005)) >= 0.95,
        "pooled_mean_selected_advantage_positive": float(np.mean(advantages)) > 0.0,
        "each_task_mean_regret_at_most_0_005": all(row["mean_selected_oracle_regret"] <= 0.005 for row in task_metrics.values()),
        "every_episode_nonconstant": all(episode["distinct_selected_action_count"] > 1 for episode in episodes),
        "all_outputs_finite": all(np.isfinite(row["candidate_scores"]).all() and np.isfinite(row["candidate_uncertainty"]).all() and np.isfinite(row["true_candidate_utilities"]).all() for row in traces),
        "all_choices_preoutcome": all(row["decision_frozen_before_environment_step"] is True for row in traces),
        "all_counterfactuals_postfreeze": all(row["counterfactual_outcomes_opened_after_decision_freeze"] is True for row in traces),
        "candidate_permutation_consistent": all(row["permutation_check"]["consistent"] is True and row["permutation_check"]["maximum_score_error"] <= 1e-6 for row in traces),
        "causal_replay_and_live_branch_exact": all(row["maximum_counterfactual_reset_error"] == 0.0 and row["live_restore_error_after_counterfactuals"] == 0.0 and row["selected_branch_live_maximum_abs_error"] == 0.0 for row in traces),
    }
    acceptance = {k: bool(v) for k, v in acceptance.items()}
    integrity = {
        "schema_role_status": report.get("schema") == "worldmodel.round679.development-closed-loop-decision-report.v1" and report.get("campaign_role") == "fresh_g4" and report.get("status") == "fresh_g4_campaign_complete_pending_independent_verification",
        "report_identity": report.get("report_id") == canonical_id(unsigned),
        "model_artifact_bound": report.get("model_artifact_id") == "83208f32f73f9e1a9181b6ccf8e17da8698a0c942278c0b6f2e220640a0ca440",
        "episode_and_task_counts": report.get("episode_count") == 90 and report.get("task_count") == 3 and report.get("fresh_g4_episode_count") == 90,
        "decision_count_recomputed": report.get("decision_count") == len(traces) == 713,
        "task_metrics_recomputed": all(
            report.get("task_metrics", {}).get(task, {}).get("decision_count") == values["decision_count"]
            and abs(report["task_metrics"][task]["epsilon_optimal_rate"] - values["epsilon_optimal_rate"]) <= 1e-15
            and abs(report["task_metrics"][task]["mean_selected_true_advantage"] - values["mean_selected_true_advantage"]) <= 1e-15
            and abs(report["task_metrics"][task]["mean_selected_oracle_regret"] - values["mean_selected_oracle_regret"]) <= 1e-15
            for task, values in task_metrics.items()
        ),
        "pooled_epsilon_rate_recomputed": abs(report.get("epsilon_optimal_decision_rate") - float(np.mean(regrets <= 0.005))) <= 1e-15,
        "pooled_advantage_recomputed": abs(report.get("mean_selected_true_advantage") - float(np.mean(advantages))) <= 1e-15,
        "pooled_regret_recomputed": abs(report.get("mean_selected_oracle_regret") - float(np.mean(regrets))) <= 1e-15,
        "no_hardware_or_visual_generation": report.get("hardware_dispatch_count") == 0 and report.get("image_video_or_3d_generation_used") is False,
    }
    integrity = {k: bool(v) for k, v in integrity.items()}
    evidence = {
        "schema": "worldmodel.round682.fresh-g4-independent-verification.v1", "round": 682,
        "status": "verified_accepted" if all(integrity.values()) and all(acceptance.values()) else "verified_rejected",
        "integrity_checks_passed": sum(integrity.values()), "integrity_checks_total": len(integrity), "integrity_checks": integrity,
        "acceptance_gates_passed": sum(acceptance.values()), "acceptance_gates_total": len(acceptance), "acceptance_gates": acceptance,
        "episode_count": len(episodes), "decision_count": len(traces), "task_metrics": task_metrics,
        "epsilon_optimal_rate": float(np.mean(regrets <= 0.005)), "mean_selected_true_advantage": float(np.mean(advantages)), "mean_oracle_regret": float(np.mean(regrets)),
        "campaign_report_id": report["report_id"], "campaign_sha256": sha256(path),
        "g4_completed": all(integrity.values()) and all(acceptance.values()), "percentage_awarded": 20.0 if all(integrity.values()) and all(acceptance.values()) else 0.0,
        "claim_boundary": "fresh structured-state simulator decision evidence; no hardware or deployment claim",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    (path.parent / "fresh-g4-verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    if not all(integrity.values()): raise SystemExit(1)


if __name__ == "__main__": main()
