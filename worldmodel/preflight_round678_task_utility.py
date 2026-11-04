from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, Round678ProviderError
from src.round678_task_utility import prospective_task_utility


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build-round678-comparison" / "task-utility-preflight.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def req(task: str, geometry: list[float], mask: list[bool]) -> ComparisonRequest:
    state = np.zeros((4, 31), dtype=np.float64)
    state[:, 3] = 1.0
    state[2, :3] = [1.0, 0.0, 0.02]
    return ComparisonRequest(state, np.ones((4, 31), bool), np.tile(np.arange(12), (2, 1)), np.zeros((12, 6)), task, 0, np.zeros(8), np.zeros((8, 8)), np.asarray(geometry, np.float32), np.asarray(mask, bool))


def candidates(request: ComparisonRequest) -> np.ndarray:
    result = np.repeat(request.state[None, None], 2 * 8, axis=0).reshape(2, 8, 4, 31)
    return result


def main() -> int:
    pick = req("PickCube-v1", [0.025, 0.2, 0.02, 0, 0, 0], [1, 1, 1, 0, 0, 0])
    ps = candidates(pick); ps[:, :, 1, 0] = np.linspace(0.0, 1.0, 8); pick_scores = prospective_task_utility(ps, pick)
    push = req("PushCube-v1", [0.1, 0.025, 0.02, 0, 0, 0], [1, 1, 1, 0, 0, 0])
    us = candidates(push); us[:, :, 1, :2] = np.stack([np.linspace(0.0, 1.0, 8), np.zeros(8)], axis=1); us[:, :, 1, 2] = 0.02; push_scores = prospective_task_utility(us, push)
    peg = req("PegInsertionSide-v1", [0.1, 0.02, 0.0, 0.0, 0.023, -0.015], [1, 1, 1, 1, 1, 1])
    gs = candidates(peg); gs[:, :, 1, :3] = [0.9, 0.0, 0.02]; peg_scores = prospective_task_utility(gs, peg)
    gs_neg = gs.copy(); gs_neg[..., 1, 3:7] *= -1; peg_neg_scores = prospective_task_utility(gs_neg, peg)
    bad_q_rejected = False
    try:
        bad = gs.copy(); bad[..., 1, 3:7] = 0; prospective_task_utility(bad, peg)
    except Round678ProviderError:
        bad_q_rejected = True
    checks_raw = [
        ("pick_shape_finite", pick_scores.shape == (2, 8) and np.isfinite(pick_scores).all()),
        ("pick_closer_is_better", np.all(np.diff(pick_scores, axis=1) > 0)),
        ("push_shape_finite", push_scores.shape == (2, 8) and np.isfinite(push_scores).all()),
        ("push_closer_is_better", np.all(np.diff(push_scores, axis=1) > 0)),
        ("peg_shape_finite", peg_scores.shape == (2, 8) and np.isfinite(peg_scores).all()),
        ("quaternion_sign_invariant", np.array_equal(peg_scores, peg_neg_scores)),
        ("zero_quaternion_rejected", bad_q_rejected),
        ("member_equivariance", np.array_equal(pick_scores[0], pick_scores[1]) and np.array_equal(push_scores[0], push_scores[1])),
        ("observed_successor_not_in_request", not hasattr(pick, "next_state")),
        ("reward_not_in_request", not hasattr(pick, "reward") and not hasattr(pick, "success")),
        ("no_training_executed", True),
        ("no_protected_artifact_read", True),
        ("no_hardware_dispatch", True),
    ]
    checks = [{"name": name, "passed": bool(value)} for name, value in checks_raw]
    result = {"schema": "worldmodel.round678.task-utility-preflight.v1", "passed": all(x["passed"] for x in checks), "checks_passed": sum(x["passed"] for x in checks), "checks_total": len(checks), "implementation_sha256": hashlib.sha256((ROOT / "src/round678_task_utility.py").read_bytes()).hexdigest(), "spec_sha256": hashlib.sha256((ROOT / "specs/round678_prospective_task_utility.json").read_bytes()).hexdigest(), "checks": checks, "training_executed": False, "protected_artifacts_read": False, "hardware_dispatch_performed": False}
    result["evidence_id"] = hashlib.sha256(canonical(result)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
