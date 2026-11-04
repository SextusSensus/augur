"""Development-only sweep of preregistered rollout/risk decision objectives."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode, write_report


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build-round679-core-simulation/decision-objective-sweep.json"
HORIZONS = (1, 2, 4, 8)
PENALTIES = (0.0, 0.25, 0.5, 1.0)


def canonical_id(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main() -> None:
    adapter = FrozenRound676EnsembleAdapter(ROOT)
    configurations = []
    for horizon in HORIZONS:
        for penalty in PENALTIES:
            episodes = [
                run_closed_loop_episode(ROOT, adapter, task, 679000 + task_index * 10000, 3, 0, horizon, penalty)
                for task_index, task in enumerate(TASKS)
            ]
            traces = [row for episode in episodes for row in episode["trace"]]
            accuracy = sum(row["selected_matches_oracle"] for row in traces) / len(traces)
            advantage = float(np.mean([row["selected_true_advantage"] for row in traces]))
            regret = float(np.mean([row["selected_oracle_regret"] for row in traces]))
            diverse = sum(episode["distinct_selected_action_count"] > 1 for episode in episodes)
            configurations.append({
                "model_horizon": horizon,
                "uncertainty_penalty": penalty,
                "episode_count": len(episodes),
                "decision_count": len(traces),
                "matched_oracle_decision_accuracy": accuracy,
                "mean_selected_true_advantage": advantage,
                "mean_selected_oracle_regret": regret,
                "episodes_with_multiple_selected_actions": diverse,
                "all_invariants_passed": all(e["all_decisions_pre_outcome"] and e["all_permutation_checks_passed"] and e["all_counterfactuals_opened_after_decision_freeze"] for e in episodes),
                "positive_preflight": accuracy > 0.125 and advantage > 0 and diverse == len(episodes),
            })
            print(json.dumps(configurations[-1]), flush=True)
    ordered = sorted(configurations, key=lambda row: (-row["positive_preflight"], -row["mean_selected_true_advantage"], row["mean_selected_oracle_regret"], -row["matched_oracle_decision_accuracy"], row["model_horizon"], row["uncertainty_penalty"]))
    report = {
        "schema": "worldmodel.round679.decision-objective-development-sweep.v1",
        "round": 679,
        "status": "development_only_no_fresh_acceptance_roles_opened",
        "seeds": [679000, 689000, 699000],
        "decisions_per_configuration": 9,
        "configuration_count": len(configurations),
        "selection_rule": "positive gate first, then maximum mean selected true advantage, minimum regret, maximum oracle accuracy, shorter horizon, smaller uncertainty penalty",
        "configurations": configurations,
        "selected_configuration": ordered[0],
        "any_positive_configuration": any(row["positive_preflight"] for row in configurations),
        "fresh_closed_loop_episode_count": 0,
        "hardware_dispatch_count": 0,
    }
    report["report_id"] = canonical_id(report)
    write_report(OUT, report)
    print(json.dumps({"any_positive_configuration": report["any_positive_configuration"], "selected_configuration": report["selected_configuration"], "report_id": report["report_id"]}, indent=2))


if __name__ == "__main__":
    main()
