from __future__ import annotations
import hashlib,math,tempfile
from pathlib import Path
from typing import Any
from src.dimension_dag_validator import compile_dimension_dag_validation
from src.energy_derivative_compiler import _identity,_load
from src.physical_law_interval_evaluator import I,compile_interval_evaluation
from src.variable_scene_reasoning_contract import canonical
G7_EVIDENCE="5de36b1f9a48b83a5e6be3ecb6ebf84c664d4ddd6c22444de0cd8abbb4427083";G7_RECEIPT="1aba6073633fd02ad409f42a193024b393f7e257d78b43355f2ac7f30ed5bb8f";POLICY_SHA256="87116c3167b83d4c6cd242c053a53f09406353c8c4d5a6304a08e3c136915ca2";LAW_SHA256="2c1c4a9f7e959d12c01a61c4381cd7f899ba5557d5bc7a4b4341a0b8198e76a8";REQUEST_SHA256="5184ebd587f943808eb4b96892b6d6c44ec524854d07220aefc91a0f90188e8c"
class LawCompiledSelectionError(ValueError):pass
def _scale_nonnegative(interval:I,weight:float)->I:
 if weight==0.0:return I(0.0,0.0)
 return interval.mul(I(weight,weight))
def _verified(path):
 v=_load(path);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round657.heldout-law-composition-evidence.v1" or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G7_EVIDENCE or stored!=_identity(u) or v.get("heldout_law_composition_receipt_id")!=G7_RECEIPT or v.get("physical_execution_authorized") is not False:raise LawCompiledSelectionError("Gate 7 evidence differs")
 return v
def _outputs(result):
 if len(result["law_certificates"])!=1:raise LawCompiledSelectionError("rollout law count differs")
 return {x["symbol"]:x["interval"] for x in result["law_certificates"][0]["outputs"]}
