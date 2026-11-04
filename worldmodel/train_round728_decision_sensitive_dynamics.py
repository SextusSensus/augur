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
from train_round727_recurrent_structured_dynamics import decision_metrics


def main() -> None:
    root = Path(__file__).resolve().parent; source_dir = root / "data/round727-recurrent-dynamics-tensors"
    manifest = json.loads((source_dir / "manifest.json").read_text()); verification = json.loads((source_dir / "verification.json").read_text())
    utility_verification = json.loads((root / "build-round728-decision-sensitive-dynamics/utility-verification.json").read_text())
    tensor_path = source_dir / "tensors.npz"
    if verification.get("status") != "passed" or utility_verification.get("status") != "passed" or manifest.get("tensor_sha256") != sha256(tensor_path):
        raise SystemExit("Round728 prerequisites are not verified")
    with np.load(tensor_path, allow_pickle=False) as archive: t = {key: archive[key].copy() for key in archive.files}
    with np.load(root / "data/round725-multidomain-contact-corpus/counterfactuals.npz", allow_pickle=False) as archive: corpus = {key: archive[key].copy() for key in archive.files}
    history = t["history"].astype(np.float32); lengths = t["history_length"].astype(np.int64); query = t["query"].astype(np.float32)
    base = t["base_successor"].astype(np.float32); target = t["target_successor"].astype(np.float32); mask = t["target_mask"].astype(np.float32); domain = t["domain_id"]
    build = root / "build-round728-decision-sensitive-dynamics"; runs = []
    for heldout in range(3):
        seed = 72801 + heldout; train = domain != heldout; valid = domain == heldout; train_indices = np.flatnonzero(train); valid_indices = np.flatnonzero(valid)
        history_rows = history[train][np.arange(train.sum())[:, None], np.minimum(np.arange(8)[None], lengths[train, None] - 1)]
        history_mean = history_rows.reshape(-1, 204).mean(0, dtype=np.float64); history_scale = history_rows.reshape(-1, 204).std(0, dtype=np.float64); history_scale[history_scale < 1e-8] = 1
        query_mean = query[train].reshape(-1, 20).mean(0, dtype=np.float64); query_scale = query[train].reshape(-1, 20).std(0, dtype=np.float64); query_scale[query_scale < 1e-8] = 1
        residual = target - base; valid_values = np.where(mask[train].astype(bool), residual[train], np.nan)
        residual_scale = np.nanstd(valid_values, axis=(0, 1)).astype(np.float64); residual_scale[~np.isfinite(residual_scale) | (residual_scale < 1e-8)] = 1
        utility_mean = float(corpus["candidate_utilities"][train].mean(dtype=np.float64)); utility_scale = float(corpus["candidate_utilities"][train].std(dtype=np.float64))
        nh = ((history - history_mean) / history_scale).astype(np.float32); nq = ((query - query_mean) / query_scale).astype(np.float32); nr = (residual / residual_scale).astype(np.float32)
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); model = RecurrentStructuredResidualDynamics().cuda()
        optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
        for step in range(1, 6001):
            local = torch.randint(0, len(train_indices), (48,), generator=generator); idx = train_indices[local.numpy()]
            prediction = model(torch.from_numpy(nh[idx]).cuda(), torch.from_numpy(lengths[idx]).cuda(), torch.from_numpy(nq[idx]).cuda())
            target_residual = torch.from_numpy(nr[idx]).cuda(); active = torch.from_numpy(mask[idx]).cuda()
            dynamics_loss = F.smooth_l1_loss(prediction * active, target_residual * active, reduction="sum") / active.sum()
            corrected = torch.from_numpy(base[idx]).cuda() + prediction * torch.from_numpy(residual_scale.astype(np.float32)).cuda()
            predicted_utility = differentiable_peg_utility(corrected.reshape(-1, 8, 4, 31), torch.from_numpy(corpus["state"][idx]).cuda(), torch.from_numpy(corpus["task_geometry"][idx]).cuda())
            true_utility = torch.from_numpy(corpus["candidate_utilities"][idx]).cuda(); pu = (predicted_utility - utility_mean) / utility_scale; tu = (true_utility - utility_mean) / utility_scale
            utility_loss = F.smooth_l1_loss(pu, tu); pd = pu[:, :, None] - pu[:, None, :]; td = tu[:, :, None] - tu[:, None, :]
            ranking_loss = F.softplus(-torch.sign(td) * pd)[pair_mask.expand_as(pd)].mean(); loss = dynamics_loss + utility_loss + ranking_loss
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 6000: terminal = {"step": step, "total_loss": float(loss.detach()), "dynamics_loss": float(dynamics_loss.detach()), "utility_loss": float(utility_loss.detach()), "ranking_loss": float(ranking_loss.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-heldout-{heldout}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()},
            "history_mean": torch.from_numpy(history_mean), "history_scale": torch.from_numpy(history_scale), "query_mean": torch.from_numpy(query_mean), "query_scale": torch.from_numpy(query_scale),
            "residual_scale": torch.from_numpy(residual_scale), "utility_mean": utility_mean, "utility_scale": utility_scale, "heldout_seed_block": heldout, "seed": seed,
            "source_manifest_id": manifest["manifest_id"], "optimizer_steps": 6000}; torch.save(payload, checkpoint); model.eval()
        with torch.inference_mode(): prediction = model(torch.from_numpy(nh[valid]).cuda(), torch.from_numpy(lengths[valid]).cuda(), torch.from_numpy(nq[valid]).cuda()).cpu().numpy()
        corrected = base[valid] + prediction * residual_scale; active = mask[valid].astype(bool); broadcast_scale = np.broadcast_to(residual_scale, corrected.shape)
        learned_rmse = float(np.sqrt(np.mean(((corrected - target[valid])[active] / broadcast_scale[active]) ** 2))); baseline_rmse = float(np.sqrt(np.mean(((base[valid] - target[valid])[active] / broadcast_scale[active]) ** 2)))
        metrics = decision_metrics(corrected, corpus, valid_indices); runs.append({"heldout_seed_block": heldout, "seed": seed, "training_state_count": int(train.sum()), "validation_state_count": int(valid.sum()),
            "optimizer_steps": 6000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model),
            "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal, "validation": {"analytic_normalized_rmse": baseline_rmse, "learned_normalized_rmse": learned_rmse, "successor_error_improved": learned_rmse < baseline_rmse, **metrics}})
    release = all(run["validation"]["successor_error_improved"] and run["validation"]["epsilon_optimal_rate"] >= .95 and run["validation"]["mean_selected_oracle_regret"] <= .005 for run in runs)
    result = {"schema": "worldmodel.round728.decision-sensitive-dynamics-training-result.v1", "round": 728, "status": "terminal_training_complete_pending_independent_verification",
        "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"], "utility_verification_evidence_id": utility_verification["evidence_id"],
        "preregistration_sha256": sha256(root / "specs/round728_decision_sensitive_dynamics_preregistration.json"), "member_count": 3, "total_optimizer_steps": 18000,
        "objective_weights": {"dynamics": 1.0, "utility": 1.0, "ranking": 1.0}, "direct_policy_head": False, "runs": runs, "all_release_gates_passed": release,
        "fresh_closed_loop_permission": "pending_independent_verification" if release else "denied", "round684_access_count": 0, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"release": release, "validations": [run["validation"] for run in runs], "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__": main()
