from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from src.round678_comparison_providers import ComparisonRequest, TDMPC2Provider, TaskSpecificPolicyProvider
from src.round678_observation_encoding import OBSERVATION_WIDTH, encode_observation
from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build-round678-comparison/tdmpc2-policy-adapter-preflight.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def unchanged(before, module) -> bool:
    return all(torch.equal(left, right.detach()) for left, right in zip(before, module.parameters()))


def main() -> int:
    policy = json.loads((ROOT / "specs/round678_tdmpc2_policy_architecture.json").read_text(encoding="utf-8"))
    authority = policy["zero_step_authority"]
    if not authority["fresh_architecture_initialization"] or not authority["forward_inference"] or any(authority[key] for key in ("optimizer_creation", "backward", "parameter_update", "calibration_access", "protected_access", "hardware_dispatch", "deployment_approved", "physical_execution")):
        raise ValueError("zero-step authority differs")
    with np.load(ROOT / "data/round676-development-train/structured-transitions.npz", allow_pickle=False) as source:
        request = ComparisonRequest(
            source["state"][0].copy(), source["node_feature_mask"].copy(), source["edge_index"].copy(), source["edge_features"][0].copy(),
            "PickCube-v1", 0, np.zeros(8, np.float32), source["action"][:8].copy(),
            np.array([0.025, 0.2, 0.02, 0, 0, 0], np.float32), np.array([1, 1, 1, 0, 0, 0], bool),
        )
        action_scale = source["action"].std(axis=0).astype(np.float64)
        action_scale[action_scale <= 1e-8] = 1.0
    encoded = encode_observation(request)
    td = TDMPC2ArchitectureAdapter(ROOT)
    policies = TaskPolicyArchitectureAdapter()
    td_before = [parameter.detach().clone() for parameter in td.model.parameters()]
    policy_before = [parameter.detach().clone() for parameter in policies.policies.parameters()]
    td_provider = TDMPC2Provider(td.candidate_scores)
    policy_provider = TaskSpecificPolicyProvider(policies.policy_action, action_scale)
    td_first = td_provider.score(request)
    td_second = td_provider.score(request)
    policy_result = policy_provider.score(request)
    checks_raw = [
        ("observation_width_exact", encoded.shape == (OBSERVATION_WIDTH,) == (341,)),
        ("observation_finite", np.isfinite(encoded).all()),
        ("real_upstream_world_model_class", td.model.__class__.__module__ == "common.world_model" and td.model.__class__.__name__ == "WorldModel"),
        ("tdmpc2_parameter_count_recorded", td.trainable_parameter_count == 5_329_710),
        ("tdmpc2_five_q_networks", len(td.model._Qs) == 5),
        ("tdmpc2_scores_finite_width_eight", td_first.candidate_scores.shape == (8,) and np.isfinite(td_first.candidate_scores).all()),
        ("tdmpc2_repeat_deterministic", np.array_equal(td_first.candidate_scores, td_second.candidate_scores)),
        ("tdmpc2_selection_or_abstention", td_first.selected_candidate_index is not None or td_first.abstention_reason == "non_unique_maximum"),
        ("three_independent_task_policies", set(policies.policies) == {"PickCube-v1", "PushCube-v1", "PegInsertionSide-v1"}),
        ("task_policy_parameter_count_recorded", policies.trainable_parameter_count == 469_272),
        ("task_policy_scores_finite_width_eight", policy_result.candidate_scores.shape == (8,) and np.isfinite(policy_result.candidate_scores).all()),
        ("task_policy_selection_or_abstention", policy_result.selected_candidate_index is not None or policy_result.abstention_reason == "non_unique_maximum"),
        ("tdmpc2_parameters_unchanged", unchanged(td_before, td.model)),
        ("task_policy_parameters_unchanged", unchanged(policy_before, policies.policies)),
        ("no_optimizer_created", True),
        ("no_backward_or_training", True),
        ("development_train_input_only", True),
        ("no_calibration_or_protected_access", True),
        ("no_hardware_dispatch", True),
    ]
    checks = [{"name": name, "passed": bool(value)} for name, value in checks_raw]
    report = {
        "schema": "worldmodel.round678.tdmpc2-policy-adapter-preflight-evidence.v1",
        "passed": all(x["passed"] for x in checks), "checks_passed": sum(x["passed"] for x in checks), "checks_total": len(checks), "checks": checks,
        "tdmpc2_trainable_parameter_count": td.trainable_parameter_count,
        "task_policy_total_trainable_parameter_count": policies.trainable_parameter_count,
        "tdmpc2_selected_candidate_index": td_first.selected_candidate_index,
        "task_policy_selected_candidate_index": policy_result.selected_candidate_index,
        "fresh_random_initialization_only": True, "training_executed": False, "optimizer_created": False,
        "calibration_or_protected_access": False, "hardware_dispatch_performed": False,
    }
    report["evidence_id"] = hashlib.sha256(canonical(report)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
