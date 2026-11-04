from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    directory = root / "data/round683-on-policy-counterfactuals"
    manifest_path, tensor_path = directory / "manifest.json", directory / "counterfactuals.npz"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    with np.load(tensor_path, allow_pickle=False) as data:
        arrays = {key: data[key] for key in data.files}
    expected_seeds = {
        *(range(683000, 683032)), *(range(693000, 693032)), *(range(703000, 703032))
    }
    actual_seeds = set(map(int, np.unique(arrays["episode_seed"])))
    excluded = {
        *(range(681000, 681030)), *(range(691000, 691030)), *(range(701000, 701030)),
        *(range(682000, 682030)), *(range(692000, 692030)), *(range(702000, 702030)),
        *(range(684000, 684030)), *(range(694000, 694030)), *(range(704000, 704030)),
    }
    unsigned = {k: v for k, v in manifest.items() if k not in ("manifest_id", "tensor_sha256")}
    checks = {
        "schema_status": manifest.get("schema") == "worldmodel.round683.on-policy-counterfactual-dataset.v1" and manifest.get("status") == "development_only_complete",
        "tensor_identity": manifest.get("tensor_sha256") == sha256(tensor_path),
        "manifest_identity": manifest.get("manifest_id") == canonical_id(unsigned),
        "state_inventory": arrays["state"].shape[0] == 768 and manifest.get("start_state_count") == 768,
        "candidate_inventory": arrays["candidate_actions"].shape[:2] == (768, 8) and manifest.get("counterfactual_outcome_count") == 6144,
        "task_inventory": set(arrays["task_id"].tolist()) == {"PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"},
        "seed_inventory": actual_seeds == expected_seeds,
        "excluded_and_fresh_seeds_absent": actual_seeds.isdisjoint(excluded),
        "whole_episode_roles": all(len(set(arrays["role"][arrays["episode_seed"] == seed].tolist())) == 1 for seed in expected_seeds),
        "role_counts": {role: int(np.sum(arrays["role"] == role)) for role in ("train", "calibration", "development_test")} == {"train": 576, "calibration": 96, "development_test": 96},
        "step_inventory": set(map(int, np.unique(arrays["step_index"]))) == set(range(8)),
        "selected_indices_valid": bool(np.all((arrays["exploration_index"] >= 0) & (arrays["exploration_index"] < 8))),
        "all_decisions_preoutcome": bool(np.all(arrays["decision_frozen_before_outcome"])),
        "counterfactuals_finite": bool(np.isfinite(arrays["candidate_successor_states"]).all() and np.isfinite(arrays["candidate_utilities"]).all()),
        "candidate_reset_exact": float(np.max(arrays["maximum_reset_error"])) == 0.0,
        "live_restore_exact": float(np.max(arrays["live_restore_error"])) == 0.0,
        "selected_live_branch_exact": float(np.max(arrays["live_branch_error"])) == 0.0,
        "trajectory_policy_bound": manifest.get("trajectory_policy_artifact_id") == "83208f32f73f9e1a9181b6ccf8e17da8698a0c942278c0b6f2e220640a0ca440",
        "fresh_roles_unopened": manifest.get("fresh_684_seeds_opened") is False,
        "no_hardware": manifest.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {
        "schema": "worldmodel.round683.on-policy-dataset-verification.v1", "round": 683,
        "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "manifest_id": manifest.get("manifest_id"), "tensor_sha256": manifest.get("tensor_sha256"),
        "fresh_acceptance_seeds_opened": False,
    }
    evidence["evidence_id"] = canonical_id(evidence)
    (directory / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__":
    main()
