from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256
from src.round728_differentiable_peg_utility import differentiable_peg_utility
from src.round731_multimodal_hybrid_dynamics import MultimodalHybridContactDynamics
from train_round719_contact_residual_ranker import parameter_hash


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round729-role-separated-dynamics-tensors"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); path = directory / "fit.npz"
    if verification.get("status") != "passed" or sha256(path) != manifest["artifacts"]["fit"]["sha256"]: raise SystemExit("Round731 fit source is not verified")
    with np.load(path, allow_pickle=False) as archive: d = {key: archive[key].copy() for key in archive.files}
    history = d["history"].astype(np.float32); lengths = d["history_length"].astype(np.int64); query = d["query"].astype(np.float32); base = d["base_successor"].astype(np.float32); target = d["target_successor"].astype(np.float32); mask = d["target_mask"].astype(np.float32)
    rows = history[np.arange(len(history))[:, None], np.minimum(np.arange(8)[None], lengths[:, None] - 1)]; hm = rows.reshape(-1, 204).mean(0, dtype=np.float64); hs = rows.reshape(-1, 204).std(0, dtype=np.float64); hs[hs < 1e-8] = 1; qm = query.reshape(-1, 20).mean(0, dtype=np.float64); qs = query.reshape(-1, 20).std(0, dtype=np.float64); qs[qs < 1e-8] = 1
    residual = target - base; values = np.where(mask.astype(bool), residual, np.nan); rs = np.nanstd(values, axis=(0, 1)).astype(np.float64); rs[~np.isfinite(rs) | (rs < 1e-8)] = 1; um = float(d["candidate_utilities"].mean(dtype=np.float64)); us = float(d["candidate_utilities"].std(dtype=np.float64))
    nh = ((history - hm) / hs).astype(np.float32); nq = ((query - qm) / qs).astype(np.float32); nr = (residual / rs).astype(np.float32); span = np.ptp(d["candidate_utilities"], axis=1); normalized_span = span / max(float(np.mean(span)), 1e-8); sampling = np.clip(1 + 4 * normalized_span, 1, 10); sampling = torch.from_numpy((sampling / sampling.sum()).astype(np.float32))
    build = root / "build-round731-multimodal-hybrid"; build.mkdir(exist_ok=True); runs = []; pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    for member, seed in enumerate((73101, 73102, 73103)):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); model = MultimodalHybridContactDynamics().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 8001):
            idx = torch.multinomial(sampling, 48, replacement=True, generator=generator).numpy(); residuals, logits = model(torch.from_numpy(nh[idx]).cuda(), torch.from_numpy(lengths[idx]).cuda(), torch.from_numpy(nq[idx]).cuda()); active = torch.from_numpy(mask[idx]).cuda(); truth_residual = torch.from_numpy(nr[idx]).cuda()
            per_mode = F.smooth_l1_loss(residuals * active[:, :, None], truth_residual[:, :, None] * active[:, :, None], reduction="none").sum(-1) / active.sum(-1)[:, :, None]; winner = per_mode.argmin(-1); dynamics_loss = per_mode.min(-1).values.mean(); mode_nll = F.cross_entropy(logits.reshape(-1, 3), winner.reshape(-1))
            expected = model.expected_residual(residuals, logits); corrected = torch.from_numpy(base[idx]).cuda() + expected * torch.from_numpy(rs.astype(np.float32)).cuda(); pu = (differentiable_peg_utility(corrected.reshape(-1, 8, 4, 31), torch.from_numpy(d["current_state"][idx]).cuda(), torch.from_numpy(d["task_geometry"][idx]).cuda()) - um) / us; tu = (torch.from_numpy(d["candidate_utilities"][idx]).cuda() - um) / us
            utility_loss = F.smooth_l1_loss(pu, tu); pd = pu[:, :, None] - pu[:, None, :]; td = tu[:, :, None] - tu[:, None, :]; pair_loss = F.softplus(-torch.sign(td) * pd)[:, pair_mask[0]].mean(1); tail_count = max(1, int(np.ceil(len(idx) * .1))); tail_ranking = torch.topk(pair_loss, tail_count).values.mean(); loss = dynamics_loss + .25 * mode_nll + utility_loss + tail_ranking
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 8000: terminal = {"step": step, "total_loss": float(loss.detach()), "best_mode_dynamics": float(dynamics_loss.detach()), "mode_nll": float(mode_nll.detach()), "expected_utility": float(utility_loss.detach()), "worst_decile_ranking": float(tail_ranking.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-{member}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "history_mean": torch.from_numpy(hm), "history_scale": torch.from_numpy(hs), "query_mean": torch.from_numpy(qm), "query_scale": torch.from_numpy(qs), "residual_scale": torch.from_numpy(rs), "utility_mean": um, "utility_scale": us,
            "member": member, "seed": seed, "optimizer_steps": 8000, "source_manifest_id": manifest["manifest_id"]}; torch.save(payload, checkpoint); runs.append({"member": member, "seed": seed, "optimizer_steps": 8000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal})
    result = {"schema": "worldmodel.round731.multimodal-hybrid-training-result.v1", "round": 731, "status": "terminal_training_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"], "fit_artifact_sha256": sha256(path),
        "preregistration_sha256": sha256(root / "specs/round731_multimodal_hybrid_contact_dynamics_preregistration.json"), "member_count": 3, "latent_modes_per_member": 3, "total_optimizer_steps": 24000, "runs": runs, "accessed_role_files": ["fit.npz"], "forbidden_role_files_accessed": [],
        "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"member_count": 3, "latent_modes_per_member": 3, "total_optimizer_steps": 24000, "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__": main()
