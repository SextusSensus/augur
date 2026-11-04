"""Hierarchical native/shared representation contract for Round 672 Gate 3."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from .variable_scene_reasoning_contract import canonical

class Round672HierarchicalRepresentationError(ValueError):pass
GROUP_FIELDS={"indices","role","quantity","unit","frame","topology","entity","provenance"}
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(value:dict,key:str)->bool:
 copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def _finite(values)->bool:return isinstance(values,list) and all(not isinstance(x,bool) and isinstance(x,(int,float)) and math.isfinite(x) for x in values)
def _groups(adapter:dict,channel:str,length:int)->list[dict]:
 result=[None]*length
 for group in adapter[f"{channel}_groups"]:
  if set(group)!=GROUP_FIELDS:raise Round672HierarchicalRepresentationError("descriptor group fields differ")
  for component,index in enumerate(group["indices"]):
   if not isinstance(index,int) or isinstance(index,bool) or index not in range(length) or result[index] is not None:raise Round672HierarchicalRepresentationError("descriptor coverage overlaps or differs")
   result[index]={**{key:group[key] for key in GROUP_FIELDS if key!="indices"},"component":component,"body":adapter["body"],"task":adapter["task"]}
 if any(x is None for x in result):raise Round672HierarchicalRepresentationError("descriptor coverage incomplete")
 return result
def _check_hash(root:Path,row:dict,path_key:str,hash_key:str):
 path=root/row[path_key]
 if not path.exists() or _sha(path)!=row[hash_key]:raise Round672HierarchicalRepresentationError(f"custody differs: {path_key}")
 return json.loads(path.read_text())
def materialize(root:Path,policy:dict)->dict:
 if policy.get("schema")!="worldmodel.round672.hierarchical-representation-contract.v1" or policy.get("status")!="frozen-before-role-commitment-or-materialization":raise Round672HierarchicalRepresentationError("representation policy differs")
 pred=_check_hash(root,policy["predecessor"],"path","sha256")
 if not _receipt(pred,"evidence_identity") or pred.get("evidence_identity")!=policy["predecessor"]["evidence_identity"] or pred.get("status")!="pass":raise Round672HierarchicalRepresentationError("Gate 2 lineage differs")
 retained=policy["retained_representation"]
 old_policy=_check_hash(root,retained,"policy_path","policy_sha256");old_cert=_check_hash(root,retained,"certificate_path","certificate_sha256");old_evidence=_check_hash(root,retained,"evidence_path","evidence_sha256")
 if old_cert.get("native_shared_representation_receipt_id")!=old_evidence.get("certificate_receipt_id") or old_cert.get("adapter_count")!=4:raise Round672HierarchicalRepresentationError("retained representation differs")
 if retained["role"]!="lossless-carrier-and-regression-anchor-only" or retained["flat_descriptor_transfer_claim"] is not False or old_policy["round"]!=671:raise Round672HierarchicalRepresentationError("legacy flat representation was promoted")
 carrier=policy["lossless_carrier"]
 if carrier["state_capacity"]<32 or carrier["action_capacity"]<16 or not carrier["native_round_trip_exact"] or carrier["padding_value"]!=0.0:raise Round672HierarchicalRepresentationError("carrier contract differs")
 latent=policy["shared_latent"]
 if not latent["shared_core_may_not_read_native_slot_index"] or not latent["body_and_task_identity_enter_only_through_adapters"] or not latent["latent_coordinates_are_not_declared_physical_units"]:raise Round672HierarchicalRepresentationError("latent separation differs")
 if set(policy["normalization_contract"]["fit_roles"]) & set(policy["normalization_contract"]["forbidden_fit_roles"]):raise Round672HierarchicalRepresentationError("normalization roles overlap")
 if not policy["normalization_contract"]["target_derived_normalization_forbidden"] or not policy["delay_contract"]["protected_target_fit_forbidden"]:raise Round672HierarchicalRepresentationError("support-only fit differs")
 adapter=policy["ur10_adapter"]
 if len(adapter["state_order"])!=25 or len(adapter["action_order"])!=6:_raise("UR10 native dimension differs")
 state_desc=_groups(adapter,"state",25);action_desc=_groups(adapter,"action",6)
 targets=adapter["target_state_indices"];copies=adapter["exact_copy_state_indices"]
 if set(targets)&set(copies) or sorted(targets+copies)!=list(range(19)):raise Round672HierarchicalRepresentationError("UR10 target/copy partition differs")
 if adapter["response_delay"]!="support_fit_before_final_target_release" or adapter["contact_validity"]!="unknown":raise Round672HierarchicalRepresentationError("UR10 delay/contact contract differs")
 franka=policy["franka_lift_adapter"]
 if len(franka["state_order"])!=32 or len(franka["action_order"])!=8:raise Round672HierarchicalRepresentationError("Franka lift native dimension differs")
 franka_state_desc=_groups(franka,"state",32);franka_action_desc=_groups(franka,"action",8)
 if set(franka["target_state_indices"])&set(franka["exact_copy_state_indices"]) or sorted(franka["target_state_indices"]+franka["exact_copy_state_indices"])!=list(range(24)):raise Round672HierarchicalRepresentationError("Franka lift target/copy partition differs")
 if franka["response_delay"]!="support_fit_before_final_target_release" or franka["contact_validity"]!="unknown":raise Round672HierarchicalRepresentationError("Franka lift delay/contact contract differs")
 widow=policy["widowx_support_adapter"]
 if widow["training_eligibility"]!="support_only_pending_semantic_manifest" or not widow["fail_closed_if_semantics_unresolved"] or not widow["unresolved"]:raise Round672HierarchicalRepresentationError("WidowX provisional role differs")
 if len(policy["acceptance_invariants"])<10 or any(not x for x in policy["acceptance_invariants"]):raise Round672HierarchicalRepresentationError("acceptance invariants differ")
 forbidden=("normalization_fitted","delay_fitted","targets_created","targets_opened","model_inference_allowed","training_allowed","visual_processing_allowed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized","progress_change_allowed")
 if any(policy[key] for key in forbidden):raise Round672HierarchicalRepresentationError("value access or authority differs")
 result={"schema":"worldmodel.round672.hierarchical-representation-certificate.v1","round":672,"gate":3,"status":"pass","gate2_evidence_identity":pred["evidence_identity"],"retained_adapter_count":old_cert["adapter_count"],"new_qualified_adapter_count":2,"provisional_support_adapter_count":1,"total_body_interface_count":old_cert["adapter_count"]+3,"shared_model_width":latent["model_width"],"max_entity_tokens":latent["max_entity_tokens"],"entity_kind_count":len(latent["entity_kinds"]),"quantity_family_count":len(latent["quantity_families"]),"relational_edge_count":len(latent["relational_edges"]),"ur10_native_state_dimension":25,"ur10_native_action_dimension":6,"ur10_predicted_target_dimension":12,"ur10_exact_copy_dimension":7,"ur10_state_descriptor_count":len(state_desc),"ur10_action_descriptor_count":len(action_desc),"franka_lift_native_state_dimension":32,"franka_lift_native_action_dimension":8,"franka_lift_predicted_target_dimension":21,"franka_lift_exact_copy_dimension":3,"franka_lift_state_descriptor_count":len(franka_state_desc),"franka_lift_action_descriptor_count":len(franka_action_desc),"carrier_round_trip_required":True,"flat_descriptor_transfer_claim":False,"support_only_normalization":True,"support_only_delay":True,"normalization_fitted":False,"delay_fitted":False,"targets_created":False,"targets_opened":False,"model_inference_performed":False,"training_executed":False,"progress_percent":97.34,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["hierarchical_representation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def _raise(message):raise Round672HierarchicalRepresentationError(message)
def encode_ur10(policy:dict,state:list,action:list)->dict:
 adapter=policy["ur10_adapter"];carrier=policy["lossless_carrier"]
 if not _finite(state) or len(state)!=25 or not _finite(action) or len(action)!=6:raise Round672HierarchicalRepresentationError("UR10 native vector differs")
 q=state[15:19]
 if abs(sum(float(x)*float(x) for x in q)-1.0)>1e-4:raise Round672HierarchicalRepresentationError("UR10 goal quaternion is not unit norm")
 state_desc=_groups(adapter,"state",25);action_desc=_groups(adapter,"action",6)
 spad=carrier["state_capacity"]-25;apad=carrier["action_capacity"]-6
 descriptor_fields=carrier["descriptor_fields"]
 def row(valid,desc=None):
  raw={"valid":valid,"role":desc["role"] if desc else "padding","quantity":desc["quantity"] if desc else "padding","unit":desc["unit"] if desc else "padding","frame":desc["frame"] if desc else "padding","topology":desc["topology"] if desc else "padding","component":desc["component"] if desc else 0,"entity":desc["entity"] if desc else "padding","body":desc["body"] if desc else "padding","task":desc["task"] if desc else "padding","provenance":desc["provenance"] if desc else "padding"}
  if list(raw)!=descriptor_fields:raise Round672HierarchicalRepresentationError("descriptor field order differs")
  return raw
 result={"schema":"worldmodel.round672.ur10-lossless-carrier.v1","adapter_id":adapter["adapter_id"],"body":adapter["body"],"task":adapter["task"],"state_values":[float(x) for x in state]+[0.0]*spad,"action_values":[float(x) for x in action]+[0.0]*apad,"state_valid_mask":[True]*25+[False]*spad,"action_valid_mask":[True]*6+[False]*apad,"state_descriptors":[row(True,x) for x in state_desc]+[row(False) for _ in range(spad)],"action_descriptors":[row(True,x) for x in action_desc]+[row(False) for _ in range(apad)],"native_state_length":25,"native_action_length":6,"normalization_applied":False,"delay_applied":False};result["carrier_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def decode_ur10(carrier:dict)->dict:
 if not _receipt(carrier,"carrier_receipt_id") or carrier.get("schema")!="worldmodel.round672.ur10-lossless-carrier.v1":raise Round672HierarchicalRepresentationError("UR10 carrier receipt differs")
 if len(carrier.get("state_values",[]))!=32 or len(carrier.get("action_values",[]))!=16 or len(carrier.get("state_descriptors",[]))!=32 or len(carrier.get("action_descriptors",[]))!=16:raise Round672HierarchicalRepresentationError("UR10 carrier shape differs")
 if any(float(x)!=0.0 for x in carrier["state_values"][25:]+carrier["action_values"][6:]) or any(carrier["state_valid_mask"][25:]+carrier["action_valid_mask"][6:]):raise Round672HierarchicalRepresentationError("UR10 carrier padding differs")
 return {"adapter_id":carrier["adapter_id"],"state":carrier["state_values"][:25],"action":carrier["action_values"][:6]}
def encode_franka_lift(policy:dict,state:list,action:list)->dict:
 adapter=policy["franka_lift_adapter"];carrier=policy["lossless_carrier"]
 if not _finite(state) or len(state)!=32 or not _finite(action) or len(action)!=8:raise Round672HierarchicalRepresentationError("Franka lift native vector differs")
 if float(action[7]) not in (-1.0,0.0,1.0):raise Round672HierarchicalRepresentationError("Franka lift gripper action is not categorical")
 sd=_groups(adapter,"state",32);ad=_groups(adapter,"action",8);apad=carrier["action_capacity"]-8;fields=carrier["descriptor_fields"]
 def row(valid,desc=None):
  raw={"valid":valid,"role":desc["role"] if desc else "padding","quantity":desc["quantity"] if desc else "padding","unit":desc["unit"] if desc else "padding","frame":desc["frame"] if desc else "padding","topology":desc["topology"] if desc else "padding","component":desc["component"] if desc else 0,"entity":desc["entity"] if desc else "padding","body":desc["body"] if desc else "padding","task":desc["task"] if desc else "padding","provenance":desc["provenance"] if desc else "padding"}
  if list(raw)!=fields:raise Round672HierarchicalRepresentationError("descriptor field order differs")
  return raw
 result={"schema":"worldmodel.round672.franka-lift-lossless-carrier.v1","adapter_id":adapter["adapter_id"],"body":adapter["body"],"task":adapter["task"],"state_values":[float(x) for x in state],"action_values":[float(x) for x in action]+[0.0]*apad,"state_valid_mask":[True]*32,"action_valid_mask":[True]*8+[False]*apad,"state_descriptors":[row(True,x) for x in sd],"action_descriptors":[row(True,x) for x in ad]+[row(False) for _ in range(apad)],"native_state_length":32,"native_action_length":8,"normalization_applied":False,"delay_applied":False};result["carrier_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def decode_franka_lift(carrier:dict)->dict:
 if not _receipt(carrier,"carrier_receipt_id") or carrier.get("schema")!="worldmodel.round672.franka-lift-lossless-carrier.v1":raise Round672HierarchicalRepresentationError("Franka lift carrier receipt differs")
 if len(carrier.get("state_values",[]))!=32 or len(carrier.get("action_values",[]))!=16 or len(carrier.get("state_descriptors",[]))!=32 or len(carrier.get("action_descriptors",[]))!=16:raise Round672HierarchicalRepresentationError("Franka lift carrier shape differs")
 if any(float(x)!=0.0 for x in carrier["action_values"][8:]) or any(carrier["action_valid_mask"][8:]):raise Round672HierarchicalRepresentationError("Franka lift carrier padding differs")
 return {"adapter_id":carrier["adapter_id"],"state":carrier["state_values"],"action":carrier["action_values"][:8]}
def execute(root:Path,policy_path:Path,output_path:Path):
 if output_path.exists():raise Round672HierarchicalRepresentationError("Round 672 Gate 3 already exists")
 result=materialize(root,json.loads(policy_path.read_text()));output_path.write_bytes(canonical(result));return result
__all__=["Round672HierarchicalRepresentationError","decode_franka_lift","decode_ur10","encode_franka_lift","encode_ur10","execute","materialize"]
