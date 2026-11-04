"""Run a development closed-loop decision campaign with the frozen Round 676 model."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode, write_report
from src.round680_integrated_decision_scorer import IntegratedDecisionScorer


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--episodes-per-task", type=int, default=1)
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--model-horizon", type=int, choices=(1, 2, 4, 8), default=8)
    parser.add_argument("--uncertainty-penalty", type=float, default=0.0)
    parser.add_argument("--base-seed", type=int, default=679000)
    parser.add_argument("--integrated-head", action="store_true")
    parser.add_argument("--campaign-role", choices=("development", "fresh_g4"), default="development")
    parser.add_argument("--output", type=Path, default=Path("build-round679-core-simulation/development-closed-loop.json"))
    args = parser.parse_args()
    root = args.root.resolve()
    if args.episodes_per_task <= 0 or args.steps <= 0:
        raise SystemExit("episodes-per-task and steps must be positive")
    if args.campaign_role == "fresh_g4" and not (args.integrated_head and args.episodes_per_task == 30 and args.steps == 8 and args.base_seed == 682000):
        raise SystemExit("fresh G4 requires the integrated head, 30 episodes/task, eight decisions/episode, and base seed 682000")
    adapter = FrozenRound676EnsembleAdapter(root)
    integrated = IntegratedDecisionScorer(root) if args.integrated_head else None
    episodes = []
    for task_index, task in enumerate(TASKS):
        for episode_index in range(args.episodes_per_task):
            seed = args.base_seed + task_index * 10000 + episode_index
            episodes.append(run_closed_loop_episode(root, adapter, task, seed, args.steps, episode_index, args.model_horizon, args.uncertainty_penalty, None if integrated is None else integrated.score))
    traces = [row for episode in episodes for row in episode["trace"]]
    epsilon = 0.005
    epsilon_optimal_count = sum(row["selected_oracle_regret"] <= epsilon for row in traces)
    task_metrics = {}
    for task in TASKS:
        task_traces = [row for episode in episodes if episode["task"] == task for row in episode["trace"]]
        task_metrics[task] = {
            "decision_count": len(task_traces),
            "epsilon_optimal_rate": sum(row["selected_oracle_regret"] <= epsilon for row in task_traces) / len(task_traces),
            "mean_selected_true_advantage": sum(row["selected_true_advantage"] for row in task_traces) / len(task_traces),
            "mean_selected_oracle_regret": sum(row["selected_oracle_regret"] for row in task_traces) / len(task_traces),
        }
    report = {
        "schema": "worldmodel.round679.development-closed-loop-decision-report.v1",
        "round": 679,
        "status": "fresh_g4_campaign_complete_pending_independent_verification" if args.campaign_role == "fresh_g4" else "development_evidence_not_protected_acceptance",
        "campaign_role": args.campaign_role,
        "model": "round680_integrated_dynamics_and_shared_value_head" if integrated is not None else "frozen_round676_ranked_three_member_ensemble",
        "model_artifact_id": None if integrated is None else integrated.artifact_id,
        "model_horizon": args.model_horizon,
        "uncertainty_penalty": args.uncertainty_penalty,
        "base_seed": args.base_seed,
        "scope_sha256": sha256(root / "specs/round679_simulation_decision_core.json"),
        "episode_count": len(episodes),
        "decision_count": len(traces),
        "task_count": len({episode["task"] for episode in episodes}),
        "all_decisions_pre_outcome": all(episode["all_decisions_pre_outcome"] for episode in episodes),
        "all_permutation_checks_passed": all(episode["all_permutation_checks_passed"] for episode in episodes),
        "all_counterfactuals_opened_after_decision_freeze": all(episode["all_counterfactuals_opened_after_decision_freeze"] for episode in episodes),
        "all_executed_actions_changed_state": all(row["state_changed"] for row in traces),
        "matched_oracle_decision_count": sum(row["selected_matches_oracle"] for row in traces),
        "matched_oracle_decision_accuracy": sum(row["selected_matches_oracle"] for row in traces) / len(traces),
        "mean_selected_true_advantage": sum(row["selected_true_advantage"] for row in traces) / len(traces),
        "mean_selected_oracle_regret": sum(row["selected_oracle_regret"] for row in traces) / len(traces),
        "epsilon_optimal_regret_threshold": epsilon,
        "epsilon_optimal_decision_count": epsilon_optimal_count,
        "epsilon_optimal_decision_rate": epsilon_optimal_count / len(traces),
        "task_metrics": task_metrics,
        "episodes_with_multiple_selected_actions": sum(episode["distinct_selected_action_count"] > 1 for episode in episodes),
        "hardware_dispatch_count": 0,
        "fresh_g4_episode_count": len(episodes) if args.campaign_role == "fresh_g4" else 0,
        "image_video_or_3d_generation_used": False,
        "episodes": episodes,
    }
    unsigned = json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
    report["report_id"] = hashlib.sha256(unsigned).hexdigest()
    output = args.output if args.output.is_absolute() else root / args.output
    write_report(output, report)
    print(json.dumps({key: report[key] for key in ("status", "episode_count", "decision_count", "task_count", "all_decisions_pre_outcome", "all_permutation_checks_passed", "all_counterfactuals_opened_after_decision_freeze", "all_executed_actions_changed_state", "matched_oracle_decision_accuracy", "epsilon_optimal_decision_rate", "mean_selected_true_advantage", "mean_selected_oracle_regret", "episodes_with_multiple_selected_actions", "report_id")}, indent=2))


if __name__ == "__main__":
    main()
