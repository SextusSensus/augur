from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from src.round728_differentiable_peg_utility import differentiable_peg_utility
from train_select_round729_nested_dynamics import ALPHAS, CONFIGS, metrics


def load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive: return {key: archive[key].copy() for key in archive.files}


def utility(successor: np.ndarray, data: dict[str, np.ndarray]) -> np.ndarray:
    with torch.inference_mode(): return differentiable_peg_utility(torch.from_numpy(successor.reshape(-1, 8, 4, 31).astype(np.float32)), torch.from_numpy(data["current_state"].astype(np.float32)), torch.from_numpy(data["task_geometry"].astype(np.float32))).numpy()


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round729-nested-selection"; directory = root / "data/round729-role-separated-dynamics-tensors"
    freeze = json.loads((build / "selection-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text())
    fit_path = directory / "fit.npz"; selection_path = directory / "selection.npz"; selection = load(selection_path); recomputed_runs = []; strict = True
    try:
        for saved_run, config in zip(freeze["candidate_runs"], CONFIGS):
            checkpoint = torch.load(root / saved_run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
            history = ((selection["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((selection["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
            with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(selection["history_length"]), torch.from_numpy(query)).numpy()
            learned = selection["base_successor"] + prediction * checkpoint["residual_scale"].numpy(); alpha_results = []
            for alpha in ALPHAS:
                blended = selection["base_successor"] + alpha * (learned - selection["base_successor"]); alpha_results.append({"alpha": alpha, **metrics(utility(blended, selection), selection["candidate_utilities"])})
            recomputed_runs.append(alpha_results)
    except Exception:
        strict = False
    close = lambda a, b: abs(a - b) <= 2e-5
    grid_exact = strict and all(all(all((actual[key] == saved[key] if isinstance(actual[key], int) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(recomputed, saved_run["selection_alpha_results"])) for recomputed, saved_run in zip(recomputed_runs, freeze["candidate_runs"]))
    choices = [(recomputed_runs[r][a], r, a) for r in range(3) for a in range(4)]; chosen, chosen_run, chosen_alpha = min(choices, key=lambda x: (-x[0]["epsilon_optimal_rate"], x[0]["mean_selected_oracle_regret"], x[1], x[2]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round729.nested-selection-freeze.v1" and freeze.get("status") == "selection_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze),
        "source_identity": freeze.get("source_manifest_id") == manifest.get("manifest_id") and freeze.get("source_verification_evidence_id") == verification.get("evidence_id"),
        "source_verified": verification.get("status") == "passed" and verification.get("checks_passed") == verification.get("checks_total") == 14,
        "preregistration": freeze.get("preregistration_sha256") == sha256(root / "specs/round729_nested_contact_generalization_preregistration.json"),
        "authorized_hashes": freeze.get("fit_artifact_sha256") == sha256(fit_path) == manifest["artifacts"]["fit"]["sha256"] and freeze.get("selection_artifact_sha256") == sha256(selection_path) == manifest["artifacts"]["selection"]["sha256"],
        "role_firewall": freeze.get("accessed_role_files") == ["fit.npz", "selection.npz"] and freeze.get("forbidden_role_files_accessed") == [] and freeze.get("outer_validation_opened") is False,
        "candidate_inventory": freeze.get("total_optimizer_steps") == 18000 and [run["config_id"] for run in freeze["candidate_runs"]] == [config[0] for config in CONFIGS],
        "checkpoint_hashes": all(sha256(root / run["checkpoint_path"]) == run["checkpoint_sha256"] for run in freeze["candidate_runs"]),
        "independent_parameters": len({run["parameter_hash"] for run in freeze["candidate_runs"]}) == 3, "selection_grid_recomputed": grid_exact,
        "choice_recomputed": freeze.get("chosen_config_index") == chosen_run and close(freeze.get("chosen_alpha"), ALPHAS[chosen_alpha]) and all(close(freeze["chosen_selection_metrics"][key], chosen[key]) if isinstance(chosen[key], float) else freeze["chosen_selection_metrics"][key] == chosen[key] for key in chosen),
        "chosen_checkpoint_bound": freeze.get("chosen_checkpoint_path") == freeze["candidate_runs"][chosen_run]["checkpoint_path"] and freeze.get("chosen_checkpoint_sha256") == freeze["candidate_runs"][chosen_run]["checkpoint_sha256"],
        "acceptance_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round729.nested-selection-freeze-verification.v1", "round": 729, "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "freeze_id": stored_id, "calibration_authorized": all(checks.values()), "outer_validation_permission": "forbidden", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "selection-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
