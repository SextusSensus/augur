"""Independent receipt-only safety intake for body-conditioned model proposals."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_counterfactual_action_interface import inspect_counterfactual_action_package
from .contracts import ContractValidationError
OWNER="model-external-safety-supervisor"
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("safety intake JSON is unreadable") from exc
 reject(not isinstance(value,dict),"safety intake JSON root differs");return value
def create_independent_proposal_intake(source:Mapping[str,Any],source_manifest_sha256:str)->dict[str,Any]:
 reject(not isinstance(source,Mapping) or set(source)!={"manifest","proposal","lineage","status","terminal_tensors"},"proposal inspection fields differ");manifest=source["manifest"];proposal=source["proposal"];lineage=source["lineage"];status=source["status"]
 reject(not isinstance(source_manifest_sha256,str) or len(source_manifest_sha256)!=64,"source manifest receipt differs");reject(proposal.get("output_contract")!=["candidate_id","action_receipt","terminal_branch_receipt"] or proposal.get("raw_actuator_values_returned") is not False or proposal.get("dispatch_performed") is not False,"proposal output boundary differs");reject(status.get("execution_authorized") is not False or status.get("physical_execution_authorized") is not False or status.get("hardware_approved") is not False,"upstream proposal has authority")
 selected=proposal.get("selected_proposal");reject(proposal.get("status")!="proposal_selected" or not isinstance(selected,Mapping) or set(selected)!={"candidate_id","action_receipt","terminal_branch_receipt"},"receipt-only proposal differs");reject(selected["action_receipt"] not in lineage.get("action_receipts",[]) or not any(selected["terminal_branch_receipt"] in branch for branch in lineage.get("branch_receipts",[])),"selected proposal lineage differs")
 untrained=status.get("initialized_untrained_model") is True or status.get("training_executed") is not True;decision_ineligible=proposal.get("decision_eligible") is not True or status.get("decision_eligible") is not True;reasons=[]
 if untrained:reasons.append("model_not_trained")
 if decision_ineligible:reasons.append("upstream_not_decision_eligible")
 reject(not reasons,"Gate 1 intake fixture unexpectedly claims eligible learned authority")
 scientific={"schema":"worldmodel.independent-safety-proposal-intake.v1","safety_owner":OWNER,"source_package_id":manifest["package_id"],"source_manifest_sha256":source_manifest_sha256,"parent_state_receipt":lineage["parent_state_receipt"],"analytic_provider_identity":lineage["analytic_provider_identity"],"checkpoint_model_sha256":manifest["checkpoint_model_sha256"],"candidate_id":selected["candidate_id"],"action_receipt":selected["action_receipt"],"terminal_branch_receipt":selected["terminal_branch_receipt"],"disposition":"mandatory_abstention","abstention_reasons":reasons,"next_required_gate":"trusted_action_registry_resolution","raw_action_values_present":False,"command_materialized":False,"safety_evaluated":False,"decision_eligible":False,"dispatch_performed":False,"training_executed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False};scientific["intake_id"]=hashlib.sha256(canonical(scientific)).hexdigest();return scientific
def build_independent_safety_intake_package(counterfactual_package:Path,graph_package:Path,memory_path:Path,adapter_config:Path,inference_package:Path,checkpoint:Path,binding:Path,job:Path,inference_config:Path,request_path:Path,output:Path)->dict[str,Any]:
 source=inspect_counterfactual_action_package(counterfactual_package,graph_package,memory_path,adapter_config,inference_package,checkpoint,binding,job,inference_config,request_path);intake=create_independent_proposal_intake(source,sha(counterfactual_package/"artifact_manifest.json"))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"safety-intake.json").write_bytes(canonical(intake));status={key:intake[key] for key in ("disposition","raw_action_values_present","command_materialized","safety_evaluated","decision_eligible","dispatch_performed","training_executed","hardware_approved","execution_authorized","physical_execution_authorized")};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.independent-safety-proposal-intake-manifest.v1","intake_id":intake["intake_id"],"files":{name:sha(temp/name) for name in ("safety-intake.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_independent_safety_intake_package(output,counterfactual_package,graph_package,memory_path,adapter_config,inference_package,checkpoint,binding,job,inference_config,request_path)
def inspect_independent_safety_intake_package(package:Path,counterfactual_package:Path,graph_package:Path,memory_path:Path,adapter_config:Path,inference_package:Path,checkpoint:Path,binding:Path,job:Path,inference_config:Path,request_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");intake=load(package/"safety-intake.json");status=load(package/"status.json");names={"safety-intake.json","status.json"};reject(manifest.get("schema")!="worldmodel.independent-safety-proposal-intake-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"safety intake package receipt differs");source=inspect_counterfactual_action_package(counterfactual_package,graph_package,memory_path,adapter_config,inference_package,checkpoint,binding,job,inference_config,request_path);expected=create_independent_proposal_intake(source,sha(counterfactual_package/"artifact_manifest.json"));reject(intake!=expected or manifest.get("intake_id")!=expected["intake_id"] or status!={key:intake[key] for key in ("disposition","raw_action_values_present","command_materialized","safety_evaluated","decision_eligible","dispatch_performed","training_executed","hardware_approved","execution_authorized","physical_execution_authorized")},"safety intake content differs");return {"manifest":manifest,"intake":intake,"status":status}
__all__=["build_independent_safety_intake_package","create_independent_proposal_intake","inspect_independent_safety_intake_package"]
