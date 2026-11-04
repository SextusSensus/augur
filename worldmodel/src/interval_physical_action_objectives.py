from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.validated_interval_dependency_kernel import Interval
G5_ID="66eb26079b0060ac0e15fc1ac33f97d635d4836af4d41c9ab02b4ac90b0fd107";G5_RECEIPT="d78dbe20cfff3eead4232135f99b625748e8eb959d22a37111b2f348e2c4993f";G3_RECEIPT="d1aac5d6a5431664b952ee1a60c5a8fc03fb8c305d968192059beb120d9b6ca1";G2_RECEIPT="477d24d87fa120c5acc52fa536048fad2437d89e997e45411af34ec62bbe94a8"
class IntervalPhysicalActionObjectivesError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text());
 if not isinstance(v,dict):raise IntervalPhysicalActionObjectivesError("JSON root differs")
 return v
def _verify_evidence(p):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round654.terminal-reachable-cell-constraint-evidence.v1" or v.get("round")!=654 or v.get("gate")!=5 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G5_ID or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise IntervalPhysicalActionObjectivesError("Gate 5 evidence differs")
 return v
def _verify_artifact(p,schema,key,receipt):
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=receipt or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise IntervalPhysicalActionObjectivesError("upstream artifact differs")
 return v
def _expected():return {"schema":"worldmodel.interval-physical-objective-policy.v1","policy_id":"round654-five-term-reachable-path-objectives","round_654_gate5_evidence_identity":G5_ID,"round_654_gate5_constraint_receipt_id":G5_RECEIPT,"round_654_gate3_reachable_sets_receipt_id":G3_RECEIPT,"round_654_gate2_intervention_receipt_id":G2_RECEIPT,"objective_terms":{"task_error":{"weight":.4,"target_terminal_tangential_velocity_m_s":.4,"normalization_scale_m_s":.4,"clip":[0.,1.]},"effort":{"weight":.2,"normalization_action_delta":.02,"clip":[0.,1.]},"contact_risk":{"weight":.2,"stick":.1,"slide_contact_0":.4},"uncertainty_width":{"weight":.15,"normalization_terminal_velocity_width_m_s":.05,"clip":[0.,1.]},"information_gain_credit":{"weight":-.05,"boundary_both_modes":1.,"single_mode":0.}},"normalization":{"all_terms_dimensionless":True,"sum_absolute_weights":1.,"outward_interval_arithmetic":True},"aggregation":{"one_record_per_reachable_path":True,"action_objective_is_hull_of_path_cost_intervals":True,"robust_value_is_action_hull_upper_bound":True,"only_gate5_eligible_actions_evaluated":True},"failure_policy":{"missing_path_or_term":"abstain","nonfinite_or_out_of_range_term":"refuse"},"claim_policy":{"objective_evaluation_is_not_action_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _clip(i:Interval,lo=0.,hi=1.):return Interval(max(lo,i.lower),min(hi,i.upper))
def _absolute_distance(i:Interval,target:float):
 if i.upper<target:return Interval(target-i.upper,target-i.lower)
 if i.lower>target:return Interval(i.lower-target,i.upper-target)
 return Interval(0.,max(target-i.lower,i.upper-target))
def _abs_interval(i:Interval):
 if i.lower>=0:return i
 if i.upper<=0:return Interval(-i.upper,-i.lower)
 return Interval(0.,max(-i.lower,i.upper))
def compile_interval_physical_action_objectives(g5e_path:Path,constraint_path:Path,reach_path:Path,intervention_path:Path,policy_path:Path)->dict[str,Any]:
 g5=_verify_evidence(g5e_path);constraints=_verify_artifact(constraint_path,"worldmodel.terminal-reachable-cell-constraint-certificate.v1","terminal_reachable_cell_constraint_receipt_id",G5_RECEIPT);reach=_verify_artifact(reach_path,"worldmodel.per-action-continuous-reachable-sets-certificate.v1","per_action_continuous_reachable_sets_receipt_id",G3_RECEIPT);interventions=_verify_artifact(intervention_path,"worldmodel.candidate-action-intervention-set.v1","candidate_action_intervention_set_receipt_id",G2_RECEIPT);q=_load(policy_path)
 if q!=_expected():raise IntervalPhysicalActionObjectivesError("objective policy differs")
 if constraints.get("eligible_action_ids")!=["reverse","hold","forward"] or constraints.get("round_654_gate3_reachable_sets_receipt_id")!=G3_RECEIPT or not reach.get("all_candidate_actions_certified") or interventions.get("candidate_action_count")!=3 or g5.get("terminal_reachable_cell_constraint_receipt_id")!=G5_RECEIPT:raise IntervalPhysicalActionObjectivesError("upstream eligibility differs")
 terms=q["objective_terms"];weights={n:x["weight"] for n,x in terms.items()};actions=[];inter_by_id={x["action_id"]:x for x in interventions["interventions"]};total_paths=0
 for action in reach["action_certificates"]:
  if action["action_id"] not in constraints["eligible_action_ids"]:continue
  intervention=inter_by_id[action["action_id"]];aenv=Interval(intervention["action_envelope"]["lower"],intervention["action_envelope"]["upper"]);effort=_clip(_abs_interval(aenv).mul(Interval(1/terms["effort"]["normalization_action_delta"],1/terms["effort"]["normalization_action_delta"])))
  cells={x["cell_id"]:x for x in action["terminal_cells"]};rows=[];hulls={n:None for n in terms};cost_hull=None
  for path in action["reachable_paths"]:
   if len(path["states"])!=3:raise IntervalPhysicalActionObjectivesError("path horizon differs")
   terminal=path["states"][-1];velocity=Interval(*terminal["tangential_velocity_interval_m_s"]);task=_clip(_absolute_distance(velocity,terms["task_error"]["target_terminal_tangential_velocity_m_s"]).mul(Interval(1/terms["task_error"]["normalization_scale_m_s"],1/terms["task_error"]["normalization_scale_m_s"])));risk=Interval(terms["contact_risk"][path["mode"]],terms["contact_risk"][path["mode"]]);width=_clip(Interval(velocity.upper-velocity.lower,velocity.upper-velocity.lower).mul(Interval(1/terms["uncertainty_width"]["normalization_terminal_velocity_width_m_s"],1/terms["uncertainty_width"]["normalization_terminal_velocity_width_m_s"])));cell=cells[path["source_cell_id"]];info_value=terms["information_gain_credit"]["boundary_both_modes"] if cell["classification"]=="boundary_both_modes_certified" else terms["information_gain_credit"]["single_mode"];info=Interval(info_value,info_value);values={"task_error":task,"effort":effort,"contact_risk":risk,"uncertainty_width":width,"information_gain_credit":info};cost=Interval(0.,0.)
   for name,value in values.items():
    if not (0<=value.lower<=value.upper<=1) or not all(math.isfinite(x) for x in (value.lower,value.upper)):raise IntervalPhysicalActionObjectivesError("objective term outside normalized range")
    cost=cost.add(value.mul(Interval(weights[name],weights[name])));hulls[name]=value if hulls[name] is None else hulls[name].hull(value)
   row={"path_id":path["path_id"],"source_cell_id":path["source_cell_id"],"mode":path["mode"],"term_intervals":{n:v.as_list() for n,v in values.items()},"weighted_total_cost_interval":cost.as_list()};row["path_objective_identity"]=hashlib.sha256(canonical(row)).hexdigest();rows.append(row);cost_hull=cost if cost_hull is None else cost_hull.hull(cost)
  if len(rows)!=action["reachable_path_count"]:raise IntervalPhysicalActionObjectivesError("missing objective path")
  result={"action_id":action["action_id"],"action_reachable_set_identity":action["action_reachable_set_identity"],"path_objective_count":len(rows),"path_objectives":rows,"term_global_hulls":{n:v.as_list() for n,v in hulls.items()},"action_total_cost_hull":cost_hull.as_list(),"robust_worst_case_cost":cost_hull.upper,"all_paths_evaluated":True};result["action_objective_identity"]=hashlib.sha256(canonical(result)).hexdigest();actions.append(result);total_paths+=len(rows)
 all_ok=len(actions)==len(constraints["eligible_action_ids"]) and total_paths==reach["total_reachable_path_count"]
 output={"schema":"worldmodel.interval-physical-action-objective-certificate.v1","status":"all_eligible_action_objectives_certified" if all_ok else "abstain","round_654_gate5_evidence_identity":g5["evidence_identity"],"round_654_gate5_constraint_receipt_id":constraints["terminal_reachable_cell_constraint_receipt_id"],"round_654_gate3_reachable_sets_receipt_id":reach["per_action_continuous_reachable_sets_receipt_id"],"round_654_gate2_intervention_receipt_id":interventions["candidate_action_intervention_set_receipt_id"],"policy_id":q["policy_id"],"objective_weights":weights,"sum_absolute_weights":sum(abs(x) for x in weights.values()),"eligible_action_count":len(actions),"action_objectives":actions,"total_path_objective_count":total_paths,"all_eligible_actions_and_paths_evaluated":all_ok,"objective_evaluation_executed":True,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};output["interval_physical_action_objective_receipt_id"]=hashlib.sha256(canonical(output)).hexdigest();return output
