from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch

from src.round675_rollout_training import Round675RolloutConfig, TaskBalancedWindowSampler
from src.round676_action_causal_training import Round676RankingConfig, combined_rollout_and_ranking_loss
from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model
from train_round676_action_causal_campaign import base_batch, parameter_hash, ranking_batch_np, specialist_starts


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
RANK_POLICY_PATH = ROOT / "specs" / "round676_ranking_objective.json"
RANK_PREFLIGHT_PATH = ROOT / "build-round676-training" / "ranking-objective-preflight.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
TENSOR_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization.npz"
CANDIDATE_PATH = ROOT / "data" / "round676-development-train-action-candidates" / "action-candidates.npz"
OUT_PATH = ROOT / "build-round676-training" / "campaign-preflight.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 campaign preflight is one-shot")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    rank_policy = json.loads(RANK_POLICY_PATH.read_text(encoding="utf-8"))
    rank_preflight = json.loads(RANK_PREFLIGHT_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    checks = {
        "runner_bound": sha(ROOT / campaign["runner"]) == campaign["runner_sha256"],
        "ranking_implementation_bound": sha(ROOT / campaign["ranking_implementation"]) == campaign["ranking_implementation_sha256"] == rank_policy["implementation_sha256"],
        "rollout_implementation_bound": sha(ROOT / campaign["rollout_implementation"]) == campaign["rollout_implementation_sha256"],
        "ranking_preflight_bound": rank_preflight["passed"] is True and rank_preflight["evidence_id"] == campaign["ranking_objective_preflight_evidence_id"] and rank_preflight["optimizer_steps"] == 0,
        "eleven_unique_run_seeds": len(campaign["runs"]) == len({run["seed"] for run in campaign["runs"]}) == campaign["total_runs"] == 11,
        "run_inventory_exact": [sum(run["kind"] == kind for run in campaign["runs"]) for kind in ["primary", "ablation", "specialist"]] == [3, 5, 3],
        "ranking_inventory_exact": sum(run["ranking_enabled"] for run in campaign["runs"]) == campaign["ranked_runs"] == 8 and sum(not run["ranking_enabled"] for run in campaign["runs"]) == campaign["unranked_control_runs"] == 3,
        "step_and_checkpoint_budgets_exact": sum(run["steps"] for run in campaign["runs"]) == campaign["total_optimizer_steps"] == 42000 and sum((run["steps"] + 999) // 1000 for run in campaign["runs"]) == campaign["expected_checkpoint_count"] == 42,
        "terminal_selection_fixed": campaign["checkpoint_selection"].startswith("terminal checkpoint fixed"),
        "zero_retry": campaign["retry_policy"].startswith("zero retry"),
        "training_closed": campaign["training_authorized"] is False,
        "fresh_initialization_and_old_state_forbidden": campaign["fresh_initialization_each_run"] is True and campaign["round675_weight_or_optimizer_import_forbidden"] is True,
    }
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required")
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    device = torch.device("cuda")
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        arrays = {name: source[name] for name in source.files}
    with np.load(NORM_PATH, allow_pickle=False) as source:
        normalization = {name: torch.from_numpy(source[name]).to(device) for name in source.files if name in {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}}
    with np.load(CANDIDATE_PATH, allow_pickle=False) as source:
        candidate_indices = source["candidate_transition_index"]
    sampler = TaskBalancedWindowSampler(arrays, Round675RolloutConfig())
    checks["schedule_exact"] = [sampler.schedule(step) for step in range(10)] == [(row[0], row[1]) for row in campaign["sampler"]["ten_step_schedule"]]
    protected = {
        (task_index, int(row["episode_id"]))
        for task_index, task in enumerate(["PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"])
        for role in campaign["protected_roles_forbidden"]
        for row in roles["assignments"][task][role]
    }
    sampled_pairs, deterministic, balanced, no_crossing = set(), True, True, True
    for step in range(10):
        mode, horizon = sampler.schedule(step)
        starts = sampler.sample_indices(step, 676101, horizon)
        replay = sampler.sample_indices(step, 676101, horizon)
        batch_np = base_batch(arrays, starts, horizon)
        deterministic = deterministic and np.array_equal(starts, replay)
        balanced = balanced and np.array_equal(np.bincount(batch_np["task_index"][:, 0], minlength=3), [16, 16, 16])
        no_crossing = no_crossing and all(len(set(arrays["episode_id"][start : start + horizon])) == 1 for start in starts)
        sampled_pairs.update(zip(map(int, batch_np["task_index"].ravel()), map(int, arrays["episode_id"][starts[:, None] + np.arange(horizon)[None, :]].ravel())))
    checks["sampler_deterministic"] = deterministic
    checks["task_balance_exact"] = balanced
    checks["windows_do_not_cross_episodes"] = no_crossing
    checks["protected_pairs_absent"] = sampled_pairs.isdisjoint(protected)
    initial_hashes = []
    for run in campaign["runs"]:
        torch.manual_seed(int(run["seed"]))
        torch.cuda.manual_seed_all(int(run["seed"]))
        disposable = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"])).to(device)
        initial_hashes.append(parameter_hash(disposable))
        del disposable
    checks["fresh_initializations_unique"] = len(initial_hashes) == len(set(initial_hashes)) == 11
    torch.manual_seed(676101)
    torch.cuda.manual_seed_all(676101)
    model = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"])).to(device)
    before = parameter_hash(model)
    rank_cfg = Round676RankingConfig(**rank_policy["configuration"])
    mode, horizon = sampler.schedule(9)
    starts = sampler.sample_indices(9, 676101, horizon)
    batch_np = base_batch(arrays, starts, horizon)
    rank_np, rank_indices = ranking_batch_np(arrays, candidate_indices, starts, "all", 9, 676101, rank_cfg)
    replay_rank_np, replay_rank_indices = ranking_batch_np(arrays, candidate_indices, starts, "all", 9, 676101, rank_cfg)
    checks["ranking_batch_deterministic"] = np.array_equal(rank_indices, replay_rank_indices) and all(np.array_equal(rank_np[name], replay_rank_np[name]) for name in rank_np)
    checks["ranking_batch_exact"] = rank_np["candidate_actions"].shape == (12, 8, 8) and rank_np["true_labels"].shape == (12,)
    batch = {name: torch.from_numpy(value).to(device) for name, value in batch_np.items()}
    rank_batch = {name: torch.from_numpy(value).to(device) for name, value in rank_np.items()}
    edge_index = torch.from_numpy(arrays["edge_index"]).to(device)
    node_mask = torch.from_numpy(arrays["node_feature_mask"]).to(device)
    result = combined_rollout_and_ranking_loss(model, batch, mode, edge_index, node_mask, normalization, rank_batch, True, ranking_config=rank_cfg)
    result["total"].backward()
    gradients = [parameter.grad for parameter in model.parameters() if parameter.grad is not None]
    checks["closed_loop_horizon8_finite"] = mode == "closed_loop" and horizon == 8 and bool(torch.isfinite(result["total"])) and all(bool(torch.isfinite(value)) for value in result["components"].values())
    checks["closed_loop_gradients_finite"] = bool(gradients and all(torch.isfinite(gradient).all() for gradient in gradients))
    checks["parameters_unchanged"] = before == parameter_hash(model)
    checks["no_optimizer_or_step"] = True
    checks["calibration_and_protected_closed"] = rank_preflight["calibration_open_count"] == rank_preflight["protected_open_count"] == 0
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "training_campaign_zero_step_cuda_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "valid_window_counts": {f"task_{task}_h{horizon}": int(len(rows)) for (task, horizon), rows in sampler.valid_starts.items()},
        "unique_disposable_initializations": len(set(initial_hashes)),
        "peak_cuda_allocated_bytes": int(torch.cuda.max_memory_allocated()),
        "optimizer_created": False,
        "optimizer_steps": 0,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Disposable sampler/model forward/backward mechanics only; no optimizer, persistent model, training, calibration, protected evaluation, capability, product progress, hardware, or deployment authority.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ["passed", "checks_passed", "checks_total", "unique_disposable_initializations", "peak_cuda_allocated_bytes", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
