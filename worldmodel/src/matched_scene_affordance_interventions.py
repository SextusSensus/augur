from __future__ import annotations
import copy,hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
G4_ID="1392369a1ada5a24a40034eae1c54cda1fe4c3a5e56148e0b3680c84b058d7b3";G4_RECEIPT="4c79e6d5084ee3c30a47518e252ba4b9921ba948f590d1ab68453d6a8aa633c1"
class MatchedSceneAffordanceInterventionsError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise MatchedSceneAffordanceInterventionsError("JSON root differs")
 return v
def _verified(p:Path,schema:str,key:str,identity:str,required:dict[str,Any])->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=identity or stored!=hashlib.sha256(canonical(u)).hexdigest() or any(v.get(k)!=x for k,x in required.items()) or v.get("physical_execution_authorized") is not False:raise MatchedSceneAffordanceInterventionsError("upstream evidence differs")
 return v
def _expected()->dict[str,Any]:
 return {"schema":"worldmodel.matched-scene-affordance-intervention-policy.v1","policy_id":"round655-three-matched-interventions-two-refusal-controls","round_655_gate4_evidence_identity":G4_ID,"round_655_gate4_affordance_receipt_id":G4_RECEIPT,"horizon_s":.2,"interventions":[{"action_family":"push","target_id":"cube","intervention_variable":"robot_push_y_displacement_m","active_value_interval":[.08,.1],"control_value_interval":[0.,0.],"expected_effect":"positive_cube_y_displacement"},{"action_family":"grasp","target_id":"cube","intervention_variable":"gripper_closure","active_value":"closed","control_value":"open","expected_effect":"cube_attachment_created"},{"action_family":"place","target_id":"table","intervention_variable":"gripper_release","active_value":"released","control_value":"retained","conditional_context":"cube_carried_under_gate4_grasp_certificate","expected_effect":"support_created_attachment_removed_contact_preserved"}],"refusal_controls":[{"action_family":"traverse","target_id":"person","expected_reason":"constraint_failure"},{"action_family":"open","target_id":"door","expected_reason":"constraint_failure"}],"matching":{"same_scene_identity":True,"same_state_sequence":True,"same_entity_states_except_intervention_consequence":True,"same_uncertainty_model":True,"intervention_variable_is_only_exogenous_difference":True,"all_six_entities_in_each_consequence":True},"attribution":{"interval_difference":"active_minus_control","discrete_relation_difference_required":True,"zero_effect_must_not_be_promoted":True,"invalid_affordances_must_not_execute":True},"failure_policy":{"unmatched_initial_context":"refuse","missing_entity_consequence":"refuse","invalid_affordance_execution":"refuse","effect_interval_contains_wrong_sign":"unresolved","stale_or_mismatched_lineage":"refuse"},"claim_policy":{"matched_fixture_effect_is_not_population_causality":True,"causal_attribution_is_not_joint_reachability":True,"causal_attribution_is_not_action_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _propagate(nodes:list[dict[str,Any]],h:float)->list[dict[str,Any]]:
 out=[]
 for node in nodes:
  x={"entity_id":node["entity_id"],"type":node["state"]["type"],"position_intervals_m":copy.deepcopy(node["state"]["position_intervals_m"]),"velocity_intervals_m_s":copy.deepcopy(node["state"]["velocity_intervals_m_s"]),"relation_state":{"attached_to_robot":False,"supported_by_table":node["entity_id"]=="cube","contacts_table":node["entity_id"]=="cube"}}
  for i in range(3):
   p=x["position_intervals_m"][i];v=x["velocity_intervals_m_s"][i];x["position_intervals_m"][i]=[p[0]+h*v[0],p[1]+h*v[1]]
  out.append(x)
 return out
def _identity(v:dict[str,Any])->str:return hashlib.sha256(canonical(v)).hexdigest()
def compile_matched_scene_affordance_interventions(gate4_evidence_path:Path,affordance_path:Path,scene_path:Path,policy_path:Path)->dict[str,Any]:
 ev=_verified(gate4_evidence_path,"worldmodel.round655.capability-conditioned-affordances-evidence.v1","evidence_identity",G4_ID,{"gate":4,"status":"pass","checks_passed":16})
 aff=_verified(affordance_path,"worldmodel.capability-conditioned-affordance-certificate-set.v1","capability_conditioned_affordance_receipt_id",G4_RECEIPT,{"status":"five_affordance_families_certified","all_requirements_complete":True})
 scene=_load(scene_path);u=dict(scene);receipt=u.pop("persistent_uncertain_scene_graph_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(u)).hexdigest() or scene.get("head",{}).get("scene_state_identity")!=aff["scene_state_identity"] or scene.get("head",{}).get("state_sequence")!=aff["state_sequence"] or scene.get("physical_execution_authorized") is not False:raise MatchedSceneAffordanceInterventionsError("scene lineage differs")
 q=_load(policy_path)
 if q!=_expected():raise MatchedSceneAffordanceInterventionsError("intervention policy differs")
 cert={x["action_family"]:x for x in aff["affordance_certificates"]};nodes=scene["head"]["nodes"];base=_propagate(nodes,q["horizon_s"]);records=[]
 if len(base)!=6 or len({x["entity_id"] for x in base})!=6:raise MatchedSceneAffordanceInterventionsError("scene consequence incomplete")
 for spec in q["interventions"]:
  family=spec["action_family"]
  if cert[family]["validity"]!="valid":raise MatchedSceneAffordanceInterventionsError("valid intervention differs")
  control=copy.deepcopy(base);active=copy.deepcopy(base);context={"scene_state_identity":scene["head"]["scene_state_identity"],"state_sequence":scene["head"]["state_sequence"],"uncertainty_model":"closed_interval_endpoint_propagation","conditional_context":spec.get("conditional_context")}
  effect:dict[str,Any]
  if family=="push":
   c=next(x for x in active if x["entity_id"]=="cube");d=spec["active_value_interval"];c["position_intervals_m"][1]=[c["position_intervals_m"][1][0]+d[0],c["position_intervals_m"][1][1]+d[1]];effect={"entity_id":"cube","coordinate":"y","active_minus_control_interval_m":d,"sign":"strictly_positive"}
  elif family=="grasp":
   next(x for x in active if x["entity_id"]=="cube")["relation_state"]["attached_to_robot"]=True;effect={"entity_id":"cube","relation":"attached_to_robot","active":True,"control":False,"created":True}
  else:
   # Place is explicitly conditional on the carried-object state certified by
   # the valid grasp affordance. Both branches share that context; release is
   # the sole exogenous difference.
   placement=cert[family]["predicted_consequence"]["placement_center_world_m"]
   for branch in (control,active):
    cube=next(x for x in branch if x["entity_id"]=="cube");cube["position_intervals_m"]=[[v,v] for v in placement];cube["velocity_intervals_m_s"]=[[0.,0.],[0.,0.],[0.,0.]];cube["relation_state"]={"attached_to_robot":True,"supported_by_table":False,"contacts_table":True}
   a=next(x for x in active if x["entity_id"]=="cube");a["relation_state"]={"attached_to_robot":False,"supported_by_table":True,"contacts_table":True};effect={"entity_id":"cube","relations":{"attached_to_robot":{"active":False,"control":True},"supported_by_table":{"active":True,"control":False},"contacts_table":{"active":True,"control":True}},"attachment_removed":True,"support_created":True,"contact_preserved":True}
  pair={"action_family":family,"target_id":spec["target_id"],"status":"matched_intervention_attributed","matched_initial_context":context,"intervention":{"variable":spec["intervention_variable"],"active_value":spec.get("active_value",spec.get("active_value_interval")),"control_value":spec.get("control_value",spec.get("control_value_interval")),"only_exogenous_difference":True},"control_consequence":control,"active_consequence":active,"causal_effect":effect,"affordance_certificate_identity":cert[family]["affordance_certificate_identity"],"matched_entity_count":6,"physical_execution_performed":False};pair["matched_pair_identity"]=_identity(pair);records.append(pair)
 for spec in q["refusal_controls"]:
  family=spec["action_family"];c=cert[family]
  if c["validity"]!="invalid" or c["failure_reason"]!=spec["expected_reason"]:raise MatchedSceneAffordanceInterventionsError("refusal control differs")
  row={"action_family":family,"target_id":spec["target_id"],"status":"intervention_refused","reason":c["failure_reason"],"affordance_certificate_identity":c["affordance_certificate_identity"],"intervention_executed":False,"causal_effect_claimed":False,"physical_execution_performed":False};row["refusal_control_identity"]=_identity(row);records.append(row)
 valid=all(x["status"]=="matched_intervention_attributed" and x["matched_entity_count"]==6 for x in records[:3]) and all(x["status"]=="intervention_refused" and not x["intervention_executed"] for x in records[3:])
 out={"schema":"worldmodel.matched-scene-affordance-intervention-set.v1","status":"three_effects_attributed_two_invalid_refused" if valid else "incomplete","round_655_gate4_evidence_identity":ev["evidence_identity"],"round_655_gate4_affordance_receipt_id":aff["capability_conditioned_affordance_receipt_id"],"scene_state_identity":scene["head"]["scene_state_identity"],"state_sequence":scene["head"]["state_sequence"],"policy_id":q["policy_id"],"horizon_s":q["horizon_s"],"record_count":len(records),"matched_intervention_count":3,"refusal_control_count":2,"records":records,"all_effects_attributed":valid,"matched_intervention_execution_executed":True,"joint_scene_reachability_executed":False,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"population_causality_claimed":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["matched_scene_affordance_intervention_receipt_id"]=_identity(out);return out
