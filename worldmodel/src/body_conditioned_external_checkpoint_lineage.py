"""Independent checkpoint and training-lineage qualification for external submissions."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_external_evidence_intake import inspect_external_submission_package
from .body_conditioned_resume_checkpoint import inspect_resume_checkpoint
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("checkpoint qualification JSON is unreadable") from exc
 reject(not isinstance(value,dict),"checkpoint qualification JSON root differs");return value
def qualify_checkpoint_lineage(submission:Mapping[str,Any],checkpoint:Mapping[str,Any])->dict[str,Any]:
 reject(submission.get("checkpoint_id")!=checkpoint.get("checkpoint_id"),"submitted checkpoint identity differs");status=checkpoint["status"];state=checkpoint["state"];trained=bool(status["training_executed"] and status["optimizer_steps"]>0 and status["dataset_rows_consumed_for_training"]>0 and checkpoint["checkpoint_sequence"]>0);reject(submission.get("checkpoint_state")=="trained_external" and not trained,"submitted trained checkpoint lacks training lineage");reject(submission.get("claims",{}).get("training_executed") is not trained,"submitted training claim contradicts checkpoint")
 metrics_receipt=checkpoint["payloads"]["metrics.jsonl"];metrics_present=metrics_receipt!=hashlib.sha256(b"").hexdigest();reasons=[]
 if not trained:reasons.extend(["checkpoint_sequence_zero","optimizer_steps_zero","training_rows_zero","training_not_executed"])
 if not metrics_present:reasons.append("training_metrics_empty")
 result={"schema":"worldmodel.external-checkpoint-lineage-qualification.v1","parent_submission_id":submission["submission_id"],"checkpoint_id":checkpoint["checkpoint_id"],"run_id":checkpoint["run_id"],"checkpoint_sequence":checkpoint["checkpoint_sequence"],"parent_checkpoint_id":checkpoint["parent_checkpoint_id"],"bundle_id":checkpoint["bundle_id"],"compiled_recipe_id":checkpoint["compiled_recipe_id"],"normalization_id":checkpoint["normalization_id"],"sampler_id":checkpoint["sampler_id"],"optimizer_state_id":checkpoint["optimizer_state_id"],"payload_receipts":checkpoint["payloads"],"optimizer_step":state["optimizer_step"],"scheduler_step":state["scheduler_step"],"dataset_rows_consumed_for_training":status["dataset_rows_consumed_for_training"],"backward_calls":status["backward_calls"],"metrics_history_present":metrics_present,"checkpoint_classification":"trained_external" if trained else "initialized_fixture","training_lineage_complete":trained and metrics_present,"qualification_status":"ready_for_heldout_isolation_audit" if trained and metrics_present else "additional_training_evidence_required","lineage_reasons":sorted(reasons),"qualified_for_deployment":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False,"next_required_gate":"heldout_role_isolation"};result["checkpoint_qualification_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def inspect_authoritative_checkpoint(checkpoint:Path,bundle:Path,recipe:Path,normalization:Path,sampler:Path,optimizer:Path)->dict[str,Any]:return inspect_resume_checkpoint(checkpoint,bundle,recipe,normalization,sampler,optimizer)
def build_checkpoint_qualification_package(submission_package:Path,trust_path:Path,checkpoint_args:tuple[Path,...],output:Path)->dict[str,Any]:
 submission=inspect_external_submission_package(submission_package,trust_path)["submission"];checkpoint=inspect_authoritative_checkpoint(*checkpoint_args);value=qualify_checkpoint_lineage(submission,checkpoint)
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"checkpoint_qualification.json").write_bytes(canonical(value));status={"checkpoint_classification":value["checkpoint_classification"],"training_lineage_complete":value["training_lineage_complete"],"qualification_status":value["qualification_status"],"qualified_for_deployment":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.external-checkpoint-qualification-manifest.v1","checkpoint_qualification_id":value["checkpoint_qualification_id"],"files":{name:sha(temp/name) for name in ("checkpoint_qualification.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_checkpoint_qualification_package(output,submission_package,trust_path,checkpoint_args)
def inspect_checkpoint_qualification_package(package:Path,submission_package:Path,trust_path:Path,checkpoint_args:tuple[Path,...])->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"checkpoint_qualification.json");status=load(package/"status.json");names={"checkpoint_qualification.json","status.json"};reject(manifest.get("schema")!="worldmodel.external-checkpoint-qualification-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"checkpoint qualification package receipt differs");expected=qualify_checkpoint_lineage(inspect_external_submission_package(submission_package,trust_path)["submission"],inspect_authoritative_checkpoint(*checkpoint_args));expected_status={"checkpoint_classification":expected["checkpoint_classification"],"training_lineage_complete":expected["training_lineage_complete"],"qualification_status":expected["qualification_status"],"qualified_for_deployment":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};reject(value!=expected or status!=expected_status or manifest.get("checkpoint_qualification_id")!=expected["checkpoint_qualification_id"],"checkpoint qualification package content differs");return {"manifest":manifest,"checkpoint_qualification":value,"status":status}
__all__=["build_checkpoint_qualification_package","inspect_authoritative_checkpoint","inspect_checkpoint_qualification_package","qualify_checkpoint_lineage"]
