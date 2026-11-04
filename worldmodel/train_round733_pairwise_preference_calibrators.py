from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256
from src.round733_pairwise_preference_calibrator import PairwisePreferenceCalibrator
from train_round719_contact_residual_ranker import parameter_hash


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round733-preference-features"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); path = directory / "fit.npz"
    if verification.get("status") != "passed" or not verification.get("fit_training_authorized") or sha256(path) != manifest["artifacts"]["fit"]["sha256"]: raise SystemExit("Round733 features are not verified")
    with np.load(path, allow_pickle=False) as archive: d = {key: archive[key].copy() for key in archive.files}
    features = d["normalized_features"].astype(np.float32); utility = d["utility_target"].astype(np.float32); mean = float(utility.mean(dtype=np.float64)); scale = float(utility.std(dtype=np.float64)); target = ((utility - mean) / scale).astype(np.float32); span = np.ptp(utility, axis=1); weights = np.clip(1 + 4 * span / max(float(np.mean(span)), 1e-8), 1, 10); weights = torch.from_numpy((weights / weights.sum()).astype(np.float32))
    build = root / "build-round733-pairwise-calibrators"; build.mkdir(exist_ok=True); runs = []; pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    for member, seed in enumerate((73301, 73302, 73303)):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); model = PairwisePreferenceCalibrator().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 6001):
            idx = torch.multinomial(weights, 64, replacement=True, generator=generator).numpy(); truth = torch.from_numpy(target[idx]).cuda(); scores = model(torch.from_numpy(features[idx]).cuda()); regression = F.smooth_l1_loss(scores, truth); pd = scores[:, :, None] - scores[:, None, :]; td = truth[:, :, None] - truth[:, None, :]; ranking = F.softplus(-torch.sign(td) * pd)[pair_mask.expand_as(pd)].mean(); classification = F.cross_entropy(scores, truth.argmax(1)); loss = regression + ranking + classification
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 6000: terminal = {"step": step, "total_loss": float(loss.detach()), "utility_regression": float(regression.detach()), "pair_ranking": float(ranking.detach()), "oracle_action_cross_entropy": float(classification.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-{member}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "utility_mean": mean, "utility_scale": scale, "member": member, "seed": seed, "optimizer_steps": 6000, "source_manifest_id": manifest["manifest_id"]}; torch.save(payload, checkpoint)
        runs.append({"member": member, "seed": seed, "optimizer_steps": 6000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal})
    result = {"schema": "worldmodel.round733.pairwise-calibrator-training-result.v1", "round": 733, "status": "terminal_training_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"], "fit_artifact_sha256": sha256(path), "preregistration_sha256": sha256(root / "specs/round733_pairwise_preference_calibrator_preregistration.json"),
        "member_count": 3, "total_optimizer_steps": 18000, "objective_weights": {"utility_regression": 1.0, "pair_ranking": 1.0, "oracle_action_cross_entropy": 1.0}, "runs": runs, "accessed_role_files": ["fit.npz"], "forbidden_role_files_accessed": [], "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"member_count": 3, "total_optimizer_steps": 18000, "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__": main()
