"""Development-only counterfactual dataset compiler for the Round 680 value head."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import gymnasium as gym
import mani_skill.envs  # noqa: F401
import numpy as np

from .round678_comparison_providers import TASKS
from .round678_fresh_simulator_collector import EDGE_INDEX, NODE_MASK, edge_features, structured_state, task_geometry
from .round678_task_utility import prospective_task_utility
from .round679_closed_loop_decision import Round679DecisionError, local_candidate_actions, make_request


class Round680DatasetError(ValueError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_id(value: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def episode_role(episode_index: int, episodes_per_task: int) -> str:
    if episodes_per_task != 16:
        return "preflight"
    if episode_index < 12:
        return "train"
    if episode_index < 14:
        return "calibration"
    return "development_test"


def collect_task_episode(
    root: Path,
    task: str,
    task_index: int,
    episode_index: int,
    seed: int,
    decisions: int,
    role: str,
) -> list[dict[str, Any]]:
    tensor_path = root / "data/round678-development-training/training-tensors.npz"
    env = gym.make(task, obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
    rows: list[dict[str, Any]] = []
    try:
        env.reset(seed=seed)
        previous_action = np.zeros(8, dtype=np.float32)
        action_history: list[np.ndarray] = []
        for step in range(decisions):
            candidates = local_candidate_actions(tensor_path, task_index, previous_action, step)
            request = make_request(env, task, previous_action, candidates)
            successors, rewards, successes = [], [], []
            maximum_reset_error = 0.0
            for candidate in candidates:
                env.reset(seed=seed)
                for historical_action in action_history:
                    for _ in range(8):
                        env.unwrapped.step(historical_action[None, :])
                restored = structured_state(env, task)
                reset_error = float(np.max(np.abs(restored - request.state)))
                maximum_reset_error = max(maximum_reset_error, reset_error)
                if reset_error > 1e-5:
                    raise Round680DatasetError("candidate branch causal replay differs")
                reward_total = 0.0
                success_any = False
                for _ in range(8):
                    _, reward, _, _, info = env.unwrapped.step(candidate[None, :])
                    reward_value = reward.detach().cpu() if hasattr(reward, "detach") else reward
                    success_value = info.get("success", False)
                    success_value = success_value.detach().cpu() if hasattr(success_value, "detach") else success_value
                    reward_total += float(np.asarray(reward_value).reshape(-1)[0])
                    success_any = success_any or bool(np.asarray(success_value).reshape(-1)[0])
                successors.append(structured_state(env, task))
                rewards.append(reward_total)
                successes.append(success_any)
            successor_array = np.asarray(successors, dtype=np.float32)
            utilities = prospective_task_utility(successor_array[None, ...], request)[0].astype(np.float32)
            exploration_index = int((episode_index * 3 + step * 5 + task_index) % 8)
            env.reset(seed=seed)
            for historical_action in action_history:
                for _ in range(8):
                    env.unwrapped.step(historical_action[None, :])
            live_restore_error = float(np.max(np.abs(structured_state(env, task) - request.state)))
            if live_restore_error > 1e-5:
                raise Round680DatasetError("live exploration causal replay differs")
            for _ in range(8):
                env.unwrapped.step(candidates[exploration_index][None, :])
            observed = structured_state(env, task)
            live_branch_error = float(np.max(np.abs(observed - successor_array[exploration_index])))
            if live_branch_error > 1e-5:
                raise Round680DatasetError(
                    f"live exploration branch differs from counterfactual: task={task} episode={episode_index} "
                    f"step={step} candidate={exploration_index} maximum_abs_error={live_branch_error:.9g}"
                )
            rows.append({
                "state": request.state,
                "node_feature_mask": request.node_feature_mask,
                "edge_index": request.edge_index,
                "edge_features": request.edge_features,
                "previous_action": request.previous_action,
                "candidate_actions": request.candidate_actions,
                "task_geometry": request.task_geometry,
                "task_geometry_mask": request.task_geometry_mask,
                "candidate_successor_states": successor_array,
                "candidate_utilities": utilities,
                "candidate_rewards": np.asarray(rewards, dtype=np.float32),
                "candidate_successes": np.asarray(successes, dtype=np.bool_),
                "task_index": task_index,
                "task_id": task,
                "episode_index": episode_index,
                "episode_seed": seed,
                "step_index": step,
                "role": role,
                "exploration_index": exploration_index,
                "maximum_reset_error": maximum_reset_error,
                "live_branch_error": live_branch_error,
            })
            previous_action = candidates[exploration_index].copy()
            action_history.append(previous_action)
        return rows
    finally:
        env.close()


def materialize(root: Path, episodes_per_task: int, decisions_per_episode: int, base_seed: int) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    if episodes_per_task <= 0 or decisions_per_episode <= 0:
        raise Round680DatasetError("episode and decision counts must be positive")
    rows = []
    for task_index, task in enumerate(TASKS):
        for episode_index in range(episodes_per_task):
            seed = base_seed + task_index * 10000 + episode_index
            rows.extend(collect_task_episode(root, task, task_index, episode_index, seed, decisions_per_episode, episode_role(episode_index, episodes_per_task)))
    array_keys = (
        "state", "node_feature_mask", "edge_index", "edge_features", "previous_action",
        "candidate_actions", "task_geometry", "task_geometry_mask", "candidate_successor_states",
        "candidate_utilities", "candidate_rewards", "candidate_successes",
    )
    arrays = {key: np.asarray([row[key] for row in rows]) for key in array_keys}
    for key in ("task_index", "episode_index", "episode_seed", "step_index", "exploration_index"):
        arrays[key] = np.asarray([row[key] for row in rows], dtype=np.int64)
    arrays["task_id"] = np.asarray([row["task_id"] for row in rows], dtype="U32")
    arrays["role"] = np.asarray([row["role"] for row in rows], dtype="U32")
    arrays["maximum_reset_error"] = np.asarray([row["maximum_reset_error"] for row in rows], dtype=np.float64)
    arrays["live_branch_error"] = np.asarray([row["live_branch_error"] for row in rows], dtype=np.float64)
    unique_episodes = {(row["task_id"], row["episode_index"]) for row in rows}
    role_episode_counts = {
        role: len({(row["task_id"], row["episode_index"]) for row in rows if row["role"] == role})
        for role in sorted({row["role"] for row in rows})
    }
    manifest = {
        "schema": "worldmodel.round680.counterfactual-development-dataset.v1",
        "round": 680,
        "status": "development_only",
        "task_count": len(TASKS),
        "episode_count": len(unique_episodes),
        "start_state_count": len(rows),
        "candidate_count_per_state": 8,
        "counterfactual_outcome_count": len(rows) * 8,
        "control_ticks_per_candidate": 8,
        "episodes_per_task": episodes_per_task,
        "decisions_per_episode": decisions_per_episode,
        "base_seed": base_seed,
        "role_episode_counts": role_episode_counts,
        "maximum_reset_error": float(arrays["maximum_reset_error"].max()),
        "maximum_live_branch_error": float(arrays["live_branch_error"].max()),
        "fresh_g4_roles_opened": False,
        "hardware_dispatch_count": 0,
    }
    return arrays, manifest


__all__ = ["Round680DatasetError", "canonical_id", "episode_role", "materialize", "sha256"]
