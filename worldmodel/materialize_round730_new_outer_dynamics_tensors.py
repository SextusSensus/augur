from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source = root / "data/round730-new-outer-corpus"; manifest = json.loads((source / "manifest.json").read_text()); verification = json.loads((source / "verification.json").read_text()); path = source / "counterfactuals.npz"
    if verification.get("status") != "passed" or not verification.get("outer_tensorization_authorized") or manifest.get("tensor_sha256") != sha256(path): raise SystemExit("Round730 outer corpus is not verified")
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(256)}; history = np.zeros((256, 8, 204), dtype=np.float32); lengths = data["step_index"] + 1; query = np.zeros((256, 8, 20), dtype=np.float32); base = np.zeros((256, 8, 124), dtype=np.float32); adapter = FrozenRound676EnsembleAdapter(root)
    for i in range(256):
        for step in range(int(lengths[i])):
            j = lookup[(int(data["episode_seed"][i]), step)]; history[i, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)]); query[i] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1); base[i] = adapter.predict_members(request_at(data, i)).mean(0).reshape(8, 124)
    target = data["candidate_successor_states"].reshape(256, 8, 124); mask = np.broadcast_to(data["node_feature_mask"][:, None].reshape(256, 1, 124), target.shape).copy(); output = root / "data/round730-new-outer-dynamics-tensors"; output.mkdir(parents=True, exist_ok=True); tensor = output / "outer.npz"
    np.savez_compressed(tensor, history=history, history_length=lengths, query=query, base_successor=base, target_successor=target, target_mask=mask, current_state=data["state"], task_geometry=data["task_geometry"], candidate_utilities=data["candidate_utilities"], seed_block=data["seed_block"], episode_seed=data["episode_seed"], step_index=data["step_index"])
    result = {"schema": "worldmodel.round730.new-outer-dynamics-tensors.v1", "round": 730, "status": "complete_pending_independent_verification", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"], "state_count": 256,
        "history_shape": [256, 8, 204], "query_shape": [256, 8, 20], "successor_shape": [256, 8, 124], "causal_prefix_only": True, "label_fields_in_inputs": [], "round684_seeds_opened": False, "hardware_dispatch_count": 0, "preregistration_sha256": sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json")}
    result["tensor_sha256"] = sha256(tensor); result["manifest_id"] = canonical_id(result); (output / "manifest.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
