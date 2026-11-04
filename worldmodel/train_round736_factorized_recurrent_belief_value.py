from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256
from src.round736_factorized_recurrent_belief_value import FactorizedRecurrentBeliefValue
from train_round719_contact_residual_ranker import parameter_hash


def normalized_data(path: Path) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    valid = np.arange(8)[None] < data["history_length"][:, None]; history_values = data["history"][valid]; history_mean = history_values.mean(0, dtype=np.float64); history_scale = history_values.std(0, dtype=np.float64); history_scale[history_scale < 1e-5] = 1
    query_mean = data["query"].mean((0, 1), dtype=np.float64); query_scale = data["query"].std((0, 1), dtype=np.float64); query_scale[query_scale < 1e-5] = 1
    residual = data["target_successor"] - data["base_successor"]; active = data["target_mask"]; residual_scale = np.zeros(124, dtype=np.float64)
    for j in range(124): residual_scale[j] = residual[..., j][active[..., j]].std(dtype=np.float64) if active[..., j].any() else 1
    residual_scale[residual_scale < 1e-4] = 1
    utility_mean = float(data["target_utility"].mean(dtype=np.float64)); utility_scale = float(data["target_utility"].std(dtype=np.float64)); utility_scale = max(utility_scale, 1e-4)
    action = data["query"][..., :8]; distance = np.sum((action[:, :, None] - action[:, None, :]) ** 2, axis=-1); nearest = np.argsort(distance, axis=-1)[..., :3]; downside = np.take_along_axis(np.broadcast_to(data["target_utility"][:, None], (len(action), 8, 8)), nearest, axis=2).min(axis=2)
    normalized = {**data, "history": ((data["history"] - history_mean) / history_scale).astype(np.float32), "query": ((data["query"] - query_mean) / query_scale).astype(np.float32), "residual_target": (residual / residual_scale).astype(np.float32), "utility_target": ((data["target_utility"] - utility_mean) / utility_scale).astype(np.float32), "downside_target": ((downside - utility_mean) / utility_scale).astype(np.float32)}
    stats = {"history_mean": history_mean, "history_scale": history_scale, "query_mean": query_mean, "query_scale": query_scale, "residual_scale": residual_scale, "utility_mean": np.asarray(utility_mean), "utility_scale": np.asarray(utility_scale)}
    return normalized, stats


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round736-factorized-fit-tensors"; path = directory / "fit.npz"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text())
    if verification.get("status") != "passed" or not verification.get("fit_training_authorized") or sha256(path) != manifest.get("fit_artifact_sha256"): raise SystemExit("Round736 fit training is not authorized")
    if not torch.cuda.is_available(): raise SystemExit("Round736 frozen training requires CUDA")
    data, stats = normalized_data(path); build = root / "build-round736-factorized-belief-value"; build.mkdir(exist_ok=True); runs = []; weights = torch.from_numpy((1 + 4 * np.ptp(data["target_utility"], axis=1) / max(float(np.ptp(data["target_utility"], axis=1).mean()), 1e-6)).astype(np.float32)); weights /= weights.sum(); pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    for member, seed in enumerate((73601, 73602, 73603)):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed); model = FactorizedRecurrentBeliefValue().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-5); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 10001):
            idx = torch.multinomial(weights, 64, replacement=True, generator=generator).numpy(); history = torch.from_numpy(data["history"][idx]).cuda(); lengths = torch.from_numpy(data["history_length"][idx]).cuda(); query = torch.from_numpy(data["query"][idx]).cuda(); target = torch.from_numpy(data["residual_target"][idx]).cuda(); mask = torch.from_numpy(data["target_mask"][idx]).cuda(); utility = torch.from_numpy(data["utility_target"][idx]).cuda(); downside = torch.from_numpy(data["downside_target"][idx]).cuda(); success = torch.from_numpy(data["target_success"][idx]).cuda(); out = model(history, lengths, query)
            squared = ((target[:, :, None] - out["mode_residuals"]) / torch.exp(out["mode_log_scales"])) ** 2; gaussian = .5 * squared + out["mode_log_scales"]; masked = (gaussian * mask[:, :, None]).sum(-1) / mask.sum(-1)[:, :, None].clamp_min(1); log_mix = torch.log_softmax(out["mode_logits"], dim=-1) - masked; nll = -torch.logsumexp(log_mix, dim=-1).mean()
            utility_loss = F.smooth_l1_loss(out["expected_utility"], utility); downside_loss = F.smooth_l1_loss(out["downside_utility"], downside); pd = out["expected_utility"][:, :, None] - out["expected_utility"][:, None, :]; td = utility[:, :, None] - utility[:, None, :]; ranking = F.softplus(-torch.sign(td) * pd)[pair_mask.expand_as(pd)].mean(); classification = F.cross_entropy(out["expected_utility"], utility.argmax(1)); success_loss = F.binary_cross_entropy_with_logits(out["success_logit"], success); information_target = torch.log1p(out["mixture_dispersion"]); information_loss = F.smooth_l1_loss(out["information_gain"], information_target)
            loss = nll + utility_loss + downside_loss + 2 * ranking + classification + .5 * success_loss + .25 * information_loss; optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)); optimizer.step()
            if step == 10000: terminal = {"step": step, "total_loss": float(loss.detach()), "successor_nll": float(nll.detach()), "utility_regression": float(utility_loss.detach()), "downside_regression": float(downside_loss.detach()), "pairwise_action_ordering": float(ranking.detach()), "oracle_action_cross_entropy": float(classification.detach()), "success_calibration": float(success_loss.detach()), "information_gain_consistency": float(information_loss.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-{member}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "normalization": {key: torch.from_numpy(np.asarray(value)) for key, value in stats.items()}, "member": member, "seed": seed, "optimizer_steps": 10000, "source_manifest_id": manifest["manifest_id"]}; torch.save(payload, checkpoint); runs.append({"member": member, "seed": seed, "optimizer_steps": 10000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal})
    result = {"schema": "worldmodel.round736.factorized-belief-value-training-result.v1", "round": 736, "status": "terminal_training_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"], "fit_artifact_sha256": sha256(path), "preregistration_sha256": sha256(root / "specs/round736_factorized_recurrent_belief_value_preregistration.json"), "member_count": 3, "parameter_count_per_member": sum(value.numel() for value in FactorizedRecurrentBeliefValue().parameters()), "total_optimizer_steps": 30000, "runs": runs, "accessed_role_files": ["fit.npz"], "selection_opened": False, "calibration_opened": False, "outer_collected": False, "retry_count": 0, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"member_count": 3, "total_optimizer_steps": 30000, "result_id": result["result_id"], "runs": runs}, indent=2))


if __name__ == "__main__": main()