def compile_law_embodied_selection(g7_path:Path,gate1_path:Path,base_gate2_path:Path,gate3_policy_path:Path,policy_path:Path,law_path:Path,request_path:Path,*,enforce_frozen_inputs=True)->dict[str,Any]:
 g7=_verified(g7_path);policy,law_set,request=map(_load,(policy_path,law_path,request_path))
 if enforce_frozen_inputs and tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in (policy_path,law_path,request_path))!=(POLICY_SHA256,LAW_SHA256,REQUEST_SHA256):raise LawCompiledSelectionError("frozen Gate 8 input differs")
 if policy.get("round_657_gate7_evidence_identity")!=g7["evidence_identity"] or policy.get("round_657_gate7_receipt_id")!=g7["heldout_law_composition_receipt_id"]:raise LawCompiledSelectionError("Gate 8 lineage differs")
 dimensions=compile_dimension_dag_validation(gate1_path,policy_path,law_path,enforce_frozen_inputs=False)
 if set(request)!={"schema","request_id","common_bindings","candidates","reachable_constraints","objective","expected_selected_action_id"}:raise LawCompiledSelectionError("selection request fields differ")
 common=request["common_bindings"];mass=common["parameter_intervals"]["mass"];dt=common["parameter_intervals"]["timestep"]
 if len(mass)!=2 or mass[0]<=0 or mass[1]<mass[0]:raise LawCompiledSelectionError("mass is singular")
 if len(dt)!=2 or dt[0]<=0 or dt[1]<dt[0]:raise LawCompiledSelectionError("timestep differs")
 candidates=request["candidates"]
 if not isinstance(candidates,list) or len(candidates)<2 or len({x.get("action_id") for x in candidates})!=len(candidates):raise LawCompiledSelectionError("candidate registry differs")
 constraints=request["reachable_constraints"];objective=request["objective"]
 if set(constraints)!={"minimum_next_position","maximum_next_position","maximum_absolute_next_velocity"}:raise LawCompiledSelectionError("reachable constraint fields differ")
 if set(objective)!={"goal_cost_weight","effort_squared_weight","robust_value","minimum_selection_margin"} or objective["robust_value"]!="upper_bound":raise LawCompiledSelectionError("selection objective differs")
 for value in list(constraints.values())+[objective[x] for x in ("goal_cost_weight","effort_squared_weight","minimum_selection_margin")]:
  if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):raise LawCompiledSelectionError("selection numeric policy differs")
 if constraints["minimum_next_position"]>constraints["maximum_next_position"] or constraints["maximum_absolute_next_velocity"]<0:raise LawCompiledSelectionError("reachable constraint bounds differ")
 if objective["goal_cost_weight"]<0 or objective["effort_squared_weight"]<0 or objective["minimum_selection_margin"]<=0:raise LawCompiledSelectionError("selection objective must be nonnegative with positive margin")
 rows=[]
 with tempfile.TemporaryDirectory(prefix="wm657-g8-bindings-") as temporary:
  directory=Path(temporary)
  for candidate in sorted(candidates,key=lambda x:x.get("action_id","")):
   if set(candidate)!={"action_id","action_force_interval"}:raise LawCompiledSelectionError("candidate fields differ")
   bindings={k:(dict(v) if isinstance(v,dict) else v) for k,v in common.items()};bindings["quantity_intervals"]=dict(common["quantity_intervals"]);bindings["quantity_intervals"]["action_force"]=candidate["action_force_interval"]
   path=directory/(candidate["action_id"]+".json");path.write_bytes(canonical(bindings));evaluation=compile_interval_evaluation(base_gate2_path,gate3_policy_path,law_path,path,enforce_frozen_inputs=False);outputs=_outputs(evaluation)
   if set(outputs)!=set(policy["required_outputs"]):raise LawCompiledSelectionError("rollout outputs differ")
   force=I(*outputs["bounded_force"]);position=I(*outputs["next_position"]);velocity=I(*outputs["next_velocity"]);goal=I(*outputs["goal_cost"])
   effort=force.square();weighted_goal=_scale_nonnegative(goal,objective["goal_cost_weight"]);weighted_effort=_scale_nonnegative(effort,objective["effort_squared_weight"]);total=weighted_goal.add(weighted_effort)
   checks={"minimum_position":position.lo>=constraints["minimum_next_position"],"maximum_position":position.hi<=constraints["maximum_next_position"],"maximum_absolute_velocity":max(abs(velocity.lo),abs(velocity.hi))<=constraints["maximum_absolute_next_velocity"]};eligible=all(checks.values())
   row={"action_id":candidate["action_id"],"action_force_interval":candidate["action_force_interval"],"bounded_force_interval":force.as_list(),"acceleration_interval":outputs["acceleration"],"next_velocity_interval":velocity.as_list(),"next_position_interval":position.as_list(),"goal_cost_interval":goal.as_list(),"effort_squared_interval":effort.as_list(),"total_objective_interval":total.as_list(),"robust_worst_case_objective":total.hi,"reachable_constraint_checks":checks,"all_reachable_constraints_certified":eligible,"eligibility":"eligible" if eligible else "ineligible_unresolved_or_violated_constraint","interval_evaluation_receipt_id":evaluation["interval_evaluation_receipt_id"]};row["candidate_certificate_id"]=_identity(row);rows.append(row)
 eligible=sorted((x for x in rows if x["all_reachable_constraints_certified"]),key=lambda x:(x["robust_worst_case_objective"],x["action_id"]))
 selected=None;margin=None;abstention=None
 if not eligible:abstention="no_eligible_candidate"
 elif len(eligible)==1:selected=eligible[0]
 else:
  margin=eligible[1]["robust_worst_case_objective"]-eligible[0]["robust_worst_case_objective"]
  if margin>=objective["minimum_selection_margin"]:selected=eligible[0]
  else:abstention="insufficient_selection_margin"
 selected_id=None if selected is None else selected["action_id"]
 expected_selected_action_id=request["expected_selected_action_id"]
 result={"schema":"worldmodel.round657.law-compiled-embodied-selection-certificate.v1","status":"robust_action_proposal_certified" if selected else "abstained","round_657_gate7_evidence_identity":g7["evidence_identity"],"round_657_gate7_receipt_id":g7["heldout_law_composition_receipt_id"],"request_id":request["request_id"],"dimension_dag_validation_receipt_id":dimensions["dimension_dag_validation_receipt_id"],"dimension_counts":dimensions["counts"],"candidate_certificates":rows,"eligible_action_ids":[x["action_id"] for x in eligible],"selected_action_id":selected_id,"expected_selected_action_id":expected_selected_action_id,"selection_matches_expectation":selected_id==expected_selected_action_id,"selection_margin":margin,"abstention_reason":abstention,"law_compiled_rollouts_executed":True,"reachable_constraints_evaluated":True,"robust_minimax_selection_executed":True,"proposal_emitted":selected is not None,"proposal_only":True,"one_step_fixture_only":True,"long_horizon_reachability_claimed":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["law_compiled_selection_receipt_id"]=_identity(result);return result
__all__=["LawCompiledSelectionError","compile_law_embodied_selection"]
