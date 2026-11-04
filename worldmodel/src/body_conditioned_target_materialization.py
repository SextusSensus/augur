"""Quaternion-safe analytic residual and event targets for graph training data."""
from __future__ import annotations
import hashlib,json,math,shutil
from pathlib import Path
from typing import Any
import numpy as np
import torch
from safetensors.torch import load as safe_load,save as safe_save
from .body_conditioned_dataset_package import _records,inspect_graph_dataset_package
from .body_conditioned_split_audit import audit_graph_dataset_splits
from .contracts import ContractValidationError

ROOT=Path(__file__).resolve().parents[1]
BOUNDS=np.asarray([.25]*3+[.5]*3+[1.0]*3+[2.0]*3,np.float32)
def _bytes(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def _sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _load(p:Path)->dict[str,Any]:
 try:v=json.loads(p.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError("target package JSON is unreadable") from e
 if not isinstance(v,dict):raise ContractValidationError("target package JSON root differs")
 return v
def _reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def _qmul(a:np.ndarray,b:np.ndarray)->np.ndarray:
 ax,ay,az,aw=np.moveaxis(a,-1,0);bx,by,bz,bw=np.moveaxis(b,-1,0);return np.stack((aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz),-1)
def _rotation_vector(post:np.ndarray,analytic:np.ndarray)->np.ndarray:
 inverse=np.concatenate((-analytic[...,:3],analytic[...,3:4]),axis=-1);delta=_qmul(post,inverse);delta=np.where(delta[...,3:4]<0,-delta,delta);xyz=delta[...,:3];w=np.clip(delta[...,3:4],-1.,1.);norm=np.linalg.norm(xyz,axis=-1,keepdims=True);angle=2.*np.arctan2(norm,w);scale=np.divide(angle,norm,out=np.full_like(angle,2.),where=norm>1e-8);return (xyz*scale).astype(np.float32)
def _materialized(package:Path):
 summary=inspect_graph_dataset_package(package);audit=audit_graph_dataset_splits(package);rows=[row for _,row in _records(package.resolve()/"records.jsonl")];providers={(x.analytic_provider["id"],x.analytic_provider["version"],x.analytic_provider["sha256"]) for x in rows};_reject(len(providers)!=1,"dataset analytic provider identity is not uniform");provider=next(iter(providers));arrays={k:[] for k in ("analytic_next_body","next_body_target","residual_target","residual_within_bound","body_mask","contact_mask","contact_mode_target","body_contact_target","constraint_violation_target","feasibility_target")};index=[]
 for row in rows:
  analytic=row.analytic_next_body;post=row.post.body[:,:13].astype(np.float32);mask=row.pre.body_mask;_reject(not np.array_equal(mask,row.post.body_mask),"pre/post body masks differ")
  residual=np.concatenate((post[:,:3]-analytic[:,:3],_rotation_vector(post[:,3:7],analytic[:,3:7]),post[:,7:10]-analytic[:,7:10],post[:,10:13]-analytic[:,10:13]),axis=-1).astype(np.float32);residual[~mask]=0.;within=np.abs(residual)<=BOUNDS
  arrays["analytic_next_body"].append(analytic);arrays["next_body_target"].append(post);arrays["residual_target"].append(residual);arrays["residual_within_bound"].append(within);arrays["body_mask"].append(mask);arrays["contact_mask"].append(row.pre.contact_mask|row.post.contact_mask);arrays["contact_mode_target"].append(row.event_targets["contact_mode"]);arrays["body_contact_target"].append(row.event_targets["body_contact"]);arrays["constraint_violation_target"].append(row.event_targets["constraint_violation"]);arrays["feasibility_target"].append(row.event_targets["feasibility"]);index.append({"record_receipt":row.canonical_sha256,"role":row.role,"episode_id":row.identity["episode_id"],"transition_index":row.identity["transition_index"]})
 tensors={name:torch.from_numpy(np.stack(values)).contiguous() for name,values in arrays.items()};return summary,audit,provider,index,tensors
def build_target_package(dataset_package:Path,output_directory:Path)->dict[str,Any]:
 dataset_package=dataset_package.resolve();summary,audit,provider,index,tensors=_materialized(dataset_package);checkpoint=safe_save(dict(sorted(tensors.items())));scientific={"schema":"worldmodel.body-conditioned-target-package.v1","dataset_id":summary["dataset_id"],"split_audit_id":audit["audit_id"],"analytic_provider":{"id":provider[0],"version":provider[1],"sha256":provider[2]},"records":len(index),"index":index,"tensor_shapes":{k:list(v.shape) for k,v in tensors.items()},"tensor_dtypes":{k:str(v.dtype) for k,v in tensors.items()},"residual_bounds":{"position_m":.25,"rotation_rad":.5,"linear_velocity_m_s":1.0,"angular_velocity_rad_s":2.0},"targets_sha256":hashlib.sha256(checkpoint).hexdigest(),"authority":{"training_executed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
 target_id=hashlib.sha256(_bytes(scientific)).hexdigest();metadata={**scientific,"target_id":target_id};status={"materialized":True,"quaternion_safe":True,"exact_residuals_unclipped":True,"training_executed":False,"physical_execution_authorized":False};output_directory=output_directory.resolve();_reject(output_directory!=ROOT and ROOT not in output_directory.parents,"target output escapes workspace");_reject(output_directory.exists(),"target output already exists");temp=output_directory.with_name(output_directory.name+".tmp-"+target_id[:16]);_reject(temp.exists(),"temporary target output exists")
 try:
  temp.mkdir(parents=True);(temp/"targets.safetensors").write_bytes(checkpoint);(temp/"targets.json").write_bytes(_bytes(metadata));(temp/"status.json").write_bytes(_bytes(status));manifest={"schema":"worldmodel.body-conditioned-target-package-manifest.v1","target_id":target_id,"files":{p.name:_sha(p) for p in temp.iterdir() if p.is_file()}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output_directory)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_target_package(output_directory)
def inspect_target_package(directory:Path)->dict[str,Any]:
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json");metadata=_load(directory/"targets.json");status=_load(directory/"status.json");files={p.name:_sha(p) for p in directory.iterdir() if p.is_file() and p.name!="artifact_manifest.json"};_reject(manifest!={"schema":"worldmodel.body-conditioned-target-package-manifest.v1","target_id":metadata.get("target_id"),"files":files},"target manifest differs")
 try:tensors=safe_load((directory/"targets.safetensors").read_bytes())
 except Exception as e:raise ContractValidationError("target SafeTensors is unreadable") from e
 scientific={k:v for k,v in metadata.items() if k!="target_id"};_reject(metadata.get("target_id")!=hashlib.sha256(_bytes(scientific)).hexdigest() or metadata.get("targets_sha256")!=_sha(directory/"targets.safetensors"),"target identity differs");_reject(set(tensors)!=set(metadata["tensor_shapes"]) or any(list(tensors[k].shape)!=metadata["tensor_shapes"][k] or str(tensors[k].dtype)!=metadata["tensor_dtypes"][k] or not bool(torch.isfinite(tensors[k]).all()) for k in tensors if torch.is_floating_point(tensors[k])),"target tensors differ")
 _reject(status!={"materialized":True,"quaternion_safe":True,"exact_residuals_unclipped":True,"training_executed":False,"physical_execution_authorized":False},"target status differs")
 return {"target_id":metadata["target_id"],"dataset_id":metadata["dataset_id"],"analytic_provider":metadata["analytic_provider"],"records":metadata["records"],"tensor_shapes":metadata["tensor_shapes"],"targets_sha256":metadata["targets_sha256"],"status":status}
__all__=["build_target_package","inspect_target_package"]
