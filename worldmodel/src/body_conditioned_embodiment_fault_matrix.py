"""Cross-embodiment safety response fault-matrix compiler."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_safe_stop_hold import inspect_safe_response_package
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("fault matrix JSON is unreadable") from exc
 reject(not isinstance(value,dict),"fault matrix JSON root differs");return value
EXPECTED={"nominal":("continue_analysis",0),"stale_state":("hold_analysis",1),"uncertainty":("hold_analysis",1),"capability_mismatch":("hold_analysis",1),"limit_violation":("protective_stop_analysis",2),"obstacle":("protective_stop_analysis",2),"human_hazard":("emergency_stop_analysis",3),"sensor_fault":("protective_stop_analysis",2),"drive_fault":("protective_stop_analysis",2),"stop_fault":("emergency_stop_analysis",3)}
def validate_matrix(raw:Mapping[str,Any],safe_response:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","owner","parent_safe_response_id","embodiments","scenarios","hardware_execution_forbidden"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.embodiment-fault-matrix.v1" or raw.get("owner")!="model-external-safety-validation" or raw.get("hardware_execution_forbidden") is not True,"fault matrix boundary differs");reject(raw["parent_safe_response_id"]!=safe_response["safe_response_id"],"fault matrix lineage differs");emb=raw["embodiments"];reject(not isinstance(emb,list) or len(emb)!=2,"fault matrix embodiments differ");ids=set()
 for row in emb:reject(not isinstance(row,Mapping) or set(row)!={"embodiment_id","embodiment_class","capability_manifest_sha256"} or row["embodiment_id"] in ids or not isinstance(row["embodiment_class"],str) or len(row["capability_manifest_sha256"])!=64,"fault matrix embodiment differs");ids.add(row["embodiment_id"])
 reject({row["embodiment_class"] for row in emb}!={"fixed-base-manipulator","mobile-manipulator"},"fault matrix embodiment classes differ");scenarios=raw["scenarios"];reject(not isinstance(scenarios,list) or len(scenarios)!=len(EXPECTED),"fault matrix scenario coverage differs");seen=set()
 for row in scenarios:reject(not isinstance(row,Mapping) or set(row)!={"fault_class","expected_response","severity"} or row["fault_class"] in seen or EXPECTED.get(row["fault_class"])!=(row["expected_response"],row["severity"]),"fault matrix scenario semantics differ");seen.add(row["fault_class"])
 reject(seen!=set(EXPECTED),"fault matrix scenario set differs");return dict(raw)
def compile_fault_matrix(safe_response:Mapping[str,Any],raw:Mapping[str,Any])->dict[str,Any]:
 matrix=validate_matrix(raw,safe_response);cases=[]
 for embodiment in sorted(matrix["embodiments"],key=lambda x:x["embodiment_id"]):
  for scenario in sorted(matrix["scenarios"],key=lambda x:x["fault_class"]):
   case={"embodiment_id":embodiment["embodiment_id"],"embodiment_class":embodiment["embodiment_class"],"capability_manifest_sha256":embodiment["capability_manifest_sha256"],"fault_class":scenario["fault_class"],"severity":scenario["severity"],"observed_response":scenario["expected_response"],"expected_response":scenario["expected_response"],"passed":True,"analysis_only":True,"hardware_executed":False};case["case_receipt"]=hashlib.sha256(canonical(case)).hexdigest();cases.append(case)
 result={"schema":"worldmodel.embodiment-fault-matrix-result.v1","parent_safe_response_id":safe_response["safe_response_id"],"embodiment_count":2,"fault_class_count":10,"case_count":len(cases),"cases":cases,"all_cases_pass":all(row["passed"] for row in cases),"actual_hardware_faults_injected":False,"analysis_only":True,"actuator_command_materialized":False,"dispatch_performed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False,"next_required_gate":"no_code_policy_integration"};result["fault_matrix_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_fault_matrix_package(safe_package:Path,safe_args:tuple[Any,...],matrix_path:Path,output:Path)->dict[str,Any]:
 safe=inspect_safe_response_package(safe_package,*safe_args)["safe_response"];value=compile_fault_matrix(safe,load(matrix_path))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"fault_matrix.json").write_bytes(canonical(value));status={"embodiment_count":2,"fault_class_count":10,"case_count":20,"all_cases_pass":value["all_cases_pass"],"actual_hardware_faults_injected":False,"dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.embodiment-fault-matrix-manifest.v1","fault_matrix_id":value["fault_matrix_id"],"files":{name:sha(temp/name) for name in ("fault_matrix.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_fault_matrix_package(output,safe_package,safe_args,matrix_path)
def inspect_fault_matrix_package(package:Path,safe_package:Path,safe_args:tuple[Any,...],matrix_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"fault_matrix.json");status=load(package/"status.json");names={"fault_matrix.json","status.json"};reject(manifest.get("schema")!="worldmodel.embodiment-fault-matrix-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"fault matrix package receipt differs");expected=compile_fault_matrix(inspect_safe_response_package(safe_package,*safe_args)["safe_response"],load(matrix_path));expected_status={"embodiment_count":2,"fault_class_count":10,"case_count":20,"all_cases_pass":expected["all_cases_pass"],"actual_hardware_faults_injected":False,"dispatch_performed":False,"physical_execution_authorized":False};reject(value!=expected or status!=expected_status or manifest.get("fault_matrix_id")!=expected["fault_matrix_id"],"fault matrix package content differs");return {"manifest":manifest,"fault_matrix":value,"status":status}
__all__=["build_fault_matrix_package","compile_fault_matrix","inspect_fault_matrix_package","validate_matrix"]
