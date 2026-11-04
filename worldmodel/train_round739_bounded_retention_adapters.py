from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from select_round734_bayesian_filter import load
from select_round736_aggregation import member_scores
from src.round680_decision_head import canonical_id, sha256
from src.round739_bounded_retention_adapter import BoundedRetentionAdapter
from train_round719_contact_residual_ranker import parameter_hash


def adapter_inputs(member: np.ndarray, query: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = member.mean(0); std = member.std(0); parent = mean - std; ordered = np.sort(parent, axis=1); margin = ordered[:, -1] - ordered[:, -2]; disagreement = np.any(np.argmax(member, axis=2) != np.argmax(member, axis=2)[0:1], axis=0); uncertain = disagreement | (margin < .05); features = np.concatenate([member.transpose(1, 2, 0), mean[..., None], std[..., None], np.broadcast_to(margin[:, None, None], (*mean.shape, 1)), query], axis=2).astype(np.float32); return features, uncertain, parent


def main() -> None:
    root = Path(__file__).resolve().parent; parent_build = root / "build-round736-factorized-belief-value"; parent = json.loads((parent_build / "training-result.json").read_text()); parent_verification = json.loads((parent_build / "training-verification.json").read_text()); fit_path = root / "data/round736-factorized-fit-tensors/fit.npz"
    if parent_verification.get("status") != "passed" or parent.get("result_id") != "759e8c44b041649ab5379547f6a99fee5e12039fbb0bc0246c372a721ed97b57": raise SystemExit("Round739 parent is not authorized")
    data = load(fit_path); member = member_scores(root, data, parent["runs"]); features, uncertain, parent_score = adapter_inputs(member, data["query"]); span = np.ptp(data["target_utility"], axis=1); inverse = 1 / np.clip(span, .02, 2.); stratified = np.zeros_like(inverse, dtype=np.float64)
    for step in range(8): selected = data["step_index"] == step; stratified[selected] = inverse[selected] / inverse[selected].sum() / 8
    uniform = np.full(len(span), 1 / len(span)); sampling = .5 * uniform + .5 * stratified; weights = torch.from_numpy(sampling.astype(np.float32)); build = root / "build-round739-bounded-retention"; build.mkdir(exist_ok=True); runs = []; pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    for member_index, seed in enumerate((73901, 73902, 73903)):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed); model = BoundedRetentionAdapter().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-5); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}; zero_initialization_verified = bool(torch.count_nonzero(model.network[-1].weight) == 0 and torch.count_nonzero(model.network[-1].bias) == 0)
        for step in range(1, 5001):
            idx = torch.multinomial(weights, 64, replacement=True, generator=generator).numpy(); truth = torch.from_numpy(data["target_utility"][idx]).cuda(); base = torch.from_numpy(parent_score[idx].astype(np.float32)).cuda(); active = torch.from_numpy(uncertain[idx]).cuda(); correction = model(torch.from_numpy(features[idx]).cuda(), active); score = base + correction; regression = F.smooth_l1_loss(score, truth); difference = truth[:, :, None] - truth[:, None, :]; pd = score[:, :, None] - score[:, None, :]; focal = 1 + 4 * torch.exp(-torch.abs(difference) / .02); ranking = (focal * F.softplus(-torch.sign(difference) * pd))[pair_mask.expand_as(pd)].mean(); classification = F.cross_entropy(score, truth.argmax(1)); distillation = F.smooth_l1_loss(score, base); loss = regression + ranking + classification + 2 * distillation; optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 5000: terminal = {"step": step, "total_loss": float(loss.detach()), "true_utility_regression": float(regression.detach()), "near_tie_pairwise_ordering": float(ranking.detach()), "oracle_action_cross_entropy": float(classification.detach()), "parent_score_distillation": float(distillation.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-{member_index}-terminal.pt"; payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "member": member_index, "seed": seed, "optimizer_steps": 5000, "parent_training_result_id": parent["result_id"], "fit_artifact_sha256": sha256(fit_path)}; torch.save(payload, checkpoint); runs.append({"member": member_index, "seed": seed, "optimizer_steps": 5000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "zero_initialization_verified": zero_initialization_verified, "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal})
    result = {"schema": "worldmodel.round739.bounded-retention-adapter-training-result.v1", "round": 739, "status": "terminal_training_complete_pending_independent_verification", "parent_training_result_id": parent["result_id"], "parent_training_verification_evidence_id": parent_verification["evidence_id"], "fit_artifact_sha256": sha256(fit_path), "preregistration_sha256": sha256(root / "specs/round739_bounded_retention_adapter_preregistration.json"), "member_count": 3, "parameter_count_per_member": sum(value.numel() for value in BoundedRetentionAdapter().parameters()), "total_optimizer_steps": 15000, "fit_uncertain_state_count": int(uncertain.sum()), "fit_confident_state_count": int((~uncertain).sum()), "maximum_absolute_correction": .25, "runs": runs, "accessed_role_files": ["round736 fit.npz"], "evaluation_roles_opened": False, "outer_collected": False, "retry_count": 0, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
