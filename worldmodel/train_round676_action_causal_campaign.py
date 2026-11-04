from __future__ import annotations

import hashlib
import json
import math
import os
import random
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

import torch

from src.round675_physics_objective import Round675ObjectiveConfig
from src.round675_rollout_training import Round675RolloutConfig, TaskBalancedWindowSampler
from src.round676_action_causal_training import (
    Round676RankingConfig,
    candidate_action_batch,
    combined_rollout_and_ranking_loss,
    deterministic_ranking_rows,
)
from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
RANKING_POLICY_PATH = ROOT / "specs" / "round676_ranking_objective.json"
TENSOR_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization.npz"
CANDIDATE_PATH = ROOT / "data" / "round676-development-train-action-candidates" / "action-candidates.npz"
AUTH_DIR = ROOT / "build-round676-training" / "authorizations"
RUNS_DIR = ROOT / "build-round676-training" / "runs"


class TrainingError(RuntimeError):
    pass


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parameter_hash(model) -> str:
    digest = hashlib.sha256()
    for name, parameter in model.state_dict().items():
        value = parameter.detach().cpu().contiguous().numpy()
        digest.update(name.encode() + b"\x00" + value.dtype.str.encode() + b"\x00")
        digest.update(np.asarray(value.shape, dtype=np.int64).tobytes())
        digest.update(value.tobytes())
    return digest.hexdigest()


def learning_rate(step: int, total: int, policy: dict) -> float:
    peak = float(policy["learning_rate"])
    terminal = float(policy["terminal_learning_rate"])
    warmup = int(policy["warmup_steps"])
    if step <= warmup:
        return peak * step / warmup
    progress = (step - warmup) / max(1, total - warmup)
    return terminal + 0.5 * (peak - terminal) * (1.0 + math.cos(math.pi * progress))


def base_batch(arrays: dict[str, np.ndarray], starts: np.ndarray, horizon: int) -> dict[str, np.ndarray]:
    indices = starts[:, None] + np.arange(horizon, dtype=np.int32)[None, :]
    names = ["state", "next_state", "edge_features", "action", "task_index", "terminated", "truncated"]
    return {name: arrays[name][indices] for name in names}


def specialist_starts(sampler, task: int, step: int, seed: int, horizon: int) -> np.ndarray:
    available = sampler.valid_starts[(task, horizon)]
    rng = np.random.default_rng(np.random.SeedSequence([seed, step, task, horizon]))
    return rng.choice(available, size=48, replace=len(available) < 48).astype(np.int32)


def ranking_batch_np(arrays, candidate_indices, starts, task_scope, step, seed, config):
    selected = deterministic_ranking_rows(len(starts), task_scope, step, seed, config)
    actions, labels, permuted_indices = candidate_action_batch(arrays["action"], candidate_indices, starts, selected, step, seed)
    selected_starts = starts[selected]
    return {
        "state": arrays["state"][selected_starts],
        "next_state": arrays["next_state"][selected_starts],
        "edge_features": arrays["edge_features"][selected_starts],
        "candidate_actions": actions,
        "true_labels": labels,
        "task_index": arrays["task_index"][selected_starts],
    }, permuted_indices


