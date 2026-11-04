from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256
from src.round683_on_policy_dataset import collect_episode
from src.round721_expanded_contact_planner import Round721ExpandedContactPlanner


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round730-probabilistic-ensemble"; calibration = json.loads((build / "calibration-freeze.json").read_text()); verification = json.loads((build / "calibration-verification.json").read_text())
    if verification.get("status") != "passed" or verification.get("new_outer_collection_permission") != "granted": raise SystemExit("Round730 new outer collection is not authorized")
    planner = Round721ExpandedContactPlanner(root); rows = []
    for block, seed_base in enumerate((730500, 730600)):
        for episode in range(16):
            episode_rows = collect_episode(root, planner, "PegInsertionSide-v1", 2, episode, seed_base + episode, 8, role_override="development_test")
            for row in episode_rows: row["seed_block"] = block; row["role"] = "outer_validation"
            rows.extend(episode_rows)
    if len(rows) != 256: raise SystemExit("Round730 outer collection inventory differs")
    array_keys = ("state", "node_feature_mask", "edge_index", "edge_features", "previous_action", "candidate_actions", "task_geometry", "task_geometry_mask", "candidate_successor_states", "candidate_utilities", "candidate_rewards", "candidate_successes")
    arrays = {key: np.asarray([row[key] for row in rows]) for key in array_keys}
    for key in ("task_index", "episode_index", "episode_seed", "step_index", "exploration_index", "seed_block"): arrays[key] = np.asarray([row[key] for row in rows], dtype=np.int64)
    arrays["task_id"] = np.asarray([row["task_id"] for row in rows], dtype="U32"); arrays["role"] = np.asarray([row["role"] for row in rows], dtype="U32")
    for key in ("maximum_reset_error", "live_restore_error", "live_branch_error"): arrays[key] = np.asarray([row[key] for row in rows], dtype=np.float64)
    arrays["decision_frozen_before_outcome"] = np.asarray([row["decision_frozen_before_outcome"] for row in rows], dtype=np.bool_)
    output = root / "data/round730-new-outer-corpus"; output.mkdir(parents=True, exist_ok=True); path = output / "counterfactuals.npz"; np.savez_compressed(path, **arrays)
    manifest = {"schema": "worldmodel.round730.new-outer-corpus.v1", "round": 730, "status": "collection_complete_pending_independent_verification", "task": "PegInsertionSide-v1", "seed_bases": [730500, 730600], "episodes_per_block": 16,
        "episode_count": 32, "state_count": 256, "candidate_count": 8, "counterfactual_transition_count": 2048, "trajectory_policy_artifact_id": planner.artifact_id, "calibration_freeze_id": calibration["freeze_id"],
        "calibration_verification_evidence_id": verification["evidence_id"], "all_decisions_frozen_before_outcome": bool(arrays["decision_frozen_before_outcome"].all()), "maximum_reset_error": float(arrays["maximum_reset_error"].max()),
        "maximum_live_restore_error": float(arrays["live_restore_error"].max()), "maximum_live_branch_error": float(arrays["live_branch_error"].max()), "round729_outer_blocks_reused": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0,
        "preregistration_sha256": sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json")}
    manifest["tensor_sha256"] = sha256(path); manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
