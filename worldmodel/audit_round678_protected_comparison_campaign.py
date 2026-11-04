from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "specs/round678_protected_comparison_campaign.json"
PREREG = ROOT / "specs/round678_four_way_comparison_preregistration.json"
EQUAL_INFO = ROOT / "specs/round678_equal_information_adapter_contract.json"
TEMPLATE = ROOT / "examples/round678-protected-comparison-authorization.template.json"
PROGRESS = ROOT / "data/round678-progress.json"
OUT = ROOT / "build-round678-comparison/protected-comparison-campaign-audit.json"


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    equal_info = json.loads(EQUAL_INFO.read_text(encoding="utf-8"))
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS.read_text(encoding="utf-8"))
    authority = spec["authority"]
    stages = spec["stage_order"]
    episode = spec["episode_contract"]
    protected = prereg["protected_policy"]
    checks = {
        "schema_round_status_exact": spec["schema"] == "worldmodel.round678.protected-comparison-campaign.v1" and spec["round"] == 678 and spec["status"].startswith("frozen_infrastructure_only_"),
        "four_provider_ids_exact": spec["systems"] == ["our_model", "tdmpc2", "task_specific_policy", "persistence_or_analytic_controller"],
        "prerequisites_exist": all((ROOT / path).is_file() for path in spec["prerequisite_artifacts"].values()),
        "training_precedes_reservation": stages.index("terminal_training_checkpoints_verified") < stages.index("fresh_source_reservation_committed"),
        "choices_precede_outcome_open": stages.index("all_four_system_choices_frozen") < stages.index("single_outcome_authorization_consumed") < stages.index("candidate_outcomes_opened_once"),
        "freshness_excludes_known_data": spec["freshness"]["new_round678_source_required"] and not spec["freshness"]["round676_episode_overlap_allowed"] and not spec["freshness"]["round676_opened_outcome_bytes_allowed"] and not spec["freshness"]["development_or_calibration_episode_allowed"],
        "minimum_ninety_fresh_episodes": episode["minimum_episodes_per_task"] >= 30 and len(episode["tasks"]) == 3,
        "request_shapes_match_equal_information": episode["candidate_count"] == equal_info["primary_track"]["candidate_count"] == 8 and episode["candidate_action_width"] == equal_info["primary_track"]["candidate_action_width"] == 8 and episode["current_state_shape"] == equal_info["common_information"]["current_state_shape"] and episode["task_geometry_shape"] == equal_info["common_information"]["task_geometry_shape"],
        "outcomes_hidden_before_freeze": episode["future_state_reward_success_hidden_until_choice_freeze"] and spec["choice_freeze"]["all_four_systems_complete_before_outcome_authorization"],
        "choice_lineage_and_resources_required": all(spec["choice_freeze"][key] for key in ("candidate_score_commitment_required", "provider_checkpoint_hash_required", "request_hash_required", "wall_time_model_calls_and_candidate_evaluations_required")),
        "one_open_zero_retry_custody": spec["outcome_custody"]["authorization_single_use"] and spec["outcome_custody"]["authorization_consumed_before_first_outcome_read"] and spec["outcome_custody"]["open_count"] == 0 and spec["outcome_custody"]["retry_authorized"] is False,
        "preregistered_protected_policy_preserved": protected["fresh_round678_outcomes_required"] and protected["choices_frozen_before_outcome_open"] and protected["one_open"] and protected["report_all_four_systems"],
        "all_four_and_no_aggregate_winner": spec["metrics"]["report_all_four_even_on_failure"] and spec["metrics"]["single_aggregate_winner_score_forbidden"],
        "simulator_claim_ceiling_exact": not spec["claim_boundary"]["hardware_competence_claim_allowed"] and not spec["claim_boundary"]["safety_or_deployment_claim_allowed"] and spec["claim_boundary"]["external_robot_or_exact_controller_hil_still_required"],
        "authority_is_infrastructure_only": authority["infrastructure_implementation_authorized"] and all(authority[key] is False for key in ("training_authorized", "fresh_source_collection_authorized", "choice_execution_authorized", "protected_outcome_open_authorized", "hardware_dispatch_authorized", "deployment_approved", "physical_execution_authorized")),
        "authorization_template_fail_closed": template["authorized"] is False and template["single_use"] is True and template["maximum_outcome_open_count"] == 1 and template["retry_authorized"] is False and all(str(template[key]).startswith("REPLACE_") or str(template[key]).startswith("REQUIRES_") for key in ("campaign_sha256", "evaluator_sha256", "evaluation_core_sha256", "independent_verifier_sha256", "input_custody_id", "choice_freeze_id", "outcome_custody_id", "authorized_by", "authorization_nonce")),
        "no_training_or_outcomes_claimed": progress["training_run_output_count"] == 0 and progress["tdmpc2_training_started"] is False and progress["fresh_round678_protected_outcomes_present"] is False,
        "progress_not_inflated": progress["current_progress_percent"] == 97.34 and progress["percentage_awarded"] == 0.0,
    }
    result = {
        "schema": "worldmodel.round678.protected-comparison-campaign-audit.v1",
        "round": 678,
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "campaign_sha256": sha(SPEC),
        "preregistration_sha256": sha(PREREG),
        "equal_information_contract_sha256": sha(EQUAL_INFO),
        "authorization_template_sha256": sha(TEMPLATE),
        "training_started": False,
        "protected_outcome_open_count": 0,
        "percentage_awarded": 0.0,
        "claim_boundary": "Protected-comparison infrastructure only; no training, collection, choice execution, outcome access, comparison result, hardware evidence, or deployment authority.",
    }
    result["evidence_id"] = canonical(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("passed", "checks_passed", "checks_total", "campaign_sha256", "evidence_id")}, indent=2))
    if not result["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
