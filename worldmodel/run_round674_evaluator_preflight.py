from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import numpy as np

from src.round672_development_training_execution import parameter_digest
from src.round672_development_training_runner import HORIZONS, deterministic_batch
from src.round673_functional_rollout import load_tasks
from src.round674_evaluator import evaluate_rollout, prediction_metrics, restore_frozen_model
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
CUSTODY = ROOT / "data/round-674-evaluation-custody.json"
OUT = ROOT / "data/round-674-evaluator-preflight-evidence.json"


def main() -> int:
    custody = json.loads(CUSTODY.read_text())
    tasks = load_tasks(ROOT, ROOT / custody["rollout_semantics"]["path"])
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    primary_item = custody["terminal_models"]["primary-member-1"]
    model = restore_frozen_model(ROOT / primary_item["model"]["path"], primary_item["parameter_digest"])
    before = parameter_digest(model)
    cell_summaries: list[dict[str, object]] = []
    deterministic = True
    shapes_valid = True
    metrics_finite = True
    action_effects: list[float] = []
    for task_index, task in enumerate(tasks):
        for horizon in HORIZONS:
            for mode_index, mode in enumerate(("teacher_forced", "closed_loop")):
                sequences = deterministic_batch(task, horizon, 674001 + task_index, horizon * 2 + mode_index, 8)
                result = evaluate_rollout(model, task, sequences, horizon, mode)
                repeat = evaluate_rollout(model, task, sequences, horizon, mode)
                deterministic &= np.array_equal(result.predicted, repeat.predicted) and np.array_equal(result.aleatoric_variance, repeat.aleatoric_variance)
                shapes_valid &= result.predicted.shape == result.target.shape == (8, horizon, 32) and result.aleatoric_variance.shape == (8, horizon, 32)
                metrics = prediction_metrics(result, task.residual_scale)
                metrics_finite &= all(np.isfinite(value) for value in metrics.values())
                permutation = np.roll(np.arange(8), 1)
                permuted = evaluate_rollout(model, task, sequences, horizon, mode, action_permutation=permutation)
                action_effect = float(np.mean(np.abs(permuted.predicted - result.predicted)))
                action_effects.append(action_effect)
                cell_summaries.append({"task_id": task.task_id, "horizon": horizon, "mode": mode, "metrics": metrics, "action_permutation_mean_absolute_effect": action_effect})
    check("primary_matrix_complete", len(cell_summaries) == 30, len(cell_summaries))
    check("deterministic_replay", deterministic, len(cell_summaries))
    check("output_shapes", shapes_valid, "[8,horizon,32]")
    check("finite_metrics_and_baselines", metrics_finite, len(cell_summaries) * 7)
    check("action_intervention_has_effect", sum(effect > 0 for effect in action_effects) >= 20 and max(action_effects) > 1e-6, {"positive_cells": sum(effect > 0 for effect in action_effects), "maximum": max(action_effects)})

    leakage_task = tasks[1]
    leakage_sequences = deterministic_batch(leakage_task, 5, 674099, 0, 8)
    ordinary = evaluate_rollout(model, leakage_task, leakage_sequences, 5, "closed_loop")
    mutated_targets = np.array(leakage_task.target_next, copy=True)
    mutated_targets[leakage_sequences.reshape(-1), : leakage_task.state_dim] += np.float32(123.0)
    mutated_task = dataclasses.replace(leakage_task, target_next=mutated_targets)
    mutated = evaluate_rollout(model, mutated_task, leakage_sequences, 5, "closed_loop")
    check("future_target_leakage_absent", np.array_equal(ordinary.predicted, mutated.predicted) and not np.array_equal(ordinary.target, mutated.target), "prediction invariant; target changed")

    variant_cells: list[dict[str, object]] = []
    variant_valid = True
    for run_id, item in custody["terminal_models"].items():
        run_model = restore_frozen_model(ROOT / item["model"]["path"], item["parameter_digest"])
        source_index = item.get("source_index")
        task = tasks[int(source_index) if source_index is not None else 0]
        sequences = deterministic_batch(task, 2, int(item["seed"]), 0, 4)
        result = evaluate_rollout(run_model, task, sequences, 2, "closed_loop", item["variant"])
        metrics = prediction_metrics(result, task.residual_scale)
        variant_valid &= all(np.isfinite(value) for value in metrics.values()) and parameter_digest(run_model) == item["parameter_digest"]
        variant_cells.append({"run_id": run_id, "task_id": task.task_id, "variant": item["variant"], "metrics": metrics})
        del run_model
    check("all_frozen_models_restore_and_infer", variant_valid and len(variant_cells) == 11, len(variant_cells))
    check("weights_immutable", parameter_digest(model) == before == primary_item["parameter_digest"], before)
    check("no_target_role_open", custody["development_calibration_open_count"] == 0 and all(value == 0 for value in custody["protected_open_counts"].values()), 0)

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round674.evaluator-preflight-evidence.v1",
        "round": 674,
        "gate": 2,
        "status": "pass" if passed == len(checks) else "fail",
        "custody_id": custody["custody_id"],
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "primary_cells": cell_summaries,
        "variant_cells": variant_cells,
        "development_train_inference_cells": len(cell_summaries) + len(variant_cells),
        "development_calibration_open_count": 0,
        "protected_target_open_count": 0,
        "weights_modified": False,
        "checkpoint_selection_performed": False,
        "progress_change_allowed": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    OUT.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
