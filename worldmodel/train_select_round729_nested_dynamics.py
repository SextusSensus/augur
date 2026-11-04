from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from src.round728_differentiable_peg_utility import differentiable_peg_utility
from train_round719_contact_residual_ranker import parameter_hash


CONFIGS = (("balanced", 1.0, 1.0, 72901), ("decision_heavy", 4.0, 4.0, 72902), ("ordering_heavy", 1.0, 4.0, 72903))
ALPHAS = (0.25, 0.5, 0.75, 1.0)


def load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive: return {key: archive[key].copy() for key in archive.files}


def utility(successor: np.ndarray, data: dict[str, np.ndarray]) -> np.ndarray:
    with torch.inference_mode(): return differentiable_peg_utility(torch.from_numpy(successor.reshape(-1, 8, 4, 31).astype(np.float32)), torch.from_numpy(data["current_state"].astype(np.float32)), torch.from_numpy(data["task_geometry"].astype(np.float32))).numpy()


def metrics(scores: np.ndarray, truth: np.ndarray) -> dict[str, float | int]:
    selected = np.argmax(scores, axis=1); regret = truth.max(1) - truth[np.arange(len(truth)), selected]
    return {"state_count": len(truth), "epsilon_optimal_rate": float(np.mean(regret <= .005)), "mean_selected_oracle_regret": float(np.mean(regret)),
        "maximum_selected_oracle_regret": float(np.max(regret)), "mean_selected_true_advantage": float(np.mean(truth[np.arange(len(truth)), selected] - truth[:, 0]))}


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round729-role-separated-dynamics-tensors"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text())
    if verification.get("status") != "passed" or not verification.get("fit_selection_calibration_authorized"): raise SystemExit("Round729 tensors are not verified")
    fit_path = directory / "fit.npz"; selection_path = directory / "selection.npz"
    if sha256(fit_path) != manifest["artifacts"]["fit"]["sha256"] or sha256(selection_path) != manifest["artifacts"]["selection"]["sha256"]: raise SystemExit("Round729 authorized input hash differs")
    fit = load(fit_path); selection = load(selection_path); history = fit["history"].astype(np.float32); lengths = fit["history_length"].astype(np.int64); query = fit["query"].astype(np.float32)
    base = fit["base_successor"].astype(np.float32); target = fit["target_successor"].astype(np.float32); mask = fit["target_mask"].astype(np.float32)
    history_rows = history[np.arange(len(history))[:, None], np.minimum(np.arange(8)[None], lengths[:, None] - 1)]; history_mean = history_rows.reshape(-1, 204).mean(0, dtype=np.float64); history_scale = history_rows.reshape(-1, 204).std(0, dtype=np.float64); history_scale[history_scale < 1e-8] = 1
    query_mean = query.reshape(-1, 20).mean(0, dtype=np.float64); query_scale = query.reshape(-1, 20).std(0, dtype=np.float64); query_scale[query_scale < 1e-8] = 1
    residual = target - base; valid_values = np.where(mask.astype(bool), residual, np.nan); residual_scale = np.nanstd(valid_values, axis=(0, 1)).astype(np.float64); residual_scale[~np.isfinite(residual_scale) | (residual_scale < 1e-8)] = 1
    utility_mean = float(fit["candidate_utilities"].mean(dtype=np.float64)); utility_scale = float(fit["candidate_utilities"].std(dtype=np.float64)); nh = ((history - history_mean) / history_scale).astype(np.float32); nq = ((query - query_mean) / query_scale).astype(np.float32); nr = (residual / residual_scale).astype(np.float32)
    build = root / "build-round729-nested-selection"; build.mkdir(exist_ok=True); runs = []; pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    selection_h = ((selection["history"] - history_mean) / history_scale).astype(np.float32); selection_q = ((selection["query"] - query_mean) / query_scale).astype(np.float32)
    for config_index, (config_id, utility_weight, ranking_weight, seed) in enumerate(CONFIGS):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); model = RecurrentStructuredResidualDynamics().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 6001):
            idx = torch.randint(0, len(history), (48,), generator=generator).numpy(); prediction = model(torch.from_numpy(nh[idx]).cuda(), torch.from_numpy(lengths[idx]).cuda(), torch.from_numpy(nq[idx]).cuda())
            active = torch.from_numpy(mask[idx]).cuda(); dynamics_loss = F.smooth_l1_loss(prediction * active, torch.from_numpy(nr[idx]).cuda() * active, reduction="sum") / active.sum()
            corrected = torch.from_numpy(base[idx]).cuda() + prediction * torch.from_numpy(residual_scale.astype(np.float32)).cuda(); predicted_utility = differentiable_peg_utility(corrected.reshape(-1, 8, 4, 31), torch.from_numpy(fit["current_state"][idx]).cuda(), torch.from_numpy(fit["task_geometry"][idx]).cuda())
            pu = (predicted_utility - utility_mean) / utility_scale; tu = (torch.from_numpy(fit["candidate_utilities"][idx]).cuda() - utility_mean) / utility_scale; utility_loss = F.smooth_l1_loss(pu, tu)
            pd = pu[:, :, None] - pu[:, None, :]; td = tu[:, :, None] - tu[:, None, :]; ranking_loss = F.softplus(-torch.sign(td) * pd)[pair_mask.expand_as(pd)].mean(); loss = dynamics_loss + utility_weight * utility_loss + ranking_weight * ranking_loss
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 6000: terminal = {"step": step, "total_loss": float(loss.detach()), "dynamics_loss": float(dynamics_loss.detach()), "utility_loss": float(utility_loss.detach()), "ranking_loss": float(ranking_loss.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"candidate-{config_index}-{config_id}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "history_mean": torch.from_numpy(history_mean), "history_scale": torch.from_numpy(history_scale),
            "query_mean": torch.from_numpy(query_mean), "query_scale": torch.from_numpy(query_scale), "residual_scale": torch.from_numpy(residual_scale), "utility_mean": utility_mean, "utility_scale": utility_scale,
            "config_id": config_id, "utility_weight": utility_weight, "ranking_weight": ranking_weight, "seed": seed, "optimizer_steps": 6000, "source_manifest_id": manifest["manifest_id"]}; torch.save(payload, checkpoint); model.eval()
        with torch.inference_mode(): prediction = model(torch.from_numpy(selection_h).cuda(), torch.from_numpy(selection["history_length"]).cuda(), torch.from_numpy(selection_q).cuda()).cpu().numpy()
        learned = selection["base_successor"] + prediction * residual_scale; alpha_results = []
        for alpha in ALPHAS:
            blended = selection["base_successor"] + alpha * (learned - selection["base_successor"]); alpha_results.append({"alpha": alpha, **metrics(utility(blended, selection), selection["candidate_utilities"])})
        runs.append({"config_index": config_index, "config_id": config_id, "weights": {"dynamics": 1.0, "utility": utility_weight, "ranking": ranking_weight}, "seed": seed, "optimizer_steps": 6000,
            "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal, "selection_alpha_results": alpha_results})
    choices = [(run["selection_alpha_results"][a], run, a) for run in runs for a in range(len(ALPHAS))]; chosen_metrics, chosen_run, chosen_alpha_index = min(choices, key=lambda x: (-x[0]["epsilon_optimal_rate"], x[0]["mean_selected_oracle_regret"], x[1]["config_index"], x[2]))
    freeze = {"schema": "worldmodel.round729.nested-selection-freeze.v1", "round": 729, "status": "selection_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"],
        "preregistration_sha256": sha256(root / "specs/round729_nested_contact_generalization_preregistration.json"), "fit_artifact_sha256": sha256(fit_path), "selection_artifact_sha256": sha256(selection_path),
        "accessed_role_files": ["fit.npz", "selection.npz"], "forbidden_role_files_accessed": [], "candidate_runs": runs, "chosen_config_index": chosen_run["config_index"], "chosen_config_id": chosen_run["config_id"],
        "chosen_checkpoint_path": chosen_run["checkpoint_path"], "chosen_checkpoint_sha256": chosen_run["checkpoint_sha256"], "chosen_alpha": chosen_metrics["alpha"], "chosen_selection_metrics": chosen_metrics,
        "total_optimizer_steps": 18000, "outer_validation_opened": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    freeze["freeze_id"] = canonical_id(freeze); (build / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_config_id": freeze["chosen_config_id"], "chosen_alpha": freeze["chosen_alpha"], "selection_metrics": chosen_metrics, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
