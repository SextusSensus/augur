"""ManiSkill fresh counterfactual collection primitives for Round 678."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import gymnasium as gym
import mani_skill
import mani_skill.envs  # noqa: F401
import numpy as np
import torch

from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_protected_comparison_custody import canonical_id, sha256
from src.round678_task_utility import prospective_task_utility


class Round678CollectionError(ValueError):
    """Raised before collection can violate freshness or branch equality."""


def consume_collection_authorization(authorization: dict[str, Any], receipt_path: Path, expected: dict[str, Any]) -> dict[str, Any]:
    if authorization.get("schema") != "worldmodel.round678.fresh-simulator-collection-authorization.v1" or authorization.get("round") != 678:
        raise Round678CollectionError("collection authorization schema or round differs")
    if authorization.get("authorized") is not True or authorization.get("single_use") is not True or authorization.get("retry_authorized") is not False:
        raise Round678CollectionError("explicit one-use zero-retry collection authorization is absent")
    if authorization.get("training_authorized") is not False or authorization.get("choice_execution_authorized") is not False or authorization.get("protected_outcome_open_authorized") is not False or authorization.get("hardware_dispatch_authorized") is not False:
        raise Round678CollectionError("collection authorization crosses a forbidden boundary")
    if any(authorization.get(key) != value for key, value in expected.items()):
        raise Round678CollectionError("collection authorization bindings differ")
    if not all(isinstance(authorization.get(key), str) and authorization[key] for key in ("authorized_by", "authorization_nonce", "custodian_identity")):
        raise Round678CollectionError("collection operator or custodian identity is absent")
    if authorization.get("authorization_id") != canonical_id({key: value for key, value in authorization.items() if key != "authorization_id"}):
        raise Round678CollectionError("collection authorization identity differs")
    receipt = {"schema": "worldmodel.round678.fresh-simulator-collection-receipt.v1", "round": 678, "authorization_id": authorization["authorization_id"], **expected, "consumed_before_environment_creation": True, "retry_authorized": False, "training_executed": False, "choice_execution_performed": False, "protected_outcome_open_count": 0, "hardware_dispatch_count": 0}
    receipt["receipt_id"] = canonical_id(receipt)
    try:
        with receipt_path.open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, indent=2); stream.write("\n")
    except FileExistsError as exc:
        raise Round678CollectionError("collection authorization was already consumed") from exc
    return receipt


EDGE_INDEX = np.asarray([(source, target) for source in range(4) for target in range(4) if source != target], dtype=np.int32).T
NODE_MASK = np.vstack([np.ones((1, 31), dtype=np.bool_), np.pad(np.ones((3, 13), dtype=np.bool_), ((0, 0), (0, 18)))])
MAPPING = {
    "PickCube-v1": ("panda", "cube", "goal_site", "table-workspace"),
    "PushCube-v1": ("panda", "cube", "goal_region", "table-workspace"),
    "PegInsertionSide-v1": ("panda_wristcam", "peg", "box_with_hole", "table-workspace"),
}


def edge_features(state: np.ndarray) -> np.ndarray:
    result = np.empty((12, 6), dtype=np.float32)
    for edge, (source, target) in enumerate(EDGE_INDEX.T):
        result[edge, :3] = state[source, :3] - state[target, :3]
        result[edge, 3:] = state[source, 7:10] - state[target, 7:10]
    return result


def structured_state(env: Any, task: str) -> np.ndarray:
    state_dict = env.unwrapped.get_state_dict()
    articulation, manipulated, target, workspace = MAPPING[task]
    rows = [
        state_dict["articulations"][articulation].detach().cpu().numpy()[0],
        state_dict["actors"][manipulated].detach().cpu().numpy()[0],
        state_dict["actors"][target].detach().cpu().numpy()[0],
        state_dict["actors"][workspace].detach().cpu().numpy()[0],
    ]
    output = np.zeros((4, 31), dtype=np.float32)
    output[0] = rows[0]
    for index in range(1, 4):
        output[index, :13] = rows[index]
    if not np.isfinite(output).all():
        raise Round678CollectionError("structured simulator state is nonfinite")
    return output


def task_geometry(env: Any, task: str) -> tuple[np.ndarray, np.ndarray]:
    unwrapped = env.unwrapped
    if task == "PickCube-v1":
        return np.asarray([float(unwrapped.goal_thresh), 0.2, float(unwrapped.cube_half_size), 0, 0, 0], np.float32), np.asarray([1, 1, 1, 0, 0, 0], bool)
    if task == "PushCube-v1":
        return np.asarray([0.1, float(unwrapped.cube_half_size) + 0.005, float(unwrapped.cube_half_size), 0, 0, 0], np.float32), np.asarray([1, 1, 1, 0, 0, 0], bool)
    half = unwrapped.peg_half_sizes.detach().cpu().numpy()[0]
    offset = unwrapped.box_hole_offsets.p.detach().cpu().numpy()[0]
    radius = float(unwrapped.box_hole_radii.detach().cpu().numpy()[0])
    return np.asarray([half[0], half[1], offset[1], offset[2], radius, -0.015], np.float32), np.ones(6, bool)


def candidate_actions(training_tensor: Path, task_index: int, local_episode_index: int, *, base_seed: int = 67881000) -> np.ndarray:
    with np.load(training_tensor, allow_pickle=False) as source:
        rows = np.flatnonzero(source["task_index"] == task_index)
        actions = source["native_action"]
        rng = np.random.default_rng(np.random.SeedSequence([base_seed, task_index, local_episode_index]))
        selected = rng.choice(rows, size=8, replace=False)
        result = actions[selected].copy()
    if result.shape != (8, 8) or not np.isfinite(result).all():
        raise Round678CollectionError("candidate action construction differs")
    return result.astype(np.float32, copy=False)


def collect_episode(task: str, seed: int, candidates: np.ndarray) -> tuple[dict[str, np.ndarray], dict[str, Any], float]:
    if task not in TASKS or candidates.shape != (8, 8):
        raise Round678CollectionError("collection task or candidates differ")
    env = gym.make(task, obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
    try:
        env.reset(seed=seed)
        complete_start = env.unwrapped.get_state().detach().cpu().clone()
        current = structured_state(env, task)
        geometry, geometry_mask = task_geometry(env, task)
        successors, successes, rewards, maximum_reset_error = [], [], [], 0.0
        for candidate in candidates:
            env.reset(seed=seed)
            branch_start = env.unwrapped.get_state().detach().cpu()
            reset_error = float(torch.max(torch.abs(branch_start - complete_start)).item())
            maximum_reset_error = max(maximum_reset_error, reset_error)
            if reset_error != 0.0:
                raise Round678CollectionError("candidate branch does not start from identical complete simulator state")
            _, reward, _, _, info = env.step(candidate[None, :])
            successors.append(structured_state(env, task))
            reward_value = np.asarray(reward.detach().cpu() if isinstance(reward, torch.Tensor) else reward).reshape(-1)[0]
            success_value = info.get("success", False)
            success_value = np.asarray(success_value.detach().cpu() if isinstance(success_value, torch.Tensor) else success_value).reshape(-1)[0]
            rewards.append(float(reward_value)); successes.append(bool(success_value))
        successor_array = np.asarray(successors, dtype=np.float32)
        request = ComparisonRequest(current, NODE_MASK.copy(), EDGE_INDEX.copy(), edge_features(current), task, 0, np.zeros(8, np.float32), candidates, geometry, geometry_mask)
        utilities = prospective_task_utility(successor_array[None, ...], request)[0]
        public = {
            "state": current, "node_feature_mask": NODE_MASK.copy(), "edge_index": EDGE_INDEX.copy(),
            "edge_features": edge_features(current), "previous_action": np.zeros(8, np.float32),
            "candidate_actions": candidates.copy(), "task_geometry": geometry, "task_geometry_mask": geometry_mask,
            "task_id": np.asarray(task), "embodiment_id": np.asarray(0, np.int64),
        }
        held = {
            "candidate_successor_states": successor_array.tolist(),
            "candidate_utilities": utilities.astype(np.float64).tolist(),
            "candidate_successes": successes,
            "candidate_rewards": rewards,
        }
        return public, held, maximum_reset_error
    finally:
        env.close()


def historical_reset_seeds(root: Path) -> set[int]:
    seeds: set[int] = set()
    for task in TASKS:
        path = root / f"data/round675-maniskill/{task}/{task}/motionplanning/trajectory.json"
        metadata = json.loads(path.read_text(encoding="utf-8"))
        for row in metadata["episodes"]:
            value = row.get("reset_kwargs", {}).get("seed")
            if value is not None:
                seeds.add(int(value))
    return seeds


def mani_skill_revision() -> dict[str, str]:
    package = Path(mani_skill.__file__).resolve().parent
    task_files = [
        package / "envs/tasks/tabletop/pick_cube.py",
        package / "envs/tasks/tabletop/push_cube.py",
        package / "envs/tasks/tabletop/peg_insertion_side.py",
    ]
    return {"version": mani_skill.__version__, **{path.name: sha256(path) for path in task_files}}


__all__ = ["EDGE_INDEX", "NODE_MASK", "Round678CollectionError", "candidate_actions", "collect_episode", "consume_collection_authorization", "edge_features", "historical_reset_seeds", "mani_skill_revision", "structured_state", "task_geometry"]
