"""Deterministic role-isolated tensor batches for the body-conditioned graph."""
from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
from typing import Any
import numpy as np,torch
from safetensors.torch import load as safe_load,save as safe_save
from .body_conditioned_dataset_package import ROLES,_records,inspect_graph_dataset_package
from .body_conditioned_split_audit import audit_graph_dataset_splits
from .body_conditioned_target_materialization import inspect_target_package
from .contracts import ContractValidationError

ROOT=Path(__file__).resolve().parents[1]
INPUTS=("body","body_type","body_mask","relation","relation_index","relation_type","relation_mask","joint","joint_index","joint_type","joint_mask","contact","contact_index","contact_mask","goal","goal_mask","action","action_mask","duration_s")
TARGETS=("next_body_target","residual_target","residual_within_bound","body_contact_target","contact_mode_target","constraint_violation_target","feasibility_target")
def _bytes(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def _sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _load(p:Path)->dict[str,Any]:
 try:v=json.loads(p.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError("batch package JSON is unreadable") from e
 if not isinstance(v,dict):raise ContractValidationError("batch package JSON root differs")
 return v
def _reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def build_batch_package(dataset_package:Path,target_package:Path,output_directory:Path)->dict[str,Any]:
 dataset_package=dataset_package.resolve();target_package=target_package.resolve();dataset=inspect_graph_dataset_package(dataset_package);audit=audit_graph_dataset_splits(dataset_package);targets=inspect_target_package(target_package);_reject(targets["dataset_id"]!=dataset["dataset_id"],"target and dataset identities differ");target_meta=_load(target_package/"targets.json");target_tensors=safe_load((target_package/"targets.safetensors").read_bytes());rows=[row for _,row in _records(dataset_package/"records.jsonl")];receipt_to_target={item["record_receipt"]:i for i,item in enumerate(target_meta["index"])};_reject(len(receipt_to_target)!=len(rows),"target index coverage differs")
 tensors={};role_index={};seen=set()
 for role in ROLES:
  selected=sorted((row for row in rows if row.role==role),key=lambda x:(x.identity["episode_id"],x.identity["transition_index"],x.canonical_sha256));receipts=[x.canonical_sha256 for x in selected];_reject(any(x in seen for x in receipts) or any(x not in receipt_to_target for x in receipts),"role batch receipt isolation differs");seen.update(receipts);indices=torch.tensor([receipt_to_target[x] for x in receipts],dtype=torch.int64)
  for name in INPUTS:tensors[f"{role}__input__{name}"]=torch.from_numpy(np.stack([getattr(row.pre,name) for row in selected])).contiguous()
  tensors[f"{role}__input__analytic_next_body"]=target_tensors["analytic_next_body"].index_select(0,indices).contiguous()
  for name in TARGETS:tensors[f"{role}__target__{name}"]=target_tensors[name].index_select(0,indices).contiguous()
  role_index[role]={"rows":len(selected),"record_receipts":receipts,"episode_ids":[x.identity["episode_id"] for x in selected],"transition_indices":[x.identity["transition_index"] for x in selected]}
 _reject(len(seen)!=len(rows),"role batch coverage differs");payload=safe_save(dict(sorted(tensors.items())));scientific={"schema":"worldmodel.body-conditioned-batch-package.v1","dataset_id":dataset["dataset_id"],"split_audit_id":audit["audit_id"],"target_id":targets["target_id"],"roles":role_index,"input_fields":list(INPUTS)+["analytic_next_body"],"target_fields":list(TARGETS),"tensor_shapes":{k:list(v.shape) for k,v in tensors.items()},"tensor_dtypes":{k:str(v.dtype) for k,v in tensors.items()},"batches_sha256":hashlib.sha256(payload).hexdigest(),"authority":{"training_executed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
 batch_id=hashlib.sha256(_bytes(scientific)).hexdigest();metadata={**scientific,"batch_id":batch_id};status={"collated":True,"roles_isolated":True,"all_rows_covered_once":True,"training_executed":False,"physical_execution_authorized":False};output_directory=output_directory.resolve();_reject(output_directory!=ROOT and ROOT not in output_directory.parents,"batch output escapes workspace");_reject(output_directory.exists(),"batch output already exists");temp=output_directory.with_name(output_directory.name+".tmp-"+batch_id[:16]);_reject(temp.exists(),"temporary batch output exists")
 try:
  temp.mkdir(parents=True);(temp/"batches.safetensors").write_bytes(payload);(temp/"batches.json").write_bytes(_bytes(metadata));(temp/"status.json").write_bytes(_bytes(status));manifest={"schema":"worldmodel.body-conditioned-batch-package-manifest.v1","batch_id":batch_id,"files":{p.name:_sha(p) for p in temp.iterdir() if p.is_file()}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output_directory)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_batch_package(output_directory)
def inspect_batch_package(directory:Path)->dict[str,Any]:
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json");metadata=_load(directory/"batches.json");status=_load(directory/"status.json");files={p.name:_sha(p) for p in directory.iterdir() if p.is_file() and p.name!="artifact_manifest.json"};_reject(manifest!={"schema":"worldmodel.body-conditioned-batch-package-manifest.v1","batch_id":metadata.get("batch_id"),"files":files},"batch manifest differs")
 try:tensors=safe_load((directory/"batches.safetensors").read_bytes())
 except Exception as e:raise ContractValidationError("batch SafeTensors is unreadable") from e
 scientific={k:v for k,v in metadata.items() if k!="batch_id"};_reject(metadata.get("batch_id")!=hashlib.sha256(_bytes(scientific)).hexdigest() or metadata.get("batches_sha256")!=_sha(directory/"batches.safetensors"),"batch identity differs");_reject(set(tensors)!=set(metadata["tensor_shapes"]) or any(list(tensors[k].shape)!=metadata["tensor_shapes"][k] or str(tensors[k].dtype)!=metadata["tensor_dtypes"][k] or (torch.is_floating_point(tensors[k]) and not bool(torch.isfinite(tensors[k]).all())) for k in tensors),"batch tensors differ")
 _reject(status!={"collated":True,"roles_isolated":True,"all_rows_covered_once":True,"training_executed":False,"physical_execution_authorized":False},"batch status differs");return {"batch_id":metadata["batch_id"],"dataset_id":metadata["dataset_id"],"target_id":metadata["target_id"],"roles":metadata["roles"],"input_fields":metadata["input_fields"],"target_fields":metadata["target_fields"],"tensor_count":len(tensors),"batches_sha256":metadata["batches_sha256"],"status":status}
def load_role_batch(directory:Path,role:str)->tuple[dict[str,torch.Tensor],dict[str,torch.Tensor]]:
 _reject(role not in ROLES,"batch role differs");inspect_batch_package(directory);all_tensors=safe_load((directory.resolve()/"batches.safetensors").read_bytes());inputs={k.split("__",2)[2]:v for k,v in all_tensors.items() if k.startswith(role+"__input__")};targets={k.split("__",2)[2]:v for k,v in all_tensors.items() if k.startswith(role+"__target__")};_reject(set(inputs)!=set(INPUTS)|{"analytic_next_body"} or set(targets)!=set(TARGETS),"role batch fields differ");return inputs,targets
__all__=["build_batch_package","inspect_batch_package","load_role_batch"]
