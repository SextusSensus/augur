"""Seven-role held-out isolation qualification for external evidence."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_external_checkpoint_lineage import inspect_checkpoint_qualification_package
from .body_conditioned_split_audit import audit_graph_dataset_splits
from .contracts import ContractValidationError

ROLES=("train","validation","calibration","test","simulator","hardware","safety")
FIXTURE_ROLES=("train","validation","calibration","test")
MISSING_ROLES=("simulator","hardware","safety")
IDENTITY_KEYS=("causal_group_ids","episode_ids","environment_ids","session_ids","intervention_ids","source_ids")
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("role isolation JSON is unreadable") from exc
 reject(not isinstance(value,dict),"role isolation JSON root differs");return value
def qualify_role_isolation(source:Mapping[str,Any],checkpoint_qualification:Mapping[str,Any],dataset_audit:Mapping[str,Any])->dict[str,Any]:
 reject(source.get("schema")!="worldmodel.external-role-isolation-source.v1","role source schema differs")
 entries=source.get("roles");reject(not isinstance(entries,list) or len(entries)!=len(ROLES),"exactly seven role entries required")
 reject(any(not isinstance(x,dict) for x in entries),"role entry differs")
 names=[x.get("role") for x in entries];reject(tuple(names)!=ROLES,"role order, coverage, or uniqueness differs")
 by_role={x["role"]:x for x in entries}
 for role,item in by_role.items():
  status=item.get("evidence_status");reject(status not in {"present_fixture","present_external","missing"},f"{role} evidence status differs")
  reject(status=="present_fixture" and role not in FIXTURE_ROLES,f"{role} cannot claim fixture evidence")
  reject(item.get("targets_visible") is not (role=="train"),f"{role} target visibility differs")
  reject(item.get("may_update_weights") is not (role=="train"),f"{role} weight authority differs")
  reject(item.get("may_select_checkpoint") is not (role=="validation"),f"{role} selection authority differs")
  reject(set(item)!={"role","evidence_status","targets_visible","may_update_weights","may_select_checkpoint",*IDENTITY_KEYS},f"{role} fields differ")
  for key in IDENTITY_KEYS:
   values=item[key];reject(not isinstance(values,list) or len(values)!=len(set(values)) or any(not isinstance(x,str) or not x for x in values),f"{role} {key} differs")
   reject(status!="missing" and not values,f"{role} {key} missing")
   reject(status=="missing" and bool(values),f"missing {role} claims {key}")
 for index,left in enumerate(ROLES):
  for right in ROLES[index+1:]:
   for key in IDENTITY_KEYS:reject(bool(set(by_role[left][key])&set(by_role[right][key])),f"{key} crosses {left}/{right}")
 reject(not dataset_audit.get("split_isolated") or tuple(dataset_audit.get("roles",()))!=FIXTURE_ROLES,"fixture split audit differs")
 singular={"causal_group_ids":"causal_group_id","episode_ids":"episode_id","session_ids":"session_id"}
 for role in FIXTURE_ROLES:
  if by_role[role]["evidence_status"]!="present_fixture":continue
  for source_key,audit_key in singular.items():
   reject(len(by_role[role][source_key])!=dataset_audit["role_key_counts"][role][audit_key],f"{role} {source_key} count differs from dataset audit")
 external_complete=all(by_role[x]["evidence_status"]=="present_external" for x in ROLES)
 result={"schema":"worldmodel.external-role-isolation-qualification.v1","parent_checkpoint_qualification_id":checkpoint_qualification["checkpoint_qualification_id"],"dataset_id":dataset_audit["dataset_id"],"dataset_audit_id":dataset_audit["audit_id"],"roles":list(ROLES),"identity_dimensions":list(IDENTITY_KEYS),"role_evidence_status":{r:by_role[r]["evidence_status"] for r in ROLES},"missing_external_roles":[r for r in ROLES if by_role[r]["evidence_status"]!="present_external"],"fixture_roles":list(FIXTURE_ROLES),"heldout_roles":[r for r in ROLES if r!="train"],"weight_update_roles":[r for r in ROLES if by_role[r]["may_update_weights"]],"checkpoint_selection_roles":[r for r in ROLES if by_role[r]["may_select_checkpoint"]],"targets_hidden_for_heldout":all(not by_role[r]["targets_visible"] for r in ROLES if r!="train"),"heldout_isolation_verified_for_fixture":True,"external_role_evidence_complete":external_complete,"qualification_status":"ready_for_heldout_dynamics_evaluation" if external_complete else "additional_external_split_evidence_required","qualified_for_deployment":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False,"next_required_gate":"heldout_dynamics_evaluation"}
 result["role_isolation_qualification_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_role_isolation_package(source_path:Path,checkpoint_package:Path,submission_package:Path,trust_path:Path,checkpoint_args:tuple[Path,...],dataset_package:Path,output:Path)->dict[str,Any]:
 checkpoint=inspect_checkpoint_qualification_package(checkpoint_package,submission_package,trust_path,checkpoint_args)["checkpoint_qualification"]
 value=qualify_role_isolation(load(source_path),checkpoint,audit_graph_dataset_splits(dataset_package))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"role_isolation.json").write_bytes(canonical(value));status={k:value[k] for k in ("qualification_status","heldout_isolation_verified_for_fixture","external_role_evidence_complete","qualified_for_deployment","hardware_dispatch_performed","physical_execution_authorized")};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.external-role-isolation-manifest.v1","role_isolation_qualification_id":value["role_isolation_qualification_id"],"files":{name:sha(temp/name) for name in ("role_isolation.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_role_isolation_package(output,source_path,checkpoint_package,submission_package,trust_path,checkpoint_args,dataset_package)
def inspect_role_isolation_package(package:Path,source_path:Path,checkpoint_package:Path,submission_package:Path,trust_path:Path,checkpoint_args:tuple[Path,...],dataset_package:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"role_isolation.json");status=load(package/"status.json");names={"role_isolation.json","status.json"}
 reject(manifest.get("schema")!="worldmodel.external-role-isolation-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"role isolation package receipt differs")
 checkpoint=inspect_checkpoint_qualification_package(checkpoint_package,submission_package,trust_path,checkpoint_args)["checkpoint_qualification"];expected=qualify_role_isolation(load(source_path),checkpoint,audit_graph_dataset_splits(dataset_package));expected_status={k:expected[k] for k in ("qualification_status","heldout_isolation_verified_for_fixture","external_role_evidence_complete","qualified_for_deployment","hardware_dispatch_performed","physical_execution_authorized")}
 reject(value!=expected or status!=expected_status or manifest.get("role_isolation_qualification_id")!=expected["role_isolation_qualification_id"],"role isolation package content differs");return {"manifest":manifest,"role_isolation":value,"status":status}
__all__=["IDENTITY_KEYS","ROLES","build_role_isolation_package","inspect_role_isolation_package","qualify_role_isolation"]
