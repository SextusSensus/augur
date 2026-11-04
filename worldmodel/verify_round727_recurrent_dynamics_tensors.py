from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; output = root / "data/round727-recurrent-dynamics-tensors"
    source_dir = root / "data/round725-multidomain-contact-corpus"; result = json.loads((output / "manifest.json").read_text())
    stored_id = result.pop("manifest_id"); source_manifest = json.loads((source_dir / "manifest.json").read_text())
    source_verification = json.loads((source_dir / "verification.json").read_text())
    with np.load(output / "tensors.npz", allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
    with np.load(source_dir / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(576)}
    expected_history = np.zeros((576, 8, 204), dtype=np.float32); expected_query = np.zeros((576, 8, 20), dtype=np.float32)
    expected_base = np.zeros((576, 8, 124), dtype=np.float32); adapter = FrozenRound676EnsembleAdapter(root); causal = True
    for i in range(576):
        length = int(data["step_index"][i]) + 1; seed = int(data["episode_seed"][i])
        for step in range(length):
            j = lookup.get((seed, step)); causal &= j is not None and step <= int(data["step_index"][i])
            if j is not None:
                expected_history[i, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)])
        expected_query[i] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1)
        expected_base[i] = adapter.predict_members(request_at(data, i)).mean(axis=0).reshape(8, 124)
    expected_target = data["candidate_successor_states"].reshape(576, 8, 124)
    expected_mask = np.broadcast_to(data["node_feature_mask"][:, None].reshape(576, 1, 124), expected_target.shape)
    checks = {
        "schema_status": result.get("schema") == "worldmodel.round727.recurrent-dynamics-tensors.v1" and result.get("status") == "complete_pending_independent_verification",
        "manifest_identity": stored_id == canonical_id(result), "tensor_hash": result.get("tensor_sha256") == sha256(output / "tensors.npz"),
        "source_identity": result.get("source_manifest_id") == source_manifest.get("manifest_id") and result.get("source_verification_evidence_id") == source_verification.get("evidence_id"),
        "source_verified": source_verification.get("status") == "passed" and source_verification.get("checks_passed") == source_verification.get("checks_total"),
        "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round727_recurrent_structured_dynamics_preregistration.json"),
        "inventory": saved["history"].shape == (576, 8, 204) and saved["query"].shape == (576, 8, 20) and saved["target_successor"].shape == (576, 8, 124),
        "causal_prefixes": causal and np.array_equal(saved["history_length"], data["step_index"] + 1) and np.array_equal(saved["history"], expected_history),
        "query_recomputed": np.array_equal(saved["query"], expected_query), "analytic_successor_recomputed": np.array_equal(saved["base_successor"], expected_base),
        "target_recomputed": np.array_equal(saved["target_successor"], expected_target), "mask_recomputed": np.array_equal(saved["target_mask"], expected_mask),
        "partition_identity": np.array_equal(saved["domain_id"], data["domain_id"]) and set(saved["role"].tolist()) == {"train"},
        "input_firewall": result.get("label_fields_in_inputs") == [] and result.get("actual_successors_in_inputs") is False,
        "acceptance_firewall": result.get("round684_seeds_opened") is False and result.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {
        "schema": "worldmodel.round727.recurrent-dynamics-tensors-verification.v1", "round": 727,
        "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks),
        "checks": checks, "manifest_id": stored_id, "training_authorized": all(checks.values()), "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
