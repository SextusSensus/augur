from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from src.round728_differentiable_peg_utility import differentiable_peg_utility
from train_select_round729_nested_dynamics import metrics


def load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive: return {key: archive[key].copy() for key in archive.files}


def utility(successor: np.ndarray, data: dict[str, np.ndarray]) -> np.ndarray:
    with torch.inference_mode(): return differentiable_peg_utility(torch.from_numpy(successor.reshape(-1, 8, 4, 31).astype(np.float32)), torch.from_numpy(data["current_state"].astype(np.float32)), torch.from_numpy(data["task_geometry"].astype(np.float32))).numpy()


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round729-nested-selection"; directory = root / "data/round729-role-separated-dynamics-tensors"
    selection = json.loads((build / "selection-freeze.json").read_text()); selection_verification = json.loads((build / "selection-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text())
    if selection_verification.get("status") != "passed" or not selection_verification.get("calibration_authorized"): raise SystemExit("Round729 selection is not verified")
    calibration_path = directory / "calibration.npz"
    if sha256(calibration_path) != manifest["artifacts"]["calibration"]["sha256"]: raise SystemExit("Round729 calibration hash differs")
    data = load(calibration_path); checkpoint_path = root / selection["chosen_checkpoint_path"]
    if sha256(checkpoint_path) != selection["chosen_checkpoint_sha256"]: raise SystemExit("Round729 chosen checkpoint differs")
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
    history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
    with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
    learned = data["base_successor"] + prediction * checkpoint["residual_scale"].numpy(); alpha = float(selection["chosen_alpha"]); blended = data["base_successor"] + alpha * (learned - data["base_successor"])
    learned_scores = utility(blended, data); analytic_scores = utility(data["base_successor"], data); disagreement = np.max(np.abs(learned_scores - analytic_scores), axis=1); quantiles = (0.25, 0.5, 0.75, 1.0); results = []
    for quantile in quantiles:
        threshold = float(np.quantile(disagreement, quantile)); use_learned = disagreement <= threshold; scores = np.where(use_learned[:, None], learned_scores, analytic_scores)
        results.append({"quantile": quantile, "threshold": threshold, "learned_state_count": int(use_learned.sum()), "analytic_fallback_state_count": int((~use_learned).sum()), **metrics(scores, data["candidate_utilities"])})
    chosen_index, chosen = min(enumerate(results), key=lambda x: (-x[1]["epsilon_optimal_rate"], x[1]["mean_selected_oracle_regret"], x[1]["threshold"], x[0]))
    freeze = {"schema": "worldmodel.round729.analytic-fallback-calibration-freeze.v1", "round": 729, "status": "calibration_complete_pending_independent_verification", "selection_freeze_id": selection["freeze_id"],
        "selection_verification_evidence_id": selection_verification["evidence_id"], "tensor_manifest_id": manifest["manifest_id"], "calibration_artifact_sha256": sha256(calibration_path),
        "chosen_checkpoint_path": selection["chosen_checkpoint_path"], "chosen_checkpoint_sha256": selection["chosen_checkpoint_sha256"], "chosen_config_id": selection["chosen_config_id"], "chosen_alpha": alpha,
        "disagreement_definition": "maximum absolute learned-blend versus analytic utility difference across candidates", "quantile_results": results, "chosen_quantile_index": chosen_index,
        "chosen_quantile": chosen["quantile"], "chosen_threshold": chosen["threshold"], "chosen_calibration_metrics": chosen, "accessed_role_files": ["calibration.npz"], "forbidden_role_files_accessed": [],
        "outer_validation_opened": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    freeze["freeze_id"] = canonical_id(freeze); (build / "calibration-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_quantile": chosen["quantile"], "chosen_threshold": chosen["threshold"], "calibration_metrics": chosen, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
