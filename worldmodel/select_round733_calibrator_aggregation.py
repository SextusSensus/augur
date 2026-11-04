from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import canonical_id, sha256
from src.round733_pairwise_preference_calibrator import PairwisePreferenceCalibrator
from train_select_round729_nested_dynamics import metrics


def member_scores(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> np.ndarray:
    values = []
    for run in runs:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = PairwisePreferenceCalibrator(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); predictions = []
        with torch.inference_mode():
            for row in data["normalized_features"]: predictions.append(model.forward_exact(torch.from_numpy(row)[None]).numpy())
        values.append(np.asarray(predictions))
    return np.asarray(values)


def load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive: return {key: archive[key].copy() for key in archive.files}


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round733-pairwise-calibrators"; directory = root / "data/round733-preference-features"; training = json.loads((build / "training-result.json").read_text()); verification = json.loads((build / "training-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "selection.npz"
    if verification.get("status") != "passed" or not verification.get("selection_authorized") or sha256(path) != manifest["artifacts"]["selection"]["sha256"]: raise SystemExit("Round733 selection is not authorized")
    data = load(path); scores = member_scores(root, data, training["runs"]); results = []
    for index, aggregation in enumerate(("mean", "median")):
        aggregate = scores.mean(0) if aggregation == "mean" else np.median(scores, axis=0); results.append({"aggregation_index": index, "aggregation": aggregation, **metrics(aggregate, data["utility_target"])})
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"])); freeze = {"schema": "worldmodel.round733.calibrator-aggregation-selection-freeze.v1", "round": 733, "status": "selection_complete_pending_independent_verification", "training_result_id": training["result_id"], "training_verification_evidence_id": verification["evidence_id"], "feature_manifest_id": manifest["manifest_id"], "selection_artifact_sha256": sha256(path),
        "preregistration_sha256": sha256(root / "specs/round733_pairwise_preference_calibrator_preregistration.json"), "aggregation_results": results, "chosen_aggregation_index": chosen["aggregation_index"], "chosen_aggregation": chosen["aggregation"], "chosen_selection_metrics": chosen, "member_checkpoint_hashes": [run["checkpoint_sha256"] for run in training["runs"]],
        "accessed_role_files": ["selection.npz"], "forbidden_role_files_accessed": [], "calibration_opened": False, "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; freeze["freeze_id"] = canonical_id(freeze); (build / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_aggregation": chosen["aggregation"], "selection_metrics": chosen, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
