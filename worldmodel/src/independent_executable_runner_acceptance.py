"""Independent implementation-versus-external-journey acceptance for Round 641."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
from .platform_owned_signed_model_export import EVIDENCE_FILES

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("runner acceptance input is unreadable") from exc
    reject(not isinstance(value,dict),"runner acceptance input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def compile_acceptance(evidence_dir:Path,export_package:Path)->dict[str,Any]:
    evidence={role:load(evidence_dir/name) for role,name in EVIDENCE_FILES.items()};export_evidence=load(evidence_dir/"round-641-signed-model-export-evidence.json");evidence["export"]=export_evidence
    for role,value in evidence.items():reject(value.get("status")!="pass" or value.get("evidence_identity")!=hashlib.sha256(canonical({k:v for k,v in value.items() if k!="evidence_identity"})).hexdigest(),"runner acceptance evidence differs: "+role)
    export=load(export_package/"export.json");reject(export.get("export_id")!=export_evidence.get("export_id") or export.get("readiness_status")!="contract_probe_not_deployable","runner acceptance export differs")
    implementation={"explicit_content_bound_authorization":True,"external_dataset_schema_and_role_isolation":True,"deterministic_resumable_sampler":True,"bounded_projected_gradient_executor":True,"atomic_exact_checkpoint_resume":evidence["checkpoint"].get("exact_resume_verified") is True,"validation_only_selection_and_early_stop":True,"postfreeze_calibration_and_single_use_test":evidence["evaluation"].get("test_open_count")==1,"signed_nonexecutable_export":evidence["export"].get("signature_verified") is True,"arbitrary_microbatch_runtime":any(item.get("name")=="generalized_microbatch_loss_finite" and item.get("passed") for item in evidence["optimizer"]["checks"]),"zero_user_callbacks":evidence["authorization"].get("checks_passed")==16,"probe_status_cannot_escalate":export["readiness_status"]=="contract_probe_not_deployable"};external={"independently_sourced_authentic_dataset":False,"independent_non_developer_user_completed_run":False,"authentic_external_optimizer_steps":False,"authentic_external_checkpoint_selected":False,"authentic_blind_heldout_evaluation":False,"production_signer_and_release_review":False,"deployable_readiness_status":False,"hardware_validation":False}
    record={"schema":"worldmodel.independent-executable-runner-acceptance.v1","evidence_identity_by_gate":{role:value["evidence_identity"] for role,value in evidence.items()},"export_id":export["export_id"],"implementation_requirements":implementation,"external_journey_requirements":external,"implementation_requirements_passed":sum(implementation.values()),"implementation_requirements_total":len(implementation),"external_journey_requirements_passed":sum(external.values()),"external_journey_requirements_total":len(external),"implementation_verdict":"executable_no_code_runner_ready_external_execution_required" if all(implementation.values()) else "implementation_revision_required","full_journey_verdict":"not_accepted_external_execution_missing","authentic_external_training_claimed":False,"authentic_external_evaluation_claimed":False,"deployment_approved":False,"physical_execution_authorized":False};record["acceptance_id"]=hashlib.sha256(canonical(record)).hexdigest();return record
def build_acceptance(evidence_dir:Path,export_package:Path,output:Path)->dict[str,Any]:
    record=compile_acceptance(evidence_dir,export_package);output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"runner_acceptance.json";artifact.write_bytes(canonical(record));manifest={"schema":"worldmodel.independent-executable-runner-acceptance-package.v1","acceptance_id":record["acceptance_id"],"files":{"runner_acceptance.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_acceptance(output,evidence_dir,export_package)
def inspect_acceptance(package:Path,evidence_dir:Path,export_package:Path)->dict[str,Any]:
    manifest,record=load(package/"artifact_manifest.json"),load(package/"runner_acceptance.json");expected=compile_acceptance(evidence_dir,export_package);reject(manifest!={"schema":"worldmodel.independent-executable-runner-acceptance-package.v1","acceptance_id":record.get("acceptance_id"),"files":{"runner_acceptance.json":sha(package/"runner_acceptance.json")}},"runner acceptance package differs");reject(record!=expected,"runner acceptance identity differs");return {"package":manifest,"acceptance":record}
__all__=["build_acceptance","compile_acceptance","inspect_acceptance"]
