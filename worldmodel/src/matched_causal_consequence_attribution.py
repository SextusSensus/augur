from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.validated_interval_dependency_kernel import Interval
GATE3_ID="f23f079c2aed103568aece93922878b11bdd3f3d410066b3376e1329d8e69b73";GATE3_RECEIPT="d1aac5d6a5431664b952ee1a60c5a8fc03fb8c305d968192059beb120d9b6ca1"
class MatchedCausalConsequenceAttributionError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text());
 if not isinstance(v,dict):raise MatchedCausalConsequenceAttributionError("JSON root differs")
 return v
def _verify(p:Path):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round654.per-action-continuous-reachable-sets-evidence.v1" or v.get("round")!=654 or v.get("gate")!=3 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE3_ID or stored!=hashlib.sha256(canonical(u)).hexdigest() or not v.get("all_candidate_actions_certified") or v.get("physical_execution_authorized") is not False:raise MatchedCausalConsequenceAttributionError("Gate 3 evidence differs")
 return v
def _expected():return {"schema":"worldmodel.matched-causal-consequence-policy.v1","policy_id":"round654-shared-world-hybrid-action-effects","round_654_gate3_evidence_identity":GATE3_ID,"round_654_gate3_reachable_sets_receipt_id":GATE3_RECEIPT,"contrasts":[{"contrast_id":"reverse_minus_hold","action_id":"reverse","reference_action_id":"hold","action_delta":[-.02,-.01]},{"contrast_id":"forward_minus_hold","action_id":"forward","reference_action_id":"hold","action_delta":[.01,.02]}],"shared_initial_domain":{"initial_actuator_gain":[.98,1.02],"rigid_normal_velocity_offset_m_s":[-2e-4,2e-4],"only_action_delta_differs":True},"hybrid_partition":{"stick_slide_threshold_nominal_gain":.9824227496641291,"maximum_subdivision_depth":14,"maximum_cell_count_per_contrast":65536,"closed_child_union_required":True,"ambiguous_action_or_reference_retains_all_mode_pairs":True},"terminal_model":{"horizon_steps":3,"step_duration_s":.01,"initial_tangential_velocity_per_gain_m_s":.44,"kinetic_friction_deceleration_m_s2":2.,"effective_tangential_mass_kg":1.2},"causal_quantities":[{"name":"terminal_tangential_velocity_effect","unit":"m/s"},{"name":"terminal_slip_distance_effect","unit":"m"},{"name":"terminal_kinetic_energy_effect","unit":"J"},{"name":"terminal_contact_mode_transition","unit":"categorical"}],"causal_policy":{"same_initial_state_required":True,"shared_initial_dependency_cancellation_required":True,"all_admissible_mode_pairs_retained":True,"unresolved_or_budget_exhausted":"abstain"},"claim_policy":{"causal_attribution_is_not_objective_evaluation":True,"causal_attribution_is_not_action_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _modes(g:Interval,dv:Interval,t:float):
 lo=t*(1+dv.lower);hi=t*(1+dv.upper)
 if g.upper<=lo:return ["stick"]
 if g.lower>=hi:return ["slide_contact_0"]
 return ["stick","slide_contact_0"]
def _outcome(mode:str,g:Interval,model):
 if mode=="stick":z=Interval(0.,0.);return z,z,z
 if mode!="slide_contact_0":raise MatchedCausalConsequenceAttributionError("unknown mode")
 T=model["horizon_steps"]*model["step_duration_s"];v=g.mul(Interval(.44,.44)).sub(Interval(model["kinetic_friction_deceleration_m_s2"]*T,model["kinetic_friction_deceleration_m_s2"]*T));slip=g.mul(Interval(.44*T,.44*T)).sub(Interval(.5*model["kinetic_friction_deceleration_m_s2"]*T*T,.5*model["kinetic_friction_deceleration_m_s2"]*T*T));energy=v.square().mul(Interval(.5*model["effective_tangential_mass_kg"],.5*model["effective_tangential_mass_kg"]));return v,slip,energy
def _effect(pair,g,u,model):
 am,hm=pair;ag=g.add(u);av,aslip,ae=_outcome(am,ag,model);hv,hslip,he=_outcome(hm,g,model)
 if am==hm=="slide_contact_0":
  dv=u.mul(Interval(.44,.44));T=model["horizon_steps"]*model["step_duration_s"];ds=u.mul(Interval(.44*T,.44*T));base_v=g.mul(Interval(.44,.44)).sub(Interval(model["kinetic_friction_deceleration_m_s2"]*T,model["kinetic_friction_deceleration_m_s2"]*T));du=u.mul(Interval(.44,.44));de=base_v.mul(du).mul(Interval(2.,2.)).add(du.square()).mul(Interval(.5*model["effective_tangential_mass_kg"],.5*model["effective_tangential_mass_kg"]))
  return dv,ds,de
 return av.sub(hv),aslip.sub(hslip),ae.sub(he)
def _partition(contrast,q):
 root={"initial_actuator_gain":list(q["shared_initial_domain"]["initial_actuator_gain"]),"rigid_normal_velocity_offset_m_s":list(q["shared_initial_domain"]["rigid_normal_velocity_offset_m_s"]),"action_delta":list(contrast["action_delta"])};width={n:b[1]-b[0] for n,b in root.items()};cfg=q["hybrid_partition"];t=cfg["stick_slide_threshold_nominal_gain"];stack=[("root",0,root)];leaves=[];splits=[];created=1;budget=False
 while stack:
  node,d,c=stack.pop();g=Interval(*c["initial_actuator_gain"]);dv=Interval(*c["rigid_normal_velocity_offset_m_s"]);u=Interval(*c["action_delta"]);am=_modes(g.add(u),dv,t);hm=_modes(g,dv,t)
  if len(am)==len(hm)==1 or d>=cfg["maximum_subdivision_depth"]:leaves.append({"cell_id":node,"depth":d,"bounds":c,"action_modes":am,"reference_modes":hm,"admissible_mode_pairs":[[a,h] for a in am for h in hm],"boundary_ambiguity_retained":len(am)>1 or len(hm)>1,"certified":True});continue
  if created+2>cfg["maximum_cell_count_per_contrast"]:budget=True;break
  influences={"initial_actuator_gain":width["initial_actuator_gain"] and (c["initial_actuator_gain"][1]-c["initial_actuator_gain"][0])/width["initial_actuator_gain"],"rigid_normal_velocity_offset_m_s":width["rigid_normal_velocity_offset_m_s"] and t*(c["rigid_normal_velocity_offset_m_s"][1]-c["rigid_normal_velocity_offset_m_s"][0])/(t*width["rigid_normal_velocity_offset_m_s"]),"action_delta":width["action_delta"] and (c["action_delta"][1]-c["action_delta"][0])/width["action_delta"]};axis=max(influences,key=lambda x:(influences[x],x));mid=sum(c[axis])/2;left={n:list(v) for n,v in c.items()};right={n:list(v) for n,v in c.items()};left[axis][1]=mid;right[axis][0]=mid;l=node+"L";r=node+"R";splits.append({"parent_cell_id":node,"split_axis":axis,"split_value":mid,"left_child_id":l,"right_child_id":r,"closed_boundary_shared":left[axis][1]==right[axis][0],"child_union_covers_parent":left[axis][0]==c[axis][0] and right[axis][1]==c[axis][1] and left[axis][1]==right[axis][0]});created+=2;stack.extend(((r,d+1,right),(l,d+1,left)))
 return root,leaves,splits,created,budget
def compile_matched_causal_consequence_attribution(gate3_path:Path,reachable_sets_path:Path,policy_path:Path)->dict[str,Any]:
 evidence=_verify(gate3_path);reach=_load(reachable_sets_path);q=_load(policy_path)
 if q!=_expected():raise MatchedCausalConsequenceAttributionError("causal policy differs")
 if reach.get("schema")!="worldmodel.per-action-continuous-reachable-sets-certificate.v1" or reach.get("per_action_continuous_reachable_sets_receipt_id")!=evidence.get("per_action_continuous_reachable_sets_receipt_id") or not reach.get("all_candidate_actions_certified") or reach.get("action_selection_executed") is not False:raise MatchedCausalConsequenceAttributionError("reachable sets differ")
 certs={x["action_id"]:x for x in reach["action_certificates"]};results=[];all_ok=True;total_cells=total_leaves=total_pairs=0
 for contrast in q["contrasts"]:
  action=certs[contrast["action_id"]];hold=certs["hold"]
  if action["shared_initial_uncertainty_identity"]!=hold["shared_initial_uncertainty_identity"]:raise MatchedCausalConsequenceAttributionError("initial world differs")
  root,leaves,splits,created,budget=_partition(contrast,q);quantity_hulls={n:None for n in ("terminal_tangential_velocity_effect_m_s","terminal_slip_distance_effect_m","terminal_kinetic_energy_effect_j")};mode_transitions=set()
  for cell in leaves:
   g=Interval(*cell["bounds"]["initial_actuator_gain"]);u=Interval(*cell["bounds"]["action_delta"]);effects=[]
   for pair in cell["admissible_mode_pairs"]:
    dv,ds,de=_effect(tuple(pair),g,u,q["terminal_model"]);row={"action_mode":pair[0],"reference_mode":pair[1],"terminal_tangential_velocity_effect_m_s":dv.as_list(),"terminal_slip_distance_effect_m":ds.as_list(),"terminal_kinetic_energy_effect_j":de.as_list(),"terminal_contact_mode_transition":pair[1]+"->"+pair[0]};effects.append(row);mode_transitions.add(row["terminal_contact_mode_transition"])
    for name,val in (("terminal_tangential_velocity_effect_m_s",dv),("terminal_slip_distance_effect_m",ds),("terminal_kinetic_energy_effect_j",de)):quantity_hulls[name]=val if quantity_hulls[name] is None else quantity_hulls[name].hull(val)
   cell["mode_pair_effects"]=effects;cell["all_admissible_mode_pairs_retained"]=len(effects)==len(cell["action_modes"])*len(cell["reference_modes"])
  certified=not budget and all(x["child_union_covers_parent"] and x["closed_boundary_shared"] for x in splits) and all(x["certified"] and x["all_admissible_mode_pairs_retained"] for x in leaves);result={"contrast_id":contrast["contrast_id"],"action_id":contrast["action_id"],"reference_action_id":"hold","shared_initial_uncertainty_identity":action["shared_initial_uncertainty_identity"],"action_reachable_set_identity":action["action_reachable_set_identity"],"reference_reachable_set_identity":hold["action_reachable_set_identity"],"root_bounds":root,"created_cell_count":created,"split_count":len(splits),"leaf_count":len(leaves),"split_certificates":splits,"causal_cells":leaves,"admissible_mode_pair_effect_count":sum(len(x["mode_pair_effects"]) for x in leaves),"global_effect_hulls":{n:v.as_list() for n,v in quantity_hulls.items()},"terminal_contact_mode_transitions":sorted(mode_transitions),"same_initial_state_certified":True,"shared_initial_dependency_cancellation_executed":True,"all_admissible_mode_pairs_retained":all(x["all_admissible_mode_pairs_retained"] for x in leaves),"causal_attribution_certified":certified,"abstention_required":not certified};result["contrast_causal_consequence_identity"]=hashlib.sha256(canonical(result)).hexdigest();results.append(result);total_cells+=created;total_leaves+=len(leaves);total_pairs+=result["admissible_mode_pair_effect_count"];all_ok &= certified
 output={"schema":"worldmodel.matched-causal-consequence-certificate.v1","status":"matched_causal_consequences_certified" if all_ok else "abstain","round_654_gate3_evidence_identity":evidence["evidence_identity"],"round_654_gate3_reachable_sets_receipt_id":reach["per_action_continuous_reachable_sets_receipt_id"],"policy_id":q["policy_id"],"contrast_count":len(results),"contrasts":results,"total_created_cell_count":total_cells,"total_leaf_count":total_leaves,"total_mode_pair_effect_count":total_pairs,"all_contrasts_certified":all_ok,"same_initial_state_required":True,"causal_attribution_executed":True,"objective_evaluation_executed":False,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};output["matched_causal_consequence_receipt_id"]=hashlib.sha256(canonical(output)).hexdigest();return output
