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


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round729-role-separated-dynamics-tensors"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); fit_path = directory / "fit.npz"
    if verification.get("status") != "passed" or sha256(fit_path) != manifest["artifacts"]["fit"]["sha256"]: raise SystemExit("Round730 fit source is not verified")
    with np.load(fit_path, allow_pickle=False) as archive: d = {key: archive[key].copy() for key in archive.files}
    history = d["history"].astype(np.float32); lengths = d["history_length"].astype(np.int64); query = d["query"].astype(np.float32); base = d["base_successor"].astype(np.float32); target = d["target_successor"].astype(np.float32); mask = d["target_mask"].astype(np.float32)
    history_rows = history[np.arange(len(history))[:, None], np.minimum(np.arange(8)[None], lengths[:, None] - 1)]; history_mean = history_rows.reshape(-1, 204).mean(0, dtype=np.float64); history_scale = history_rows.reshape(-1, 204).std(0, dtype=np.float64); history_scale[history_scale < 1e-8] = 1
    query_mean = query.reshape(-1, 20).mean(0, dtype=np.float64); query_scale = query.reshape(-1, 20).std(0, dtype=np.float64); query_scale[query_scale < 1e-8] = 1
    residual = target - base; values = np.where(mask.astype(bool), residual, np.nan); residual_scale = np.nanstd(values, axis=(0, 1)).astype(np.float64); residual_scale[~np.isfinite(residual_scale) | (residual_scale < 1e-8)] = 1
    utility_mean = float(d["candidate_utilities"].mean(dtype=np.float64)); utility_scale = float(d["candidate_utilities"].std(dtype=np.float64)); nh = ((history - history_mean) / history_scale).astype(np.float32); nq = ((query - query_mean) / query_scale).astype(np.float32); nr = (residual / residual_scale).astype(np.float32)
    build = root / "build-round730-probabilistic-ensemble"; build.mkdir(exist_ok=True); runs = []; pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    for member, seed in enumerate(range(73001, 73006)):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); model = RecurrentStructuredResidualDynamics().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 6001):
            idx = torch.randint(0, len(history), (48,), generator=generator).numpy(); prediction = model(torch.from_numpy(nh[idx]).cuda(), torch.from_numpy(lengths[idx]).cuda(), torch.from_numpy(nq[idx]).cuda()); active = torch.from_numpy(mask[idx]).cuda()
            dynamics_loss = F.smooth_l1_loss(prediction * active, torch.from_numpy(nr[idx]).cuda() * active, reduction="sum") / active.sum(); corrected = torch.from_numpy(base[idx]).cuda() + prediction * torch.from_numpy(residual_scale.astype(np.float32)).cuda()
            pu = (differentiable_peg_utility(corrected.reshape(-1, 8, 4, 31), torch.from_numpy(d["current_state"][idx]).cuda(), torch.from_numpy(d["task_geometry"][idx]).cuda()) - utility_mean) / utility_scale; tu = (torch.from_numpy(d["candidate_utilities"][idx]).cuda() - utility_mean) / utility_scale
            utility_loss = F.smooth_l1_loss(pu, tu); pd = pu[:, :, None] - pu[:, None, :]; td = tu[:, :, None] - tu[:, None, :]; ranking_loss = F.softplus(-torch.sign(td) * pd)[pair_mask.expand_as(pd)].mean(); loss = dynamics_loss + utility_loss + 4 * ranking_loss
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 6000: terminal = {"step": step, "total_loss": float(loss.detach()), "dynamics_loss": float(dynamics_loss.detach()), "utility_loss": float(utility_loss.detach()), "ranking_loss": float(ranking_loss.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-{member}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "history_mean": torch.from_numpy(history_mean), "history_scale": torch.from_numpy(history_scale), "query_mean": torch.from_numpy(query_mean), "query_scale": torch.from_numpy(query_scale),
            "residual_scale": torch.from_numpy(residual_scale), "utility_mean": utility_mean, "utility_scale": utility_scale, "member": member, "seed": seed, "optimizer_steps": 6000, "source_manifest_id": manifest["manifest_id"]}; torch.save(payload, checkpoint)
        runs.append({"member": member, "seed": seed, "optimizer_steps": 6000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal})
    result = {"schema": "worldmodel.round730.probabilistic-dynamics-ensemble-training.v1", "round": 730, "status": "terminal_training_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"],
        "fit_artifact_sha256": sha256(fit_path), "preregistration_sha256": sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"), "member_count": 5, "total_optimizer_steps": 30000,
        "objective_weights": {"dynamics": 1.0, "utility": 1.0, "ranking": 4.0}, "runs": runs, "accessed_role_files": ["fit.npz"], "forbidden_role_files_accessed": [], "selection_opened": False, "calibration_opened": False,
        "round729_opened_outer_blocks_used": False, "new_outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"member_count": 5, "total_optimizer_steps": 30000, "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__": main()
