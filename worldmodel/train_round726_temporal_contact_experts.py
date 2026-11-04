from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256
from src.round726_temporal_contact_ranker import TemporalContactResidualSetRanker
from train_round719_contact_residual_ranker import parameter_hash


def evaluate(model: TemporalContactResidualSetRanker, features: np.ndarray, base: np.ndarray,
             truth: np.ndarray, mean: np.ndarray, scale: np.ndarray,
             residual_mean: float, residual_scale: float) -> dict[str, float | int]:
    normalized = ((features - mean) / scale).astype(np.float32)
    predictions = []
    model.eval()
    with torch.inference_mode():
        for row in normalized:
            predictions.append(model.forward_exact(torch.from_numpy(row)[None].cuda()).cpu().numpy())
    scores = base + np.asarray(predictions) * residual_scale + residual_mean
    selected = np.argmax(scores, axis=1)
    regret = truth.max(1) - truth[np.arange(len(truth)), selected]
    return {"state_count": len(truth), "epsilon_optimal_rate": float(np.mean(regret <= .005)),
        "mean_selected_oracle_regret": float(np.mean(regret)), "maximum_selected_oracle_regret": float(np.max(regret)),
        "mean_selected_true_advantage": float(np.mean(truth[np.arange(len(truth)), selected] - truth[:, 0]))}


def main() -> None:
    root = Path(__file__).resolve().parent
    source_dir = root / "data/round726-temporal-contact-features"
    manifest = json.loads((source_dir / "manifest.json").read_text())
    verification = json.loads((source_dir / "verification.json").read_text())
    source_path = source_dir / "features.npz"
    if verification.get("status") != "passed" or not verification.get("leave_domain_out_training_authorized") or manifest.get("tensor_sha256") != sha256(source_path):
        raise SystemExit("Round726 features are not verified")
    with np.load(source_path, allow_pickle=False) as data:
        features = data["features"].astype(np.float32); base = data["analytic_base_score"].astype(np.float32)
        utility = data["utility_target"].astype(np.float32); domain = data["domain_id"].astype(np.int64); roles = data["role"]
    if features.shape != (576, 8, 424) or set(roles.tolist()) != {"train"}:
        raise SystemExit("Round726 training inventory differs")
    build = root / "build-round726-temporal-contact-training"; build.mkdir(exist_ok=True)
    runs = []
    for heldout in range(3):
        seed = 72601 + heldout; train = domain != heldout; valid = domain == heldout
        residual = utility - base; fit = features[train].reshape(-1, 424).astype(np.float64)
        mean = fit.mean(0); scale = fit.std(0); scale[scale < 1e-8] = 1.
        residual_mean = float(residual[train].mean(dtype=np.float64)); residual_scale = float(residual[train].std(dtype=np.float64))
        utility_mean = float(utility[train].mean(dtype=np.float64)); utility_scale = float(utility[train].std(dtype=np.float64))
        x = torch.from_numpy(((features[train] - mean) / scale).astype(np.float32))
        y = torch.from_numpy(((residual[train] - residual_mean) / residual_scale).astype(np.float32))
        base_t = torch.from_numpy(((base[train] - utility_mean) / utility_scale).astype(np.float32))
        true_t = torch.from_numpy(((utility[train] - utility_mean) / utility_scale).astype(np.float32))
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
        model = TemporalContactResidualSetRanker().cuda(); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
        generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 4001):
            idx = torch.randint(0, len(x), (64,), generator=generator); xb = x[idx].cuda(); yb = y[idx].cuda()
            pred = model(xb); regression = F.smooth_l1_loss(pred, yb)
            corrected = base_t[idx].cuda() + pred * (residual_scale / utility_scale); target = true_t[idx].cuda()
            predicted_difference = corrected[:, :, None] - corrected[:, None, :]
            target_difference = target[:, :, None] - target[:, None, :]
            mask = torch.triu(torch.ones(8, 8, dtype=torch.bool, device="cuda"), diagonal=1)[None]
            ranking = F.softplus(-torch.sign(target_difference) * predicted_difference)[mask.expand_as(predicted_difference)].mean()
            loss = regression + ranking; optimizer.zero_grad(set_to_none=True); loss.backward()
            gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 4000:
                terminal = {"step": step, "loss": float(loss.detach()), "regression": float(regression.detach()),
                    "ranking": float(ranking.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-heldout-{heldout}-terminal.pt"
        payload = {"model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()},
            "feature_mean": torch.from_numpy(mean), "feature_scale": torch.from_numpy(scale),
            "residual_mean": residual_mean, "residual_scale": residual_scale, "source_manifest_id": manifest["manifest_id"],
            "seed": seed, "heldout_domain": heldout, "optimizer_steps": 4000}
        torch.save(payload, checkpoint)
        validation = evaluate(model, features[valid], base[valid], utility[valid], mean, scale, residual_mean, residual_scale)
        runs.append({"heldout_domain": heldout, "seed": seed, "training_state_count": int(train.sum()),
            "validation_state_count": int(valid.sum()), "optimizer_steps": 4000,
            "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint),
            "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started,
            "terminal_metrics": terminal, "heldout_validation": validation})
    release = all(run["heldout_validation"]["epsilon_optimal_rate"] >= .95 and run["heldout_validation"]["mean_selected_oracle_regret"] <= .005 for run in runs)
    result = {"schema": "worldmodel.round726.temporal-contact-training-result.v1", "round": 726,
        "status": "terminal_training_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"],
        "source_verification_evidence_id": verification["evidence_id"],
        "preregistration_sha256": sha256(root / "specs/round726_temporal_contact_generalization_preregistration.json"),
        "member_count": 3, "total_optimizer_steps": 12000, "feature_width": 424,
        "predicted_successor_features_used": False, "runs": runs,
        "all_leave_domain_out_release_gates_passed": release,
        "fresh_closed_loop_permission": "pending_independent_verification" if release else "denied",
        "round684_access_count": 0, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result)
    (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"release": release, "heldout_validations": [run["heldout_validation"] for run in runs], "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__":
    main()
