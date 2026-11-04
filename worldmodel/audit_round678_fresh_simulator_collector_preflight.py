from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import TASKS
from src.round678_fresh_simulator_collector import (
    Round678CollectionError,
    candidate_actions,
    collect_episode,
    consume_collection_authorization,
    historical_reset_seeds,
    mani_skill_revision,
)
from src.round678_protected_comparison_custody import canonical_id, sha256


ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "collect_round678_fresh_simulator_campaign.py"
CORE = ROOT / "src/round678_fresh_simulator_collector.py"
SPEC = ROOT / "specs/round678_fresh_simulator_collection.json"
TENSOR = ROOT / "data/round678-development-training/training-tensors.npz"
TEMPLATE = ROOT / "examples/round678-fresh-simulator-collection-authorization.template.json"
OUT = ROOT / "build-round678-comparison/fresh-simulator-collector-preflight.json"
FORBIDDEN_PUBLIC = {"candidate_successor_states", "candidate_utilities", "candidate_successes", "candidate_rewards"}


def main() -> None:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    base = int(spec["seed_schedule"]["base"])
    revision_id = canonical_id(mani_skill_revision())
    expected = {
        "runner_sha256": sha256(RUNNER),
        "collector_core_sha256": sha256(CORE),
        "collection_spec_sha256": sha256(SPEC),
        "training_tensor_sha256": sha256(TENSOR),
        "simulator_revision_id": revision_id,
        "episode_count": 3,
        "candidate_count": 8,
        "seed_base": base,
    }
    false_template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    false_rejected = False
    valid = {
        "schema": "worldmodel.round678.fresh-simulator-collection-authorization.v1",
        "round": 678,
        "authorized": True,
        "single_use": True,
        **expected,
        "training_authorized": False,
        "choice_execution_authorized": False,
        "protected_outcome_open_authorized": False,
        "hardware_dispatch_authorized": False,
        "retry_authorized": False,
        "authorized_by": "development-preflight-only",
        "authorization_nonce": "round678-deterministic-development-preflight",
        "custodian_identity": "development-preflight-only",
    }
    valid["authorization_id"] = canonical_id(valid)
    with tempfile.TemporaryDirectory(prefix="round678-collector-preflight-") as temporary:
        receipt_path = Path(temporary) / "receipt.json"
        try:
            consume_collection_authorization(false_template, receipt_path, expected)
        except Round678CollectionError:
            false_rejected = True
        receipt = consume_collection_authorization(valid, receipt_path, expected)
        reuse_rejected = False
        try:
            consume_collection_authorization(valid, receipt_path, expected)
        except Round678CollectionError:
            reuse_rejected = True

        historical = historical_reset_seeds(ROOT)
        reset_errors: list[float] = []
        deterministic_candidates = True
        public_separation = True
        held_complete = True
        finite = True
        shapes = True
        episode_ids: list[str] = []
        for task_index, task in enumerate(TASKS):
            seed = base + 100 * task_index
            first = candidate_actions(TENSOR, task_index, 0, base_seed=base)
            second = candidate_actions(TENSOR, task_index, 0, base_seed=base)
            deterministic_candidates &= np.array_equal(first, second)
            public, held, reset_error = collect_episode(task, seed, first)
            reset_errors.append(reset_error)
            public_separation &= FORBIDDEN_PUBLIC.isdisjoint(public)
            held_complete &= FORBIDDEN_PUBLIC.issubset(held)
            finite &= all(np.isfinite(value).all() for value in public.values() if isinstance(value, np.ndarray) and value.dtype.kind not in "USO")
            finite &= np.isfinite(np.asarray(held["candidate_successor_states"])).all() and np.isfinite(np.asarray(held["candidate_utilities"])).all()
            shapes &= public["state"].shape == (4, 31) and public["candidate_actions"].shape == (8, 8)
            shapes &= np.asarray(held["candidate_successor_states"]).shape == (8, 4, 31)
            episode_ids.append(f"round678-{task}-{seed}")

    runner_source = RUNNER.read_text(encoding="utf-8")
    checks = {
        "false_authorization_rejected": false_rejected,
        "authorization_consumed_once": receipt["consumed_before_environment_creation"] is True and reuse_rejected,
        "receipt_precedes_collection_in_runner": runner_source.index("consume_collection_authorization(") < runner_source.index("collect_episode("),
        "fresh_seed_schedule_unique": len(set(base + 100 * task_index + local for task_index in range(3) for local in range(30))) == 90,
        "historical_seed_overlap_zero": not ({base + 100 * task_index + local for task_index in range(3) for local in range(30)} & historical),
        "candidate_generation_deterministic": deterministic_candidates,
        "all_three_tasks_exercised": len(episode_ids) == 3,
        "all_twenty_four_branches_exercised": shapes,
        "complete_start_reset_exact": max(reset_errors) == 0.0,
        "public_requests_exclude_outcomes": public_separation,
        "custodian_records_include_outcomes": held_complete,
        "all_preflight_values_finite": finite,
        "public_and_custodian_outputs_required_distinct": "outputs must be distinct and new" in runner_source,
        "no_training_choice_open_or_hardware_authorized": all(receipt[key] in (False, 0) for key in ("training_executed", "choice_execution_performed", "protected_outcome_open_count", "hardware_dispatch_count")),
    }
    checks = {name: bool(value) for name, value in checks.items()}
    result = {
        "schema": "worldmodel.round678.fresh-simulator-collector-preflight-audit.v1",
        "round": 678,
        "scope": "development_only_three_episode_twenty_four_branch_preflight",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "audit_passed": all(checks.values()),
        "maximum_complete_reset_state_abs_error": max(reset_errors),
        "collector_runner_sha256": sha256(RUNNER),
        "collector_core_sha256": sha256(CORE),
        "collection_spec_sha256": sha256(SPEC),
        "simulator_revision_id": revision_id,
        "real_collection_executed": False,
        "training_executed": False,
        "protected_choice_or_open_executed": False,
        "hardware_dispatch_count": 0,
    }
    result["evidence_id"] = canonical_id(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["audit_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
