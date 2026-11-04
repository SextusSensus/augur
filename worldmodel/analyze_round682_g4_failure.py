from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256


ROOT = Path(__file__).resolve().parent
CAMPAIGN = ROOT / "build-round682-fresh-g4/fresh-g4-campaign.json"
VERIFICATION = ROOT / "build-round682-fresh-g4/fresh-g4-verification.json"
OUTPUT = ROOT / "build-round682-fresh-g4/fresh-g4-failure-analysis.json"


def correlation(x: list[float], y: list[float]) -> float | None:
    xa, ya = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    if len(xa) < 2 or np.std(xa) == 0.0 or np.std(ya) == 0.0:
        return None
    return float(np.corrcoef(xa, ya)[0, 1])


def metrics(rows: list[dict]) -> dict:
    regrets = np.asarray([r["selected_oracle_regret"] for r in rows], dtype=np.float64)
    advantages = np.asarray([r["selected_true_advantage"] for r in rows], dtype=np.float64)
    return {
        "decision_count": len(rows),
        "epsilon_optimal_rate": float(np.mean(regrets <= 0.005)),
        "mean_regret": float(np.mean(regrets)),
        "median_regret": float(np.median(regrets)),
        "p95_regret": float(np.quantile(regrets, 0.95)),
        "maximum_regret": float(np.max(regrets)),
        "mean_advantage": float(np.mean(advantages)),
        "negative_advantage_rate": float(np.mean(advantages < 0.0)),
    }


def main() -> None:
    campaign = json.loads(CAMPAIGN.read_text(encoding="utf-8"))
    verification = json.loads(VERIFICATION.read_text(encoding="utf-8"))
    assert verification["status"] == "verified_rejected"
    assert verification["integrity_checks_passed"] == verification["integrity_checks_total"]

    rows: list[dict] = []
    by_task: dict[str, list[dict]] = defaultdict(list)
    by_step: dict[int, list[dict]] = defaultdict(list)
    episode_failures = []
    for episode in campaign["episodes"]:
        if episode["distinct_selected_action_count"] <= 1:
            episode_failures.append({"task": episode["task"], "seed": episode["seed"]})
        for trace in episode["trace"]:
            scores = np.asarray(trace["candidate_scores"], dtype=np.float64)
            means = np.asarray(trace["candidate_mean_scores"], dtype=np.float64)
            uncertainty = np.asarray(trace["candidate_uncertainty"], dtype=np.float64)
            utility = np.asarray(trace["true_candidate_utilities"], dtype=np.float64)
            selected = int(trace["selected_candidate_index"])
            oracle = int(np.argmax(utility))
            order = np.sort(scores)
            row = {
                **trace,
                "task": episode["task"],
                "seed": episode["seed"],
                "selected_uncertainty": float(uncertainty[selected]),
                "maximum_uncertainty": float(np.max(uncertainty)),
                "score_margin": float(order[-1] - order[-2]),
                "oracle_score_shortfall": float(scores[oracle] - scores[selected]),
                "selected_absolute_value_error": float(abs(means[selected] - utility[selected])),
                "oracle_absolute_value_error": float(abs(means[oracle] - utility[oracle])),
            }
            rows.append(row); by_task[episode["task"]].append(row); by_step[int(trace["step"])].append(row)

    regrets = [float(r["selected_oracle_regret"]) for r in rows]
    diagnostic_signals = {}
    for name in ("selected_uncertainty", "maximum_uncertainty", "score_margin", "selected_absolute_value_error", "oracle_absolute_value_error"):
        diagnostic_signals[f"pearson_{name}_vs_regret"] = correlation([float(r[name]) for r in rows], regrets)

    worst = sorted(rows, key=lambda r: r["selected_oracle_regret"], reverse=True)[:20]
    evidence = {
        "schema": "worldmodel.round682.g4-failure-analysis.v1",
        "round": 682,
        "status": "postmortem_complete",
        "source_campaign_report_id": campaign["report_id"],
        "source_campaign_sha256": sha256(CAMPAIGN),
        "source_verification_evidence_id": verification["evidence_id"],
        "source_verification_sha256": sha256(VERIFICATION),
        "pooled": metrics(rows),
        "by_task": {task: metrics(task_rows) for task, task_rows in sorted(by_task.items())},
        "by_macro_step": {str(step): metrics(step_rows) for step, step_rows in sorted(by_step.items())},
        "diagnostic_signals": diagnostic_signals,
        "single_action_episodes": episode_failures,
        "worst_20_decisions": [
            {
                "task": r["task"], "seed": r["seed"], "step": r["step"],
                "regret": r["selected_oracle_regret"], "advantage": r["selected_true_advantage"],
                "selected_uncertainty": r["selected_uncertainty"], "maximum_uncertainty": r["maximum_uncertainty"],
                "score_margin": r["score_margin"], "selected_absolute_value_error": r["selected_absolute_value_error"],
                "oracle_absolute_value_error": r["oracle_absolute_value_error"],
            }
            for r in worst
        ],
        "findings": [
            "The campaign is mechanically valid but the learned ranking does not generalize to the frozen fresh closed-loop distribution.",
            "Failure is cross-task, so a single task adapter is not an adequate repair.",
            "Positive pooled advantage is insufficient because PickCube advantage is negative and regret gates fail.",
            "The rejected seeds are now analysis-only and must never be used for training, calibration, model selection, or another acceptance claim.",
        ],
        "required_next_action": "preregister a new training-data collection and robustness repair using development-only seeds, then evaluate once on a disjoint frozen fresh seed set",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    OUTPUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
