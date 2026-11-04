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
    freeze = json.loads((build / "selection-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); training = json.loads((build / "training-result.json").read_text()); verification = json.loads((build / "training-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "selection.npz"; data = load(path); members = []
    for run in training["runs"]:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
        members.append(data["base_successor"] + prediction * checkpoint["residual_scale"].numpy())
    members = np.asarray(members); results = []
    for ai, aggregation in enumerate(("mean", "median")):
        aggregate = members.mean(0) if aggregation == "mean" else np.median(members, axis=0)
        for xi, alpha in enumerate((0.25, 0.5, 0.75, 1.0)):
            scores = utility(data["base_successor"] + alpha * (aggregate - data["base_successor"]), data); results.append({"aggregation_index": ai, "aggregation": aggregation, "alpha_index": xi, "alpha": alpha, **metrics(scores, data["candidate_utilities"])})
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"], value["alpha_index"])); close = lambda a, b: abs(a - b) <= 2e-5
    grid = all(all((actual[key] == saved[key] if isinstance(actual[key], (str, int)) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, freeze["selection_results"]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round730.ensemble-aggregation-selection-freeze.v1" and freeze.get("status") == "selection_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze),
        "training_bound": freeze.get("training_result_id") == training.get("result_id") and freeze.get("training_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed",
        "tensor_bound": freeze.get("tensor_manifest_id") == manifest.get("manifest_id") and freeze.get("selection_artifact_sha256") == sha256(path) == manifest["artifacts"]["selection"]["sha256"],
        "preregistration": freeze.get("preregistration_sha256") == sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"), "checkpoint_hashes": freeze.get("member_checkpoint_hashes") == [run["checkpoint_sha256"] for run in training["runs"]],
        "grid_recomputed": grid, "choice_recomputed": freeze.get("chosen_aggregation") == chosen["aggregation"] and freeze.get("chosen_alpha") == chosen["alpha"],
        "role_firewall": freeze.get("accessed_role_files") == ["selection.npz"] and freeze.get("forbidden_role_files_accessed") == [] and freeze.get("calibration_opened") is False,
        "outer_firewall": freeze.get("round729_opened_outer_blocks_used") is False and freeze.get("new_outer_collected") is False, "acceptance_hardware_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round730.ensemble-aggregation-selection-verification.v1", "round": 730, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "selection_freeze_id": stored_id, "risk_calibration_authorized": all(checks.values()), "new_outer_collection_permission": "forbidden", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "selection-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
