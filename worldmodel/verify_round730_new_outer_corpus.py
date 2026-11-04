from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round730-new-outer-corpus"; path = directory / "counterfactuals.npz"; manifest = json.loads((directory / "manifest.json").read_text()); stored_id = manifest.pop("manifest_id"); calibration = json.loads((root / "build-round730-probabilistic-ensemble/calibration-freeze.json").read_text()); verification = json.loads((root / "build-round730-probabilistic-ensemble/calibration-verification.json").read_text())
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    utilities = np.stack([prospective_task_utility(data["candidate_successor_states"][i:i + 1], request_at(data, i))[0] for i in range(256)]).astype(np.float32); blocks = []
    for block, base in enumerate((730500, 730600)):
        selected = data["seed_block"] == block; blocks.append(bool(int(selected.sum()) == 128 and set(data["episode_seed"][selected].tolist()) == set(range(base, base + 16)) and set(data["step_index"][selected].tolist()) == set(range(8))))
    checks = {"schema_status": manifest.get("schema") == "worldmodel.round730.new-outer-corpus.v1" and manifest.get("status") == "collection_complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(manifest), "tensor_hash": manifest.get("tensor_sha256") == sha256(path),
        "calibration_bound": manifest.get("calibration_freeze_id") == calibration.get("freeze_id") and manifest.get("calibration_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed",
        "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"), "inventory": data["state"].shape == (256, 4, 31) and data["candidate_successor_states"].shape == (256, 8, 4, 31) and manifest.get("counterfactual_transition_count") == 2048,
        "block_zero": blocks[0], "block_one": blocks[1], "outer_roles": set(data["role"].tolist()) == {"outer_validation"}, "decisions_frozen": bool(data["decision_frozen_before_outcome"].all()),
        "exact_replay": bool(np.max(data["maximum_reset_error"]) == np.max(data["live_restore_error"]) == np.max(data["live_branch_error"]) == 0), "utilities_recomputed": np.array_equal(utilities, data["candidate_utilities"]),
        "old_outer_firewall": manifest.get("round729_outer_blocks_reused") is False, "acceptance_hardware_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round730.new-outer-corpus-verification.v1", "round": 730, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id,
        "outer_tensorization_authorized": all(checks.values()), "model_evaluation_permission": "forbidden_until_tensor_verification", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (directory / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
