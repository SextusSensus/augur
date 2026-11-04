"""Configuration-only company safety policy bundle compiler."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path,PurePosixPath
from typing import Any,Mapping
from .body_conditioned_embodiment_fault_matrix import inspect_fault_matrix_package
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("company safety JSON is unreadable") from exc
 reject(not isinstance(value,dict),"company safety JSON root differs");return value
REQUIRED={"action_registry","action_registry_trust","state_revalidation_policy","eligibility_policy","eligibility_evidence_provider","physical_constraint_policy","physical_evidence_provider","supervisor_policy","supervisor_signal_provider","safe_response_policy","arm_embodiment_mapping","mobile_embodiment_mapping"}
def validate_config(raw:Mapping[str,Any],fault_matrix:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","company_id","safety_owner","parent_fault_matrix_id","bindings","source_code_changes_required","training_execution_requested","hardware_dispatch_forbidden","physical_execution_authorized"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.company-safety-integration.v1" or not isinstance(raw.get("company_id"),str) or not raw["company_id"] or not isinstance(raw.get("safety_owner"),str) or not raw["safety_owner"],"company safety config differs");reject(raw["parent_fault_matrix_id"]!=fault_matrix["fault_matrix_id"],"company safety lineage differs");reject(raw["source_code_changes_required"] is not False or raw["training_execution_requested"] is not False or raw["hardware_dispatch_forbidden"] is not True or raw["physical_execution_authorized"] is not False,"company safety authority boundary differs");bindings=raw["bindings"];reject(not isinstance(bindings,list) or len(bindings)!=len(REQUIRED),"company safety binding coverage differs");seen=set()
 for row in bindings:
  reject(not isinstance(row,Mapping) or set(row)!={"alias","schema","path"} or row["alias"] in seen or row["alias"] not in REQUIRED or not isinstance(row["schema"],str) or not row["schema"].startswith("worldmodel.") or not isinstance(row["path"],str),"company safety binding differs");path=PurePosixPath(row["path"]);reject(path.is_absolute() or ".." in path.parts or path.suffix!=".json","company safety binding path differs");seen.add(row["alias"])
 reject(seen!=REQUIRED,"company safety required bindings differ");return dict(raw)
def resolve_bindings(config:Mapping[str,Any],workspace:Path)->list[dict[str,Any]]:
 resolved=[]
 for row in sorted(config["bindings"],key=lambda x:x["alias"]):
  path=workspace/Path(row["path"]);reject(not path.is_file(),"company safety binding missing");document=load(path);reject(document.get("schema")!=row["schema"],"company safety bound schema differs");resolved.append({"alias":row["alias"],"schema":row["schema"],"source_path":row["path"],"sha256":hashlib.sha256(canonical(document)).hexdigest(),"document":document})
 arm=next(x["document"] for x in resolved if x["alias"]=="arm_embodiment_mapping");mobile=next(x["document"] for x in resolved if x["alias"]=="mobile_embodiment_mapping");reject(arm.get("embodiment_id")==mobile.get("embodiment_id") or arm.get("capability_manifest_sha256")==mobile.get("capability_manifest_sha256"),"company embodiment mappings are not distinct");return resolved
def build_company_safety_package(config_path:Path,workspace:Path,fault_package:Path,fault_args:tuple[Any,...],output:Path)->dict[str,Any]:
 fault=inspect_fault_matrix_package(fault_package,*fault_args)["fault_matrix"];config=validate_config(load(config_path),fault);resolved=resolve_bindings(config,workspace);summary={"schema":"worldmodel.company-safety-integration-result.v1","company_id":config["company_id"],"safety_owner":config["safety_owner"],"parent_fault_matrix_id":fault["fault_matrix_id"],"binding_receipts":{row["alias"]:row["sha256"] for row in resolved},"binding_count":len(resolved),"configuration_only":True,"source_code_changes_required":False,"training_execution_requested":False,"hardware_dispatch_forbidden":True,"physical_execution_authorized":False,"next_required_gate":"packaging_and_regression"};summary["integration_id"]=hashlib.sha256(canonical(summary)).hexdigest()
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"bindings").mkdir();(temp/"integration.json").write_bytes(canonical(summary));(temp/"configuration.json").write_bytes(canonical({**config,"bindings":[{k:v for k,v in row.items() if k!="document"} for row in resolved]}))
  for row in resolved:(temp/"bindings"/(row["alias"]+".json")).write_bytes(canonical(row["document"]))
  names=["integration.json","configuration.json"]+["bindings/"+row["alias"]+".json" for row in resolved];manifest={"schema":"worldmodel.company-safety-integration-manifest.v1","integration_id":summary["integration_id"],"files":{name:sha(temp/name) for name in names}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_company_safety_package(output,fault["fault_matrix_id"])
def inspect_company_safety_package(package:Path,expected_fault_matrix_id:str)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");summary=load(package/"integration.json");config=load(package/"configuration.json");reject(manifest.get("schema")!="worldmodel.company-safety-integration-manifest.v1" or summary.get("schema")!="worldmodel.company-safety-integration-result.v1" or summary.get("parent_fault_matrix_id")!=expected_fault_matrix_id or manifest.get("integration_id")!=summary.get("integration_id"),"company safety package identity differs");reject(set(manifest.get("files",{}))!={"integration.json","configuration.json"}|{"bindings/"+name+".json" for name in REQUIRED} or any(not (package/name).is_file() or sha(package/name)!=digest for name,digest in manifest["files"].items()),"company safety package files differ");reject(set(summary.get("binding_receipts",{}))!=REQUIRED or summary.get("binding_count")!=len(REQUIRED),"company safety package bindings differ")
 for row in config.get("bindings",[]):
  document=load(package/"bindings"/(row["alias"]+".json"));reject(document.get("schema")!=row["schema"] or sha(package/"bindings"/(row["alias"]+".json"))!=summary["binding_receipts"][row["alias"]],"company safety embedded binding differs")
 reject(not summary.get("configuration_only") or summary.get("source_code_changes_required") or summary.get("training_execution_requested") or not summary.get("hardware_dispatch_forbidden") or summary.get("physical_execution_authorized"),"company safety package authority differs");expected_id=hashlib.sha256(canonical({k:v for k,v in summary.items() if k!="integration_id"})).hexdigest();reject(summary["integration_id"]!=expected_id,"company safety integration receipt differs");return {"manifest":manifest,"integration":summary,"configuration":config}
__all__=["build_company_safety_package","inspect_company_safety_package","resolve_bindings","validate_config"]
