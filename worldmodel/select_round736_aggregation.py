from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round736_factorized_recurrent_belief_value import FactorizedRecurrentBeliefValue


def committed_metrics(scores: np.ndarray, truth: np.ndarray) -> dict[str, float | int]:
    selected = np.argmax(scores, axis=1); regret = truth.max(1) - truth[np.arange(len(truth)), selected]
    return {"state_count": len(truth), "epsilon_optimal_rate": float(np.mean(regret <= .01)), "mean_selected_oracle_regret": float(np.mean(regret)), "maximum_selected_oracle_regret": float(np.max(regret)), "mean_selected_true_advantage": float(np.mean(truth[np.arange(len(truth)), selected] - truth[:, 0]))}


def member_scores(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> np.ndarray:
    values = []
    for run in runs:
        payload = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = FactorizedRecurrentBeliefValue(); model.load_state_dict(payload["model_state_dict"], strict=True); model.eval(); norm = payload["normalization"]; history = ((data["history"] - norm["history_mean"].numpy()) / norm["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - norm["query_mean"].numpy()) / norm["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): score = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query))["expected_utility"].numpy()
        values.append(score * float(norm["utility_scale"]) + float(norm["utility_mean"]))
    return np.asarray(values)


def aggregations(member: np.ndarray) -> dict[str, np.ndarray]:
    return {"mean": member.mean(0), "median": np.median(member, axis=0), "lower_confidence_bound": member.mean(0) - member.std(0)}


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round736-factorized-selection-tensors"; build = root / "build-round736-factorized-belief-value"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); training = json.loads((build / "training-result.json").read_text()); path = directory / "selection.npz"
    if verification.get("status") != "passed" or not verification.get("selection_authorized") or sha256(path) != manifest.get("selection_artifact_sha256"): raise SystemExit("Round736 selection is not authorized")
    data = load(path); member = member_scores(root, data, training["runs"]); results = []; order = ("mean", "median", "lower_confidence_bound")
    for index, name in enumerate(order): results.append({"aggregation_index": index, "aggregation": name, **committed_metrics(aggregations(member)[name], data["target_utility"])})
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"])); freeze = {"schema": "worldmodel.round736.aggregation-selection-freeze.v1", "round": 736, "status": "selection_complete_pending_independent_verification", "training_result_id": training["result_id"], "selection_tensor_manifest_id": manifest["manifest_id"], "selection_tensor_verification_evidence_id": verification["evidence_id"], "selection_artifact_sha256": sha256(path), "implementation_commitment_sha256": sha256(root / "specs/round736_selection_implementation_commitment.json"), "aggregation_results": results, "chosen_aggregation": chosen["aggregation"], "chosen_metrics": chosen, "accessed_role_files": ["selection.npz"], "calibration_opened": False, "outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; freeze["freeze_id"] = canonical_id(freeze); (build / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps(freeze, indent=2))


if __name__ == "__main__": main()
