from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source = root / "data/round736-fresh-development-corpus"; output = root / "data/round736-factorized-fit-tensors"; report = json.loads((output / "manifest.json").read_text()); stored_id = report.pop("manifest_id"); path = output / "fit.npz"
    source_manifest = json.loads((source / "manifest.json").read_text()); source_verification = json.loads((source / "verification.json").read_text())
    with np.load(source / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    with np.load(path, allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
    indices = np.flatnonzero(np.isin(data["seed_block"], [0, 1, 2])); lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(640)}; history = np.zeros((384, 8, 204), dtype=np.float32); query = np.zeros((384, 8, 20), dtype=np.float32); base = np.zeros((384, 8, 124), dtype=np.float32); adapter = FrozenRound676EnsembleAdapter(root)
    for local, i in enumerate(indices):
        for step in range(int(data["step_index"][i]) + 1):
            j = lookup[(int(data["episode_seed"][i]), step)]; history[local, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
        geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)]); query[local] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1); base[local] = adapter.predict_members(request_at(data, int(i))).mean(axis=0).reshape(8, 124)
    target = data["candidate_successor_states"][indices].reshape(384, 8, 124); mask = np.broadcast_to(data["node_feature_mask"][indices, None].reshape(384, 1, 124), target.shape)
    checks = {"schema_status": report.get("schema") == "worldmodel.round736.factorized-fit-tensors.v1" and report.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(report), "source_bound": report.get("source_manifest_id") == source_manifest.get("manifest_id") and report.get("source_verification_evidence_id") == source_verification.get("evidence_id") and source_verification.get("status") == "passed", "artifact_hash": report.get("fit_artifact_sha256") == sha256(path), "inventory": report.get("state_count") == 384 and saved["history"].shape == (384, 8, 204) and saved["query"].shape == (384, 8, 20) and saved["target_successor"].shape == (384, 8, 124), "history_exact": np.array_equal(saved["history"], history) and np.array_equal(saved["history_length"], data["step_index"][indices] + 1), "query_and_base_exact": np.array_equal(saved["query"], query) and np.array_equal(saved["base_successor"], base), "targets_exact": np.array_equal(saved["target_successor"], target) and np.array_equal(saved["target_mask"], mask) and np.array_equal(saved["target_utility"], data["candidate_utilities"][indices]) and np.array_equal(saved["target_reward"], data["candidate_rewards"][indices]) and np.array_equal(saved["target_success"], data["candidate_successes"][indices]), "indices_and_blocks_exact": np.array_equal(saved["original_index"], indices) and set(saved["seed_block"].tolist()) == {0, 1, 2}, "finite": bool(all(np.isfinite(saved[key]).all() for key in ("history", "query", "base_successor", "target_successor", "target_utility", "target_reward", "target_success"))), "input_firewall": report.get("label_fields_in_inputs") == [], "role_firewall": report.get("accessed_roles") == ["fit"] and report.get("selection_opened") is False and report.get("calibration_opened") is False and report.get("outer_collected") is False, "preregistration": report.get("preregistration_sha256") == sha256(root / "specs/round736_factorized_recurrent_belief_value_preregistration.json"), "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round736.factorized-fit-tensors-verification.v1", "round": 736, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "fit_training_authorized": all(checks.values()), "selection_permission": "sealed", "calibration_permission": "sealed", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
