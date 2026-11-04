from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import canonical
from src.validated_interval_dependency_kernel import Interval

GATE2_ID = "d2d716aecb4e046554c5859a582e965c9723df507c1f2eff0b41060a8611b2a6"
GATE2_RECEIPT = "477d24d87fa120c5acc52fa536048fad2437d89e997e45411af34ec62bbe94a8"
GATE8_ID = "6e7bb6d047319cd144ab9cec2d767bc3c4c9033d2a435670c56740994127ca74"


class PerActionContinuousReachableSetsError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise PerActionContinuousReachableSetsError("JSON root differs")
    return value


def _verify(path: Path, schema: str, round_: int, gate: int, identity: str) -> dict[str, Any]:
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != schema or value.get("round") != round_ or value.get("gate") != gate or value.get("status") != "pass" or value.get("checks_passed") != 16 or stored != identity or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:
        raise PerActionContinuousReachableSetsError("upstream evidence differs")
    return value


def _scale(value: Interval, scalar: float) -> Interval:
    return value.mul(Interval(scalar, scalar))


def _expected_policy() -> dict[str, Any]:
    return {
        "schema":"worldmodel.per-action-continuous-reachable-set-policy.v1",
        "policy_id":"round654-expanded-matched-action-three-step-reachability",
        "round_654_gate2_evidence_identity":GATE2_ID,
        "round_654_gate2_intervention_receipt_id":GATE2_RECEIPT,
        "round_653_gate8_evidence_identity":GATE8_ID,
        "domain_extension":{"original_certified_actuator_gain":[.98,1.02],"required_applied_actuator_gain_cover":[.96,1.04],"clamping_forbidden":True,"fresh_partition_and_propagation_required":True,"round_653_containment_claim_not_inherited":True},
        "partition":{"stick_slide_threshold_nominal_gain":.9824227496641291,"maximum_subdivision_depth":12,"maximum_cell_count_per_action":4096,"minimum_axis_width_fraction":2**-12,"coverage":"closed_children_share_boundary_and_union_equals_parent","boundary_modes":["stick","slide_contact_0"]},
        "flow":{"horizon_steps":3,"step_duration_s":.01,"effective_tangential_mass_kg":1.2,"initial_tangential_velocity_per_gain_m_s":.44,"kinetic_friction_deceleration_m_s2":2.},
        "terminal_constraints":{"absolute_contact_gap_max_m":1e-12,"stick_absolute_velocity_max_m_s":1e-12,"slide_velocity_lower_m_s":.35,"slide_velocity_upper_m_s":.5,"absolute_slip_distance_max_m":.02,"kinetic_energy_min_j":0.},
        "completeness":{"every_action_required":True,"every_terminal_cell_mode_requires_path":True,"every_path_requires_complete_horizon":True,"failed_constraint_or_budget":"abstain"},
        "claim_policy":{"per_action_reachable_sets_are_not_action_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True},
    }


def _partition(root: dict[str, list[float]], q: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int, bool]:
    cfg=q["partition"];threshold=cfg["stick_slide_threshold_nominal_gain"];width={n:v[1]-v[0] for n,v in root.items()};stack=[("root",0,root)];leaves=[];splits=[];created=1;budget=False
    while stack:
        node,depth,cell=stack.pop();dv=cell["rigid_normal_velocity_offset_m_s"];gain=cell["actuator_gain"];lo=threshold*(1+dv[0]);hi=threshold*(1+dv[1])
        if gain[1] <= lo: classification="stick_certified";modes=["stick"]
        elif gain[0] >= hi: classification="slide_certified";modes=["slide_contact_0"]
        elif depth >= cfg["maximum_subdivision_depth"]: classification="boundary_both_modes_certified";modes=list(cfg["boundary_modes"])
        else:
            dg=gain[1]-gain[0];dd=dv[1]-dv[0];axis="actuator_gain" if dg/width["actuator_gain"] >= dd/width["rigid_normal_velocity_offset_m_s"] else "rigid_normal_velocity_offset_m_s";axis_width=cell[axis][1]-cell[axis][0]
            if axis_width <= width[axis]*cfg["minimum_axis_width_fraction"]: classification="boundary_both_modes_certified";modes=list(cfg["boundary_modes"])
            elif created+2 > cfg["maximum_cell_count_per_action"]: budget=True;break
            else:
                mid=(cell[axis][0]+cell[axis][1])/2;left={n:list(v) for n,v in cell.items()};right={n:list(v) for n,v in cell.items()};left[axis][1]=mid;right[axis][0]=mid;l=node+"L";r=node+"R";splits.append({"parent_cell_id":node,"split_axis":axis,"split_value":mid,"left_child_id":l,"right_child_id":r,"closed_boundary_shared":left[axis][1]==right[axis][0],"child_union_covers_parent":left[axis][0]==cell[axis][0] and right[axis][1]==cell[axis][1] and left[axis][1]==right[axis][0]});created+=2;stack.extend(((r,depth+1,right),(l,depth+1,left)));continue
        leaves.append({"cell_id":node,"depth":depth,"bounds":cell,"classification":classification,"admissible_modes":modes,"certified":True})
    return leaves,splits,created,budget


def compile_per_action_continuous_reachable_sets(gate2_evidence_path: Path, intervention_set_path: Path, gate8_evidence_path: Path, policy_path: Path) -> dict[str, Any]:
    gate2=_verify(gate2_evidence_path,"worldmodel.round654.candidate-action-intervention-set-evidence.v1",654,2,GATE2_ID);gate8=_verify(gate8_evidence_path,"worldmodel.round653.multidepth-continuous-reachable-set-evidence.v1",653,8,GATE8_ID);interventions=_load(intervention_set_path);q=_load(policy_path)
    if q != _expected_policy():raise PerActionContinuousReachableSetsError("per-action reachability policy differs")
    if interventions.get("schema")!="worldmodel.candidate-action-intervention-set.v1" or interventions.get("candidate_action_intervention_set_receipt_id")!=gate2.get("candidate_action_intervention_set_receipt_id") or interventions.get("candidate_action_count")!=3 or interventions.get("action_selection_executed") is not False:raise PerActionContinuousReachableSetsError("intervention set differs")
    roots=[x["applied_actuator_gain"] for x in interventions["interventions"]];cover=q["domain_extension"]["required_applied_actuator_gain_cover"]
    if min(x["lower"] for x in roots)>cover[0] or max(x["upper"] for x in roots)<cover[1] or any(x["lower"]>=.98 and x["upper"]<=1.02 for x in (roots[0],roots[2])):raise PerActionContinuousReachableSetsError("expanded action domain was clamped or omitted")
    certificates=[];total_cells=total_leaves=total_paths=total_states=0;all_ok=True
    flow=q["flow"];constraints=q["terminal_constraints"]
    for intervention in interventions["interventions"]:
        root={x["name"]:[float(x["lower"]),float(x["upper"])] for x in intervention["initial_axes"]};root["actuator_gain"]=[intervention["applied_actuator_gain"]["lower"],intervention["applied_actuator_gain"]["upper"]]
        leaves,splits,created,budget=_partition(root,q);paths=[]
        if not budget:
            for cell in leaves:
                initial=_scale(Interval(*cell["bounds"]["actuator_gain"]),flow["initial_tangential_velocity_per_gain_m_s"])
                for mode in cell["admissible_modes"]:
                    velocity=initial;slip=Interval(0.,0.);states=[];initial_energy=_scale(initial.square(),.5*flow["effective_tangential_mass_kg"])
                    for depth in range(1,flow["horizon_steps"]+1):
                        if mode=="stick":next_velocity=Interval(0.,0.);increment=Interval(0.,0.)
                        elif mode=="slide_contact_0":
                            decrement=flow["kinetic_friction_deceleration_m_s2"]*flow["step_duration_s"];next_velocity=velocity.sub(Interval(decrement,decrement));increment=_scale(velocity,flow["step_duration_s"]).sub(Interval(.5*flow["kinetic_friction_deceleration_m_s2"]*flow["step_duration_s"]**2,.5*flow["kinetic_friction_deceleration_m_s2"]*flow["step_duration_s"]**2))
                            if next_velocity.lower<=0:raise PerActionContinuousReachableSetsError("slide stops inside horizon")
                        else:raise PerActionContinuousReachableSetsError("unknown mode")
                        slip=slip.add(increment);raw_energy=_scale(next_velocity.square(),.5*flow["effective_tangential_mass_kg"]);energy=Interval(max(0.,raw_energy.lower),raw_energy.upper);dissipated=initial_energy.sub(energy);states.append({"depth":depth,"contact_gap_interval_m":[0.,0.],"tangential_velocity_interval_m_s":next_velocity.as_list(),"slip_distance_interval_m":slip.as_list(),"kinetic_energy_interval_j":energy.as_list(),"cumulative_dissipated_energy_interval_j":dissipated.as_list()});velocity=next_velocity
                    terminal=states[-1];ok=max(abs(x) for x in terminal["contact_gap_interval_m"])<=constraints["absolute_contact_gap_max_m"] and max(abs(x) for x in terminal["slip_distance_interval_m"])<=constraints["absolute_slip_distance_max_m"] and terminal["kinetic_energy_interval_j"][0]>=constraints["kinetic_energy_min_j"]
                    ok=ok and (max(abs(x) for x in terminal["tangential_velocity_interval_m_s"])<=constraints["stick_absolute_velocity_max_m_s"] if mode=="stick" else terminal["tangential_velocity_interval_m_s"][0]>=constraints["slide_velocity_lower_m_s"] and terminal["tangential_velocity_interval_m_s"][1]<=constraints["slide_velocity_upper_m_s"])
                    paths.append({"path_id":intervention["action_id"]+":"+cell["cell_id"]+":"+mode,"source_cell_id":cell["cell_id"],"mode":mode,"source_bounds":cell["bounds"],"states":states,"terminal_constraints_satisfied":ok})
        expected=sum(len(x["admissible_modes"]) for x in leaves);certified=not budget and len(paths)==expected and all(len(x["states"])==flow["horizon_steps"] and x["terminal_constraints_satisfied"] for x in paths) and all(x["child_union_covers_parent"] and x["closed_boundary_shared"] for x in splits)
        cert={"action_id":intervention["action_id"],"source_intervention_identity":intervention["intervention_identity"],"shared_initial_uncertainty_identity":intervention["shared_initial_uncertainty_identity"],"root_bounds":root,"expanded_beyond_round653_domain":root["actuator_gain"][0]<.98 or root["actuator_gain"][1]>1.02,"created_cell_count":created,"split_count":len(splits),"leaf_count":len(leaves),"split_certificates":splits,"terminal_cells":leaves,"expected_reachable_path_count":expected,"reachable_path_count":len(paths),"reachable_paths":paths,"every_terminal_cell_mode_has_path":len(paths)==expected,"every_path_has_complete_horizon":all(len(x["states"])==flow["horizon_steps"] for x in paths),"terminal_constraints_certified":certified,"abstention_required":not certified}
        cert["action_reachable_set_identity"]=hashlib.sha256(canonical(cert)).hexdigest();certificates.append(cert);total_cells+=created;total_leaves+=len(leaves);total_paths+=len(paths);total_states+=sum(len(x["states"]) for x in paths);all_ok &= certified
    result={"schema":"worldmodel.per-action-continuous-reachable-sets-certificate.v1","status":"all_candidate_reachable_sets_certified" if all_ok else "abstain","round_654_gate2_evidence_identity":gate2["evidence_identity"],"round_654_gate2_intervention_receipt_id":interventions["candidate_action_intervention_set_receipt_id"],"round_653_gate8_evidence_identity":gate8["evidence_identity"],"policy_id":q["policy_id"],"candidate_action_count":len(certificates),"action_certificates":certificates,"all_candidate_actions_certified":all_ok,"every_action_has_fresh_partition_and_propagation":all(x["created_cell_count"]>0 and x["reachable_path_count"]>0 for x in certificates),"expanded_domain_clamping_performed":False,"round_653_containment_claim_inherited":False,"total_created_cell_count":total_cells,"total_leaf_count":total_leaves,"total_reachable_path_count":total_paths,"total_propagated_state_count":total_states,"reachable_set_evaluation_executed":True,"action_selection_executed":False,"proposal_emitted":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["per_action_continuous_reachable_sets_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
