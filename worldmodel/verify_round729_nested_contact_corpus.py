from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round729-nested-contact-corpus"; path = directory / "counterfactuals.npz"
    manifest = json.loads((directory / "manifest.json").read_text()); stored_id = manifest.pop("manifest_id")
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    roles = ("fit", "fit", "fit", "selection", "calibration", "outer_validation", "outer_validation"); expected_counts = {"fit": 384, "selection": 128, "calibration": 128, "outer_validation": 256}
    recomputed_utilities = np.stack([prospective_task_utility(data["candidate_successor_states"][i:i + 1], request_at(data, i))[0] for i in range(896)]).astype(np.float32)
    seed_ok = True; role_ok = True; episode_grid_ok = True
    for block, (seed_base, role) in enumerate(zip(range(729000, 729700, 100), roles)):
        selected = data["seed_block"] == block; seeds = set(data["episode_seed"][selected].tolist()); seed_ok &= seeds == set(range(seed_base, seed_base + 16))
        role_ok &= set(data["role"][selected].tolist()) == {role}; episode_grid_ok &= int(selected.sum()) == 128 and set(data["step_index"][selected].tolist()) == set(range(8))
    checks = {"schema_status": manifest.get("schema") == "worldmodel.round729.nested-contact-corpus.v1" and manifest.get("status") == "complete_pending_independent_verification",
        "manifest_identity": stored_id == canonical_id(manifest), "tensor_hash": manifest.get("tensor_sha256") == sha256(path),
        "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round729_nested_contact_generalization_preregistration.json"),
        "inventory": data["state"].shape == (896, 4, 31) and data["candidate_successor_states"].shape == (896, 8, 4, 31) and manifest.get("counterfactual_transition_count") == 7168,
        "block_seed_boundaries": seed_ok, "block_role_boundaries": role_ok, "episode_step_grid": episode_grid_ok,
        "role_counts": {role: int(np.sum(data["role"] == role)) for role in set(data["role"].tolist())} == expected_counts,
        "decision_frozen": bool(data["decision_frozen_before_outcome"].all()) and manifest.get("all_decisions_frozen_before_outcome") is True,
        "exact_replay": bool(np.max(data["maximum_reset_error"]) == np.max(data["live_restore_error"]) == np.max(data["live_branch_error"]) == 0),
        "utilities_recomputed": np.array_equal(recomputed_utilities, data["candidate_utilities"]),
        "finite_physical_tensors": bool(all(np.isfinite(data[key]).all() for key in ("state", "edge_features", "previous_action", "candidate_actions", "candidate_successor_states", "candidate_utilities"))),
        "old_development_firewall": manifest.get("round725_through_round728_records_used") is False,
        "acceptance_hardware_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round729.nested-contact-corpus-verification.v1", "round": 729,
        "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "manifest_id": stored_id, "fit_tensorization_authorized": all(checks.values()), "outer_validation_status": "sealed_unopened_for_modeling", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (directory / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
