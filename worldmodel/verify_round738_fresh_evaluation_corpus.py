from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round738-fresh-evaluation-corpus"; path = directory / "counterfactuals.npz"; report = json.loads((directory / "manifest.json").read_text()); stored_id = report.pop("manifest_id")
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    seed_ok = role_ok = grid_ok = True
    for block, (base, role) in enumerate(((738300, "selection"), (738400, "calibration"))):
        selected = data["seed_block"] == block; seed_ok &= set(data["episode_seed"][selected].tolist()) == set(range(base, base + 16)); role_ok &= set(data["role"][selected].tolist()) == {role}; grid_ok &= int(selected.sum()) == 128 and set(data["step_index"][selected].tolist()) == set(range(8))
    utility = np.stack([prospective_task_utility(data["candidate_successor_states"][i:i + 1], request_at(data, i))[0] for i in range(256)]).astype(np.float32)
    checks = {"schema_status": report.get("schema") == "worldmodel.round738.fresh-evaluation-corpus.v1" and report.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(report), "tensor_hash": report.get("tensor_sha256") == sha256(path), "preregistration": report.get("preregistration_sha256") == sha256(root / "specs/round738_near_tie_ranking_repair_preregistration.json"), "inventory": data["state"].shape == (256, 4, 31) and data["candidate_successor_states"].shape == (256, 8, 4, 31) and report.get("counterfactual_transition_count") == 2048, "block_seed_boundaries": seed_ok, "block_role_boundaries": role_ok, "episode_step_grid": grid_ok, "decision_frozen": bool(data["decision_frozen_before_outcome"].all()), "exact_replay": bool(np.max(data["maximum_reset_error"]) == np.max(data["live_restore_error"]) == np.max(data["live_branch_error"]) == 0), "utilities_recomputed": np.array_equal(utility, data["candidate_utilities"]), "finite": bool(all(np.isfinite(data[key]).all() for key in ("state", "candidate_actions", "candidate_successor_states", "candidate_utilities"))), "old_role_firewall": report.get("round736_records_used") is False and report.get("outer_collected") is False, "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round738.fresh-evaluation-corpus-verification.v1", "round": 738, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "selection_tensorization_authorized": all(checks.values()), "calibration_status": "sealed", "outer_status": "uncollected", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (directory / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
