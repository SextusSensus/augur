"""Frozen nonvisual evaluator for Round 675 structured physical dynamics."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import h5py
import numpy as np
import torch

from .round675_physics_objective import normalize_inputs, normalized_delta_target, physical_prediction
from .round675_rollout_training import edge_features_from_state
from .structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model


TASK_ORDER = ["PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"]
NODE_MAPPING = {
    "PickCube-v1": ["articulations/panda", "actors/cube", "actors/goal_site", "actors/table-workspace"],
    "PushCube-v1": ["articulations/panda", "actors/cube", "actors/goal_region", "actors/table-workspace"],
    "PegInsertionSide-v1": ["articulations/panda_wristcam", "actors/peg", "actors/box_with_hole", "actors/table-workspace"],
}


class EvaluationError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_normalization(root: Path, custody: dict, device):
    path = root / custody["normalization_npz_path"]
    if sha256_file(path) != custody["normalization_npz_sha256"]:
        raise EvaluationError("normalization custody differs")
    with np.load(path, allow_pickle=False) as source:
        names = {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}
        return {name: torch.from_numpy(source[name]).to(device) for name in names}


def load_model(root: Path, custody: dict, run_id: str, config: dict, device):
    row = next((x for x in custody["models"] if x["run_id"] == run_id), None)
    if row is None:
        raise EvaluationError("model is not in custody")
    checkpoint_path = root / row["checkpoint_path"]
    if sha256_file(checkpoint_path) != row["checkpoint_sha256"]:
        raise EvaluationError("checkpoint custody differs")
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    if checkpoint["parameter_hash"] != row["parameter_hash"]:
        raise EvaluationError("parameter identity differs")
    model = build_model(StructuredPhysicalWorldModelConfig(**config)).to(device)
    model.load_state_dict(checkpoint["model_state_dict"], strict=True)
    model.round675_evaluation_mode = row["mode"]
    model.round675_run_id = run_id
    model.eval()
    return model


def load_role_episode(root: Path, custody: dict, env_id: str, role: str, episode_id: int):
    if env_id not in custody["sources"] or role not in custody["role_episode_ids"][env_id] or episode_id not in custody["role_episode_ids"][env_id][role]:
        raise EvaluationError("episode is outside authorized role")
    source_row = custody["sources"][env_id]
    path = root / source_row["hdf5_path"]
    if sha256_file(path) != source_row["hdf5_sha256"]:
        raise EvaluationError("HDF5 custody differs")
    with h5py.File(path, "r") as source:
        group = source[f"traj_{episode_id}"]
        action = group["actions"][...]
        count = action.shape[0]
        state = np.zeros((count + 1, 4, 31), dtype=np.float32)
        for node, h5_key in enumerate(NODE_MAPPING[env_id]):
            native = group["env_states"][h5_key][...]
            width = 31 if node == 0 else 13
            if native.dtype != np.float32 or native.shape != (count + 1, width):
                raise EvaluationError("native episode schema differs")
            state[:, node, :width] = native
        terminated = group["terminated"][...]
        truncated = group["truncated"][...]
    return {"state": state, "action": action, "terminated": terminated, "truncated": truncated}


def edge_index_tensor(device):
    pairs = [(source, target) for source in range(4) for target in range(4) if source != target]
    return torch.tensor(pairs, dtype=torch.int32, device=device).T


def infer_step(model, state, action, task_index, edge_index, normalization):
    edges = edge_features_from_state(state, edge_index)
    state_n, edges_n, action_n, mask = normalize_inputs(state, edges, action, normalization)
    if getattr(model, "round675_evaluation_mode", "full") == "zero_normalized_action":
        action_n = torch.zeros_like(action_n)
    output = model(state_n, mask, edge_index, edges_n, action_n, task_index)
    physical_next, _ = physical_prediction(state, output["delta_mean"], normalization)
    return output, physical_next


def aligned_error(predicted, target, current):
    target_q = target[..., 3:7]
    current_q = current[..., 3:7]
    sign = torch.where((target_q * current_q).sum(-1, keepdim=True) < 0, -torch.ones_like(target_q[..., :1]), torch.ones_like(target_q[..., :1]))
    aligned_target = torch.cat((target[..., :3], target_q * sign, target[..., 7:]), dim=-1)
    return predicted - aligned_target


def ensemble_step(models, state, action, task_index, edge_index, normalization):
    outputs, physical = [], []
    for model in models:
        output, next_state = infer_step(model, state, action, task_index, edge_index, normalization)
        outputs.append(output)
        physical.append(next_state)
    means = torch.stack([x["delta_mean"] for x in outputs])
    variances = torch.stack([torch.exp(x["log_variance"]) for x in outputs])
    ensemble_mean = means.mean(0)
    total_variance = (variances + means.square()).mean(0) - ensemble_mean.square()
    return torch.stack(physical).mean(0), ensemble_mean, total_variance.clamp_min(1e-8)


def episode_rollout_metrics(models, episode: dict, task_index: int, horizons: tuple[int, ...], stride_policy: str, normalization, device):
    state_all = torch.from_numpy(episode["state"]).to(device)
    action_all = torch.from_numpy(episode["action"]).to(device)
    edge_index = edge_index_tensor(device)
    mask = normalization["node_feature_mask"].bool()
    rows = []
    for horizon in horizons:
        if stride_policy != "equal_to_horizon":
            raise EvaluationError("rollout stride policy differs from frozen protocol")
        stride = horizon
        for start in range(0, len(action_all) - horizon + 1, stride):
            member_states = [state_all[start : start + 1].clone() for _ in models]
            for offset in range(horizon):
                action = action_all[start + offset : start + offset + 1]
                task = torch.tensor([task_index], dtype=torch.int32, device=device)
                next_member_states = []
                normalized_means, normalized_vars = [], []
                for model, member_state in zip(models, member_states):
                    output, physical_next = infer_step(model, member_state, action, task, edge_index, normalization)
                    next_member_states.append(physical_next)
                    normalized_means.append(output["delta_mean"])
                    normalized_vars.append(torch.exp(output["log_variance"]))
                member_states = next_member_states
            predicted = torch.stack(member_states).mean(0)
            target = state_all[start + horizon : start + horizon + 1]
            current = state_all[start : start + 1]
            error = aligned_error(predicted, target, current)
            persistence_error = aligned_error(current, target, current)
            valid_error = error[:, mask]
            normalized_error = valid_error / normalization["delta_scale"][mask]
            q_pred = predicted[..., 3:7]
            q_true = target[..., 3:7]
            qdot = (q_pred * q_true).sum(-1).abs().clamp_max(1.0)
            rows.append({
                "horizon": horizon,
                "start": start,
                "normalized_rmse": float(torch.sqrt(normalized_error.square().mean())),
                "persistence_normalized_rmse": float(torch.sqrt((persistence_error[:, mask] / normalization["delta_scale"][mask]).square().mean())),
                "object_position_rmse_m": float(torch.sqrt(error[:, 1, :3].square().mean())),
                "object_velocity_rmse_mps": float(torch.sqrt(error[:, 1, 7:10].square().mean())),
                "quaternion_angle_rad": float((2.0 * torch.acos(qdot)).mean()),
                "static_drift_m": float(torch.linalg.vector_norm(predicted[:, 2:4, :3] - current[:, 2:4, :3], dim=-1).mean()),
            })
    return rows


def one_step_probabilistic_metrics(models, episode: dict, task_index: int, stride: int, normalization, device):
    state_all = torch.from_numpy(episode["state"]).to(device)
    action_all = torch.from_numpy(episode["action"]).to(device)
    edge_index = edge_index_tensor(device)
    mask = normalization["node_feature_mask"].bool()
    rows = []
    for step in range(0, len(action_all), stride):
        state = state_all[step : step + 1]
        target_state = state_all[step + 1 : step + 2]
        action = action_all[step : step + 1]
        task = torch.tensor([task_index], dtype=torch.int32, device=device)
        predicted, mean, variance = ensemble_step(models, state, action, task, edge_index, normalization)
        target = normalized_delta_target(state, target_state, normalization)
        z = (target - mean) / variance.sqrt()
        nll = 0.5 * (z.square() + variance.log())
        coverage = (z.abs() <= 1.6448536269514722)
        error = aligned_error(predicted, target_state, state)
        persistence_error = aligned_error(state, target_state, state)
        rows.append({
            "step": step,
            "normalized_rmse": float(torch.sqrt((error[:, mask] / normalization["delta_scale"][mask]).square().mean())),
            "persistence_normalized_rmse": float(torch.sqrt((persistence_error[:, mask] / normalization["delta_scale"][mask]).square().mean())),
            "nll": float(nll[:, mask].mean()),
            "coverage_90": float(coverage[:, mask].float().mean()),
            "interval_width_normalized": float((2 * 1.6448536269514722 * variance.sqrt())[:, mask].mean()),
        })
    return rows


def action_identification(models, episode: dict, task_index: int, candidate_count: int, stride: int, normalization, device):
    state_all = torch.from_numpy(episode["state"]).to(device)
    action_all = torch.from_numpy(episode["action"]).to(device)
    edge_index = edge_index_tensor(device)
    mask = normalization["node_feature_mask"].bool()
    correct, total, margins = 0, 0, []
    for step in range(0, len(action_all), stride):
        indices = [step] + [int((step + 17 * k) % len(action_all)) for k in range(1, candidate_count)]
        state = state_all[step : step + 1].expand(candidate_count, -1, -1)
        actions = action_all[indices]
        task = torch.full((candidate_count,), task_index, dtype=torch.int32, device=device)
        target_state = state_all[step + 1 : step + 2].expand(candidate_count, -1, -1)
        means = []
        for model in models:
            edges = edge_features_from_state(state, edge_index)
            state_n, edges_n, action_n, node_mask = normalize_inputs(state, edges, actions, normalization)
            if getattr(model, "round675_evaluation_mode", "full") == "zero_normalized_action":
                action_n = torch.zeros_like(action_n)
            means.append(model(state_n, node_mask, edge_index, edges_n, action_n, task)["delta_mean"])
        mean = torch.stack(means).mean(0)
        target = normalized_delta_target(state, target_state, normalization)
        scores = ((mean - target).square()[:, mask]).mean(-1)
        alternative = scores[1:].min()
        correct += int(scores[0] < alternative)
        margins.append(float(alternative - scores[0]))
        total += 1
    return {"correct": correct, "total": total, "accuracy": correct / total, "mean_true_advantage": float(np.mean(margins))}


def aggregate_episode_rows(rows: list[dict]):
    numeric = [key for key, value in rows[0].items() if key not in {"step", "start", "horizon"} and isinstance(value, (int, float))]
    return {key: float(np.mean([row[key] for row in rows])) for key in numeric}


__all__ = ["TASK_ORDER", "EvaluationError", "action_identification", "aggregate_episode_rows", "episode_rollout_metrics", "load_model", "load_normalization", "load_role_episode", "one_step_probabilistic_metrics", "sha256_file"]
