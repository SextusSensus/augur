from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import TASKS
from src.round678_fresh_simulator_collector import (
    candidate_actions,
    collect_episode,
    consume_collection_authorization,
    historical_reset_seeds,
    mani_skill_revision,
)
from src.round678_protected_comparison_custody import canonical_id, sha256, validate_fresh_input_package


ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "specs/round678_fresh_simulator_collection.json"
CORE = ROOT / "src/round678_fresh_simulator_collector.py"
TRAINING_TENSOR = ROOT / "data/round678-development-training/training-tensors.npz"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--public-output", type=Path, required=True)
    parser.add_argument("--custodian-output", type=Path, required=True)
    args = parser.parse_args()
    if args.public_output.exists() or args.custodian_output.exists() or args.public_output.resolve() == args.custodian_output.resolve():
        raise FileExistsError("collection outputs must be distinct and new")
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    revision = mani_skill_revision()
    revision_id = canonical_id(revision)
    expected = {"runner_sha256": sha256(Path(__file__)), "collector_core_sha256": sha256(CORE), "collection_spec_sha256": sha256(SPEC), "training_tensor_sha256": sha256(TRAINING_TENSOR), "simulator_revision_id": revision_id, "episode_count": 90, "candidate_count": 8, "seed_base": spec["seed_schedule"]["base"]}
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    args.public_output.mkdir(parents=True)
    args.custodian_output.mkdir(parents=True)
    receipt = consume_collection_authorization(authorization, args.public_output / "collection-consumption-receipt.json", expected)
    historical = historical_reset_seeds(ROOT)
    scheduled = [spec["seed_schedule"]["base"] + 100 * task_index + local for task_index in range(3) for local in range(30)]
    if len(set(scheduled)) != 90 or set(scheduled) & historical:
        raise ValueError("fresh seed schedule overlaps historical reset seeds")
    episodes, outcomes, maximum_reset_error = [], [], 0.0
    for task_index, task in enumerate(TASKS):
        for local in range(30):
            seed = spec["seed_schedule"]["base"] + 100 * task_index + local
            candidates = candidate_actions(TRAINING_TENSOR, task_index, local, base_seed=spec["seed_schedule"]["base"])
            public, held, reset_error = collect_episode(task, seed, candidates)
            maximum_reset_error = max(maximum_reset_error, reset_error)
            identity = f"round678-{task}-{seed}"
            request_path = args.public_output / "requests" / f"{task_index}-{local:02d}.npz"
            request_path.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(request_path, **public)
            episodes.append({"episode_identity": identity, "task_id": task, "reset_identity": f"seed-{seed}", "request_path": str(request_path.relative_to(args.public_output)).replace("\\", "/"), "request_sha256": sha256(request_path)})
            outcomes.append({"episode_identity": identity, "request_sha256": sha256(request_path), **held})
    manifest = {"schema": "worldmodel.round678.fresh-comparison-inputs.v1", "round": 678, "role": "protected_comparison", "source_revision": revision, "source_revision_sha256": revision_id, "round676_overlap_count": 0, "episode_count": 90, "episodes": episodes}
    custody = validate_fresh_input_package(args.public_output, manifest)
    (args.public_output / "fresh-input-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    held_package = {"schema": "worldmodel.round678.opened-candidate-outcomes.v1", "round": 678, "episodes": outcomes}
    held_path = args.custodian_output / "candidate-outcomes.json"
    held_path.write_text(json.dumps(held_package, separators=(",", ":")) + "\n", encoding="utf-8")
    summary = {"schema": "worldmodel.round678.fresh-simulator-collection-summary.v1", "round": 678, "receipt_id": receipt["receipt_id"], "input_custody_id": custody["custody_id"], "episode_count": 90, "candidate_branch_count": 720, "maximum_complete_reset_state_abs_error": maximum_reset_error, "historical_seed_overlap_count": 0, "public_manifest_sha256": sha256(args.public_output / "fresh-input-manifest.json"), "held_outcome_sha256": sha256(held_path), "held_outcome_written_only_to_distinct_custodian_output": True, "training_executed": False, "choice_execution_performed": False, "protected_outcome_open_count": 0, "hardware_dispatch_count": 0}
    summary["collection_id"] = canonical_id(summary)
    (args.custodian_output / "collection-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"collection_id": summary["collection_id"], "episode_count": 90, "candidate_branch_count": 720, "maximum_complete_reset_state_abs_error": maximum_reset_error, "input_custody_id": custody["custody_id"]}, indent=2))


if __name__ == "__main__":
    main()
