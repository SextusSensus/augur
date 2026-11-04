from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from evaluate_round700_multistep_consistency import metrics
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id, sha256
from src.round688_residual_dynamics import normalize_actor_quaternions, task_utility


METRICS = ("masked_terminal_state_mae", "absolute_terminal_utility_error", "actor_quaternion_geodesic_error")


def fused_state(recursive: np.ndarray, corrected: np.ndarray, nonquat: float, quat: float) -> np.ndarray:
    weights = np.full((1, 1, 31), nonquat, dtype=np.float32)
    weights[:, :, 3:7] = quat
    fused = recursive + weights * (corrected - recursive)
    return normalize_actor_quaternions(torch.from_numpy(fused)).numpy()


def main() -> None:
    root = Path(__file__).resolve().parent
    prereg = root / "specs/round709_taskwise_pareto_safe_correction_preregistration.json"
    source_dir = root / "build-round705-selective-multistep-training"
    target_dir = root / "data/round702-aggregated-multistep-targets"
    source_result = json.loads((source_dir / "training-result.json").read_text())
    source_verification = json.loads((source_dir / "training-verification.json").read_text())
    target_manifest = json.loads((target_dir / "manifest.json").read_text())
    if source_verification.get("status") != "passed":
        raise SystemExit("Round705 out-of-fold source is not verified")
    with np.load(source_dir / "out-of-fold-predictions.npz", allow_pickle=False) as source:
        oof = {key: source[key].copy() for key in source.files}
    with np.load(target_dir / "targets.npz", allow_pickle=False) as source:
        data = {key: source[key].copy() for key in source.files}
    grid = np.linspace(0.0, 1.0, 21, dtype=np.float64)
    selections = []
    for task_index, task in enumerate(TASKS):
        selected = data["task_index"] == task_index
        recursive = data["recursive_terminal"][selected]
        corrected = oof["oof_corrected"][selected]
        truth = data["true_terminal"][selected]
        masks = data["node_feature_mask"][selected]
        true_utility = data["true_utility"][selected]
        baseline = metrics(recursive, data["recursive_utility"][selected], truth, true_utility, masks)
        best = None
        feasible_count = 0
        for nonquat in grid:
            for quat in grid:
                fused = fused_state(recursive, corrected, float(nonquat), float(quat))
                utilities = task_utility(
                    torch.from_numpy(fused),
                    torch.from_numpy(data["state"][selected]),
                    torch.from_numpy(data["task_geometry"][selected]),
                    torch.from_numpy(data["task_index"][selected]),
                ).numpy()
                candidate = metrics(fused, utilities, truth, true_utility, masks)
                relative = [(baseline[name] - candidate[name]) / max(baseline[name], 1e-12) for name in METRICS]
                improvement_count = sum(value > 0.0 for value in relative)
                if improvement_count < 2:
                    continue
                feasible_count += 1
                score = min(relative)
                key = (score, sum(relative), -float(nonquat + quat))
                if best is None or key > best[0]:
                    best = (key, float(nonquat), float(quat), candidate, relative, improvement_count)
        if best is None or best[0][0] <= 0.0:
            choice = {"nonquaternion_strength": 0.0, "quaternion_strength": 0.0, "fallback": True, "metrics": baseline, "relative_improvements": [0.0, 0.0, 0.0], "improvement_count": 0}
        else:
            choice = {"nonquaternion_strength": best[1], "quaternion_strength": best[2], "fallback": False, "metrics": best[3], "relative_improvements": best[4], "improvement_count": best[5]}
        selections.append({"task_index": task_index, "task_id": task, "sample_count": int(selected.sum()), "baseline_metrics": baseline, "feasible_grid_points": feasible_count, **choice})
    all_safe = all(row["improvement_count"] == 3 and min(row["relative_improvements"]) > 0.0 for row in selections)
    result = {
        "schema": "worldmodel.round709.taskwise-pareto-safe-correction-result.v1",
        "round": 709,
        "status": "calibration_complete_evaluation_unopened" if all_safe else "rejected_before_evaluation",
        "preregistration_sha256": sha256(prereg),
        "target_manifest_id": target_manifest["manifest_id"],
        "source_training_result_id": source_result["result_id"],
        "source_training_verification_id": source_verification["evidence_id"],
        "source_oof_sha256": source_result["oof_prediction_sha256"],
        "grid": {"minimum": 0.0, "maximum": 1.0, "points_per_axis": 21, "candidate_pairs": 441},
        "selection_objective": "maximize minimum relative improvement, then sum, then prefer lower total strength",
        "selections": selections,
        "all_tasks_training_pareto_safe": all_safe,
        "evaluation_access_count": 0,
        "round684_access_count": 0,
        "hardware_dispatch_count": 0,
    }
    result["result_id"] = canonical_id(result)
    out = root / "build-round709-taskwise-pareto-safe-correction"
    out.mkdir(parents=True, exist_ok=True)
    (out / "calibration-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if not all_safe:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
