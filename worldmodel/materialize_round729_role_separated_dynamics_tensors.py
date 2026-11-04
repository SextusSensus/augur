from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source_dir = root / "data/round729-nested-contact-corpus"
    source_manifest = json.loads((source_dir / "manifest.json").read_text()); source_verification = json.loads((source_dir / "verification.json").read_text()); source_path = source_dir / "counterfactuals.npz"
    if source_verification.get("status") != "passed" or not source_verification.get("fit_tensorization_authorized") or source_manifest.get("tensor_sha256") != sha256(source_path): raise SystemExit("Round729 corpus is not verified")
    with np.load(source_path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(896)}; history = np.zeros((896, 8, 204), dtype=np.float32); lengths = data["step_index"].astype(np.int64) + 1
    query = np.zeros((896, 8, 20), dtype=np.float32); base = np.zeros((896, 8, 124), dtype=np.float32); adapter = FrozenRound676EnsembleAdapter(root)
    for i in range(896):
        for step in range(int(lengths[i])):
            j = lookup.get((int(data["episode_seed"][i]), step))
            if j is None: raise SystemExit("Round729 causal prefix is incomplete")
            history[i, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)])
        query[i] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1)
        base[i] = adapter.predict_members(request_at(data, i)).mean(axis=0).reshape(8, 124)
    target = data["candidate_successor_states"].reshape(896, 8, 124).astype(np.float32); target_mask = np.broadcast_to(data["node_feature_mask"][:, None].reshape(896, 1, 124), target.shape).copy()
    output = root / "data/round729-role-separated-dynamics-tensors"; output.mkdir(parents=True, exist_ok=True); artifacts = {}
    role_blocks = {"fit": [0, 1, 2], "selection": [3], "calibration": [4], "outer_validation": [5, 6]}
    for role, blocks in role_blocks.items():
        selected = np.isin(data["seed_block"], blocks); indices = np.flatnonzero(selected); path = output / f"{role}.npz"
        np.savez_compressed(path, history=history[selected], history_length=lengths[selected], query=query[selected], base_successor=base[selected], target_successor=target[selected], target_mask=target_mask[selected],
            current_state=data["state"][selected], task_geometry=data["task_geometry"][selected], candidate_utilities=data["candidate_utilities"][selected], seed_block=data["seed_block"][selected],
            episode_seed=data["episode_seed"][selected], step_index=data["step_index"][selected], original_index=indices)
        artifacts[role] = {"file": path.name, "sha256": sha256(path), "state_count": int(selected.sum()), "blocks": blocks}
    manifest = {"schema": "worldmodel.round729.role-separated-dynamics-tensors.v1", "round": 729, "status": "complete_pending_independent_verification",
        "source_manifest_id": source_manifest["manifest_id"], "source_verification_evidence_id": source_verification["evidence_id"], "artifacts": artifacts,
        "history_width": 204, "query_width": 20, "successor_width": 124, "maximum_history_length": 8, "outer_validation_separate_artifact": True,
        "preregistration_sha256": sha256(root / "specs/round729_nested_contact_generalization_preregistration.json"), "label_fields_in_inputs": [], "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
