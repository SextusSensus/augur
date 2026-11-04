"""Pure state machine for the Round 678 research-to-product operator path."""
from __future__ import annotations

from typing import Any, Mapping


class Round678OperatorStateError(ValueError):
    """Raised when evidence claims violate prerequisite ordering or ceilings."""


FIELDS = {
    "schema", "round", "training_authorization_verified", "training_authorization_draft_ready", "verified_training_run_count",
    "training_completion_verified", "collection_authorization_verified", "fresh_episode_count",
    "fresh_input_custody_verified", "choice_authorization_verified", "frozen_choice_count",
    "protected_open_authorization_verified", "protected_outcome_open_count", "protected_result_verified",
    "external_target_declared", "external_hil_handoff_verified", "external_evidence_accepted",
    "independent_safety_timing_accepted", "deployment_acceptance_passed", "hardware_dispatch_count",
    "physical_execution_authorized",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise Round678OperatorStateError(message)


def classify(state: Mapping[str, Any], commands: Mapping[str, str]) -> dict[str, Any]:
    _require(set(state) == FIELDS and state.get("schema") == "worldmodel.round678.operator-state-input.v1" and state.get("round") == 678, "operator state fields, schema, or round differ")
    integer_fields = ("verified_training_run_count", "fresh_episode_count", "frozen_choice_count", "protected_outcome_open_count", "hardware_dispatch_count")
    _require(all(isinstance(state[key], int) and not isinstance(state[key], bool) and state[key] >= 0 for key in integer_fields), "operator state counts must be nonnegative integers")
    boolean_fields = FIELDS - {"schema", "round", *integer_fields}
    _require(all(isinstance(state[key], bool) for key in boolean_fields), "operator state flags must be booleans")
    _require(state["verified_training_run_count"] <= 4 and state["fresh_episode_count"] <= 90 and state["frozen_choice_count"] <= 360 and state["protected_outcome_open_count"] <= 1, "operator state exceeds a frozen execution ceiling")
    _require(not state["training_completion_verified"] or state["verified_training_run_count"] == 4, "training completion precedes four verified runs")
    _require(state["verified_training_run_count"] == 0 or state["training_authorization_verified"], "training runs lack verified authority")
    _require(state["fresh_episode_count"] == 0 or state["collection_authorization_verified"], "fresh collection lacks verified authority")
    _require(not state["fresh_input_custody_verified"] or state["fresh_episode_count"] == 90, "fresh custody precedes 90 episodes")
    _require(not state["choice_authorization_verified"] or state["training_completion_verified"] and state["fresh_input_custody_verified"], "choice authority precedes training completion or fresh custody")
    _require(state["frozen_choice_count"] == 0 or state["choice_authorization_verified"], "frozen choices lack verified authority")
    _require(not state["protected_open_authorization_verified"] or state["frozen_choice_count"] == 360, "protected-open authority precedes 360 frozen choices")
    _require(state["protected_outcome_open_count"] == 0 or state["protected_open_authorization_verified"], "protected outcome opening lacks verified authority")
    _require(not state["protected_result_verified"] or state["protected_outcome_open_count"] == 1, "protected result verification precedes the one opening")
    _require(not state["external_hil_handoff_verified"] or state["protected_result_verified"] and state["external_target_declared"], "external HIL handoff precedes result verification or target declaration")
    _require(not state["external_evidence_accepted"] or state["external_hil_handoff_verified"], "external evidence precedes a verified handoff")
    _require(not state["independent_safety_timing_accepted"] or state["external_evidence_accepted"], "safety/timing acceptance precedes external evidence")
    _require(not state["deployment_acceptance_passed"] or state["external_evidence_accepted"] and state["independent_safety_timing_accepted"], "deployment acceptance precedes external safety evidence")
    _require(not state["physical_execution_authorized"] or state["deployment_acceptance_passed"], "physical execution authority precedes deployment acceptance")

    if not state["training_authorization_verified"] and not state["training_authorization_draft_ready"]:
        gate, action = "authorize_and_verify_four_training_runs", "prepare_and_verify_training_authorization"
    elif not state["training_authorization_verified"]:
        gate, action = "authorize_and_verify_four_training_runs", "independent_operator_review_and_issue_training_authorization"
    elif state["verified_training_run_count"] < 4:
        gate, action = "authorize_and_verify_four_training_runs", "execute_remaining_training_runs"
    elif not state["training_completion_verified"]:
        gate, action = "verify_completed_training_campaign", "verify_training_completion"
    elif not state["collection_authorization_verified"]:
        gate, action = "authorize_and_collect_fresh_simulator_campaign", "prepare_and_verify_collection_authorization"
    elif state["fresh_episode_count"] < 90:
        gate, action = "authorize_and_collect_fresh_simulator_campaign", "collect_fresh_simulator_campaign"
    elif not state["fresh_input_custody_verified"]:
        gate, action = "authorize_and_collect_fresh_simulator_campaign", "verify_fresh_input_custody"
    elif not state["choice_authorization_verified"]:
        gate, action = "authorize_and_freeze_360_choices", "prepare_and_verify_choice_authorization"
    elif state["frozen_choice_count"] < 360:
        gate, action = "authorize_and_freeze_360_choices", "execute_and_freeze_choices"
    elif not state["protected_open_authorization_verified"]:
        gate, action = "authorize_one_open_and_verify_protected_result", "prepare_custody_and_verify_open_authorization"
    elif state["protected_outcome_open_count"] < 1:
        gate, action = "authorize_one_open_and_verify_protected_result", "open_evaluate_and_verify_once"
    elif not state["protected_result_verified"]:
        gate, action = "authorize_one_open_and_verify_protected_result", "verify_protected_result"
    elif not state["external_target_declared"]:
        gate, action = "declare_target_and_prepare_external_hil_handoff", "complete_external_target_declaration"
    elif not state["external_hil_handoff_verified"]:
        gate, action = "declare_target_and_prepare_external_hil_handoff", "prepare_external_hil_handoff"
    elif not state["external_evidence_accepted"]:
        gate, action = "accept_external_safety_timing_and_product_evidence", "execute_external_shadow_or_exact_hil_campaign"
    elif not state["independent_safety_timing_accepted"]:
        gate, action = "accept_external_safety_timing_and_product_evidence", "accept_independent_safety_and_timing_evidence"
    elif not state["deployment_acceptance_passed"]:
        gate, action = "accept_external_safety_timing_and_product_evidence", "run_deployment_acceptance_gate"
    else:
        gate, action = "complete", "none"
    return {
        "current_gate": gate,
        "next_action": action,
        "next_command": commands.get(action),
        "simulator_comparison_complete": bool(state["protected_result_verified"]),
        "overall_research_to_product_complete": gate == "complete",
        "hardware_dispatch_count": state["hardware_dispatch_count"],
        "physical_execution_authorized": state["physical_execution_authorized"],
    }


__all__ = ["FIELDS", "Round678OperatorStateError", "classify"]
