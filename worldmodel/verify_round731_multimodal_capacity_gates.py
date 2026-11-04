from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from calibrate_round729_analytic_fallback import load, utility
from src.round680_decision_head import canonical_id, sha256
from src.round731_multimodal_hybrid_dynamics import MultimodalHybridContactDynamics


def recompute(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> dict:
    actions = []; diversity = []
    for run in runs:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = MultimodalHybridContactDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): residuals, _ = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query))
        member_actions = []
        for mode in range(3):
            action = utility(data["base_successor"] + residuals.numpy()[:, :, mode] * checkpoint["residual_scale"].numpy(), data).argmax(1); actions.append(action); member_actions.append(action)
        diversity.append(float(np.mean(np.ptp(np.asarray(member_actions), axis=0) > 0)))
    proposals = np.stack(actions, axis=1); truth = data["candidate_utilities"]; regret = np.asarray([min(float(truth[i].max() - truth[i, action]) for action in set(proposals[i].tolist())) for i in range(len(truth))])
    return {"state_count": len(truth), "proposal_count_per_state": 9, "epsilon_optimal_rate": float(np.mean(regret <= .005)), "mean_oracle_union_regret": float(np.mean(regret)), "maximum_oracle_union_regret": float(np.max(regret)), "mean_member_fraction_with_distinct_mode_actions": float(np.mean(diversity)), "all_modes_action_collapsed_fraction": float(np.mean(np.ptp(proposals, axis=1) == 0))}


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round731-multimodal-hybrid"; directory = root / "data/round729-role-separated-dynamics-tensors"; report = json.loads((build / "capacity-result.json").read_text()); stored_id = report.pop("result_id"); training = json.loads((build / "training-result.json").read_text()); verification = json.loads((build / "training-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); results = {role: recompute(root, load(directory / f"{role}.npz"), training["runs"]) for role in ("selection", "calibration")}; close = lambda a, b: abs(a - b) <= 2e-5
    exact = all(all((actual[key] == saved[key] if isinstance(actual[key], int) else close(actual[key], saved[key])) for key in actual) for actual, saved in ((results[role], report["role_results"][role]) for role in results)); gates = {role: value["epsilon_optimal_rate"] >= .97 and value["mean_oracle_union_regret"] <= .01 for role, value in results.items()}; passed = all(gates.values())
    checks = {"schema_status": report.get("schema") == "worldmodel.round731.multimodal-capacity-gates.v1" and report.get("status") == "development_capacity_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(report), "training_bound": report.get("training_result_id") == training.get("result_id") and report.get("training_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed",
        "tensor_bound": report.get("tensor_manifest_id") == manifest.get("manifest_id") and report.get("selection_artifact_sha256") == sha256(directory / "selection.npz") and report.get("calibration_artifact_sha256") == sha256(directory / "calibration.npz"), "metrics_recomputed": exact,
        "gates_recomputed": report.get("role_gates") == gates and report.get("all_development_capacity_gates_passed") == passed and passed, "mode_diversity": all(value["all_modes_action_collapsed_fraction"] == 0 for value in results.values()),
        "role_firewall": report.get("accessed_role_files") == ["selection.npz", "calibration.npz"] and report.get("forbidden_role_files_accessed") == [], "opened_outer_firewall": report.get("previously_opened_outer_blocks_used") is False,
        "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round731.multimodal-capacity-verification.v1", "round": 731, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "capacity_result_id": stored_id, "role_results": results,
        "non_oracle_selector_research_authorized": all(checks.values()), "new_outer_collection_permission": "forbidden_until_selector_preregistered_and_verified", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "capacity-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
