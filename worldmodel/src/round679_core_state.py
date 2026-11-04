"""Pure evidence router for the simulation-first Round 679 core milestone."""
from __future__ import annotations

from typing import Any, Mapping


class Round679CoreStateError(ValueError):
    pass


FIELDS = {
    "schema",
    "round",
    "scope_contract_frozen",
    "round676_decision_evidence_accepted",
    "closed_loop_runner_preflight_passed",
    "decision_quality_preflight_positive",
    "fresh_closed_loop_episode_count",
    "fresh_closed_loop_decision_count",
    "g4_acceptance_verified",
    "four_way_comparison_verified",
    "reproducible_demo_verified",
    "hardware_evidence_present",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise Round679CoreStateError(message)


def classify(state: Mapping[str, Any], commands: Mapping[str, str]) -> dict[str, Any]:
    _require(set(state) == FIELDS, "core state fields differ")
    _require(state.get("schema") == "worldmodel.round679.core-state-input.v1" and state.get("round") == 679, "core state schema or round differs")
    counts = ("fresh_closed_loop_episode_count", "fresh_closed_loop_decision_count")
    _require(all(isinstance(state[key], int) and not isinstance(state[key], bool) and state[key] >= 0 for key in counts), "core counts must be nonnegative integers")
    _require(all(isinstance(state[key], bool) for key in FIELDS - {"schema", "round", *counts}), "core flags must be booleans")
    _require(state["fresh_closed_loop_episode_count"] <= 90, "fresh episode count exceeds frozen campaign")
    _require(not state["closed_loop_runner_preflight_passed"] or state["scope_contract_frozen"] and state["round676_decision_evidence_accepted"], "runner preflight precedes its prerequisites")
    _require(state["fresh_closed_loop_episode_count"] == 0 or state["closed_loop_runner_preflight_passed"] and state["decision_quality_preflight_positive"], "fresh campaign precedes positive decision-quality preflight")
    _require(not state["g4_acceptance_verified"] or state["fresh_closed_loop_episode_count"] == 90 and state["fresh_closed_loop_decision_count"] > 0, "G4 verdict precedes complete fresh evidence")
    _require(not state["four_way_comparison_verified"] or state["g4_acceptance_verified"], "four-way result precedes G4 acceptance")
    _require(not state["reproducible_demo_verified"] or state["four_way_comparison_verified"], "demo verification precedes comparison")

    if not state["scope_contract_frozen"]:
        gate, action = "freeze_core_scope", "freeze_scope_contract"
    elif not state["round676_decision_evidence_accepted"]:
        gate, action = "bind_existing_decision_evidence", "verify_round676_decision_evidence"
    elif not state["closed_loop_runner_preflight_passed"]:
        gate, action = "preflight_closed_loop_runner", "run_development_preflight"
    elif not state["decision_quality_preflight_positive"]:
        gate, action = "repair_goal_conditioned_decision_objective", "iterate_decision_objective_on_development_roles"
    elif state["fresh_closed_loop_episode_count"] < 90:
        gate, action = "g4_fresh_closed_loop_acceptance", "run_fresh_closed_loop_campaign"
    elif not state["g4_acceptance_verified"]:
        gate, action = "g4_fresh_closed_loop_acceptance", "verify_g4_acceptance"
    elif not state["four_way_comparison_verified"]:
        gate, action = "g5_four_way_decision_comparison", "run_and_verify_four_way_comparison"
    elif not state["reproducible_demo_verified"]:
        gate, action = "g6_reproducible_decision_demo", "package_and_verify_demo"
    else:
        gate, action = "complete", "none"
    return {
        "current_gate": gate,
        "next_action": action,
        "next_command": commands.get(action),
        "core_simulation_decision_complete": gate == "complete",
        "hardware_required_for_core_completion": False,
        "hardware_evidence_present": state["hardware_evidence_present"],
    }


__all__ = ["FIELDS", "Round679CoreStateError", "classify"]
