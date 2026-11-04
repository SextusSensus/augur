from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import canonical_id, sha256, task_utility_normalization, tensor_tree_hash, train_member


def main() -> None:
    root = Path(__file__).resolve().parent
    feature_dir = root / "data/round680-decision-head-training"
    manifest = json.loads((feature_dir / "manifest.json").read_text(encoding="utf-8"))
    verification = json.loads((feature_dir / "verification.json").read_text(encoding="utf-8"))
    tensor_path = feature_dir / "decision-head-features.npz"
    if verification.get("status") != "passed" or manifest.get("tensor_sha256") != sha256(tensor_path):
        raise SystemExit("verified feature prerequisite differs")
    with np.load(tensor_path, allow_pickle=False) as source:
        features = source["normalized_features"].copy()
        utilities = source["utility_target"].copy()
        tasks = source["task_index"].copy()
        roles = source["role"].copy()
        successes = source["success_target"].copy()
    train_mask = roles == "train"
    if int(successes[train_mask].sum()) != 0:
        raise SystemExit("success-loss mask policy differs")
    utility_mean, utility_scale = task_utility_normalization(utilities, tasks, train_mask)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_features = torch.from_numpy(features[train_mask]).to(device)
    train_utilities = torch.from_numpy(utilities[train_mask]).to(device)
    train_tasks = torch.from_numpy(tasks[train_mask]).long().to(device)
    means = torch.from_numpy(utility_mean).to(device)
    scales = torch.from_numpy(utility_scale).to(device)
    output = root / "build-round680-decision-head-training"
    output.mkdir(parents=True, exist_ok=True)
    runs = []
    for seed in (68001, 68002, 68003):
        model, trace, resource = train_member(train_features, train_utilities, train_tasks, means, scales, seed, 3000, device)
        checkpoint = {
            "schema": "worldmodel.round680.shared-decision-value-head-checkpoint.v1",
            "round": 680,
            "seed": seed,
            "optimizer_steps": 3000,
            "feature_manifest_id": manifest["manifest_id"],
            "feature_tensor_sha256": manifest["tensor_sha256"],
            "utility_mean": torch.from_numpy(utility_mean),
            "utility_scale": torch.from_numpy(utility_scale),
            "model_state_dict": model.state_dict(),
            "development_test_access_during_training": False,
            "success_loss_enabled": False,
        }
        checkpoint_path = output / f"member-{seed}-terminal.pt"
        torch.save(checkpoint, checkpoint_path)
        trace_path = output / f"member-{seed}-trace.json"
        trace_path.write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
        runs.append({**resource, "checkpoint_path": str(checkpoint_path.relative_to(root)).replace("\\", "/"), "checkpoint_sha256": sha256(checkpoint_path), "parameter_hash": tensor_tree_hash(model.state_dict()), "trace_path": str(trace_path.relative_to(root)).replace("\\", "/"), "trace_sha256": sha256(trace_path), "terminal_metrics": trace[-1]})
    result = {
        "schema": "worldmodel.round680.integrated-decision-head-training-result.v1",
        "round": 680,
        "status": "fixed_terminal_training_complete_development_test_unopened",
        "feature_manifest_id": manifest["manifest_id"],
        "feature_verification_evidence_id": verification["evidence_id"],
        "utility_mean_by_task": utility_mean.astype(float).tolist(),
        "utility_scale_by_task": utility_scale.astype(float).tolist(),
        "success_positive_training_count": 0,
        "success_loss_enabled": False,
        "member_count": 3,
        "total_optimizer_steps": 9000,
        "runs": runs,
        "development_test_access_count": 0,
        "fresh_g4_access_count": 0,
        "hardware_dispatch_count": 0,
    }
    result["result_id"] = canonical_id(result)
    (output / "training-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "member_count": 3, "total_optimizer_steps": 9000, "runs": runs, "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__":
    main()
