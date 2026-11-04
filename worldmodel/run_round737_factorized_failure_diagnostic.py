from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from evaluate_round736_calibration_gate import predictions
from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round728_differentiable_peg_utility import differentiable_peg_utility
import torch


def diagnose(root: Path, role: str, tensor_path: Path, source: dict[str, np.ndarray], runs: list[dict]) -> dict:
    data = load(tensor_path); member, _, successors = predictions(root, data, runs); score = member.mean(0) - member.std(0); selected = np.argmax(score, axis=1); oracle = np.argmax(data["target_utility"], axis=1); rows = np.arange(len(selected)); regret = data["target_utility"][rows, oracle] - data["target_utility"][rows, selected]; failure = regret > .01; original = data["original_index"]; state = source["state"][original]; distance = np.linalg.norm(state[:, 1, :3] - state[:, 2, :3], axis=1); agreement = np.max(np.stack([(np.argmax(member, axis=2) == action[None]).mean(0) for action in np.argmax(member.mean(0), axis=1)]), axis=0) if False else np.asarray([np.mean(np.argmax(member[:, i], axis=1) == selected[i]) for i in rows]); sorted_score = np.sort(score, axis=1); margin = sorted_score[:, -1] - sorted_score[:, -2]; displacement = np.linalg.norm(data["query"][rows, selected, :8] - data["query"][rows, oracle, :8], axis=1); span = np.ptp(data["target_utility"], axis=1)
    current = source["state"][original].astype(np.float32); geometry = source["task_geometry"][original].astype(np.float32)
    with torch.inference_mode(): analytic_scores = differentiable_peg_utility(torch.from_numpy(data["base_successor"].reshape(-1, 8, 4, 31)), torch.from_numpy(current), torch.from_numpy(geometry)).numpy()
    analytic = np.argmax(analytic_scores, axis=1); scale = np.mean([torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False)["normalization"]["residual_scale"].numpy() for run in runs], axis=0); learned_error = np.sqrt(np.mean((((successors.mean(0) - data["target_successor"]) / scale) ** 2) * data["target_mask"], axis=(1, 2)) / np.maximum(data["target_mask"].mean(axis=(1, 2)), 1e-8))
    def group(mask: np.ndarray) -> dict:
        return {"count": int(mask.sum()), "mean_regret": float(regret[mask].mean()) if mask.any() else 0.0, "mean_member_action_agreement": float(agreement[mask].mean()) if mask.any() else 0.0, "mean_score_margin": float(margin[mask].mean()) if mask.any() else 0.0, "mean_peg_hole_center_distance": float(distance[mask].mean()) if mask.any() else 0.0, "mean_transition_error": float(learned_error[mask].mean()) if mask.any() else 0.0, "mean_selected_oracle_action_displacement": float(displacement[mask].mean()) if mask.any() else 0.0, "mean_true_utility_span": float(span[mask].mean()) if mask.any() else 0.0}
    step_failure = {str(step): {"states": int(np.sum(data["step_index"] == step)), "failures": int(np.sum(failure & (data["step_index"] == step)))} for step in range(8)}
    return {"state_count": len(rows), "failure_count": int(failure.sum()), "failure_regret_mass": float(regret[failure].sum()), "maximum_failure_regret": float(regret[failure].max()) if failure.any() else 0.0, "pass": group(~failure), "failure": group(failure), "failure_by_episode_step": step_failure, "analytic_matches_oracle_on_failures": int(np.sum(failure & (analytic == oracle))), "analytic_rescues_learned_failure": int(np.sum(failure & (analytic == oracle) & (selected != oracle))), "learned_matches_oracle_on_failures": int(np.sum(failure & (selected == oracle))), "failed_state_episode_seeds": data["episode_seed"][failure].astype(int).tolist(), "failed_state_step_indices": data["step_index"][failure].astype(int).tolist()}


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round737-factorized-failure-diagnostic"; build.mkdir(exist_ok=True); model_build = root / "build-round736-factorized-belief-value"; training = json.loads((model_build / "training-result.json").read_text()); calibration = json.loads((model_build / "calibration-verification.json").read_text())
    with np.load(root / "data/round736-fresh-development-corpus/counterfactuals.npz", allow_pickle=False) as archive: source = {key: archive[key].copy() for key in archive.files}
    paths = {"selection": root / "data/round736-factorized-selection-tensors/selection.npz", "calibration": root / "data/round736-factorized-calibration-tensors/calibration.npz"}; roles = {role: diagnose(root, role, path, source, training["runs"]) for role, path in paths.items()}; calibration_role = roles["calibration"]; statistical = calibration_role["failure"]["mean_member_action_agreement"] < calibration_role["pass"]["mean_member_action_agreement"] or calibration_role["failure"]["mean_score_margin"] < calibration_role["pass"]["mean_score_margin"]; physical = len({step for step, value in calibration_role["failure_by_episode_step"].items() if value["failures"]}) < 8 or calibration_role["failure"]["mean_peg_hole_center_distance"] != calibration_role["pass"]["mean_peg_hole_center_distance"]; interpretation = "mixed_failure" if statistical and physical else "ranking_margin_failure" if statistical else "physical_regime_failure"
    result = {"schema": "worldmodel.round737.factorized-failure-diagnostic.v1", "round": 737, "status": "complete_pending_independent_verification", "interpretation": interpretation, "round736_calibration_evidence_id": calibration["evidence_id"], "training_result_id": training["result_id"], "preregistration_sha256": sha256(root / "specs/round737_factorized_failure_diagnostic_preregistration.json"), "role_artifact_sha256": {role: sha256(path) for role, path in paths.items()}, "roles": roles, "model_selection_performed": False, "percentage_credit": 0, "outer_collection_permission": "denied", "fresh_closed_loop_permission": "denied", "round684_seeds_opened": False, "hardware_dispatch_count": 0}; result["result_id"] = canonical_id(result); (build / "diagnostic-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
