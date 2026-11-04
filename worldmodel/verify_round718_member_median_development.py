from __future__ import annotations
import hashlib, json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close(a, b) -> bool:
    return abs(a - b) <= 1e-15


def main() -> None:
    root = Path(__file__).resolve().parent
    path = root / "build-round718-member-median-development/development-campaign.json"
    report = json.loads(path.read_text())
    episodes = report["episodes"]
    traces = [row for episode in episodes for row in episode["trace"]]
    tasks = ("PickCube-v1", "PushCube-v1", "PegInsertionSide-v1")
    expected_seeds = {*range(718000, 718012), *range(728000, 728012), *range(738000, 738012)}
    regrets = np.asarray([row["selected_oracle_regret"] for row in traces])
    advantages = np.asarray([row["selected_true_advantage"] for row in traces])
    per_task = {}
    for task in tasks:
        rows = [row for episode in episodes if episode["task"] == task for row in episode["trace"]]
        rr = np.asarray([row["selected_oracle_regret"] for row in rows])
        aa = np.asarray([row["selected_true_advantage"] for row in rows])
        per_task[task] = {
            "decision_count": len(rows),
            "epsilon_optimal_rate": float(np.mean(rr <= .005)),
            "mean_selected_true_advantage": float(np.mean(aa)),
            "mean_selected_oracle_regret": float(np.mean(rr)),
        }
    base = json.loads((root / "build-round695-physics-arbitration-training/training-result.json").read_text())
    pre = sha256(root / "specs/round718_member_median_preregistration.json")
    artifact = canonical_id({
        "schema": "worldmodel.round718.member-median-planner.v1",
        "round696_artifact_id": base["result_id"],
        "preregistration_sha256": pre,
    })
    payload = {k: v for k, v in report.items() if k != "report_id"}
    integrity = {
        "schema_status": report.get("schema") == "worldmodel.round718.member-median-development-report.v1" and report.get("status") == "development_campaign_complete_pending_independent_verification",
        "identity": report.get("report_id") == hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "artifact": report.get("model_artifact_id") == artifact and report.get("round696_artifact_id") == base["result_id"],
        "preregistration": report.get("preregistration_sha256") == pre,
        "inventory": len(episodes) == 36 and {e["seed"] for e in episodes} == expected_seeds and {e["task"] for e in episodes} == set(tasks),
        "metrics": close(report["epsilon_optimal_decision_rate"], float(np.mean(regrets <= .005))) and close(report["mean_selected_true_advantage"], float(np.mean(advantages))) and close(report["mean_selected_oracle_regret"], float(np.mean(regrets))),
        "per_task": all(report["task_metrics"][task][key] == value[key] if key == "decision_count" else close(report["task_metrics"][task][key], value[key]) for task, value in per_task.items() for key in value),
        "rule": report.get("selection_rule") == "argmax_median_of_three_round695_arbitrator_member_utilities",
        "firewalls": report.get("round717_outcomes_used_for_numeric_tuning") is False and report.get("round684_access_count") == 0,
        "no_hardware_visual": report.get("hardware_dispatch_count") == 0 and report.get("image_video_or_3d_generation_used") is False,
    }
    integrity = {k: bool(v) for k, v in integrity.items()}
    gates = {
        "epsilon_rate": float(np.mean(regrets <= .005)) >= .95,
        "pooled_advantage": float(np.mean(advantages)) > 0,
        "each_task_advantage": all(value["mean_selected_true_advantage"] >= 0 for value in per_task.values()),
        "each_task_regret": all(value["mean_selected_oracle_regret"] <= .005 for value in per_task.values()),
        "all_episodes_nonconstant": all(e["distinct_selected_action_count"] > 1 for e in episodes),
        "finite": all(np.isfinite(row["candidate_scores"]).all() and np.isfinite(row["candidate_uncertainty"]).all() for row in traces),
        "preoutcome": all(row["decision_frozen_before_environment_step"] for row in traces),
        "postfreeze": all(row["counterfactual_outcomes_opened_after_decision_freeze"] for row in traces),
        "permutation": all(row["permutation_check"]["consistent"] and row["permutation_check"]["maximum_score_error"] <= 1e-6 for row in traces),
        "replay": all(row["maximum_counterfactual_reset_error"] == row["live_restore_error_after_counterfactuals"] == row["selected_branch_live_maximum_abs_error"] == 0 for row in traces),
    }
    gates = {k: bool(v) for k, v in gates.items()}
    accepted = all(integrity.values()) and all(gates.values())
    evidence = {
        "schema": "worldmodel.round718.member-median-development-verification.v1",
        "round": 718,
        "status": "verified_accepted" if accepted else "verified_rejected",
        "integrity_checks_passed": sum(integrity.values()),
        "integrity_checks_total": len(integrity),
        "integrity_checks": integrity,
        "acceptance_gates_passed": sum(gates.values()),
        "acceptance_gates_total": len(gates),
        "acceptance_gates": gates,
        "episode_count": len(episodes),
        "decision_count": len(traces),
        "epsilon_optimal_rate": float(np.mean(regrets <= .005)),
        "mean_regret": float(np.mean(regrets)),
        "mean_advantage": float(np.mean(advantages)),
        "per_task": per_task,
        "g4_permission": "granted" if accepted else "denied",
        "round684_seeds_opened": False,
    }
    evidence["evidence_id"] = canonical_id(evidence)
    out = path.parent / "development-verification.json"
    out.write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()

