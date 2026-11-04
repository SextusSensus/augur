from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; output = root / "data/round729-role-separated-dynamics-tensors"; source_dir = root / "data/round729-nested-contact-corpus"
    manifest = json.loads((output / "manifest.json").read_text()); stored_id = manifest.pop("manifest_id"); source_manifest = json.loads((source_dir / "manifest.json").read_text()); source_verification = json.loads((source_dir / "verification.json").read_text())
    with np.load(source_dir / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(896)}; adapter = FrozenRound676EnsembleAdapter(root); role_checks = {}; all_indices = []
    role_blocks = {"fit": [0, 1, 2], "selection": [3], "calibration": [4], "outer_validation": [5, 6]}
    for role, blocks in role_blocks.items():
        artifact = manifest["artifacts"][role]; path = output / artifact["file"]
        with np.load(path, allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
        indices = np.flatnonzero(np.isin(data["seed_block"], blocks)); all_indices.extend(indices.tolist()); count = len(indices); expected_history = np.zeros((count, 8, 204), dtype=np.float32); expected_query = np.zeros((count, 8, 20), dtype=np.float32); expected_base = np.zeros((count, 8, 124), dtype=np.float32)
        for local, i in enumerate(indices):
            for step in range(int(data["step_index"][i]) + 1):
                j = lookup[(int(data["episode_seed"][i]), step)]; expected_history[local, step] = np.concatenate([data["state"][j].reshape(-1), data["edge_features"][j].reshape(-1), data["previous_action"][j]])
            geometry = np.concatenate([data["task_geometry"][i], data["task_geometry_mask"][i].astype(np.float32)]); expected_query[local] = np.concatenate([data["candidate_actions"][i], np.broadcast_to(geometry, (8, 12))], axis=1)
            expected_base[local] = adapter.predict_members(request_at(data, int(i))).mean(axis=0).reshape(8, 124)
        expected_target = data["candidate_successor_states"][indices].reshape(count, 8, 124); expected_mask = np.broadcast_to(data["node_feature_mask"][indices, None].reshape(count, 1, 124), expected_target.shape)
        role_checks[role] = bool(sha256(path) == artifact["sha256"] and artifact["state_count"] == count and artifact["blocks"] == blocks and np.array_equal(saved["original_index"], indices)
            and np.array_equal(saved["history"], expected_history) and np.array_equal(saved["history_length"], data["step_index"][indices] + 1) and np.array_equal(saved["query"], expected_query)
            and np.array_equal(saved["base_successor"], expected_base) and np.array_equal(saved["target_successor"], expected_target) and np.array_equal(saved["target_mask"], expected_mask)
            and np.array_equal(saved["candidate_utilities"], data["candidate_utilities"][indices]) and np.array_equal(saved["seed_block"], data["seed_block"][indices]))
    checks = {"schema_status": manifest.get("schema") == "worldmodel.round729.role-separated-dynamics-tensors.v1" and manifest.get("status") == "complete_pending_independent_verification",
        "manifest_identity": stored_id == canonical_id(manifest), "source_identity": manifest.get("source_manifest_id") == source_manifest.get("manifest_id") and manifest.get("source_verification_evidence_id") == source_verification.get("evidence_id"),
        "source_verified": source_verification.get("status") == "passed" and source_verification.get("checks_passed") == source_verification.get("checks_total") == 15,
        "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round729_nested_contact_generalization_preregistration.json"),
        "fit_exact": role_checks["fit"], "selection_exact": role_checks["selection"], "calibration_exact": role_checks["calibration"], "outer_exact": role_checks["outer_validation"],
        "partition_complete_disjoint": len(all_indices) == len(set(all_indices)) == 896 and set(all_indices) == set(range(896)),
        "role_files_distinct": len({item["sha256"] for item in manifest["artifacts"].values()}) == 4,
        "outer_separate": manifest.get("outer_validation_separate_artifact") is True and manifest["artifacts"]["outer_validation"]["file"] == "outer_validation.npz",
        "input_firewall": manifest.get("label_fields_in_inputs") == [], "acceptance_hardware_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round729.role-separated-dynamics-tensors-verification.v1", "round": 729, "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "fit_selection_calibration_authorized": all(checks.values()),
        "outer_validation_permission": "forbidden_until_selection_and_calibration_freeze_verified", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
