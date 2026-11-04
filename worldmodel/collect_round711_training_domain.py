from __future__ import annotations

import argparse
import json
from pathlib import Path

import gymnasium as gym
import mani_skill.envs  # noqa: F401
import numpy as np
import torch

from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX, NODE_MASK, edge_features, structured_state, task_geometry
from src.round678_task_utility import prospective_task_utility
from src.round679_closed_loop_decision import local_candidate_actions
from src.round680_decision_head import canonical_id, sha256


DOMAIN_COUNT = 9
EPISODES_PER_TASK = 12
SEED_BASE = 711000


def episode_seed(domain: int, task_index: int, episode_index: int) -> int:
    return SEED_BASE + domain * 100 + task_index * 10000 + episode_index


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("domain", type=int, choices=range(DOMAIN_COUNT))
    args = parser.parse_args()
    domain = args.domain
    root = Path(__file__).resolve().parent
    training_tensor = root / "data/round678-development-training/training-tensors.npz"
    rows = []
    maximum_reset_error = 0.0
    maximum_first_replay_error = 0.0
    for task_index, task in enumerate(TASKS):
        for episode_index in range(EPISODES_PER_TASK):
            seed = episode_seed(domain, task_index, episode_index)
            env = gym.make(task, obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
            try:
                env.reset(seed=seed)
                complete_initial = env.unwrapped.get_state().detach().cpu().clone()
                initial = structured_state(env, task)
                geometry, geometry_mask = task_geometry(env, task)
                first_actions = local_candidate_actions(training_tensor, task_index, np.zeros(8, np.float32), 0)
                for first_index, action_first in enumerate(first_actions):
                    env.reset(seed=seed)
                    reset = env.unwrapped.get_state().detach().cpu()
                    maximum_reset_error = max(maximum_reset_error, float(torch.max(torch.abs(reset - complete_initial)).item()))
                    for _ in range(8):
                        env.unwrapped.step(action_first[None, :])
                    first_successor = structured_state(env, task)
                    second_actions = local_candidate_actions(training_tensor, task_index, action_first, 1)
                    terminals = []
                    for action_second in second_actions:
                        env.reset(seed=seed)
                        reset = env.unwrapped.get_state().detach().cpu()
                        maximum_reset_error = max(maximum_reset_error, float(torch.max(torch.abs(reset - complete_initial)).item()))
                        for _ in range(8):
                            env.unwrapped.step(action_first[None, :])
                        maximum_first_replay_error = max(maximum_first_replay_error, float(np.max(np.abs(structured_state(env, task) - first_successor))))
                        for _ in range(8):
                            env.unwrapped.step(action_second[None, :])
                        terminals.append(structured_state(env, task))
                    terminal_array = np.asarray(terminals, np.float32)
                    request = ComparisonRequest(initial, NODE_MASK.copy(), EDGE_INDEX.copy(), edge_features(initial), task, 0, np.zeros(8, np.float32), second_actions, geometry, geometry_mask)
                    utilities = prospective_task_utility(terminal_array[None], request)[0]
                    for second_index, action_second in enumerate(second_actions):
                        rows.append({"state": initial, "node_feature_mask": NODE_MASK.copy(), "edge_features": edge_features(initial), "action_first": action_first, "action_second": action_second, "first_successor": first_successor, "true_terminal": terminal_array[second_index], "true_utility": utilities[second_index], "task_geometry": geometry, "task_geometry_mask": geometry_mask, "task_index": task_index, "task_one_hot": np.eye(3, dtype=np.float32)[task_index], "domain_index": domain, "episode_index": episode_index, "episode_seed": seed, "first_action_index": first_index, "second_action_index": second_index})
            finally:
                env.close()
    if maximum_reset_error != 0 or maximum_first_replay_error > 1e-5:
        raise SystemExit("Round711 replay differs")
    keys = ("state", "node_feature_mask", "edge_features", "action_first", "action_second", "first_successor", "true_terminal", "true_utility", "task_geometry", "task_geometry_mask", "task_index", "task_one_hot", "domain_index", "episode_index", "episode_seed", "first_action_index", "second_action_index")
    arrays = {key: np.asarray([row[key] for row in rows]) for key in keys}
    validation = domain >= 6
    out = root / (f"data/round713-validation-domain-{domain}" if validation else f"data/round711-training-domain-{domain}")
    out.mkdir(parents=True, exist_ok=True)
    tensor_path = out / "action-pairs.npz"
    np.savez_compressed(tensor_path, **arrays)
    spec = root / ("specs/round713_fieldwise_fallback_new_domain_preregistration.json" if validation else "specs/round711_nested_domain_safe_correction_preregistration.json")
    manifest = {"schema": "worldmodel.round713.validation-domain.v1" if validation else "worldmodel.round711.training-domain.v1", "round": 713 if validation else 711, "status": "validation_only_domain_complete_models_unopened" if validation else "training_only_domain_complete", "domain_index": domain, "task_count": 3, "initial_state_count": 36, "first_branch_count": 288, "action_pair_count": len(rows), "first_actions_per_state": 8, "second_actions_per_first_successor": 8, "control_ticks_per_action": 8, "seed_base": SEED_BASE, "maximum_reset_error": maximum_reset_error, "maximum_first_successor_replay_error": maximum_first_replay_error, "prior_evaluation_data_used": False, "validation_data_used_for_training": False if validation else None, "round684_seeds_opened": False, "hardware_dispatch_count": 0, "preregistration_sha256": sha256(spec)}
    manifest["tensor_sha256"] = sha256(tensor_path)
    manifest["manifest_id"] = canonical_id(manifest)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
