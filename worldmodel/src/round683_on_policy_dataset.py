"""Development-only on-policy counterfactual aggregation for the G4 repair."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import gymnasium as gym
import mani_skill.envs  # noqa: F401
import numpy as np

from .round678_comparison_providers import TASKS
from .round678_fresh_simulator_collector import structured_state
from .round678_task_utility import prospective_task_utility
from .round679_closed_loop_decision import local_candidate_actions, make_request
from .round680_decision_head import canonical_id, sha256
from .round680_integrated_decision_scorer import IntegratedDecisionScorer


class Round683DatasetError(ValueError):
    pass


def role_for_episode(index: int) -> str:
    if index < 24:
        return "train"
    if index < 28:
        return "calibration"
    return "development_test"


def collect_episode(root: Path, scorer: IntegratedDecisionScorer, task: str, task_index: int,
                    episode_index: int, seed: int, decisions: int,
                    role_override: str | None = None) -> list[dict[str, Any]]:
    if role_override not in {None, "train", "calibration", "development_test"}:
        raise Round683DatasetError("role override differs")
    tensor_path = root / "data/round678-development-training/training-tensors.npz"
    env = gym.make(task, obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
    rows, action_history = [], []
    previous_action = np.zeros(8, dtype=np.float32)
    try:
        env.reset(seed=seed)
        for step in range(decisions):
            candidates = local_candidate_actions(tensor_path, task_index, previous_action, step)
            request = make_request(env, task, previous_action, candidates)
            decision = scorer.score(request)
            selected = int(decision["selected_index"])
            decision_frozen = True
            successors, rewards, successes = [], [], []
            maximum_reset_error = 0.0
            for candidate in candidates:
                env.reset(seed=seed)
                for historical_action in action_history:
                    for _ in range(8): env.unwrapped.step(historical_action[None, :])
                reset_error = float(np.max(np.abs(structured_state(env, task) - request.state)))
                maximum_reset_error = max(maximum_reset_error, reset_error)
                if reset_error > 1e-5: raise Round683DatasetError("candidate causal replay differs")
                reward_total, success_any = 0.0, False
                for _ in range(8):
                    _, reward, _, _, info = env.unwrapped.step(candidate[None, :])
                    rv = reward.detach().cpu() if hasattr(reward, "detach") else reward
                    sv = info.get("success", False); sv = sv.detach().cpu() if hasattr(sv, "detach") else sv
                    reward_total += float(np.asarray(rv).reshape(-1)[0]); success_any |= bool(np.asarray(sv).reshape(-1)[0])
                successors.append(structured_state(env, task)); rewards.append(reward_total); successes.append(success_any)
            successor_array = np.asarray(successors, dtype=np.float32)
            utilities = prospective_task_utility(successor_array[None, ...], request)[0].astype(np.float32)
            env.reset(seed=seed)
            for historical_action in action_history:
                for _ in range(8): env.unwrapped.step(historical_action[None, :])
            live_restore_error = float(np.max(np.abs(structured_state(env, task) - request.state)))
            for _ in range(8): env.unwrapped.step(candidates[selected][None, :])
            live_branch_error = float(np.max(np.abs(structured_state(env, task) - successor_array[selected])))
            if live_restore_error > 1e-5 or live_branch_error > 1e-5: raise Round683DatasetError("selected live branch differs")
            rows.append({
                "state": request.state, "node_feature_mask": request.node_feature_mask, "edge_index": request.edge_index,
                "edge_features": request.edge_features, "previous_action": request.previous_action,
                "candidate_actions": request.candidate_actions, "task_geometry": request.task_geometry,
                "task_geometry_mask": request.task_geometry_mask, "candidate_successor_states": successor_array,
                "candidate_utilities": utilities, "candidate_rewards": np.asarray(rewards, dtype=np.float32),
                "candidate_successes": np.asarray(successes, dtype=np.bool_), "task_index": task_index, "task_id": task,
                "episode_index": episode_index, "episode_seed": seed, "step_index": step,
                "role": role_for_episode(episode_index) if role_override is None else role_override,
                "exploration_index": selected, "maximum_reset_error": maximum_reset_error,
                "live_restore_error": live_restore_error, "live_branch_error": live_branch_error,
                "decision_frozen_before_outcome": decision_frozen,
            })
            previous_action = candidates[selected].copy(); action_history.append(previous_action)
        return rows
    finally:
        env.close()


def materialize(root: Path, episodes_per_task: int = 32, decisions: int = 8, base_seed: int = 683000):
    if (episodes_per_task, decisions, base_seed) != (32, 8, 683000):
        raise Round683DatasetError("arguments differ from frozen preregistration")
    prereg = root / "specs/round683_on_policy_repair_preregistration.json"
    scorer = IntegratedDecisionScorer(root); rows = []
    for task_index, task in enumerate(TASKS):
        for episode_index in range(episodes_per_task):
            rows.extend(collect_episode(root, scorer, task, task_index, episode_index,
                                        base_seed + task_index * 10000 + episode_index, decisions))
    array_keys = ("state", "node_feature_mask", "edge_index", "edge_features", "previous_action", "candidate_actions",
                  "task_geometry", "task_geometry_mask", "candidate_successor_states", "candidate_utilities",
                  "candidate_rewards", "candidate_successes")
    arrays = {key: np.asarray([row[key] for row in rows]) for key in array_keys}
    for key in ("task_index", "episode_index", "episode_seed", "step_index", "exploration_index"):
        arrays[key] = np.asarray([row[key] for row in rows], dtype=np.int64)
    arrays["task_id"] = np.asarray([row["task_id"] for row in rows], dtype="U32")
    arrays["role"] = np.asarray([row["role"] for row in rows], dtype="U32")
    for key in ("maximum_reset_error", "live_restore_error", "live_branch_error"):
        arrays[key] = np.asarray([row[key] for row in rows], dtype=np.float64)
    arrays["decision_frozen_before_outcome"] = np.asarray([row["decision_frozen_before_outcome"] for row in rows], dtype=np.bool_)
    manifest = {
        "schema": "worldmodel.round683.on-policy-counterfactual-dataset.v1", "round": 683,
        "status": "development_only_complete", "task_count": 3, "episode_count": 96,
        "start_state_count": len(rows), "candidate_count_per_state": 8,
        "counterfactual_outcome_count": len(rows) * 8, "control_ticks_per_candidate": 8,
        "base_seed": base_seed, "roles_per_task": {"train": 24, "calibration": 4, "development_test": 4},
        "trajectory_policy_artifact_id": scorer.artifact_id, "all_decisions_frozen_before_outcome": True,
        "maximum_reset_error": float(arrays["maximum_reset_error"].max()),
        "maximum_live_restore_error": float(arrays["live_restore_error"].max()),
        "maximum_live_branch_error": float(arrays["live_branch_error"].max()),
        "round682_seeds_used": False, "fresh_684_seeds_opened": False, "hardware_dispatch_count": 0,
        "preregistration_sha256": sha256(prereg),
    }
    manifest["manifest_id"] = canonical_id(manifest)
    return arrays, manifest


__all__ = ["Round683DatasetError", "materialize", "role_for_episode"]
