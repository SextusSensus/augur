from __future__ import annotations

import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from train_round719_contact_residual_ranker import parameter_hash


def decision_metrics(predicted: np.ndarray, data: dict[str, np.ndarray], indices: np.ndarray) -> dict[str, float | int]:
    predicted_utility = []
    for local, source_index in enumerate(indices):
        predicted_utility.append(prospective_task_utility(predicted[local:local + 1].reshape(1, 8, 4, 31), request_at(data, int(source_index)))[0])
    scores = np.asarray(predicted_utility); truth = data["candidate_utilities"][indices]
    selected = np.argmax(scores, axis=1); regret = truth.max(1) - truth[np.arange(len(truth)), selected]
    return {"state_count": len(indices), "epsilon_optimal_rate": float(np.mean(regret <= .005)),
        "mean_selected_oracle_regret": float(np.mean(regret)), "maximum_selected_oracle_regret": float(np.max(regret)),
        "mean_selected_true_advantage": float(np.mean(truth[np.arange(len(truth)), selected] - truth[:, 0]))}


def main() -> None:
    root = Path(__file__).resolve().parent; source_dir = root / "data/round727-recurrent-dynamics-tensors"
    manifest = json.loads((source_dir / "manifest.json").read_text()); verification = json.loads((source_dir / "verification.json").read_text())
    tensor_path = source_dir / "tensors.npz"
    if verification.get("status") != "passed" or not verification.get("training_authorized") or manifest.get("tensor_sha256") != sha256(tensor_path):
        raise SystemExit("Round727 tensors are not verified")
    with np.load(tensor_path, allow_pickle=False) as archive: tensors = {key: archive[key].copy() for key in archive.files}
    corpus_path = root / "data/round725-multidomain-contact-corpus/counterfactuals.npz"
    with np.load(corpus_path, allow_pickle=False) as archive: corpus = {key: archive[key].copy() for key in archive.files}
    history = tensors["history"].astype(np.float32); lengths = tensors["history_length"].astype(np.int64)
    query = tensors["query"].astype(np.float32); base = tensors["base_successor"].astype(np.float32)
    target = tensors["target_successor"].astype(np.float32); mask = tensors["target_mask"].astype(np.float32); domain = tensors["domain_id"]
    build = root / "build-round727-recurrent-dynamics-training"; build.mkdir(exist_ok=True); runs = []
    for heldout in range(3):
        seed = 72701 + heldout; train = domain != heldout; valid = domain == heldout; train_indices = np.flatnonzero(train); valid_indices = np.flatnonzero(valid)
        history_rows = history[train][np.arange(train.sum())[:, None], np.minimum(np.arange(8)[None], lengths[train, None] - 1)]
        history_mean = history_rows.reshape(-1, 204).mean(0, dtype=np.float64); history_scale = history_rows.reshape(-1, 204).std(0, dtype=np.float64); history_scale[history_scale < 1e-8] = 1
        query_mean = query[train].reshape(-1, 20).mean(0, dtype=np.float64); query_scale = query[train].reshape(-1, 20).std(0, dtype=np.float64); query_scale[query_scale < 1e-8] = 1
        residual = target - base; valid_values = np.where(mask[train].astype(bool), residual[train], np.nan)
        residual_scale = np.nanstd(valid_values, axis=(0, 1)).astype(np.float64); residual_scale[~np.isfinite(residual_scale) | (residual_scale < 1e-8)] = 1
        normalized_history = ((history - history_mean) / history_scale).astype(np.float32)
        normalized_query = ((query - query_mean) / query_scale).astype(np.float32)
        normalized_residual = (residual / residual_scale).astype(np.float32)
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); model = RecurrentStructuredResidualDynamics().cuda()
        optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator().manual_seed(seed); started = time.perf_counter(); terminal = {}
        for step in range(1, 6001):
            local = torch.randint(0, len(train_indices), (48,), generator=generator); idx = train_indices[local.numpy()]
            h = torch.from_numpy(normalized_history[idx]).cuda(); l = torch.from_numpy(lengths[idx]).cuda(); q = torch.from_numpy(normalized_query[idx]).cuda()
            y = torch.from_numpy(normalized_residual[idx]).cuda(); w = torch.from_numpy(mask[idx]).cuda(); prediction = model(h, l, q)
            loss = F.smooth_l1_loss(prediction * w, y * w, reduction="sum") / w.sum()
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)); optimizer.step()
            if step == 6000: terminal = {"step": step, "masked_smooth_l1": float(loss.detach()), "gradient_norm_before_clip": gradient}
        checkpoint = build / f"member-heldout-{heldout}-terminal.pt"; payload = {
            "model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()},
            "history_mean": torch.from_numpy(history_mean), "history_scale": torch.from_numpy(history_scale),
            "query_mean": torch.from_numpy(query_mean), "query_scale": torch.from_numpy(query_scale),
            "residual_scale": torch.from_numpy(residual_scale), "heldout_seed_block": heldout, "seed": seed,
            "source_manifest_id": manifest["manifest_id"], "optimizer_steps": 6000}
        torch.save(payload, checkpoint); model.eval()
        with torch.inference_mode():
            prediction = model(torch.from_numpy(normalized_history[valid]).cuda(), torch.from_numpy(lengths[valid]).cuda(), torch.from_numpy(normalized_query[valid]).cuda()).cpu().numpy()
        corrected = base[valid] + prediction * residual_scale; active = mask[valid].astype(bool)
        learned_rmse = float(np.sqrt(np.mean(((corrected - target[valid])[active] / np.broadcast_to(residual_scale, corrected.shape)[active]) ** 2)))
        baseline_rmse = float(np.sqrt(np.mean(((base[valid] - target[valid])[active] / np.broadcast_to(residual_scale, base[valid].shape)[active]) ** 2)))
        metrics = decision_metrics(corrected, corpus, valid_indices)
        runs.append({"heldout_seed_block": heldout, "seed": seed, "training_state_count": int(train.sum()), "validation_state_count": int(valid.sum()),
            "optimizer_steps": 6000, "checkpoint_path": checkpoint.relative_to(root).as_posix(), "checkpoint_sha256": sha256(checkpoint),
            "parameter_hash": parameter_hash(model), "wall_time_seconds": time.perf_counter() - started, "terminal_metrics": terminal,
            "validation": {"analytic_normalized_rmse": baseline_rmse, "learned_normalized_rmse": learned_rmse,
                "successor_error_improved": learned_rmse < baseline_rmse, **metrics}})
    release = all(run["validation"]["successor_error_improved"] and run["validation"]["epsilon_optimal_rate"] >= .95 and run["validation"]["mean_selected_oracle_regret"] <= .005 for run in runs)
    result = {"schema": "worldmodel.round727.recurrent-structured-dynamics-training-result.v1", "round": 727,
        "status": "terminal_training_complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"],
        "source_verification_evidence_id": verification["evidence_id"], "preregistration_sha256": sha256(root / "specs/round727_recurrent_structured_dynamics_preregistration.json"),
        "member_count": 3, "total_optimizer_steps": 18000, "fixed_terminal_checkpoints": True, "runs": runs,
        "all_release_gates_passed": release, "fresh_closed_loop_permission": "pending_independent_verification" if release else "denied",
        "round684_access_count": 0, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); (build / "training-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"release": release, "validations": [run["validation"] for run in runs], "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__": main()
