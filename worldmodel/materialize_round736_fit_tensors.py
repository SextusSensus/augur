from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source = root / "data/round736-fresh-development-corpus"; output = root / "data/round736-factorized-fit-tensors"; output.mkdir(parents=True, exist_ok=True)
    source_manifest = json.loads((source / "manifest.json").read_text()); source_verification = json.loads((source / "verification.json").read_text()); source_path = source / "counterfactuals.npz"
    if source_verification.get("status") != "passed" or not source_verification.get("fit_tensorization_authorized") or source_manifest.get("tensor_sha256") != sha256(source_path): raise SystemExit("Round736 corpus is not verified")
    with np.load(source_path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    fit = np.isin(data["seed_block"], [0, 1, 2]); indices = np.flatnonzero(fit); lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(640)}; count = len(indices)
    history = np.zeros((count, 8, 204), dtype=np.float32); lengths = data["step_index"][indices].astype(np.int64) + 1; query = np.zeros((count, 8, 20), dtype=np.float32); base = np.zeros((count, 8, 124), dtype=np.float32); adapter = FrozenRound676EnsembleAdapter(root)
    for local, i in enumerate(indices):
        for step in range(int(lengths[local])):
            j = lookup[(int(data["episode_seed"][i]), step)]; history[local, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)]); query[local] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1); base[local] = adapter.predict_members(request_at(data, int(i))).mean(axis=0).reshape(8, 124)
    target = data["candidate_successor_states"][indices].reshape(count, 8, 124).astype(np.float32); mask = np.broadcast_to(data["node_feature_mask"][indices, None].reshape(count, 1, 124), target.shape).copy(); path = output / "fit.npz"
    np.savez_compressed(path, history=history, history_length=lengths, query=query, base_successor=base, target_successor=target, target_mask=mask, target_utility=data["candidate_utilities"][indices].astype(np.float32), target_reward=data["candidate_rewards"][indices].astype(np.float32), target_success=data["candidate_successes"][indices].astype(np.float32), episode_seed=data["episode_seed"][indices], step_index=data["step_index"][indices], seed_block=data["seed_block"][indices], original_index=indices)
    manifest = {"schema": "worldmodel.round736.factorized-fit-tensors.v1", "round": 736, "status": "complete_pending_independent_verification", "source_manifest_id": source_manifest["manifest_id"], "source_verification_evidence_id": source_verification["evidence_id"], "fit_artifact_sha256": sha256(path), "state_count": count, "history_width": 204, "query_width": 20, "successor_width": 124, "maximum_history_length": 8, "fit_blocks": [0, 1, 2], "accessed_roles": ["fit"], "selection_opened": False, "calibration_opened": False, "outer_collected": False, "label_fields_in_inputs": [], "preregistration_sha256": sha256(root / "specs/round736_factorized_recurrent_belief_value_preregistration.json"), "round684_seeds_opened": False, "hardware_dispatch_count": 0}; manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
