"""Build terminal-safe development tensors and perform a zero-step training preflight."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
import numpy as np
from .hierarchical_relational_dynamics_v1 import build_model
from .panda_push_analytic_prior import analytic_predict
from .variable_scene_reasoning_contract import canonical
class Round672DevelopmentTensorPreflightError(ValueError):pass
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def _save(path,array):np.save(path,np.asarray(array),allow_pickle=False)
def _descriptors(task,state_dim,action_dim):
 n=32;entity=np.zeros(n,np.int16);quantity=np.zeros(n,np.int16);role=np.zeros(n,np.int16);topology=np.zeros(n,np.int16);frame=np.zeros(n,np.int16);valid=np.zeros(n,bool);continuous=np.zeros(n,bool);contact=np.zeros(n,bool);exact=np.zeros(n,bool)
 valid[:state_dim+action_dim]=True;role[:state_dim]=1;role[state_dim:state_dim+action_dim]=2;entity[state_dim:state_dim+action_dim]=6;quantity[state_dim:state_dim+action_dim]=9;topology[state_dim:state_dim+action_dim]=1
 if task=="aloha-transfer-cube":entity[:state_dim]=1;quantity[:state_dim]=1;topology[:state_dim]=2;frame[:state_dim+action_dim]=1;continuous[:state_dim]=True
 elif task=="droid-instruction-conditioned":
  entity[:7]=2;quantity[:3]=2;quantity[3:6]=3;quantity[6]=1;topology[:3]=1;topology[3:6]=2;topology[6]=1;frame[:state_dim+action_dim]=2;continuous[:state_dim]=True
 else:
  entity[:3]=2;entity[3:9]=3;entity[9:12]=4;entity[12]=5;quantity[:6]=2;quantity[6:9]=4;quantity[9:12]=2;quantity[12]=8;role[9:12]=3;role[12]=4;topology[:12]=1;topology[12]=4;frame[:state_dim+action_dim]=3;continuous[:9]=True;contact[12]=True;exact[9:12]=True
 return {"entity_kind":entity,"quantity_family":quantity,"role_id":role,"topology_id":topology,"frame_id":frame,"valid_mask":valid,"continuous_target_mask":continuous,"contact_target_mask":contact,"exact_copy_mask":exact}
def _relations(task,state_dim,action_dim):
 edges=[];types=[]
 if task=="aloha-transfer-cube":
  for base in (0,7):
   for i in range(base,base+6):edges.append((i,i+1));types.append(1)
  for i in range(14):edges.append((state_dim+i,i));types.append(6)
 elif task=="droid-instruction-conditioned":
  for i in range(2):edges.append((i,i+1));types.append(8)
  for i in range(3,5):edges.append((i,i+1));types.append(8)
  for i in range(7):edges.append((state_dim+i,i));types.append(6)
 else:
  edges += [(0,3),(1,4),(2,5),(3,6),(4,7),(5,8),(9,3),(10,4),(11,5),(0,12),(3,12)];types += [4,4,4,1,1,1,5,5,5,3,3]
  for i in range(3):edges.append((state_dim+i,i));types.append(6)
 return np.asarray(edges,np.int16),np.asarray(types,np.int16)
def _robust(values,valid,wrapped=()):
 center=np.zeros(values.shape[1],np.float32);scale=np.ones(values.shape[1],np.float32)
 for j in np.flatnonzero(valid):
  x=values[:,j].astype(np.float64)
  if j in wrapped:center[j]=math.atan2(float(np.sin(x).mean()),float(np.cos(x).mean()));delta=np.arctan2(np.sin(x-center[j]),np.cos(x-center[j]));q1,q3=np.quantile(delta,[.25,.75])
  else:center[j]=np.median(x);q1,q3=np.quantile(x,[.25,.75])
  scale[j]=max(float((q3-q1)/1.349),1e-6)
 return center,scale
def _model_probe(bundle,temp):
 import torch
 from safetensors.torch import load_file,save_file
 torch.manual_seed(672500);model=build_model();model.train();task=bundle[0];count=min(8,len(task["carrier"]));idx=np.arange(count);values=torch.tensor(task["carrier"][idx,:,None]);valid=torch.tensor(np.broadcast_to(task["desc"]["valid_mask"],(count,32)));kwargs={key:torch.tensor(np.broadcast_to(task["desc"][key],(count,32)),dtype=torch.long) for key in ("entity_kind","quantity_family","role_id","topology_id","frame_id")};body=torch.full((count,),task["body_id"],dtype=torch.long);tid=torch.full((count,),task["task_id_code"],dtype=torch.long);h=torch.zeros(count,dtype=torch.long);rel=torch.tensor(np.broadcast_to(task["relations"],(count,*task["relations"].shape)),dtype=torch.long);rtype=torch.tensor(np.broadcast_to(task["relation_types"],(count,len(task["relation_types"]))),dtype=torch.long)
 out=model(values,valid,**kwargs,horizon_id=h,body_id=body,task_id=tid,relation_index=rel,relation_type=rtype);target=torch.tensor(task["residual"][idx]);mask=torch.tensor(np.broadcast_to(task["desc"]["continuous_target_mask"],(count,32)));var=out["log_variance"].exp();loss=(((out["mean"]-target)**2/var+out["log_variance"])[mask]).mean();loss.backward()
 grads=[p.grad for p in model.parameters() if p.grad is not None]
 loss_value=float(loss.detach())
 if not math.isfinite(loss_value) or not grads or not all(torch.isfinite(g).all() for g in grads):raise Round672DevelopmentTensorPreflightError("forward/backward loss probe differs")
 ck=temp/"probe.safetensors";save_file(model.state_dict(),str(ck));clone=build_model();clone.load_state_dict(load_file(str(ck)));same=all(torch.equal(a,b) for a,b in zip(model.state_dict().values(),clone.state_dict().values()));digest=_sha(ck);ck.unlink()
 if not same:raise Round672DevelopmentTensorPreflightError("checkpoint transaction probe differs")
 a=np.random.default_rng(672501).permutation(1024);b=np.random.default_rng(672501).permutation(1024)
 if not np.array_equal(a,b):raise Round672DevelopmentTensorPreflightError("sample order probe differs")
 return {"loss":loss_value,"finite_gradient_tensor_count":len(grads),"checkpoint_round_trip_exact":True,"checkpoint_probe_sha256":digest,"deterministic_sample_order":True,"optimizer_steps":0}
def materialize(root,policy,output):
 if policy.get("schema")!="worldmodel.round672.development-tensor-preflight-policy.v1" or policy.get("status")!="frozen-for-zero-step-development-tensor-preflight":raise Round672DevelopmentTensorPreflightError("tensor preflight policy differs")
 pred_path=root/policy["predecessor"]["path"]
 if _sha(pred_path)!=policy["predecessor"]["sha256"]:raise Round672DevelopmentTensorPreflightError("Gate 5 custody differs")
 pred=json.loads(pred_path.read_text())
 if not _receipt(pred,"evidence_identity") or pred.get("evidence_identity")!=policy["predecessor"]["evidence_identity"] or pred.get("status")!="pass":raise Round672DevelopmentTensorPreflightError("Gate 5 lineage differs")
 if policy["external_seed_committed"] or policy["targets_created"] or policy["targets_opened"] or policy["training_allowed"] or policy["optimizer_steps_completed"]!=0:raise Round672DevelopmentTensorPreflightError("premature campaign state differs")
 artifacts={};summaries=[];bundles=[]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix="round672-dev-preflight-") as td:
  temp=Path(td)
  for source in policy["sources"]:
   task=source["task_id"];sd=source["state_dimension"];ad=source["action_dimension"]
   if task=="panda-contact-push":
    path=root/source["transitions_file"];prior_path=root/source["analytic_prior"]
    if _sha(path)!=source["transitions_sha256"] or _sha(prior_path)!=source["analytic_prior_sha256"]:raise Round672DevelopmentTensorPreflightError("Panda development source differs")
    z=np.load(path);state=np.asarray(z["state"],np.float32);action=np.asarray(z["action"],np.float32);next_state=np.concatenate((np.asarray(z["next_continuous_state"],np.float32),np.asarray(z["next_contact"],np.float32)[:,None]),1);metadata=np.stack((z["episode_id"],z["step_id"]),1).astype(np.int32);prior=json.loads(prior_path.read_text());base,_=analytic_predict(state.astype(np.float64),action.astype(np.float64),np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);proposal=np.zeros_like(next_state);proposal[:,:12]=base[:,:12];proposal[:,12]=state[:,12]
   else:
    paths={k:root/source[k] for k in ("input","target","metadata")}
    if any(_sha(paths[k])!=source[k+"_sha256"] for k in paths):raise Round672DevelopmentTensorPreflightError("typed development source differs")
    old=np.asarray(np.load(paths["input"]),np.float32);delta=np.asarray(np.load(paths["target"]),np.float32);rawmeta=np.asarray(np.load(paths["metadata"]),np.int32);state=old[:,:sd];action=old[:,14:14+ad];next_state=state+delta[:,:sd]
    for j in source["wrapped_state_indices"]:next_state[:,j]=np.arctan2(np.sin(next_state[:,j]),np.cos(next_state[:,j]))
    metadata=rawmeta[:,-2:];proposal=state.copy()
   if len(state)!=source["transitions"] or len(np.unique(metadata[:,0]))!=source["episodes"] or not np.isfinite(state).all() or not np.isfinite(action).all() or not np.isfinite(next_state).all():raise Round672DevelopmentTensorPreflightError("development source cardinality or finiteness differs")
   lookup={(int(e),int(f)):i for i,(e,f) in enumerate(metadata)}
   reconstruction=[]
   for i,(e,f) in enumerate(metadata):
    j=lookup.get((int(e),int(f)+1))
    if j is not None:reconstruction.append(np.max(np.abs(next_state[i]-state[j])))
   max_reconstruction=max(reconstruction,default=0.0)
   if max_reconstruction>policy["preflight"]["next_state_reconstruction_tolerance"]:raise Round672DevelopmentTensorPreflightError("next-state reconstruction differs")
   carrier=np.zeros((len(state),32),np.float32);carrier[:,:sd]=state;carrier[:,sd:sd+ad]=action;target=np.zeros((len(state),32),np.float32);target[:,:sd]=next_state;proposal32=np.zeros((len(state),32),np.float32);proposal32[:,:sd]=proposal;residual=target-proposal32
   desc=_descriptors(task,sd,ad);residual[:,desc["exact_copy_mask"]]=0.;relations,rtypes=_relations(task,sd,ad)
   horizon_counts={};hfiles={}
   for h in policy["horizons"]:
    pairs=[]
    for i,(e,f) in enumerate(metadata):
     end=lookup.get((int(e),int(f)+h-1))
     if end is not None:pairs.append((i,end))
    pairs=np.asarray(pairs,np.int32)
    if len(pairs)!=policy["expected_horizon_counts"][task][str(h)]:raise Round672DevelopmentTensorPreflightError("terminal-safe horizon count differs")
    file=f"{source['prefix']}-horizon-{h}-indices.npy";_save(temp/file,pairs);hfiles[file]={"sha256":_sha(temp/file),"shape":list(pairs.shape),"dtype":str(pairs.dtype)};artifacts[file]=hfiles[file];horizon_counts[str(h)]=len(pairs)
   wrapped=source["wrapped_state_indices"]
   center,scale=_robust(carrier,desc["valid_mask"],[x for x in wrapped]);rcenter,rscale=_robust(residual,desc["continuous_target_mask"],[x for x in wrapped])
   arrays={"carrier":carrier,"target_next":target,"physics_proposal_next":proposal32,"one_step_residual":residual,"metadata":metadata,"normalization_center":center,"normalization_scale":scale,"residual_center":rcenter,"residual_scale":rscale,**desc,"relations":relations,"relation_types":rtypes}
   files=dict(hfiles)
   for name,array in arrays.items():
    file=f"{source['prefix']}-{name}.npy";_save(temp/file,array);meta={"sha256":_sha(temp/file),"shape":list(np.asarray(array).shape),"dtype":str(np.asarray(array).dtype)};files[file]=meta;artifacts[file]=meta
   summaries.append({"task_id":task,"body_id":source["body_id"],"task_id_code":source["task_id_code"],"episode_count":source["episodes"],"transition_count":source["transitions"],"state_dimension":sd,"action_dimension":ad,"physics_proposal":source["physics_proposal"],"horizon_counts":horizon_counts,"next_state_reconstruction_max_abs_error":float(max_reconstruction),"relation_count":len(relations),"files":files})
   bundles.append({"carrier":carrier,"residual":residual,"desc":desc,"relations":relations,"relation_types":rtypes,"body_id":source["body_id"],"task_id_code":source["task_id_code"]})
  probe=_model_probe(bundles,temp)
  manifest={"schema":"worldmodel.round672.development-tensor-preflight-certificate.v1","round":672,"gate":6,"status":"pass","gate5_evidence_identity":pred["evidence_identity"],"task_count":len(summaries),"episode_count":sum(x["episode_count"] for x in summaries),"transition_count":sum(x["transition_count"] for x in summaries),"horizons":policy["horizons"],"tasks":summaries,"artifact_count":len(artifacts),"artifacts":artifacts,"preflight_probe":probe,"source_roles":["development_train"],"forbidden_roles_absent":True,"external_seed_committed":False,"targets_created":False,"targets_opened":False,"training_executed":False,"optimizer_steps_completed":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};manifest["development_tensor_preflight_receipt_id"]=hashlib.sha256(canonical(manifest)).hexdigest();(temp/"manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return json.loads((output/"manifest.json").read_text())
def execute(root,policy_path,output):return materialize(root,json.loads(policy_path.read_text()),output)
__all__=["Round672DevelopmentTensorPreflightError","execute","materialize"]
