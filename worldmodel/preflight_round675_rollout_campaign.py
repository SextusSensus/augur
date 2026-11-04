from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
import torch

from src.round675_rollout_training import Round675RolloutConfig, TaskBalancedWindowSampler, rollout_loss
from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
TENSOR_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round675-development-train-normalization" / "normalization.npz"
OUT_PATH = ROOT / "build-round675-source" / "round675-rollout-campaign-preflight.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    torch.use_deterministic_algorithms(True)
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        arrays = {name: source[name] for name in source.files}
    with np.load(NORM_PATH, allow_pickle=False) as source:
        normalization = {name: torch.from_numpy(source[name]).cuda() for name in source.files if name in {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}}
    checks = {
        "rollout_implementation_bound": hashlib.sha256((ROOT / policy["rollout_implementation"]).read_bytes()).hexdigest() == policy["rollout_implementation_sha256"],
        "cuda_available": torch.cuda.is_available(),
        "ten_unique_run_seeds": len(policy["runs"]) == len({run["seed"] for run in policy["runs"]}) == policy["total_runs"] == 10,
        "step_budget_exact": sum(run["steps"] for run in policy["runs"]) == policy["total_optimizer_steps"] == 39000,
        "three_primary_four_ablation_three_specialist": [sum(run["kind"] == kind for run in policy["runs"]) for kind in ["primary", "ablation", "specialist"]] == [3, 4, 3],
        "terminal_selection_fixed": policy["checkpoint_selection"].startswith("terminal checkpoint fixed"),
        "zero_retry": policy["retry_policy"].startswith("zero retry"),
        "training_closed": policy["training_authorized"] is False,
    }
    sampler = TaskBalancedWindowSampler(arrays, Round675RolloutConfig())
    expected_schedule = [(row[0], row[1]) for row in policy["sampler"]["ten_step_schedule"]]
    checks["schedule_exact"] = [sampler.schedule(step) for step in range(10)] == expected_schedule
    protected = {
        (task, int(row["episode_id"]))
        for task, env_id in enumerate(["PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"])
        for role in policy["protected_roles_forbidden"]
        for row in roles["assignments"][env_id][role]
    }
    sampled_pairs = set()
    deterministic = True
    task_balanced = True
    no_crossing = True
    for step in range(10):
        mode, horizon, starts, batch_np = sampler.batch(step, 675101)
        _, _, replay_starts, _ = sampler.batch(step, 675101)
        deterministic = deterministic and np.array_equal(starts, replay_starts)
        task_counts = np.bincount(batch_np["task_index"][:, 0], minlength=3)
        task_balanced = task_balanced and np.array_equal(task_counts, [16, 16, 16])
        sampled_pairs.update(zip(map(int, batch_np["task_index"].ravel()), map(int, arrays["episode_id"][starts[:, None] + np.arange(horizon)[None, :]].ravel())))
        no_crossing = no_crossing and all(len(set(arrays["episode_id"][start : start + horizon])) == 1 for start in starts)
    checks["sampler_deterministic"] = deterministic
    checks["task_balance_exact"] = task_balanced
    checks["windows_do_not_cross_episodes"] = no_crossing
    checks["protected_pairs_absent"] = sampled_pairs.isdisjoint(protected)
    torch.manual_seed(675101)
    model = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"])).cuda()
    mode, horizon, starts, batch_np = sampler.batch(9, 675101)
    batch = {name: torch.from_numpy(value).cuda() for name, value in batch_np.items()}
    edge_index = torch.from_numpy(arrays["edge_index"]).cuda()
    node_mask = torch.from_numpy(arrays["node_feature_mask"]).cuda()
    result = rollout_loss(model, batch, mode, edge_index, node_mask, normalization)
    result["total"].backward()
    gradients = [parameter.grad for parameter in model.parameters() if parameter.grad is not None]
    checks["closed_loop_horizon_8_finite"] = mode == "closed_loop" and horizon == 8 and torch.isfinite(result["total"]).item() and all(torch.isfinite(value).item() for value in result["components"].values())
    checks["closed_loop_gradients_finite"] = bool(gradients and all(torch.isfinite(g).all() for g in gradients))
    checks["no_optimizer_or_step"] = True
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "rollout_and_campaign_zero_step_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "valid_window_counts": {f"task_{task}_h{horizon}": int(len(rows)) for (task, horizon), rows in sampler.valid_starts.items()},
        "peak_cuda_allocated_bytes": int(torch.cuda.max_memory_allocated()),
        "optimizer_created": False,
        "optimizer_steps": 0,
        "protected_open_count": 0,
        "claim_boundary": "Sampler and closed-loop gradients only; campaign remains unauthorized and no persistent model or capability claim exists."
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ["passed", "checks_passed", "checks_total", "peak_cuda_allocated_bytes", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
