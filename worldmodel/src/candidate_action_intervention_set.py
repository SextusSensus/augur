from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import canonical

GATE1_ID = "eb2843c793a80a8e841f62a3840adb9414fbf9a26f138daa950a56a6073e9904"
DOMAIN_ID = "fe992f84423ab503419096ebe56cf3b4c0fef0bd55959309e2be34eb8a970c47"
GATE1_SCHEMA = "worldmodel.round654.continuous-set-embodied-decision-contract-evidence.v1"
DOMAIN_SCHEMA = "worldmodel.round653.continuous-hybrid-reachability-contract-evidence.v1"
ACTION_ROWS = (
    ("reverse", "action_delta_reverse", -0.02, -0.01),
    ("hold", "action_delta_hold", 0.0, 0.0),
    ("forward", "action_delta_forward", 0.01, 0.02),
)


class CandidateActionInterventionSetError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise CandidateActionInterventionSetError("JSON root differs")
    return value


def _verify_evidence(path: Path, schema: str, round_: int, gate: int, identity: str) -> dict[str, Any]:
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != schema or value.get("round") != round_ or value.get("gate") != gate or value.get("status") != "pass" or stored != identity or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:
        raise CandidateActionInterventionSetError("upstream evidence differs")
    return value


def build_candidate_action_intervention_set(
    gate1_evidence_path: Path,
    domain_evidence_path: Path,
    domain_contract_path: Path,
    policy_path: Path,
) -> dict[str, Any]:
    gate1 = _verify_evidence(gate1_evidence_path, GATE1_SCHEMA, 654, 1, GATE1_ID)
    domain_evidence = _verify_evidence(domain_evidence_path, DOMAIN_SCHEMA, 653, 1, DOMAIN_ID)
    domain = _load(domain_contract_path); policy = _load(policy_path)
    expected_fields = {"schema","policy_id","round_654_gate1_evidence_identity","round_653_domain_evidence_identity","shared_initial_domain","action_interventions","affine_application","causal_matching","claim_policy"}
    if set(policy) != expected_fields or policy["schema"] != "worldmodel.candidate-action-intervention-policy.v1" or policy["policy_id"] != "round654-shared-world-matched-affine-actions" or policy["round_654_gate1_evidence_identity"] != GATE1_ID or policy["round_653_domain_evidence_identity"] != DOMAIN_ID:
        raise CandidateActionInterventionSetError("policy identity differs")
    if domain.get("schema") != "worldmodel.continuous-hybrid-reachability-contract.v1" or domain.get("contract_id") != policy["shared_initial_domain"].get("source_contract_id") or domain_evidence.get("continuous_hybrid_reachability_contract_receipt_id") != "59bce3e8a88f3d49665974767bb0b25fe563bbcd512cfc9fd792a7c61280e341":
        raise CandidateActionInterventionSetError("domain lineage differs")
    expected_shared = {"source_contract_id":"round653-five-axis-continuous-contact-mode-inclusion","base_actuator_symbol":"initial_actuator_gain","all_nonaction_symbols_shared":True,"initial_world_must_be_byte_identical_across_actions":True}
    if policy["shared_initial_domain"] != expected_shared:
        raise CandidateActionInterventionSetError("shared domain policy differs")
    expected_actions = [{"id":i,"noise_symbol":s,"command":"actuator_gain_delta","unit":"1","lower":lo,"upper":hi} for i,s,lo,hi in ACTION_ROWS]
    if policy["action_interventions"] != expected_actions:
        raise CandidateActionInterventionSetError("action interventions differ")
    expected_affine = {"equation":"applied_actuator_gain=initial_actuator_gain+action_delta","rounding":"outward_directed","base_and_action_dependencies_remain_distinct":True}
    expected_causal = {"only_action_symbol_may_differ":True,"matched_intervention_required":True,"cross_action_state_substitution":"reject"}
    expected_claim = {"intervention_materialization_is_not_dynamics":True,"intervention_materialization_is_not_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}
    if policy["affine_application"] != expected_affine or policy["causal_matching"] != expected_causal or policy["claim_policy"] != expected_claim:
        raise CandidateActionInterventionSetError("affine, causal, or claim policy differs")
    axes = domain.get("uncertainty_domain",{}).get("axes")
    if not isinstance(axes,list) or len(axes) != 5 or [x.get("name") for x in axes] != ["rigid_center_x_offset_m","rigid_center_y_offset_m","rigid_center_z_offset_m","rigid_normal_velocity_offset_m_s","actuator_gain"]:
        raise CandidateActionInterventionSetError("base axes differ")
    if any(not math.isfinite(float(x[k])) or x["lower"] >= x["upper"] for x in axes for k in ("lower","upper")):
        raise CandidateActionInterventionSetError("base bounds differ")
    base_identity = hashlib.sha256(canonical(axes)).hexdigest(); gain = axes[-1]
    interventions=[]
    for action in expected_actions:
        lo=math.nextafter(float(gain["lower"])+action["lower"],-math.inf);hi=math.nextafter(float(gain["upper"])+action["upper"],math.inf)
        row={"action_id":action["id"],"shared_initial_uncertainty_identity":base_identity,"initial_axes":axes,"base_actuator_symbol":"initial_actuator_gain","action_noise_symbol":action["noise_symbol"],"action_envelope":action,"applied_actuator_gain":{"unit":"1","lower":lo,"upper":hi,"affine_coefficients":{"initial_actuator_gain":1.0,action["noise_symbol"]:1.0}},"only_action_symbol_differs":True}
        row["intervention_identity"] = hashlib.sha256(canonical(row)).hexdigest();interventions.append(row)
    result={"schema":"worldmodel.candidate-action-intervention-set.v1","status":"matched_interventions_materialized","round_654_gate1_evidence_identity":gate1["evidence_identity"],"round_653_domain_evidence_identity":domain_evidence["evidence_identity"],"shared_initial_uncertainty_identity":base_identity,"uncertainty_dimension":len(axes),"candidate_action_count":len(interventions),"interventions":interventions,"affine_application":expected_affine,"causal_matching":expected_causal,"claim_policy":expected_claim,"dynamics_executed":False,"reachable_set_evaluation_executed":False,"action_selection_executed":False,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["candidate_action_intervention_set_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
