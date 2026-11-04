from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_task_utility import prospective_task_utility
from src.round680_counterfactual_dataset import canonical_id, sha256


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset_dir", type=Path)
    parser.add_argument("--expected-episodes-per-task", type=int, required=True)
    parser.add_argument("--expected-decisions-per-episode", type=int, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    directory = args.dataset_dir if args.dataset_dir.is_absolute() else root / args.dataset_dir
    manifest_path = directory / "manifest.json"
    tensor_path = directory / "counterfactual-decision-data.npz"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    unsigned = {key: value for key, value in manifest.items() if key != "manifest_id"}
    with np.load(tensor_path, allow_pickle=False) as source:
        arrays = {key: source[key].copy() for key in source.files}
    expected_rows = 3 * args.expected_episodes_per_task * args.expected_decisions_per_episode
    identities = list(zip(arrays["task_id"].tolist(), arrays["episode_index"].tolist()))
    roles_by_episode: dict[tuple[str, int], set[str]] = {}
    for identity, role in zip(identities, arrays["role"].tolist()):
        roles_by_episode.setdefault(identity, set()).add(role)
    utility_error = 0.0
    for index in range(len(arrays["state"])):
        request = ComparisonRequest(
            arrays["state"][index], arrays["node_feature_mask"][index], arrays["edge_index"][index],
            arrays["edge_features"][index], str(arrays["task_id"][index]), 0,
            arrays["previous_action"][index], arrays["candidate_actions"][index],
            arrays["task_geometry"][index], arrays["task_geometry_mask"][index],
        )
        recomputed = prospective_task_utility(arrays["candidate_successor_states"][index][None, ...], request)[0]
        utility_error = max(utility_error, float(np.max(np.abs(recomputed - arrays["candidate_utilities"][index]))))
    expected_shapes = {
        "state": (expected_rows, 4, 31), "node_feature_mask": (expected_rows, 4, 31),
        "edge_index": (expected_rows, 2, 12), "edge_features": (expected_rows, 12, 6),
        "previous_action": (expected_rows, 8), "candidate_actions": (expected_rows, 8, 8),
        "task_geometry": (expected_rows, 6), "task_geometry_mask": (expected_rows, 6),
        "candidate_successor_states": (expected_rows, 8, 4, 31),
        "candidate_utilities": (expected_rows, 8), "candidate_rewards": (expected_rows, 8),
        "candidate_successes": (expected_rows, 8),
    }
    checks = {
        "schema_round_status": manifest.get("schema") == "worldmodel.round680.counterfactual-development-dataset.v1" and manifest.get("round") == 680 and manifest.get("status") == "development_only",
        "manifest_identity": manifest.get("manifest_id") == canonical_id(unsigned),
        "tensor_hash": manifest.get("tensor_sha256") == sha256(tensor_path),
        "expected_task_count": manifest.get("task_count") == 3 and set(arrays["task_id"].tolist()) == set(TASKS),
        "expected_episode_count": manifest.get("episode_count") == 3 * args.expected_episodes_per_task and len(set(identities)) == 3 * args.expected_episodes_per_task,
        "expected_start_state_count": manifest.get("start_state_count") == expected_rows,
        "expected_outcome_count": manifest.get("counterfactual_outcome_count") == expected_rows * 8,
        "declared_campaign_dimensions": manifest.get("episodes_per_task") == args.expected_episodes_per_task and manifest.get("decisions_per_episode") == args.expected_decisions_per_episode,
        "required_array_shapes": all(key in arrays and arrays[key].shape == shape for key, shape in expected_shapes.items()),
        "finite_float_arrays": all(np.isfinite(value).all() for value in arrays.values() if np.issubdtype(value.dtype, np.floating)),
        "boolean_masks": arrays["node_feature_mask"].dtype == np.bool_ and arrays["task_geometry_mask"].dtype == np.bool_ and arrays["candidate_successes"].dtype == np.bool_,
        "eight_unique_candidates_each_state": all(len({row.tobytes() for row in candidates}) == 8 for candidates in arrays["candidate_actions"]),
        "utility_recomputation_within_float32_quantization_bound": utility_error <= 2e-6,
        "branch_reset_bound": float(arrays["maximum_reset_error"].max()) <= 1e-6 and manifest.get("maximum_reset_error", 1) <= 1e-6,
        "live_branch_reproduction": float(arrays["live_branch_error"].max()) <= 1e-5 and manifest.get("maximum_live_branch_error", 1) <= 1e-5,
        "whole_episode_roles": all(len(roles) == 1 for roles in roles_by_episode.values()),
        "role_policy": set(arrays["role"].tolist()) == ({"train", "calibration", "development_test"} if args.expected_episodes_per_task == 16 else {"preflight"}),
        "exact_full_role_counts_or_preflight": manifest.get("role_episode_counts") == ({"train": 36, "calibration": 6, "development_test": 6} if args.expected_episodes_per_task == 16 else {"preflight": 3 * args.expected_episodes_per_task}),
        "no_fresh_or_hardware_boundary_crossed": manifest.get("fresh_g4_roles_opened") is False and manifest.get("hardware_dispatch_count") == 0,
        "array_manifest_shapes_match": manifest.get("array_shapes") == {key: list(value.shape) for key, value in arrays.items()},
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {
        "schema": "worldmodel.round680.counterfactual-dataset-verification.v1",
        "round": 680,
        "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "manifest_id": manifest.get("manifest_id"),
        "maximum_utility_recomputation_error": utility_error,
        "claim_boundary": "dataset integrity only; no trained decision-head or G4 capability claim",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    output = directory / "verification.json"
    output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("status", "checks_passed", "checks_total", "maximum_utility_recomputation_error", "evidence_id")}, indent=2))
    if evidence["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
