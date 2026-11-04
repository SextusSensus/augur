from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from calibrate_round729_analytic_fallback import load, utility
from src.round680_decision_head import canonical_id, sha256
from src.round731_multimodal_hybrid_dynamics import MultimodalHybridContactDynamics
from src.round732_latent_mode_selectors import RULES, selector_scores
from train_select_round729_nested_dynamics import metrics


def predictions(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    all_utilities, all_probabilities = [], []
    for run in runs:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = MultimodalHybridContactDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): residuals, logits = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)); probabilities = torch.softmax(logits, dim=-1).numpy()
        modes = [utility(data["base_successor"] + residuals.numpy()[:, :, mode] * checkpoint["residual_scale"].numpy(), data) for mode in range(3)]; all_utilities.append(np.stack(modes, axis=-1)); all_probabilities.append(probabilities)
    return np.asarray(all_utilities), np.asarray(all_probabilities)


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round731-multimodal-hybrid"; output = root / "build-round732-latent-selector"; output.mkdir(exist_ok=True); directory = root / "data/round729-role-separated-dynamics-tensors"
    training = json.loads((build / "training-result.json").read_text()); capacity = json.loads((build / "capacity-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "selection.npz"
    if capacity.get("status") != "passed" or not capacity.get("non_oracle_selector_research_authorized") or sha256(path) != manifest["artifacts"]["selection"]["sha256"]: raise SystemExit("Round732 selection is not authorized")
    data = load(path); utilities, probabilities = predictions(root, data, training["runs"]); scores = selector_scores(utilities, probabilities); results = [{"rule_index": index, "rule": rule, **metrics(scores[rule], data["candidate_utilities"])} for index, rule in enumerate(RULES)]; chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["rule_index"]))
    freeze = {"schema": "worldmodel.round732.latent-mode-selector-freeze.v1", "round": 732, "status": "selection_complete_pending_independent_verification", "round731_training_result_id": training["result_id"], "round731_capacity_verification_evidence_id": capacity["evidence_id"], "tensor_manifest_id": manifest["manifest_id"],
        "selection_artifact_sha256": sha256(path), "preregistration_sha256": sha256(root / "specs/round732_latent_mode_selector_preregistration.json"), "rule_results": results, "chosen_rule_index": chosen["rule_index"], "chosen_rule": chosen["rule"], "chosen_selection_metrics": chosen,
        "member_checkpoint_hashes": [run["checkpoint_sha256"] for run in training["runs"]], "accessed_role_files": ["selection.npz"], "forbidden_role_files_accessed": [], "calibration_opened": False, "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    freeze["freeze_id"] = canonical_id(freeze); (output / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_rule": chosen["rule"], "selection_metrics": chosen, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
