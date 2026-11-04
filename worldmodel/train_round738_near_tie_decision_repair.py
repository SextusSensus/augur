from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256
from src.round736_factorized_recurrent_belief_value import FactorizedRecurrentBeliefValue
from train_round719_contact_residual_ranker import parameter_hash


def main() -> None:
    root = Path(__file__).resolve().parent; parent_build = root / "build-round736-factorized-belief-value"; parent = json.loads((parent_build / "training-result.json").read_text()); parent_verification = json.loads((parent_build / "training-verification.json").read_text()); fit_dir = root / "data/round736-factorized-fit-tensors"; fit_manifest = json.loads((fit_dir / "manifest.json").read_text()); path = fit_dir / "fit.npz"
    if parent_verification.get("status") != "passed" or parent.get("result_id") != "759e8c44b041649ab5379547f6a99fee5e12039fbb0bc0246c372a721ed97b57" or sha256(path) != fit_manifest.get("fit_artifact_sha256"): raise SystemExit("Round738 repair training is not authorized")
    if not torch.cuda.is_available(): raise SystemExit("Round738 frozen training requires CUDA")
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    span = np.ptp(data["target_utility"], axis=1); raw = 1 / np.clip(span, .02, 2.0); sampling = np.zeros_like(raw, dtype=np.float64)
    for step in range(8): selected = data["step_index"] == step; sampling[selected] = raw[selected] / raw[selected].sum() / 8
    weights = torch.from_numpy(sampling.astype(np.float32)); build = root / "build-round738-near-tie-repair"; build.mkdir(exist_ok=True); runs = []; pair_mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
    for member, (run, seed) in enumerate(zip(parent["runs"], (73801, 73802, 73803))):
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed); payload = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = FactorizedRecurrentBeliefValue(); model.load_state_dict(payload["model_state_dict"], strict=True)
        for name, parameter in model.named_parameters(): parameter.requires_grad_(not name.startswith(("dynamics_history", "dynamics_trunk", "mode_logits", "mode_residuals", "mode_log_scales")))
        model.cuda(); optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=2e-4, weight_decay=1e-5); norm = payload["normalization"]; history = ((data["history"] - norm["history_mean"].numpy()) / norm["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - norm["query_mean"].numpy()) / norm["query_scale"].numpy()).astype(np.float32); utility = ((data["target_utility"] - float(norm["utility_mean"])) / float(norm["utility_scale"])).astype(np.float32); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 6001):
            idx = torch.multinomial(weights, 64, replacement=True, generator=generator).numpy(); truth = torch.from_numpy(utility[idx]).cuda(); success = torch.from_numpy(data["target_success"][idx]).cuda(); out = model(torch.from_numpy(history[idx]).cuda(), torch.from_numpy(data["history_length"][idx]).cuda(), torch.from_numpy(query[idx]).cuda()); predicted = out["expected_utility"]; regression = F.smooth_l1_loss(predicted, truth); difference = truth[:, :, None] - truth[:, None, :]; pd = predicted[:, :, None] - predicted[:, None, :]; focal = 1 + 4 * torch.exp(-torch.abs(difference * float(norm["utility_scale"])) / .02); ranking = (focal * F.softplus(-torch.sign(difference) * pd))[pair_mask.expand_as(pd)].mean(); classification = F.cross_entropy(predicted, truth.argmax(1)); success_loss = F.binary_cross_entropy_with_logits(out["success_logit"], success); loss = regression + 2 * ranking + classification + .5 * success_loss; optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)); optimizer.step()
            if step == 6000: terminal = {"step": step, "total_loss": float(loss.detach()), "utility_regression": float(regression.detach()), "near_tie_focal_pairwise_ordering": float(ranking.detach()), "oracle_action_cross_entropy": float(classification.detach()), "success_calibration": float(success_loss.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-{member}-terminal.pt"; child = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()}, "normalization": norm, "member": member, "seed": seed, "optimizer_steps": 6000, "parent_checkpoint_sha256": run["checkpoint_sha256"], "fit_manifest_id": fit_manifest["manifest_id"]}; torch.save(child, checkpoint); runs.append({"member": member, "seed": seed, "optimizer_steps": 6000, "parent_checkpoint_path": run["checkpoint_path"], "parent_checkpoint_sha256": run["checkpoint_sha256"], "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal})
    result = {"schema": "worldmodel.round738.near-tie-decision-repair-training-result.v1", "round": 738, "status": "terminal_training_complete_pending_independent_verification", "parent_training_result_id": parent["result_id"], "parent_training_verification_evidence_id": parent_verification["evidence_id"], "fit_manifest_id": fit_manifest["manifest_id"], "fit_artifact_sha256": sha256(path), "preregistration_sha256": sha256(root / "specs/round738_near_tie_ranking_repair_preregistration.json"), "member_count": 3, "total_optimizer_steps": 18000, "dynamics_parameters_frozen": True, "sampling": "equal_step_inverse_clipped_span", "runs": runs, "accessed_role_files": ["round736 fit.npz"], "round736_selection_or_calibration_opened": False, "round738_selection_or_calibration_opened": False, "outer_collected": False, "retry_count": 0, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"total_optimizer_steps": 18000, "result_id": result["result_id"], "runs": runs}, indent=2))


if __name__ == "__main__": main()
