"""Materialize only Round 671 development-train tensors."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any
import numpy as np
from .native_shared_representation import encode
from .panda_push_analytic_prior import analytic_predict
from .variable_scene_reasoning_contract import canonical
class MultitaskDevelopmentTensorizationError(ValueError):pass
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _save(path:Path,array):np.save(path,np.asarray(array),allow_pickle=False)
def _global_vocabulary(rep):
 fields=("channel","quantity","unit","frame","topology","body","task");values={field:set() for field in fields}
 for binding in rep["task_bindings"]:
  if binding["adapter_id"] is None:continue
  spec=next(x for x in rep["adapters"] if x["adapter_id"]==binding["adapter_id"]);shared=encode(rep,binding["task_id"],binding["adapter_id"],[0.]*len(spec["state_order"]),[0.]*len(spec["action_order"]))
  for d in shared["descriptors"]:
   for field in fields:values[field].add(d[field])
 return {field:{value:index for index,value in enumerate(sorted(items))} for field,items in values.items()}
def _descriptor_arrays(rep,task,adapter):
 spec=next(x for x in rep["adapters"] if x["adapter_id"]==adapter);state=[0.]*len(spec["state_order"]);action=[0.]*len(spec["action_order"]);shared=encode(rep,task,adapter,state,action);voc=_global_vocabulary(rep)
 codes=[]
 for d in shared["descriptors"]:codes.append([voc["channel"][d["channel"]],voc["quantity"][d["quantity"]],voc["unit"][d["unit"]],voc["frame"][d["frame"]],voc["topology"][d["topology"]],d["component"],voc["body"][d["body"]],voc["task"][d["task"]]])
 valid=np.asarray(shared["valid_mask"],dtype=np.bool_);action_mask=np.asarray([d["valid"] and d["channel"]=="action" for d in shared["descriptors"]],dtype=np.bool_);return np.asarray(codes,dtype=np.int16),valid,action_mask
def _stats(inputs,target,continuous_mask,wrapped_input=()):
 mean=inputs.mean(0,dtype=np.float64);std=np.maximum(inputs.std(0,dtype=np.float64),1e-6)
 for i in wrapped_input:mean[i]=0.;std[i]=math.pi
 tm=np.zeros(14,dtype=np.float64);ts=np.ones(14,dtype=np.float64)
 for i in np.flatnonzero(continuous_mask):tm[i]=target[:,i].mean(dtype=np.float64);ts[i]=max(float(target[:,i].std(dtype=np.float64)),1e-6)
 return mean.astype(np.float32),std.astype(np.float32),tm.astype(np.float32),ts.astype(np.float32)
def materialize(root:Path,gate5,policy,representation,prior,output:Path):
 if not _receipt(gate5,"evidence_identity") or gate5.get("status")!="pass" or policy.get("gate5_evidence_identity")!=gate5.get("evidence_identity"):raise MultitaskDevelopmentTensorizationError("Gate 5 lineage differs")
 if policy.get("schema")!="worldmodel.round671.development-tensorization-policy.v1" or policy.get("status")!="frozen-before-development-tensorization":raise MultitaskDevelopmentTensorizationError("policy differs")
 if prior.get("analytic_prior_receipt_id")!=policy.get("analytic_prior",{}).get("receipt_id") or _sha(root/"data/round-665-panda-push-analytic-prior.json")!=policy.get("analytic_prior",{}).get("sha256"):raise MultitaskDevelopmentTensorizationError("analytic prior differs")
 if set(x["task_id"] for x in policy["sources"]) & set(policy["forbidden_task_ids"]):raise MultitaskDevelopmentTensorizationError("forbidden task entered sources")
 artifacts={};summaries=[]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix="round671-dev-tensors-") as td:
  temp=Path(td)
  for source in policy["sources"]:
   task=source["task_id"];adapter=source["adapter_id"]
   if task=="panda-contact-push":
    path=root/source["transitions"]
    if _sha(path)!=source["transitions_sha256"]:raise MultitaskDevelopmentTensorizationError("Panda source differs")
    z=np.load(path);state=np.asarray(z["state"],dtype=np.float32);action=np.asarray(z["action"],dtype=np.float32);nextc=np.asarray(z["next_continuous_state"],dtype=np.float32);contact=np.asarray(z["next_contact"],dtype=np.float32);inputs=np.zeros((len(state),28),dtype=np.float32);inputs[:,:13]=state;inputs[:,14:17]=action
    base,_=analytic_predict(state.astype(np.float64),action.astype(np.float64),np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);target=np.zeros((len(state),14),dtype=np.float32);target[:,:9]=nextc[:,:9]-base[:,:9];target[:,12]=contact;metadata=np.stack((z["episode_id"],z["step_id"]),axis=1).astype(np.int32);continuous=np.zeros(14,dtype=np.bool_);continuous[:9]=True;discrete=np.zeros(14,dtype=np.bool_);discrete[12]=True;positive_weight=float((len(contact)-contact.sum())/max(float(contact.sum()),1.))
   else:
    paths={k:root/source[k] for k in ("input","target","metadata")}
    if any(_sha(paths[k])!=source[k+"_sha256"] for k in paths):raise MultitaskDevelopmentTensorizationError("typed source differs")
    inputs=np.asarray(np.load(paths["input"]),dtype=np.float32);target=np.asarray(np.load(paths["target"]),dtype=np.float32);metadata=np.asarray(np.load(paths["metadata"]),dtype=np.int32);valid_targets=14 if task=="aloha-transfer-cube" else 7;continuous=np.zeros(14,dtype=np.bool_);continuous[:valid_targets]=True;discrete=np.zeros(14,dtype=np.bool_);positive_weight=1.
   if len(inputs)!=source["example_count"] or inputs.shape!=(source["example_count"],28) or target.shape!=(source["example_count"],14) or metadata.shape[0]!=source["example_count"]:raise MultitaskDevelopmentTensorizationError("tensor shape differs")
   codes,valid,actions=_descriptor_arrays(representation,task,adapter);wrapped=(3,4,5) if task=="droid-instruction-conditioned" else ();im,is_,tm,ts=_stats(inputs,target,continuous,wrapped)
   prefix=task.replace("-","_");arrays={"input":inputs,"target":target,"metadata":metadata,"descriptor_codes":codes,"valid_mask":valid,"action_mask":actions,"continuous_target_mask":continuous,"discrete_target_mask":discrete,"input_mean":im,"input_scale":is_,"target_mean":tm,"target_scale":ts,"contact_positive_weight":np.asarray([positive_weight],dtype=np.float32)}
   files={}
   for name,array in arrays.items():file=f"{prefix}-{name}.npy";_save(temp/file,array);files[file]={"sha256":_sha(temp/file),"shape":list(np.asarray(array).shape),"dtype":str(np.asarray(array).dtype)};artifacts[file]=files[file]
   summaries.append({"task_id":task,"adapter_id":adapter,"example_count":len(inputs),"continuous_target_count":int(continuous.sum()),"discrete_target_count":int(discrete.sum()),"valid_input_count":int(valid.sum()),"action_input_count":int(actions.sum()),"files":files})
  manifest={"schema":"worldmodel.round671.development-tensor-bundle.v1","status":"pass","gate5_evidence_identity":gate5["evidence_identity"],"task_count":len(summaries),"example_count":sum(x["example_count"] for x in summaries),"tasks":summaries,"artifact_count":len(artifacts),"artifacts":artifacts,"source_roles":["development_train"],"forbidden_roles_absent":True,"normalization_fitted_from_development_train_only":True,"calibration_targets_opened":False,"protected_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};manifest["development_tensor_bundle_receipt_id"]=hashlib.sha256(canonical(manifest)).hexdigest();(temp/"manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return json.loads((output/"manifest.json").read_text())
def execute(root,gate5_path,policy_path,representation_path,prior_path,output):return materialize(root,json.loads(gate5_path.read_text()),json.loads(policy_path.read_text()),json.loads(representation_path.read_text()),json.loads(prior_path.read_text()),output)
__all__=["MultitaskDevelopmentTensorizationError","execute","materialize"]
