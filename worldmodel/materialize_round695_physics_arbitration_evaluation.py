from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id, sha256
from src.round683_on_policy_dataset import collect_episode
from src.round692_direct_planner import Round692DirectPlanner


def main() -> None:
    root = Path(__file__).resolve().parent
    planner = Round692DirectPlanner(root)
    rows = []
    for task_index, task in enumerate(TASKS):
        for episode_index in range(12):
            rows.extend(collect_episode(root, planner, task, task_index, episode_index, 695500 + task_index * 10000 + episode_index, 8))
    array_keys = ("state", "node_feature_mask", "edge_index", "edge_features", "previous_action", "candidate_actions", "task_geometry", "task_geometry_mask", "candidate_successor_states", "candidate_utilities")
    arrays = {key: np.asarray([row[key] for row in rows]) for key in array_keys}
    for key in ("task_index", "episode_index", "episode_seed", "step_index", "exploration_index"):
        arrays[key] = np.asarray([row[key] for row in rows], dtype=np.int64)
    arrays["task_id"] = np.asarray([row["task_id"] for row in rows], dtype="U32")
    for key in ("maximum_reset_error", "live_restore_error", "live_branch_error"):
        arrays[key] = np.asarray([row[key] for row in rows], dtype=np.float64)
    arrays["decision_frozen_before_outcome"] = np.asarray([row["decision_frozen_before_outcome"] for row in rows], dtype=np.bool_)
    output = root / "data/round695-physics-arbitration-evaluation"; output.mkdir(parents=True, exist_ok=True)
    tensor_path = output / "evaluation-transitions.npz"; np.savez_compressed(tensor_path, **arrays)
    manifest = {"schema": "worldmodel.round695.physics-arbitration-evaluation-data.v1", "round": 695, "status": "evaluation_collection_complete_models_unopened", "episode_count": 36, "state_count": len(rows), "candidate_transition_count": len(rows) * 8, "seed_base": 695500, "trajectory_policy_artifact_id": planner.artifact_id, "maximum_reset_error": float(arrays["maximum_reset_error"].max()), "maximum_live_restore_error": float(arrays["live_restore_error"].max()), "maximum_live_branch_error": float(arrays["live_branch_error"].max()), "evaluation_data_for_training": False, "round684_or_694_or_696_seeds_opened": False, "hardware_dispatch_count": 0, "preregistration_sha256": sha256(root / "specs/round695_physics_arbitration_preregistration.json")}
    manifest["tensor_sha256"] = sha256(tensor_path); manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
