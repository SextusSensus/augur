from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256
from src.round683_on_policy_dataset import collect_episode
from src.round721_expanded_contact_planner import Round721ExpandedContactPlanner


def main() -> None:
    root = Path(__file__).resolve().parent; planner = Round721ExpandedContactPlanner(root); rows = []
    roles = ("fit", "fit", "fit", "selection", "calibration", "outer_validation", "outer_validation")
    for block, (seed_base, role) in enumerate(zip(range(729000, 729700, 100), roles)):
        for episode_index in range(16):
            episode = collect_episode(root, planner, "PegInsertionSide-v1", 2, episode_index, seed_base + episode_index, 8, role_override="train")
            for row in episode:
                row["seed_block"] = block; row["role"] = role
            rows.extend(episode)
    if len(rows) != 896 or {row["role"] for row in rows} != set(roles): raise SystemExit("Round729 collection inventory differs")
    array_keys = ("state", "node_feature_mask", "edge_index", "edge_features", "previous_action", "candidate_actions", "task_geometry", "task_geometry_mask", "candidate_successor_states", "candidate_utilities", "candidate_rewards", "candidate_successes")
    arrays = {key: np.asarray([row[key] for row in rows]) for key in array_keys}
    for key in ("task_index", "episode_index", "episode_seed", "step_index", "exploration_index", "seed_block"): arrays[key] = np.asarray([row[key] for row in rows], dtype=np.int64)
    arrays["task_id"] = np.asarray([row["task_id"] for row in rows], dtype="U32"); arrays["role"] = np.asarray([row["role"] for row in rows], dtype="U32")
    for key in ("maximum_reset_error", "live_restore_error", "live_branch_error"): arrays[key] = np.asarray([row[key] for row in rows], dtype=np.float64)
    arrays["decision_frozen_before_outcome"] = np.asarray([row["decision_frozen_before_outcome"] for row in rows], dtype=np.bool_)
    output = root / "data/round729-nested-contact-corpus"; output.mkdir(parents=True, exist_ok=True); tensor_path = output / "counterfactuals.npz"; np.savez_compressed(tensor_path, **arrays)
    manifest = {"schema": "worldmodel.round729.nested-contact-corpus.v1", "round": 729, "status": "complete_pending_independent_verification", "task": "PegInsertionSide-v1",
        "seed_bases": list(range(729000, 729700, 100)), "roles_by_block": list(roles), "episodes_per_block": 16, "episode_count": 112, "state_count": 896,
        "candidate_count": 8, "counterfactual_transition_count": 7168, "control_ticks_per_candidate": 8, "trajectory_policy_artifact_id": planner.artifact_id,
        "all_decisions_frozen_before_outcome": bool(arrays["decision_frozen_before_outcome"].all()), "maximum_reset_error": float(arrays["maximum_reset_error"].max()),
        "maximum_live_restore_error": float(arrays["live_restore_error"].max()), "maximum_live_branch_error": float(arrays["live_branch_error"].max()),
        "round725_through_round728_records_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0,
        "preregistration_sha256": sha256(root / "specs/round729_nested_contact_generalization_preregistration.json")}
    manifest["tensor_sha256"] = sha256(tensor_path); manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
