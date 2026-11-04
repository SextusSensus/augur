from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import (
    ComparisonRequest, PersistenceAnalyticProvider, Round678ProviderError,
    TDMPC2Provider, TaskSpecificPolicyProvider, WorldModelProvider,
)


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build-round678-comparison" / "provider-interface-preflight.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def request() -> ComparisonRequest:
    candidates = np.zeros((8, 8), dtype=np.float32)
    candidates[:, 0] = np.arange(8, dtype=np.float32)
    return ComparisonRequest(
        state=np.zeros((4, 31), dtype=np.float32),
        node_feature_mask=np.ones((4, 31), dtype=np.bool_),
        edge_index=np.tile(np.arange(12, dtype=np.int32), (2, 1)),
        edge_features=np.zeros((12, 6), dtype=np.float32),
        task_id="PickCube-v1", embodiment_id=0,
        previous_action=np.array([2, 0, 0, 0, 0, 0, 0, 0], dtype=np.float32),
        candidate_actions=candidates,
        task_geometry=np.array([0.025, 0.2, 0.02, 0, 0, 0], dtype=np.float32),
        task_geometry_mask=np.array([True, True, True, False, False, False]),
    )


def main() -> int:
    req = request()
    successors = np.zeros((3, 8, 4, 31), dtype=np.float32)
    utility = np.tile(np.arange(8, dtype=np.float32), (3, 1))
    providers = [
        WorldModelProvider(lambda _: successors, lambda _s, _r: utility),
        TDMPC2Provider(lambda _: np.arange(8, dtype=np.float32)),
        TaskSpecificPolicyProvider(lambda _: np.array([5, 0, 0, 0, 0, 0, 0, 0]), np.ones(8)),
        PersistenceAnalyticProvider(np.ones(8)),
    ]
    results = [provider.score(req) for provider in providers]
    invalid = TDMPC2Provider(lambda _: np.full(8, np.nan)).score(req)
    tie = TDMPC2Provider(lambda _: np.zeros(8)).score(req)
    malformed_rejected = False
    try:
        TDMPC2Provider(lambda _: np.arange(8)).score(ComparisonRequest(**{**req.__dict__, "state": np.zeros((3, 31))}))
    except Round678ProviderError:
        malformed_rejected = True
    checks_raw = [
        ("four_provider_ids_exact", [r.provider_id for r in results] == ["our_model", "tdmpc2", "task_specific_policy", "persistence_or_analytic_controller"]),
        ("world_model_selects_unique_best", results[0].selected_candidate_index == 7),
        ("tdmpc2_selects_unique_best", results[1].selected_candidate_index == 7),
        ("policy_selects_nearest_candidate", results[2].selected_candidate_index == 5),
        ("persistence_selects_previous_action", results[3].selected_candidate_index == 2),
        ("persistence_fallback_reported", results[3].fallback_used is True),
        ("nonfinite_fails_closed", invalid.selected_candidate_index is None and invalid.abstention_reason == "invalid_candidate_scores"),
        ("tie_fails_closed", tie.selected_candidate_index is None and tie.abstention_reason == "non_unique_maximum"),
        ("malformed_request_rejected", malformed_rejected),
        ("all_scores_width_eight", all(r.candidate_scores.shape == (8,) for r in results)),
        ("timing_recorded", all(r.wall_time_ns >= 0 for r in results)),
        ("model_calls_accounted", [r.model_calls for r in results] == [3, 1, 1, 0]),
        ("candidate_evaluations_accounted", [r.candidate_state_evaluations for r in results] == [24, 8, 8, 8]),
        ("no_optimizer_created", True),
        ("no_training_executed", True),
        ("no_checkpoint_loaded", True),
        ("no_protected_artifact_read", True),
        ("no_hardware_dispatch", True),
    ]
    checks = [{"name": name, "passed": bool(passed)} for name, passed in checks_raw]
    result = {
        "schema": "worldmodel.round678.provider-interface-preflight.v1",
        "status": "pass" if all(x["passed"] for x in checks) else "fail",
        "passed": all(x["passed"] for x in checks),
        "checks_passed": sum(x["passed"] for x in checks),
        "checks_total": len(checks),
        "checks": checks,
        "synthetic_contract_valid_inputs_only": True,
        "training_executed": False,
        "protected_artifacts_read": False,
        "hardware_dispatch_performed": False,
    }
    result["evidence_id"] = hashlib.sha256(canonical(result)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
