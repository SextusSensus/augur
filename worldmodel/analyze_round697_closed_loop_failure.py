from __future__ import annotations

import json
from pathlib import Path
import numpy as np

from src.round680_decision_head import canonical_id


def main() -> None:
    root = Path(__file__).resolve().parent; report = json.loads((root / "build-round697-arbitrated-planner-development/development-campaign.json").read_text()); penalties = [0.0, .05, .1, .25, .5, 1.0, 2.0, 4.0]; sweep = []
    for penalty in penalties:
        regrets, per_task = [], {}
        for episode in report["episodes"]:
            for row in episode["trace"]:
                scores = np.asarray(row["candidate_scores"]) - penalty * np.asarray(row["candidate_uncertainty"]); selected = int(np.argmax(scores)); truth = np.asarray(row["true_candidate_utilities"]); regret = float(truth.max() - truth[selected]); regrets.append(regret); per_task.setdefault(episode["task"], []).append(regret)
        sweep.append({"penalty": penalty, "epsilon_optimal_rate": float(np.mean(np.asarray(regrets) <= .005)), "mean_regret": float(np.mean(regrets)), "per_task_mean_regret": {task: float(np.mean(values)) for task, values in per_task.items()}})
    failures = {}
    for task in ("PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"):
        rows = [{"seed": episode["seed"], "step": row["step"], "regret": row["selected_oracle_regret"], "advantage": row["selected_true_advantage"], "selected_uncertainty": row["candidate_uncertainty"][row["selected_candidate_index"]]} for episode in report["episodes"] if episode["task"] == task for row in episode["trace"] if row["selected_oracle_regret"] > .005]; failures[task] = sorted(rows, key=lambda item: item["regret"], reverse=True)
    result = {"schema": "worldmodel.round697.closed-loop-failure-analysis.v1", "round": 697, "status": "analysis_only_no_training_or_threshold_selection", "campaign_report_id": report["report_id"], "failed_gates": ["each_task_regret", "all_episodes_nonconstant"], "constant_action_episodes": [{"task": episode["task"], "seed": episode["seed"]} for episode in report["episodes"] if episode["distinct_selected_action_count"] <= 1], "regret_failures": failures, "uncertainty_penalty_sweep": sweep, "uncertainty_penalty_repairs_failure": False, "diagnosis": "rare high-regret one-step errors dominate Pick mean regret while arbitration ensemble uncertainty does not identify them; two constant-action episodes indicate local one-step action ranking can remain behaviorally collapsed", "next_hypothesis": "cross-model disagreement-aware robust branching or a two-step causal rollout must be evaluated on fresh development seeds", "round697_records_allowed_for_training": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; result["evidence_id"] = canonical_id(result); output = root / "build-round697-arbitrated-planner-development/failure-analysis.json"; output.write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
