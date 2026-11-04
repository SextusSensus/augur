"""Gate close-to-attachment proposals on fresh force-closure evidence and later observation."""
from __future__ import annotations
import hashlib,json,math,re
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .polyhedral_force_closure import certify_polyhedral_force_closure

def _bytes(v:Any)->bytes:return (json.dumps(v,separators=(",",":"),sort_keys=True)+"\n").encode()
def _identity(v:Any)->str:return hashlib.sha256(_bytes(v)).hexdigest()[:16]
def _id(v:Any,label:str)->str:
 if not isinstance(v,str) or not re.fullmatch(r"[0-9a-f]{64}",v):raise ContractValidationError(f"{label} invalid")
 return v
def propose_force_aware_attachment(observation:Mapping[str,Any],close_action:Mapping[str,Any],contact_evidence:Mapping[str,Any])->dict[str,Any]:
 if not isinstance(observation,Mapping) or set(observation)!={"schema_version","observation_id","tick","robot_id","object_id","relation","relative_distance_m","grasp_distance_m"} or observation["schema_version"]!="worldmodel-observed-grasp-state/1.0":raise ContractValidationError("grasp observation fields differ")
 if not isinstance(close_action,Mapping) or set(close_action)!={"schema_version","action_id","tick","robot_id","object_id","command","maximum_normal_force_per_contact_n"} or close_action["schema_version"]!="worldmodel-close-action/1.0":raise ContractValidationError("close action fields differ")
 required={"schema_version","evidence_id","observed_tick","robot_id","object_id","object_com_world","contact_points_world","inward_normals_world","tangent_directions_world","friction_coefficients","normal_force_caps_n","characteristic_length_m","external_wrenches_world","cone_sides"}
 if not isinstance(contact_evidence,Mapping) or set(contact_evidence)!=required or contact_evidence["schema_version"]!="worldmodel-grasp-contact-evidence/1.0":raise ContractValidationError("contact evidence fields differ")
 oid=_id(observation["observation_id"],"observation ID");aid=_id(close_action["action_id"],"action ID");eid=_id(contact_evidence["evidence_id"],"contact evidence ID");tick=observation["tick"]
 if not isinstance(tick,int) or isinstance(tick,bool) or tick<0 or close_action["tick"]!=tick or contact_evidence["observed_tick"]!=tick:raise ContractValidationError("close/contact evidence is not fresh and time aligned")
 if observation["relation"]!="source_support" or close_action["command"]!="close" or any(observation[x]!=close_action[x] or observation[x]!=contact_evidence[x] for x in ("robot_id","object_id")):raise ContractValidationError("close actor, object, command, or prior relation differs")
 distance=observation["relative_distance_m"];grasp_distance=observation["grasp_distance_m"];limit=close_action["maximum_normal_force_per_contact_n"]
 if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in (distance,grasp_distance,limit)) or distance<0 or grasp_distance<=0 or limit<=0:raise ContractValidationError("grasp distance or force limit invalid")
 caps=np.asarray(contact_evidence["normal_force_caps_n"],float)
 if caps.ndim!=1 or np.any(caps>limit+1e-12):raise ContractValidationError("contact evidence exceeds commanded force limit")
 certificate=certify_polyhedral_force_closure(contact_evidence["object_com_world"],contact_evidence["contact_points_world"],contact_evidence["inward_normals_world"],contact_evidence["tangent_directions_world"],contact_evidence["friction_coefficients"],contact_evidence["normal_force_caps_n"],contact_evidence["characteristic_length_m"],contact_evidence["external_wrenches_world"],contact_evidence["cone_sides"])
 within=distance<=grasp_distance;admissible=bool(within and certificate["grasp_stable"]);reason="admissible_force_aware_close" if admissible else "outside_grasp_distance" if not within else "force_closure_absent" if not certificate["force_closure"] else "external_wrench_not_resisted"
 scientific={"schema_version":"worldmodel-force-aware-attachment-proposal/1.0","observation_id":oid,"action_id":aid,"contact_evidence_id":eid,"tick":tick,"robot_id":observation["robot_id"],"object_id":observation["object_id"],"prior_relation":"source_support","within_grasp_distance":within,"force_closure_certificate_id":certificate["certificate_id"],"force_closure":certificate["force_closure"],"all_external_wrenches_resisted":certificate["all_external_wrenches_resisted"],"attachment_transition_proposed":admissible,"reason":reason,"memory_committed":False,"authority":{"proposal_only":True,"hardware_approved":False,"execution_authorized":False}}
 return {**scientific,"proposal_id":_identity(scientific),"force_closure_certificate":certificate}
def reconcile_attachment_observation(proposal:Mapping[str,Any],next_observation:Mapping[str,Any])->dict[str,Any]:
 if not isinstance(proposal,Mapping) or proposal.get("schema_version")!="worldmodel-force-aware-attachment-proposal/1.0" or proposal.get("memory_committed") is not False:raise ContractValidationError("attachment proposal invalid")
 unsigned={k:v for k,v in proposal.items() if k not in {"proposal_id","force_closure_certificate"}}
 if proposal.get("proposal_id")!=_identity(unsigned) or proposal.get("force_closure_certificate_id")!=proposal.get("force_closure_certificate",{}).get("certificate_id"):raise ContractValidationError("attachment proposal identity differs")
 fields={"schema_version","observation_id","tick","robot_id","object_id","relation","causal_action_id"}
 if not isinstance(next_observation,Mapping) or set(next_observation)!=fields or next_observation["schema_version"]!="worldmodel-observed-grasp-relation/1.0":raise ContractValidationError("next grasp observation fields differ")
 _id(next_observation["observation_id"],"next observation ID");_id(next_observation["causal_action_id"],"causal action ID")
 if next_observation["tick"]<=proposal["tick"] or next_observation["causal_action_id"]!=proposal["action_id"] or next_observation["robot_id"]!=proposal["robot_id"] or next_observation["object_id"]!=proposal["object_id"] or next_observation["relation"] not in {"source_support","attachment"}:raise ContractValidationError("next observation lineage, time, or relation differs")
 proposed=proposal["attachment_transition_proposed"];relation=next_observation["relation"]
 if not proposed and relation=="attachment":status="quarantined_unjustified_attachment";accepted=None;attachment=False;retry=False
 elif proposed and relation=="attachment":status="observed_attachment_accepted";accepted="attachment";attachment=True;retry=False
 else:status="observed_no_attachment_retry" if proposed else "observed_rejected_close_remains_supported";accepted="source_support";attachment=False;retry=bool(proposed)
 scientific={"schema_version":"worldmodel-force-aware-attachment-reconciliation/1.0","proposal_id":proposal["proposal_id"],"next_observation_id":next_observation["observation_id"],"causal_action_id":proposal["action_id"],"status":status,"accepted_relation":accepted,"attachment_accepted":attachment,"retry_close":retry,"prediction_committed_to_memory":False,"fresh_observation_required":True,"authority":{"proposal_only":True,"hardware_approved":False,"execution_authorized":False}}
 return {**scientific,"reconciliation_id":_identity(scientific)}
__all__=["propose_force_aware_attachment","reconcile_attachment_observation"]
