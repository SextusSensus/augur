from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from calibrate_round729_analytic_fallback import load, utility
from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round730-probabilistic-ensemble"; directory = root / "data/round729-role-separated-dynamics-tensors"
    training = json.loads((build / "training-result.json").read_text()); verification = json.loads((build / "training-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "selection.npz"
    if verification.get("status") != "passed" or not verification.get("selection_authorized") or sha256(path) != manifest["artifacts"]["selection"]["sha256"]: raise SystemExit("Round730 selection is not authorized")
    data = load(path); member_successors = []
    for run in training["runs"]:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
        history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
        member_successors.append(data["base_successor"] + prediction * checkpoint["residual_scale"].numpy())
    members = np.asarray(member_successors); results = []
    for aggregation_index, aggregation in enumerate(("mean", "median")):
        aggregate = members.mean(axis=0) if aggregation == "mean" else np.median(members, axis=0)
        for alpha_index, alpha in enumerate((0.25, 0.5, 0.75, 1.0)):
            blended = data["base_successor"] + alpha * (aggregate - data["base_successor"]); results.append({"aggregation_index": aggregation_index, "aggregation": aggregation, "alpha_index": alpha_index, "alpha": alpha, **metrics(utility(blended, data), data["candidate_utilities"])})
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"], value["alpha_index"]))
    freeze = {"schema": "worldmodel.round730.ensemble-aggregation-selection-freeze.v1", "round": 730, "status": "selection_complete_pending_independent_verification", "training_result_id": training["result_id"], "training_verification_evidence_id": verification["evidence_id"],
        "tensor_manifest_id": manifest["manifest_id"], "selection_artifact_sha256": sha256(path), "preregistration_sha256": sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"),
        "selection_results": results, "chosen_aggregation": chosen["aggregation"], "chosen_aggregation_index": chosen["aggregation_index"], "chosen_alpha": chosen["alpha"], "chosen_alpha_index": chosen["alpha_index"], "chosen_selection_metrics": chosen,
        "member_checkpoint_hashes": [run["checkpoint_sha256"] for run in training["runs"]], "accessed_role_files": ["selection.npz"], "forbidden_role_files_accessed": [], "calibration_opened": False,
        "round729_opened_outer_blocks_used": False, "new_outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    freeze["freeze_id"] = canonical_id(freeze); (build / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_aggregation": chosen["aggregation"], "chosen_alpha": chosen["alpha"], "selection_metrics": chosen, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
