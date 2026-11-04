from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from select_round733_calibrator_aggregation import load, member_scores
from src.round680_decision_head import canonical_id, sha256
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round733-pairwise-calibrators"; directory = root / "data/round733-preference-features"; freeze = json.loads((build / "selection-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); training = json.loads((build / "training-result.json").read_text()); verification = json.loads((build / "training-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "selection.npz"; data = load(path); scores = member_scores(root, data, training["runs"]); results = [{"aggregation_index": i, "aggregation": name, **metrics(scores.mean(0) if name == "mean" else np.median(scores, axis=0), data["utility_target"])} for i, name in enumerate(("mean", "median"))]; chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"])); close = lambda a, b: abs(a - b) <= 2e-5; grid = all(all((actual[key] == saved[key] if isinstance(actual[key], (str, int)) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, freeze["aggregation_results"]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round733.calibrator-aggregation-selection-freeze.v1" and freeze.get("status") == "selection_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze), "training_bound": freeze.get("training_result_id") == training.get("result_id") and freeze.get("training_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed", "feature_bound": freeze.get("feature_manifest_id") == manifest.get("manifest_id") and freeze.get("selection_artifact_sha256") == sha256(path),
        "preregistration": freeze.get("preregistration_sha256") == sha256(root / "specs/round733_pairwise_preference_calibrator_preregistration.json"), "grid_recomputed": grid, "choice_recomputed": freeze.get("chosen_aggregation") == chosen["aggregation"], "role_firewall": freeze.get("accessed_role_files") == ["selection.npz"] and freeze.get("forbidden_role_files_accessed") == [] and freeze.get("calibration_opened") is False, "outer_firewall": freeze.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round733.calibrator-selection-verification.v1", "round": 733, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "selection_freeze_id": stored_id, "calibration_authorized": all(checks.values()), "new_outer_collection_permission": "forbidden", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (build / "selection-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
