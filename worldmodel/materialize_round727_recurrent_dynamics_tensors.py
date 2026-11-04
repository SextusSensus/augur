from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def request_at(data: dict[str, np.ndarray], i: int) -> ComparisonRequest:
    return ComparisonRequest(data["state"][i], data["node_feature_mask"][i], data["edge_index"][i],
        data["edge_features"][i], str(data["task_id"][i]), 0, data["previous_action"][i],
        data["candidate_actions"][i], data["task_geometry"][i], data["task_geometry_mask"][i])


def main() -> None:
    root = Path(__file__).resolve().parent; source_dir = root / "data/round725-multidomain-contact-corpus"
    manifest = json.loads((source_dir / "manifest.json").read_text()); verification = json.loads((source_dir / "verification.json").read_text())
    source_path = source_dir / "counterfactuals.npz"
    if verification.get("status") != "passed" or manifest.get("tensor_sha256") != sha256(source_path):
        raise SystemExit("Round725 corpus is not verified")
    with np.load(source_path, allow_pickle=False) as archive:
        data = {key: archive[key].copy() for key in archive.files}
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(576)}
    history = np.zeros((576, 8, 204), dtype=np.float32); lengths = data["step_index"].astype(np.int64) + 1
    query = np.zeros((576, 8, 20), dtype=np.float32); base_successor = np.zeros((576, 8, 124), dtype=np.float32)
    adapter = FrozenRound676EnsembleAdapter(root)
    for i in range(576):
        length = int(lengths[i]); seed = int(data["episode_seed"][i])
        for step in range(length):
            j = lookup.get((seed, step))
            if j is None:
                raise SystemExit("causal history prefix is incomplete")
            history[i, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)])
        query[i] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1)
        base_successor[i] = adapter.predict_members(request_at(data, i)).mean(axis=0).reshape(8, 124)
    target = data["candidate_successor_states"].reshape(576, 8, 124).astype(np.float32)
    target_mask = np.broadcast_to(data["node_feature_mask"][:, None].reshape(576, 1, 124), target.shape).copy()
    if not (history.shape == (576, 8, 204) and query.shape == (576, 8, 20) and np.isfinite(base_successor).all()):
        raise SystemExit("Round727 tensor inventory differs")
    output = root / "data/round727-recurrent-dynamics-tensors"; output.mkdir(parents=True, exist_ok=True); tensor_path = output / "tensors.npz"
    np.savez_compressed(tensor_path, history=history, history_length=lengths, query=query, base_successor=base_successor,
        target_successor=target, target_mask=target_mask, domain_id=data["domain_id"].astype(np.int64),
        episode_seed=data["episode_seed"].astype(np.int64), step_index=data["step_index"].astype(np.int64), role=data["role"])
    result = {"schema": "worldmodel.round727.recurrent-dynamics-tensors.v1", "round": 727,
        "status": "complete_pending_independent_verification", "state_count": 576, "transition_count": 4608,
        "history_shape": [576, 8, 204], "query_shape": [576, 8, 20], "successor_shape": [576, 8, 124],
        "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"],
        "preregistration_sha256": sha256(root / "specs/round727_recurrent_structured_dynamics_preregistration.json"),
        "maximum_history_length": 8, "causal_prefix_only": True,
        "label_fields_in_inputs": [], "actual_successors_in_inputs": False, "round684_seeds_opened": False,
        "hardware_dispatch_count": 0}
    result["tensor_sha256"] = sha256(tensor_path); result["manifest_id"] = canonical_id(result)
    (output / "manifest.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
