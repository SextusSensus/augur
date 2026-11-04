"""Descriptor-conditioned, reversible native/shared representation for Round 671."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical
class NativeSharedRepresentationError(ValueError):pass
GROUP_FIELDS={"indices","quantity","unit","frame","topology"}
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _finite(values):return isinstance(values,list) and all(not isinstance(v,bool) and isinstance(v,(int,float)) and math.isfinite(v) for v in values)
def _descriptor_map(adapter,channel,length,groups):
 result=[None]*length
 for group in groups:
  if set(group)!=GROUP_FIELDS:raise NativeSharedRepresentationError("descriptor group fields differ")
  for component,index in enumerate(group["indices"]):
   if not isinstance(index,int) or isinstance(index,bool) or index not in range(length) or result[index] is not None:raise NativeSharedRepresentationError("descriptor index coverage differs")
   result[index]={"channel":channel,"quantity":group["quantity"],"unit":group["unit"],"frame":group["frame"],"topology":group["topology"],"component":component,"body":adapter["body"]}
 if any(row is None for row in result):raise NativeSharedRepresentationError("descriptor coverage incomplete")
 return result
def materialize(gate2,policy):
 if not _receipt(gate2,"evidence_identity") or gate2.get("status")!="pass" or policy.get("gate2_evidence_identity")!=gate2.get("evidence_identity"):raise NativeSharedRepresentationError("Gate 2 lineage differs")
 if policy.get("schema")!="worldmodel.round671.native-shared-representation.v1" or policy.get("status")!="frozen-before-adapter-materialization-or-training":raise NativeSharedRepresentationError("representation policy differs")
 layout=policy["shared_layout"]
 if layout!={"state_capacity":14,"action_capacity":14,"input_capacity":28,"target_capacity":14,"padding_value":0.0,"descriptor_fields":["valid","channel","quantity","unit","frame","topology","component","body","task"],"masked_values_excluded_from_attention":True,"masked_values_excluded_from_normalization":True,"masked_targets_excluded_from_loss":True}:raise NativeSharedRepresentationError("shared layout differs")
 adapters={};vocab={name:set(["padding"]) for name in ("channel","quantity","unit","frame","topology","body","task")}
 for adapter in policy["adapters"]:
  aid=adapter["adapter_id"]
  if aid in adapters or not _finite([float(x) for x in adapter["state_valid_mask"]]) or not _finite([float(x) for x in adapter["action_valid_mask"]]):raise NativeSharedRepresentationError("adapter identity or mask differs")
  if len(adapter["state_order"])!=len(adapter["state_valid_mask"]) or len(adapter["action_order"])!=len(adapter["action_valid_mask"]) or len(adapter["state_order"])>14 or len(adapter["action_order"])>14:raise NativeSharedRepresentationError("native dimension differs")
  if any(not isinstance(x,bool) for x in adapter["state_valid_mask"]+adapter["action_valid_mask"]):raise NativeSharedRepresentationError("mask must be boolean")
  state_desc=_descriptor_map(adapter,"state",len(adapter["state_order"]),adapter["state_groups"]);action_desc=_descriptor_map(adapter,"action",len(adapter["action_order"]),adapter["action_groups"])
  for index,valid in enumerate(adapter["state_valid_mask"]):
   if (state_desc[index]["quantity"]=="unavailable_padding") != (not valid):raise NativeSharedRepresentationError("state availability and typed padding differ")
  targets=adapter["target_state_indices"]
  if len(set(targets))!=len(targets) or any(index not in range(len(adapter["state_order"])) or not adapter["state_valid_mask"][index] for index in targets):raise NativeSharedRepresentationError("target mask differs")
  for desc in state_desc+action_desc:
   for key in ("channel","quantity","unit","frame","topology","body"):vocab[key].add(str(desc[key]))
  adapters[aid]={"spec":adapter,"state_descriptors":state_desc,"action_descriptors":action_desc}
 bindings={}
 for row in policy["task_bindings"]:
  if row["task_id"] in bindings or row["representation_mode"] not in ("trainable","conditional_trainable","benchmark_native_external"):raise NativeSharedRepresentationError("task binding differs")
  if row["representation_mode"]=="benchmark_native_external" and row["adapter_id"] is not None:raise NativeSharedRepresentationError("benchmark source was promoted")
  if row["representation_mode"]!="benchmark_native_external" and row["adapter_id"] not in adapters:raise NativeSharedRepresentationError("trainable task lacks adapter")
  bindings[row["task_id"]]=row;vocab["task"].add(row["task_id"])
 if len(bindings)!=7 or len(adapters)!=4:raise NativeSharedRepresentationError("adapter or task population differs")
 if not all(policy["invariants"].values()) or policy.get("training_allowed") or policy.get("targets_opened") or policy.get("normalization_fitted") or policy.get("visual_processing_allowed") or policy.get("hardware_dispatch_performed") or policy.get("deployment_approved") or policy.get("physical_execution_authorized"):raise NativeSharedRepresentationError("representation invariant or authority differs")
 vocabularies={key:{name:index for index,name in enumerate(sorted(values))} for key,values in vocab.items()}
 result={"schema":"worldmodel.round671.native-shared-representation-certificate.v1","round":671,"gate":3,"status":"pass","gate2_evidence_identity":gate2["evidence_identity"],"adapter_count":len(adapters),"task_binding_count":len(bindings),"trainable_task_count":sum(row["representation_mode"]!="benchmark_native_external" for row in bindings.values()),"benchmark_external_task_count":sum(row["representation_mode"]=="benchmark_native_external" for row in bindings.values()),"state_capacity":14,"action_capacity":14,"input_capacity":28,"target_capacity":14,"vocabularies":vocabularies,"normalization_fitted":False,"targets_opened":False,"training_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["native_shared_representation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def encode(policy,task_id,adapter_id,state,action):
 binding=next((row for row in policy["task_bindings"] if row["task_id"]==task_id),None);adapter=next((row for row in policy["adapters"] if row["adapter_id"]==adapter_id),None)
 if binding is None or adapter is None or binding["adapter_id"]!=adapter_id or binding["representation_mode"]=="benchmark_native_external":raise NativeSharedRepresentationError("task/adapter binding differs")
 if not _finite(state) or not _finite(action) or len(state)!=len(adapter["state_order"]) or len(action)!=len(adapter["action_order"]):raise NativeSharedRepresentationError("native vector differs")
 for value,valid in zip(state,adapter["state_valid_mask"]):
  if not valid and float(value)!=0.0:raise NativeSharedRepresentationError("unavailable native padding is nonzero")
 sd=_descriptor_map(adapter,"state",len(state),adapter["state_groups"]);ad=_descriptor_map(adapter,"action",len(action),adapter["action_groups"]);values=[float(x) for x in state]+[0.0]*(14-len(state))+[float(x) for x in action]+[0.0]*(14-len(action));valid=adapter["state_valid_mask"]+[False]*(14-len(state))+adapter["action_valid_mask"]+[False]*(14-len(action));descriptors=[]
 native=sd+[None]*(14-len(sd))+ad+[None]*(14-len(ad))
 for is_valid,desc in zip(valid,native):
  descriptors.append({"valid":is_valid,"channel":desc["channel"] if desc else "padding","quantity":desc["quantity"] if desc else "padding","unit":desc["unit"] if desc else "padding","frame":desc["frame"] if desc else "padding","topology":desc["topology"] if desc else "padding","component":desc["component"] if desc else 0,"body":adapter["body"] if desc else "padding","task":task_id if desc else "padding"})
 result={"schema":"worldmodel.round671.shared-transition-input.v1","task_id":task_id,"adapter_id":adapter_id,"body":adapter["body"],"values":values,"valid_mask":valid,"descriptors":descriptors,"native_state_length":len(state),"native_action_length":len(action),"normalization_applied":False};result["shared_input_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def decode(shared):
 if not _receipt(shared,"shared_input_receipt_id") or len(shared.get("values",[]))!=28 or len(shared.get("valid_mask",[]))!=28 or len(shared.get("descriptors",[]))!=28:raise NativeSharedRepresentationError("shared input differs")
 ns=shared["native_state_length"];na=shared["native_action_length"];state=shared["values"][:ns];action=shared["values"][14:14+na]
 if any(not shared["valid_mask"][index] and float(shared["values"][index])!=0 for index in range(28)):raise NativeSharedRepresentationError("masked shared padding is nonzero")
 return {"task_id":shared["task_id"],"adapter_id":shared["adapter_id"],"state":state,"action":action}
def execute(gate2_path:Path,policy_path:Path,output_path:Path):result=materialize(json.loads(gate2_path.read_text()),json.loads(policy_path.read_text()));output_path.write_bytes(canonical(result));return result
__all__=["NativeSharedRepresentationError","decode","encode","execute","materialize"]
