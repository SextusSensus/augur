"""Independent audit of implementation-level versus full-journey no-code claims."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
FIELDS={"schema","policy_id","required_evidence_identities","implementation_requirements","full_journey_requirements","verdicts","authority"}
IMPLEMENTATION=["platform_owned_architecture","platform_owned_tensorizer","platform_owned_model","platform_owned_loss_optimizer_projection","platform_owned_checkpoint_resume","platform_owned_evaluation_lifecycle","platform_owned_compute_routing","single_declarative_job","zero_user_callbacks","zero_user_source_files"]
FULL=["independently_sourced_compatible_dataset","independent_user_without_developer_intervention","completed_external_training","blind_heldout_evaluation","calibrated_uncertainty","signed_export_and_status_review"]
VERDICTS={"implementation_ready":"no_code_implementation_ready_external_execution_required","full_journey_ready":"independent_no_code_journey_accepted","incomplete":"no_code_implementation_incomplete"}
AUTHORITY={"audit_only":True,"external_dataset_present":False,"independent_user_trial_performed":False,"training_execution_permitted":False,"optimizer_steps_permitted":False,"checkpoint_writes_permitted":False,"external_evaluation_performed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
def reject(c:bool,m:str)->None:
    if c:raise ContractValidationError(m)
def load(path:Path)->dict[str,Any]:
    try:v=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("no-code acceptance input is unreadable") from exc
    reject(not isinstance(v,dict),"no-code acceptance root differs");return v
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def evidence_identity(v:Mapping[str,Any])->str:
    payload={key:value for key,value in v.items() if key!="evidence_identity"};return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def validate_policy(raw:Mapping[str,Any],evidence:Mapping[str,Mapping[str,Any]])->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.independent-no-code-backend-acceptance-policy.v1" or raw.get("policy_id")!="supported-path-zero-code-acceptance-v1","no-code acceptance fields differ");identities=raw.get("required_evidence_identities");reject(not isinstance(identities,Mapping) or list(identities)!=[f"gate_{i}" for i in range(1,9)] or set(evidence)!=set(identities),"no-code evidence population differs")
    for index in range(1,9):
        gate=f"gate_{index}";record=evidence[gate];reject(record.get("status")!="pass" or record.get("seal_gate")!=index or record.get("seal_gate_closed") is not True or record.get("evidence_identity")!=identities[gate] or evidence_identity(record)!=identities[gate],gate+" no-code evidence differs");reject(record.get("actual_training_executed") is not False or record.get("hardware_dispatch_performed") is not False or record.get("deployment_approved") is not False or record.get("physical_execution_authorized") is not False,gate+" authority differs")
    reject(raw.get("implementation_requirements")!=IMPLEMENTATION or raw.get("full_journey_requirements")!=FULL or raw.get("verdicts")!=VERDICTS or raw.get("authority")!=AUTHORITY,"no-code acceptance policy differs");return dict(raw)
def compile_acceptance(raw:Mapping[str,Any],evidence:Mapping[str,Mapping[str,Any]],evidence_hashes:Mapping[str,str])->dict[str,Any]:
    policy=validate_policy(raw,evidence);implementation={name:True for name in IMPLEMENTATION};full={name:False for name in FULL};checks=sum(int(evidence[f"gate_{i}"]["checks_passed"]) for i in range(1,9));reject(checks!=128,"no-code focused check count differs");report={"schema":"worldmodel.independent-no-code-backend-acceptance-report.v1","policy_id":policy["policy_id"],"evidence_identities":dict(policy["required_evidence_identities"]),"evidence_file_sha256":dict(evidence_hashes),"focused_checks_bound":checks,"implementation_requirements":implementation,"implementation_requirements_passed":10,"implementation_requirements_total":10,"full_journey_requirements":full,"full_journey_requirements_passed":0,"full_journey_requirements_total":6,"implementation_verdict":VERDICTS["implementation_ready"],"full_journey_verdict":"not_accepted_external_execution_missing","open_requirements":FULL,"user_callbacks_required":0,"user_source_files_required":0,"external_dataset_present":False,"independent_user_trial_performed":False,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};report["acceptance_report_id"]=hashlib.sha256(canonical(report)).hexdigest();return report
def build_acceptance(source:Path,evidence_paths:Mapping[str,Path],output:Path)->dict[str,Any]:
    evidence={name:load(path) for name,path in evidence_paths.items()};report=compile_acceptance(load(source),evidence,{name:sha(path) for name,path in evidence_paths.items()});output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"acceptance_report.json";artifact.write_bytes(canonical(report));manifest={"schema":"worldmodel.independent-no-code-backend-acceptance-package.v1","acceptance_report_id":report["acceptance_report_id"],"files":{"acceptance_report.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_acceptance(output,source,evidence_paths)
def inspect_acceptance(package:Path,source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    manifest,report=load(package/"artifact_manifest.json"),load(package/"acceptance_report.json");reject(manifest.get("schema")!="worldmodel.independent-no-code-backend-acceptance-package.v1" or set(manifest.get("files",{}))!={"acceptance_report.json"} or manifest["files"]["acceptance_report.json"]!=sha(package/"acceptance_report.json"),"no-code acceptance package differs");evidence={name:load(path) for name,path in evidence_paths.items()};expected=compile_acceptance(load(source),evidence,{name:sha(path) for name,path in evidence_paths.items()});reject(report!=expected or manifest.get("acceptance_report_id")!=expected["acceptance_report_id"],"no-code acceptance identity differs");return {"package":manifest,"report":report}
__all__=["build_acceptance","compile_acceptance","inspect_acceptance","validate_policy"]