def main(run_id: str) -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    ranking_policy = json.loads(RANKING_POLICY_PATH.read_text(encoding="utf-8"))
    run = next((row for row in campaign["runs"] if row["id"] == run_id), None)
    if run is None:
        raise TrainingError("unknown run")
    authorization_path = AUTH_DIR / f"{run_id}.json"
    if not authorization_path.exists():
        raise TrainingError("run is not authorized")
    authorization = json.loads(authorization_path.read_text(encoding="utf-8"))
    if authorization.get("run") != run or authorization.get("consumed") is not False:
        raise TrainingError("authorization differs or was consumed")
    if authorization.get("campaign_sha256") != file_hash(CAMPAIGN_PATH) or authorization.get("runner_sha256") != file_hash(Path(__file__)):
        raise TrainingError("authorized source differs")
    run_dir = RUNS_DIR / run_id
    if run_dir.exists():
        raise TrainingError("run output exists; retry forbidden")
    run_dir.mkdir(parents=True)
    consumed = dict(authorization)
    consumed["consumed"] = True
    consumed["consumption_id"] = canonical(consumed)
    (run_dir / "authorization-consumed.json").write_text(json.dumps(consumed, indent=2) + "\n", encoding="utf-8")
    seed = int(run["seed"])
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    if not torch.cuda.is_available():
        raise TrainingError("CUDA unavailable; silent CPU fallback forbidden")
    device = torch.device("cuda")
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        arrays = {name: source[name] for name in source.files}
    with np.load(NORM_PATH, allow_pickle=False) as source:
        normalization = {name: torch.from_numpy(source[name]).to(device) for name in source.files if name in {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}}
    with np.load(CANDIDATE_PATH, allow_pickle=False) as source:
        candidate_indices = source["candidate_transition_index"]
    sampler = TaskBalancedWindowSampler(arrays, Round675RolloutConfig())
    ranking_config = Round676RankingConfig(**ranking_policy["configuration"])
    model = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"])).to(device)
    initial_parameter_hash = parameter_hash(model)
    optimizer_policy = campaign["optimizer"]
    optimizer = torch.optim.AdamW(model.parameters(), lr=optimizer_policy["learning_rate"], betas=tuple(optimizer_policy["betas"]), eps=optimizer_policy["epsilon"], weight_decay=optimizer_policy["weight_decay"])
    edge_index = torch.from_numpy(arrays["edge_index"]).to(device)
    node_mask = torch.from_numpy(arrays["node_feature_mask"]).to(device)
    objective_config = Round675ObjectiveConfig()
    if run["mode"] == "ranked_no_physics":
        objective_config = replace(objective_config, quaternion_geodesic_weight=0.0, kinematic_consistency_weight=0.0, static_anchor_weight=0.0, continuation_weight=0.0, weak_interaction_weight=0.0)
    task_lookup = {"PickCube-v1": 0, "PushCube-v1": 1, "PegInsertionSide-v1": 2}
    metrics_path = run_dir / "metrics.jsonl"
    checkpoints = []
    loss_sum, first_loss = 0.0, None
    total_steps = int(run["steps"])
    for step_zero in range(total_steps):
        step = step_zero + 1
        mode, horizon = sampler.schedule(step_zero)
        if run["mode"] == "ranked_one_step_only":
            mode, horizon = "teacher_forced", 1
        if run["task_scope"] == "all":
            starts = sampler.sample_indices(step_zero, seed, horizon)
        else:
            starts = specialist_starts(sampler, task_lookup[run["task_scope"]], step_zero, seed, horizon)
        batch_np = base_batch(arrays, starts, horizon)
        if run["mode"] == "deterministic_within_task_action_permutation":
            action = batch_np["action"].copy()
            block = 16 if run["task_scope"] == "all" else 48
            for block_start in range(0, 48, block):
                action[block_start : block_start + block] = np.roll(action[block_start : block_start + block], 1, axis=0)
            batch_np["action"] = action
        rank_np, rank_indices = (None, None)
        if run["ranking_enabled"]:
            rank_np, rank_indices = ranking_batch_np(arrays, candidate_indices, starts, run["task_scope"], step_zero, seed, ranking_config)
        batch = {name: torch.from_numpy(value).to(device) for name, value in batch_np.items()}
        rank_batch = None if rank_np is None else {name: torch.from_numpy(value).to(device) for name, value in rank_np.items()}
        optimizer.zero_grad(set_to_none=True)
        result = combined_rollout_and_ranking_loss(
            model, batch, mode, edge_index, node_mask, normalization, rank_batch,
            run["ranking_enabled"], state_only=run["mode"] == "zero_normalized_action",
            objective_config=objective_config, ranking_config=ranking_config,
        )
        loss = result["total"]
        if not torch.isfinite(loss):
            raise TrainingError(f"nonfinite loss at step {step}")
        loss.backward()
        gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), float(optimizer_policy["gradient_norm_clip"]), error_if_nonfinite=True)
        lr = learning_rate(step, total_steps, optimizer_policy)
        for group in optimizer.param_groups:
            group["lr"] = lr
        optimizer.step()
        value = float(loss.detach())
        first_loss = value if first_loss is None else first_loss
        loss_sum += value
        metric = {
            "step": step,
            "mode": mode,
            "horizon": horizon,
            "ranking_enabled": run["ranking_enabled"],
            "loss": value,
            "base_loss": float(result["base_total"].detach()),
            "gradient_norm_preclip": float(gradient_norm),
            "learning_rate": lr,
            "components": {name: float(component.detach()) for name, component in result["components"].items()},
            "ranking_candidate_index_sha256": None if rank_indices is None else hashlib.sha256(np.ascontiguousarray(rank_indices).tobytes()).hexdigest(),
        }
        with metrics_path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(metric, sort_keys=True, separators=(",", ":")) + "\n")
        if step % int(campaign["checkpoint_every_steps"]) == 0 or step == total_steps:
            checkpoint_path = run_dir / f"checkpoint-step-{step:06d}.pt"
            torch.save({"round": 676, "run_id": run_id, "step": step, "model_state_dict": model.state_dict(), "optimizer_state_dict": optimizer.state_dict(), "parameter_hash": parameter_hash(model)}, checkpoint_path)
            checkpoints.append({"step": step, "path": checkpoint_path.name, "sha256": file_hash(checkpoint_path)})
        if step % 100 == 0 or step == total_steps:
            print(json.dumps({"run": run_id, "step": step, "steps": total_steps, "loss": value, "mode": mode, "horizon": horizon, "ranking": run["ranking_enabled"]}), flush=True)
    terminal = {
        "schema_version": 1,
        "round": 676,
        "run": run,
        "authorization_consumption_id": consumed["consumption_id"],
        "steps_completed": total_steps,
        "initial_parameter_hash": initial_parameter_hash,
        "terminal_parameter_hash": parameter_hash(model),
        "first_loss": first_loss,
        "mean_loss": loss_sum / total_steps,
        "terminal_loss": value,
        "metrics_sha256": file_hash(metrics_path),
        "metric_rows": total_steps,
        "checkpoints": checkpoints,
        "terminal_checkpoint": checkpoints[-1],
        "ranking_candidate_construction_id": campaign["candidate_construction_id"],
        "round675_state_imported": False,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "hardware_or_deployment_authority": False,
    }
    terminal["result_id"] = canonical(terminal)
    (run_dir / "terminal-result.json").write_text(json.dumps(terminal, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run": run_id, "result_id": terminal["result_id"], "terminal_parameter_hash": terminal["terminal_parameter_hash"], "mean_loss": terminal["mean_loss"]}, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    main(parser.parse_args().run_id)
