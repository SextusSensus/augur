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
from src.round675_rollout_training import Round675RolloutConfig, TaskBalancedWindowSampler, rollout_loss
from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
TENSOR_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round675-development-train-normalization" / "normalization.npz"
AUTH_DIR = ROOT / "build-round675-training" / "authorizations"
RUNS_DIR = ROOT / "build-round675-training" / "runs"


class TrainingError(RuntimeError):
    pass


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def parameter_hash(model) -> str:
    h = hashlib.sha256()
    for name, parameter in model.state_dict().items():
        value = parameter.detach().cpu().contiguous().numpy()
        h.update(name.encode() + b"\x00" + value.dtype.str.encode() + b"\x00")
        h.update(np.asarray(value.shape, dtype=np.int64).tobytes())
        h.update(value.tobytes())
    return h.hexdigest()


def learning_rate(step: int, total: int, policy: dict) -> float:
    peak = float(policy["learning_rate"])
    terminal = float(policy["terminal_learning_rate"])
    warmup = int(policy["warmup_steps"])
    if step <= warmup:
        return peak * step / warmup
    progress = (step - warmup) / max(1, total - warmup)
    return terminal + 0.5 * (peak - terminal) * (1.0 + math.cos(math.pi * progress))


def specialist_batch(sampler, arrays, task: int, step: int, seed: int, mode: str, horizon: int):
    candidates = sampler.valid_starts[(task, horizon)]
    rng = np.random.default_rng(np.random.SeedSequence([seed, step, task, horizon]))
    starts = rng.choice(candidates, size=48, replace=len(candidates) < 48).astype(np.int32)
    indices = starts[:, None] + np.arange(horizon, dtype=np.int32)[None, :]
    names = ["state", "next_state", "edge_features", "action", "task_index", "terminated", "truncated"]
    return starts, {name: arrays[name][indices] for name in names}


