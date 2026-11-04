from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "specs" / "round678_equal_information_adapter_contract.json"
OUT = ROOT / "build-round678-comparison" / "equal-information-contract-audit.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    primary = spec["primary_track"]
    info = spec["common_information"]
    prospective = spec["prospective_requirement"]
    providers = spec["providers"]
    authority = spec["authority"]
    raw_checks = [
        ("schema", spec["schema"] == "worldmodel.round678.equal-information-adapter-contract.v1"),
        ("frozen_before_execution", spec["status"] == "frozen_before_adapter_implementation_training_or_protected_collection"),
        ("eight_candidates", primary["candidate_count"] == 8),
        ("native_action_width", primary["candidate_action_width"] == 8),
        ("one_step_primary", primary["decision_horizon_steps"] == 1),
        ("identical_candidate_order", primary["candidate_order_identical_for_all_systems"] is True),
        ("state_shape", info["current_state_shape"] == [4, 31]),
        ("candidate_shape", info["candidate_actions_shape"] == [8, 8]),
        ("task_geometry_shape", info["task_geometry_shape"] == [6] and info["task_geometry_mask_shape"] == [6]),
        ("task_geometry_common", "identically to all providers" in info["task_geometry_source"]),
        ("no_visual_input", info["visual_input"] is False),
        ("no_language_input", info["language_input"] is False),
        ("no_next_state_input", info["observed_next_state_input"] is False),
        ("no_decision_reward_input", info["reward_or_success_input_at_decision_time"] is False),
        ("no_protected_input", info["protected_outcome_input"] is False),
        ("prospective_scoring", prospective["candidate_scores_must_be_computable_before_the_selected_action_executes"] is True),
        ("future_forbidden", prospective["future_observation_use_is_forbidden"] is True),
        ("round676_outcomes_forbidden", prospective["known_round676_protected_outcomes_are_forbidden"] is True),
        ("four_providers", set(providers) == {"our_model", "tdmpc2", "task_specific_policy", "persistence_or_analytic_controller"}),
        ("our_model_frozen", providers["our_model"]["trainable_in_round678"] is False),
        ("tdmpc2_fresh_no_pretrained", providers["tdmpc2"]["public_pretrained_checkpoint_forbidden"] is True),
        ("specialist_is_real_policy", providers["task_specific_policy"]["round676_task_specialist_dynamics_may_not_be_mislabeled_as_policy"] is True),
        ("analytic_nonlearned", providers["persistence_or_analytic_controller"]["fitted_parameters"] is False),
        ("adapter_not_authorized", authority["adapter_implementation_authorized"] is False),
        ("training_not_authorized", authority["training_authorized"] is False),
        ("protected_not_authorized", authority["protected_collection_authorized"] is False and authority["protected_open_authorized"] is False),
        ("hardware_not_authorized", authority["hardware_dispatch_authorized"] is False),
        ("deployment_not_authorized", authority["deployment_approved"] is False and authority["physical_execution_authorized"] is False),
    ]
    checks = [{"name": name, "passed": passed} for name, passed in raw_checks]
    result = {
        "schema": "worldmodel.round678.equal-information-contract-audit.v1",
        "passed": all(item["passed"] for item in checks),
        "checks_passed": sum(item["passed"] for item in checks),
        "checks_total": len(checks),
        "spec_sha256": hashlib.sha256(SPEC.read_bytes()).hexdigest(),
        "checks": checks,
    }
    result["evidence_id"] = hashlib.sha256(canonical(result)).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
