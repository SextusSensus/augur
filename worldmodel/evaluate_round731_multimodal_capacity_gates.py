from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from calibrate_round729_analytic_fallback import load, utility
from src.round680_decision_head import canonical_id, sha256
from src.round731_multimodal_hybrid_dynamics import MultimodalHybridContactDynamics


def role_metrics(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> dict:
    actions = []; distinct_mode_actions = []
    for run in runs:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = MultimodalHybridContactDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): residuals, logits = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query))
        residuals = residuals.numpy(); member_actions = []
        for mode in range(3):
            successor = data["base_successor"] + residuals[:, :, mode] * checkpoint["residual_scale"].numpy(); mode_action = utility(successor, data).argmax(1); actions.append(mode_action); member_actions.append(mode_action)
        distinct_mode_actions.append(float(np.mean(np.ptp(np.asarray(member_actions), axis=0) > 0)))
    proposals = np.stack(actions, axis=1); truth = data["candidate_utilities"]; regret = np.asarray([min(float(truth[i].max() - truth[i, action]) for action in set(proposals[i].tolist())) for i in range(len(truth))])
    return {"state_count": len(truth), "proposal_count_per_state": 9, "epsilon_optimal_rate": float(np.mean(regret <= .005)), "mean_oracle_union_regret": float(np.mean(regret)), "maximum_oracle_union_regret": float(np.max(regret)), "mean_member_fraction_with_distinct_mode_actions": float(np.mean(distinct_mode_actions)), "all_modes_action_collapsed_fraction": float(np.mean(np.ptp(proposals, axis=1) == 0))}


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round731-multimodal-hybrid"; directory = root / "data/round729-role-separated-dynamics-tensors"; training = json.loads((build / "training-result.json").read_text()); verification = json.loads((build / "training-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text())
    if verification.get("status") != "passed" or not verification.get("development_gate_evaluation_authorized"): raise SystemExit("Round731 development evaluation is not authorized")
    results = {}
    for role in ("selection", "calibration"):
        path = directory / f"{role}.npz"
        if sha256(path) != manifest["artifacts"][role]["sha256"]: raise SystemExit(f"Round731 {role} hash differs")
        results[role] = role_metrics(root, load(path), training["runs"])
    gates = {role: value["epsilon_optimal_rate"] >= .97 and value["mean_oracle_union_regret"] <= .01 for role, value in results.items()}; passed = all(gates.values())
    report = {"schema": "worldmodel.round731.multimodal-capacity-gates.v1", "round": 731, "status": "development_capacity_complete_pending_independent_verification", "training_result_id": training["result_id"], "training_verification_evidence_id": verification["evidence_id"], "tensor_manifest_id": manifest["manifest_id"],
        "selection_artifact_sha256": manifest["artifacts"]["selection"]["sha256"], "calibration_artifact_sha256": manifest["artifacts"]["calibration"]["sha256"], "role_results": results, "role_gates": gates, "all_development_capacity_gates_passed": passed,
        "new_outer_collection_permission": "pending_independent_verification" if passed else "denied", "accessed_role_files": ["selection.npz", "calibration.npz"], "forbidden_role_files_accessed": [], "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    report["result_id"] = canonical_id(report); (build / "capacity-result.json").write_text(json.dumps(report, indent=2) + "\n"); print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
