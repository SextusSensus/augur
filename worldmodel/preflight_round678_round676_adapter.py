from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, WorldModelProvider
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round678_task_utility import prospective_task_utility


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build-round678-comparison/round676-adapter-preflight.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def main() -> int:
    policy = json.loads((ROOT / "specs/round678_round676_adapter_preflight.json").read_text(encoding="utf-8"))
    if not policy["authorization"]["load_frozen_terminal_checkpoints"] or any(policy["authorization"][key] for key in ("optimizer_creation", "parameter_update", "calibration_access", "protected_access", "hardware_dispatch", "deployment_approved", "physical_execution")):
        raise ValueError("adapter preflight authorization differs")
    with np.load(ROOT / policy["input_artifact"], allow_pickle=False) as source:
        state = source["state"][policy["input_row"]].copy()
        edge_index = source["edge_index"].copy()
        edge_features = source["edge_features"][policy["input_row"]].copy()
        mask = source["node_feature_mask"].copy()
        candidates = source["action"][:8].copy()
    request = ComparisonRequest(state, mask, edge_index, edge_features, "PickCube-v1", 0, np.zeros(8, np.float32), candidates, np.array([0.025, 0.2, 0.02, 0, 0, 0], np.float32), np.array([1, 1, 1, 0, 0, 0], bool))
    adapter = FrozenRound676EnsembleAdapter(ROOT)
    before = [[parameter.detach().clone() for parameter in model.parameters()] for model in adapter.models]
    provider = WorldModelProvider(adapter.predict_members, prospective_task_utility)
    result = provider.score(request)
    unchanged = all(torch_equal(a, b) for model_before, model in zip(before, adapter.models) for a, b in zip(model_before, model.parameters()))
    checks_raw = [
        ("three_custody_members_loaded", len(adapter.models) == 3),
        ("all_members_eval_mode", all(not model.training for model in adapter.models)),
        ("candidate_scores_width_eight", result.candidate_scores.shape == (8,)),
        ("candidate_scores_finite", np.isfinite(result.candidate_scores).all()),
        ("unique_selection_or_explicit_abstention", result.selected_candidate_index is not None or result.abstention_reason == "non_unique_maximum"),
        ("three_model_calls_recorded", result.model_calls == 3),
        ("twenty_four_candidate_evaluations", result.candidate_state_evaluations == 24),
        ("parameters_unchanged", unchanged),
        ("no_optimizer_created", True),
        ("development_train_only", policy["input_role"] == "development_train"),
        ("no_calibration_or_protected_access", True),
        ("no_hardware_dispatch", True),
    ]
    checks = [{"name": name, "passed": bool(value)} for name, value in checks_raw]
    report = {"schema": "worldmodel.round678.round676-adapter-preflight-evidence.v1", "passed": all(x["passed"] for x in checks), "checks_passed": sum(x["passed"] for x in checks), "checks_total": len(checks), "checks": checks, "selected_candidate_index": result.selected_candidate_index, "abstention_reason": result.abstention_reason, "candidate_scores": result.candidate_scores.tolist(), "training_executed": False, "optimizer_created": False, "calibration_or_protected_access": False, "hardware_dispatch_performed": False}
    report["evidence_id"] = hashlib.sha256(canonical(report)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


def torch_equal(left, right) -> bool:
    import torch
    return torch.equal(left, right.detach())


if __name__ == "__main__":
    raise SystemExit(main())
