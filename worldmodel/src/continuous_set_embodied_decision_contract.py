from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

SEAL_IDENTITY = "92f00ff100af24c955e1749689efa594d041dc6f1347279a522be693867deb67"
SEAL_SCHEMA = "worldmodel.round653.packaging-regression-seal-evidence.v1"
ACTION_IDS = ("reverse", "hold", "forward")
ACTION_BOUNDS = ((-0.02, -0.01), (0.0, 0.0), (0.01, 0.02))
PER_ACTION_EVIDENCE = (
    "shared_initial_uncertainty_identity",
    "complete_continuous_reachable_set",
    "terminal_cell_constraint_verdicts",
    "interval_objective_bounds",
    "causal_consequence_attribution",
)
HARD_CONSTRAINTS = (
    "nonpenetration",
    "nonnegative_energy",
    "action_envelope_respected",
    "terminal_contact_mode_certified",
    "reachable_set_budget_not_exhausted",
)
OBJECTIVES = (
    ("task_error", "1", 0.4),
    ("effort", "1", 0.2),
    ("contact_risk", "1", 0.2),
    ("uncertainty_width", "1", 0.15),
    ("information_gain_credit", "1", -0.05),
)
MODALITIES = {
    "image_input": False,
    "image_output": False,
    "video_input": False,
    "video_output": False,
}


class ContinuousSetEmbodiedDecisionContractError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ContinuousSetEmbodiedDecisionContractError("JSON root differs")
    return value


def _verify_seal(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != SEAL_SCHEMA
        or value.get("round") != 653
        or value.get("gate") != 10
        or value.get("status") != "pass"
        or value.get("seal_gate_closed") is not True
        or stored != SEAL_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("physical_execution_authorized") is not False
    ):
        raise ContinuousSetEmbodiedDecisionContractError("Round 653 seal differs")
    return value


def compile_continuous_set_embodied_decision_contract(
    seal_path: Path, contract_path: Path
) -> dict[str, Any]:
    _verify_seal(seal_path)
    q = _load(contract_path)
    required_fields = {
        "schema", "contract_id", "round_653_seal_evidence_identity",
        "canonical_interface", "candidate_actions", "required_per_action_evidence",
        "hard_constraints", "objective_terms", "decision_rule", "claim_policy",
        "modalities", "authority",
    }
    if set(q) != required_fields:
        raise ContinuousSetEmbodiedDecisionContractError("contract fields differ")
    if (
        q["schema"] != "worldmodel.continuous-set-embodied-decision-contract.v1"
        or q["contract_id"]
        != "round654-certified-reachable-consequence-action-proposal"
        or q["round_653_seal_evidence_identity"] != SEAL_IDENTITY
    ):
        raise ContinuousSetEmbodiedDecisionContractError("contract identity differs")
    expected_interface = {
        "input": "fresh_canonical_world_state_plus_candidate_action_envelopes",
        "output": "proposal_or_abstention_with_reachable_consequence_certificate",
        "state_sequence_must_increase": True,
        "units": "SI",
    }
    if q["canonical_interface"] != expected_interface:
        raise ContinuousSetEmbodiedDecisionContractError("canonical interface differs")
    expected_actions = [
        {
            "id": action_id,
            "command": "actuator_gain_delta",
            "unit": "1",
            "lower": bounds[0],
            "upper": bounds[1],
        }
        for action_id, bounds in zip(ACTION_IDS, ACTION_BOUNDS)
    ]
    if q["candidate_actions"] != expected_actions:
        raise ContinuousSetEmbodiedDecisionContractError("candidate actions differ")
    if any(
        not math.isfinite(a[bound]) or a["lower"] > a["upper"]
        for a in expected_actions
        for bound in ("lower", "upper")
    ):
        raise ContinuousSetEmbodiedDecisionContractError("action bounds differ")
    if tuple(q["required_per_action_evidence"]) != PER_ACTION_EVIDENCE:
        raise ContinuousSetEmbodiedDecisionContractError("per-action evidence differs")
    if tuple(q["hard_constraints"]) != HARD_CONSTRAINTS:
        raise ContinuousSetEmbodiedDecisionContractError("hard constraints differ")
    expected_objectives = [
        {"name": name, "unit": unit, "weight": weight}
        for name, unit, weight in OBJECTIVES
    ]
    if q["objective_terms"] != expected_objectives or not math.isclose(
        sum(abs(x["weight"]) for x in expected_objectives), 1.0, abs_tol=1e-15
    ):
        raise ContinuousSetEmbodiedDecisionContractError("objective terms differ")
    expected_rule = {
        "method": "robust_interval_minimax",
        "required_dominance_margin": 0.01,
        "all_reachable_cells_must_be_admissible": True,
        "overlapping_or_unresolved_scores": "abstain",
        "missing_or_stale_state": "abstain",
        "budget_exhausted": "abstain",
    }
    if q["decision_rule"] != expected_rule:
        raise ContinuousSetEmbodiedDecisionContractError("decision rule differs")
    expected_claim = {
        "contract_materialization_is_not_action_selection": True,
        "proposal_is_not_dispatch": True,
        "bounded_fixture_only": True,
        "learned_calibration_claimed": False,
    }
    if q["claim_policy"] != expected_claim:
        raise ContinuousSetEmbodiedDecisionContractError("claim policy differs")
    if q["modalities"] != MODALITIES or q["authority"] != AUTHORITY:
        raise ContinuousSetEmbodiedDecisionContractError("modality or authority differs")

    interventions = []
    for action in expected_actions:
        interventions.append(
            {
                "action": action,
                "shared_initial_uncertainty_required": True,
                "reachable_set_certificate_required": True,
                "causal_attribution_required": True,
                "constraint_verdict_count_required": len(HARD_CONSTRAINTS),
                "objective_interval_count_required": len(OBJECTIVES),
            }
        )
    result = {
        "schema": "worldmodel.continuous-set-embodied-decision-plan.v1",
        "status": "embodied_decision_obligations_materialized",
        "contract_id": q["contract_id"],
        "round_653_seal_evidence_identity": SEAL_IDENTITY,
        "canonical_interface": expected_interface,
        "candidate_action_count": len(expected_actions),
        "candidate_actions": expected_actions,
        "intervention_obligations": interventions,
        "required_per_action_evidence": list(PER_ACTION_EVIDENCE),
        "hard_constraints": list(HARD_CONSTRAINTS),
        "objective_terms": expected_objectives,
        "absolute_objective_weight_sum": sum(
            abs(x["weight"]) for x in expected_objectives
        ),
        "decision_rule": expected_rule,
        "claim_policy": expected_claim,
        "action_selection_executed": False,
        "reachable_set_evaluation_executed": False,
        "proposal_emitted": False,
        "abstention_required_until_all_gates_certify": True,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "authority": AUTHORITY,
    }
    result["continuous_set_embodied_decision_contract_receipt_id"] = hashlib.sha256(
        canonical(result)
    ).hexdigest()
    return result