def main(run_id: str) -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    run = next((row for row in campaign["runs"] if row["id"] == run_id), None)
    if run is None:
        raise TrainingError("unknown run")
    authorization_path = AUTH_DIR / f"{run_id}.json"
    if not authorization_path.exists():
        raise TrainingError("run is not authorized")
    authorization = json.loads(authorization_path.read_text(encoding="utf-8"))
    if authorization.get("run") != run or authorization.get("consumed") is not False:
        raise TrainingError("authorization differs or was already consumed")
    if authorization.get("campaign_sha256") != file_hash(CAMPAIGN_PATH) or authorization.get("runner_sha256") != file_hash(Path(__file__)):
        raise TrainingError("authorized source custody differs")
    run_dir = RUNS_DIR / run_id
    if run_dir.exists():
        raise TrainingError("run output already exists; retry forbidden")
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
    device = torch.device("cuda")
    if not torch.cuda.is_available():
        raise TrainingError("CUDA unavailable; silent CPU fallback forbidden")
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        arrays = {name: source[name] for name in source.files}
    with np.load(NORM_PATH, allow_pickle=False) as source:
        normalization = {name: torch.from_numpy(source[name]).to(device) for name in source.files if name in {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}}
    sampler = TaskBalancedWindowSampler(arrays, Round675RolloutConfig())
    model = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"])).to(device)
    initial_parameter_hash = parameter_hash(model)
    opt = campaign["optimizer"]
    optimizer = torch.optim.AdamW(model.parameters(), lr=opt["learning_rate"], betas=tuple(opt["betas"]), eps=opt["epsilon"], weight_decay=opt["weight_decay"])
    edge_index = torch.from_numpy(arrays["edge_index"]).to(device)
    node_mask = torch.from_numpy(arrays["node_feature_mask"]).to(device)
    objective_config = Round675ObjectiveConfig()
    if run["mode"] == "gaussian_nll_only":
        objective_config = replace(objective_config, quaternion_geodesic_weight=0.0, kinematic_consistency_weight=0.0, static_anchor_weight=0.0, continuation_weight=0.0, weak_interaction_weight=0.0)
    task_lookup = {"PickCube-v1": 0, "PushCube-v1": 1, "PegInsertionSide-v1": 2}
    metrics_path = run_dir / "metrics.jsonl"
    checkpoint_records = []
    loss_sum = 0.0
    first_loss = None
    total_steps = int(run["steps"])
    for step_zero in range(total_steps):
        step = step_zero + 1
        mode, horizon = sampler.schedule(step_zero)
        if run["mode"] == "teacher_forced_horizon_1_only":
            mode, horizon = "teacher_forced", 1
        if run["task_scope"] == "all":
            starts = sampler.sample_indices(step_zero, seed, horizon)
            indices = starts[:, None] + np.arange(horizon, dtype=np.int32)[None, :]
            names = ["state", "next_state", "edge_features", "action", "task_index", "terminated", "truncated"]
            batch_np = {name: arrays[name][indices] for name in names}
        else:
            starts, batch_np = specialist_batch(sampler, arrays, task_lookup[run["task_scope"]], step_zero, seed, mode, horizon)
        if run["mode"] == "deterministic_within_task_action_permutation":
            action = batch_np["action"].copy()
            block = 16 if run["task_scope"] == "all" else 48
            for start in range(0, 48, block):
                action[start : start + block] = np.roll(action[start : start + block], 1, axis=0)
            batch_np["action"] = action
        batch = {name: torch.from_numpy(value).to(device) for name, value in batch_np.items()}
        optimizer.zero_grad(set_to_none=True)
        result = rollout_loss(model, batch, mode, edge_index, node_mask, normalization, state_only=run["mode"] == "zero_normalized_action", objective_config=objective_config)
        loss = result["total"]
        if not torch.isfinite(loss):
            raise TrainingError(f"non-finite loss at step {step}")
        loss.backward()
        gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), float(opt["gradient_norm_clip"]), error_if_nonfinite=True)
        lr = learning_rate(step, total_steps, opt)
        for group in optimizer.param_groups:
            group["lr"] = lr
        optimizer.step()
        loss_value = float(loss.detach())
        if first_loss is None:
            first_loss = loss_value
        loss_sum += loss_value
        metric = {
            "step": step, "mode": mode, "horizon": horizon, "loss": loss_value,
            "gradient_norm_preclip": float(gradient_norm), "learning_rate": lr,
            "components": {name: float(value.detach()) for name, value in result["components"].items()},
        }
        with metrics_path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(metric, sort_keys=True, separators=(",", ":")) + "\n")
        if step % int(campaign["checkpoint_every_steps"]) == 0 or step == total_steps:
            checkpoint_path = run_dir / f"checkpoint-step-{step:06d}.pt"
            torch.save({"round": 675, "run_id": run_id, "step": step, "model_state_dict": model.state_dict(), "optimizer_state_dict": optimizer.state_dict(), "parameter_hash": parameter_hash(model)}, checkpoint_path)
            checkpoint_records.append({"step": step, "path": checkpoint_path.name, "sha256": file_hash(checkpoint_path)})
        if step % 100 == 0 or step == total_steps:
            print(json.dumps({"run": run_id, "step": step, "steps": total_steps, "loss": loss_value, "mode": mode, "horizon": horizon}), flush=True)
    result = {
        "schema_version": 1,
        "round": 675,
        "run": run,
        "authorization_consumption_id": consumed["consumption_id"],
        "steps_completed": total_steps,
        "initial_parameter_hash": initial_parameter_hash,
        "terminal_parameter_hash": parameter_hash(model),
        "first_loss": first_loss,
        "mean_loss": loss_sum / total_steps,
        "terminal_loss": loss_value,
        "metrics_sha256": file_hash(metrics_path),
        "metric_rows": total_steps,
        "checkpoints": checkpoint_records,
        "terminal_checkpoint": checkpoint_records[-1],
        "protected_open_count": 0,
        "round673_state_imported": False,
        "hardware_or_deployment_authority": False,
    }
    result["result_id"] = canonical(result)
    (run_dir / "terminal-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run": run_id, "result_id": result["result_id"], "terminal_parameter_hash": result["terminal_parameter_hash"], "mean_loss": result["mean_loss"]}, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    main(parser.parse_args().run_id)
