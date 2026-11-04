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
    root = Path(__file__).resolve().parent; build = root / "build-round729-nested-selection"; directory = root / "data/round729-role-separated-dynamics-tensors"
    freeze = json.loads((build / "calibration-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); selection = json.loads((build / "selection-freeze.json").read_text()); selection_verification = json.loads((build / "selection-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text())
    path = directory / "calibration.npz"; data = load(path); checkpoint_path = root / freeze["chosen_checkpoint_path"]; checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
    history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
    with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
    learned = data["base_successor"] + prediction * checkpoint["residual_scale"].numpy(); blended = data["base_successor"] + float(freeze["chosen_alpha"]) * (learned - data["base_successor"])
    learned_scores = utility(blended, data); analytic_scores = utility(data["base_successor"], data); disagreement = np.max(np.abs(learned_scores - analytic_scores), axis=1); results = []
    for quantile in (0.25, 0.5, 0.75, 1.0):
        threshold = float(np.quantile(disagreement, quantile)); use_learned = disagreement <= threshold; scores = np.where(use_learned[:, None], learned_scores, analytic_scores)
        results.append({"quantile": quantile, "threshold": threshold, "learned_state_count": int(use_learned.sum()), "analytic_fallback_state_count": int((~use_learned).sum()), **metrics(scores, data["candidate_utilities"])})
    chosen_index, chosen = min(enumerate(results), key=lambda x: (-x[1]["epsilon_optimal_rate"], x[1]["mean_selected_oracle_regret"], x[1]["threshold"], x[0])); close = lambda a, b: abs(a - b) <= 2e-5
    grid_exact = all(all((actual[key] == saved[key] if isinstance(actual[key], int) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, freeze["quantile_results"]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round729.analytic-fallback-calibration-freeze.v1" and freeze.get("status") == "calibration_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze),
        "selection_bound": freeze.get("selection_freeze_id") == selection.get("freeze_id") and freeze.get("selection_verification_evidence_id") == selection_verification.get("evidence_id") and selection_verification.get("status") == "passed",
        "tensor_bound": freeze.get("tensor_manifest_id") == manifest.get("manifest_id") and freeze.get("calibration_artifact_sha256") == sha256(path) == manifest["artifacts"]["calibration"]["sha256"],
        "checkpoint_bound": freeze.get("chosen_checkpoint_sha256") == sha256(checkpoint_path) == selection.get("chosen_checkpoint_sha256") and freeze.get("chosen_alpha") == selection.get("chosen_alpha"),
        "grid_recomputed": grid_exact, "choice_recomputed": freeze.get("chosen_quantile_index") == chosen_index and close(freeze.get("chosen_threshold"), chosen["threshold"]),
        "role_firewall": freeze.get("accessed_role_files") == ["calibration.npz"] and freeze.get("forbidden_role_files_accessed") == [] and freeze.get("outer_validation_opened") is False,
        "acceptance_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round729.analytic-fallback-calibration-verification.v1", "round": 729, "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "calibration_freeze_id": stored_id, "outer_validation_permission": "one_use_granted" if all(checks.values()) else "forbidden", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "calibration-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
