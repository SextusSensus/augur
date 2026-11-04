from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; output = root / "data/round730-new-outer-dynamics-tensors"; source = root / "data/round730-new-outer-corpus"; manifest = json.loads((output / "manifest.json").read_text()); stored_id = manifest.pop("manifest_id"); source_manifest = json.loads((source / "manifest.json").read_text()); source_verification = json.loads((source / "verification.json").read_text())
    with np.load(output / "outer.npz", allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
    with np.load(source / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(256)}; history = np.zeros((256, 8, 204), dtype=np.float32); query = np.zeros((256, 8, 20), dtype=np.float32); base = np.zeros((256, 8, 124), dtype=np.float32); adapter = FrozenRound676EnsembleAdapter(root)
    for i in range(256):
        for step in range(int(data["step_index"][i]) + 1):
            j = lookup[(int(data["episode_seed"][i]), step)]; history[i, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)]); query[i] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1); base[i] = adapter.predict_members(request_at(data, i)).mean(0).reshape(8, 124)
    target = data["candidate_successor_states"].reshape(256, 8, 124); mask = np.broadcast_to(data["node_feature_mask"][:, None].reshape(256, 1, 124), target.shape)
    checks = {"schema_status": manifest.get("schema") == "worldmodel.round730.new-outer-dynamics-tensors.v1" and manifest.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(manifest), "tensor_hash": manifest.get("tensor_sha256") == sha256(output / "outer.npz"),
        "source_bound": manifest.get("source_manifest_id") == source_manifest.get("manifest_id") and manifest.get("source_verification_evidence_id") == source_verification.get("evidence_id") and source_verification.get("status") == "passed", "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"),
        "inventory": saved["history"].shape == (256, 8, 204) and saved["query"].shape == (256, 8, 20) and saved["target_successor"].shape == (256, 8, 124), "history_exact": np.array_equal(saved["history"], history) and np.array_equal(saved["history_length"], data["step_index"] + 1),
        "query_exact": np.array_equal(saved["query"], query), "analytic_base_exact": np.array_equal(saved["base_successor"], base), "targets_exact": np.array_equal(saved["target_successor"], target) and np.array_equal(saved["target_mask"], mask) and np.array_equal(saved["candidate_utilities"], data["candidate_utilities"]),
        "input_firewall": manifest.get("label_fields_in_inputs") == [], "acceptance_hardware_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round730.new-outer-dynamics-tensors-verification.v1", "round": 730, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id,
        "one_use_outer_evaluation_authorized": all(checks.values()), "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
