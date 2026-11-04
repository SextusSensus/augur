from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source = root / "data/round738-fresh-evaluation-corpus"; output = root / "data/round738-selection-tensors"; output.mkdir(exist_ok=True); training = json.loads((root / "build-round738-near-tie-repair/training-verification.json").read_text()); corpus = json.loads((source / "verification.json").read_text()); source_manifest = json.loads((source / "manifest.json").read_text())
    if training.get("status") != "passed" or corpus.get("status") != "passed" or not training.get("fresh_selection_materialization_authorized") or not corpus.get("selection_tensorization_authorized"): raise SystemExit("Round738 selection tensorization is not authorized")
    with np.load(source / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    indices = np.flatnonzero(data["seed_block"] == 0); lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(256)}; history = np.zeros((128, 8, 204), np.float32); lengths = data["step_index"][indices] + 1; query = np.zeros((128, 8, 20), np.float32); base = np.zeros((128, 8, 124), np.float32); adapter = FrozenRound676EnsembleAdapter(root)
    for local, i in enumerate(indices):
        for step in range(int(lengths[local])):
            j = lookup[(int(data["episode_seed"][i]), step)]; history[local, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)]); query[local] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1); base[local] = adapter.predict_members(request_at(data, int(i))).mean(0).reshape(8, 124)
    target = data["candidate_successor_states"][indices].reshape(128, 8, 124); mask = np.broadcast_to(data["node_feature_mask"][indices, None].reshape(128, 1, 124), target.shape).copy(); path = output / "selection.npz"; np.savez_compressed(path, history=history, history_length=lengths, query=query, base_successor=base, target_successor=target, target_mask=mask, target_utility=data["candidate_utilities"][indices], target_success=data["candidate_successes"][indices], episode_seed=data["episode_seed"][indices], step_index=data["step_index"][indices], seed_block=data["seed_block"][indices], original_index=indices)
    manifest = {"schema": "worldmodel.round738.selection-tensors.v1", "round": 738, "status": "complete_pending_independent_verification", "source_manifest_id": source_manifest["manifest_id"], "source_verification_evidence_id": corpus["evidence_id"], "training_verification_evidence_id": training["evidence_id"], "selection_artifact_sha256": sha256(path), "state_count": 128, "selection_block": 0, "accessed_roles": ["selection"], "calibration_opened": False, "outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
