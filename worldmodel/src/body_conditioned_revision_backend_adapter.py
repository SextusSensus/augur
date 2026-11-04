"""Compile the verified revision loss into a user-owned backend adapter contract."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
FIELDS={"schema","adapter_id","evidence_identities","protocol","tensor_contract","required_callbacks","backend_requirements","lifecycle","authority"};ROLES=["objective","batch","reference_loss","horizon_drift","proper_uncertainty","selective_risk","counterfactual_preservation"];CALLBACKS=["predict_recurrent_trajectories","compute_revision_loss","backward_revision_loss","project_conflicting_gradients","emit_revision_metrics"]
AUTHORITY={"contract_compile_only":True,"backend_bound":False,"training_execution_permitted_in_repository":False,"optimizer_step_permitted_in_repository":False,"checkpoint_write_permitted_in_repository":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
def reject(c:bool,m:str)->None:
    if c:raise ContractValidationError(m)
def load(p:Path)->dict[str,Any]:
    try:v=json.loads(p.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("revision backend JSON is unreadable") from exc
    reject(not isinstance(v,dict),"revision backend root differs");return v
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_adapter(raw:Mapping[str,Any],evidence_paths:Mapping[str,Path])->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.failure-directed-revision-backend-adapter.v1" or raw.get("adapter_id")!="round639-user-owned-revision-backend-v1","revision backend fields differ");identities=raw.get("evidence_identities");reject(not isinstance(identities,Mapping) or list(identities)!=ROLES or set(evidence_paths)!=set(ROLES),"revision backend evidence population differs")
    records={}
    for role in ROLES:
        record=load(Path(evidence_paths[role]));reject(record.get("status")!="pass" or record.get("evidence_identity")!=identities.get(role),f"revision backend {role} evidence differs");records[role]=record
    reject([records[r].get("seal_gate") for r in ROLES]!=list(range(1,8)),"revision backend gate order differs")
    protocol=raw.get("protocol");reject(protocol!={"name":"worldmodel-user-training-backend","version":"2.0","transport":"in-process-tensor-callable","ownership":"user"},"revision backend protocol differs")
    tensor=raw.get("tensor_contract");expected_tensor={"dtype":"float32-or-float64","batch_axes":["causal_group","branch","horizon","component"],"horizons":[1,4,8],"state_width":4,"event_width":2,"uncertainty_outputs":["epistemic_radius","aleatoric_log_scale"],"validity_masks_required":True,"finite_values_required":True};reject(tensor!=expected_tensor,"revision backend tensor contract differs")
    reject(raw.get("required_callbacks")!=CALLBACKS,"revision backend callbacks differ");requirements=raw.get("backend_requirements");reject(not isinstance(requirements,Mapping) or set(requirements)!={"autograd_required","deterministic_replay_required","nonfinite_policy","gradient_clip_norm","checkpoint_format","optimizer_owned_by_user"} or requirements.get("autograd_required") is not True or requirements.get("deterministic_replay_required") is not True or requirements.get("nonfinite_policy")!="reject_batch" or requirements.get("checkpoint_format")!="safetensors-or-equivalent-nonexecutable-tensor-map" or requirements.get("optimizer_owned_by_user") is not True or not isinstance(requirements.get("gradient_clip_norm"),(int,float)) or isinstance(requirements.get("gradient_clip_norm"),bool) or not math.isfinite(float(requirements["gradient_clip_norm"])) or float(requirements["gradient_clip_norm"])<=0,"revision backend requirements differ")
    lifecycle=raw.get("lifecycle");reject(lifecycle!={"training_role":"user_train","validation_role":"user_validation","calibration_role":"user_calibration","test_role":"user_test_single_use","round638_evaluation_cases_forbidden":True,"post_test_objective_updates_forbidden":True},"revision backend lifecycle differs");reject(raw.get("authority")!=AUTHORITY,"revision backend authority differs");return {"adapter":dict(raw),"records":records}
def compile_backend_adapter(raw:Mapping[str,Any],evidence_paths:Mapping[str,Path])->dict[str,Any]:
    validated=validate_adapter(raw,evidence_paths);adapter=validated["adapter"];compiled={"schema":"worldmodel.compiled-revision-backend-adapter.v1",**adapter,"evidence_file_sha256":{role:sha(Path(evidence_paths[role])) for role in ROLES},"gate_checks_bound":112,"framework_bound":False,"training_calls":0,"optimizer_steps":0,"checkpoint_writes":0,"dataset_rows_consumed_for_training":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};compiled["revision_backend_adapter_id"]=hashlib.sha256(canonical(compiled)).hexdigest();return compiled
def build_backend_adapter(source:Path,evidence_paths:Mapping[str,Path],output:Path)->dict[str,Any]:
    compiled=compile_backend_adapter(load(source),evidence_paths)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"revision_backend_adapter.json").write_bytes(canonical(compiled));manifest={"schema":"worldmodel.revision-backend-adapter-package.v1","revision_backend_adapter_id":compiled["revision_backend_adapter_id"],"files":{"revision_backend_adapter.json":sha(temp/"revision_backend_adapter.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_backend_adapter(output,source,evidence_paths)
def inspect_backend_adapter(package:Path,source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    manifest=load(package/"artifact_manifest.json");adapter=load(package/"revision_backend_adapter.json");reject(manifest.get("schema")!="worldmodel.revision-backend-adapter-package.v1" or set(manifest.get("files",{}))!={"revision_backend_adapter.json"} or sha(package/"revision_backend_adapter.json")!=manifest["files"]["revision_backend_adapter.json"],"revision backend package differs");expected=compile_backend_adapter(load(source),evidence_paths);reject(adapter!=expected or manifest.get("revision_backend_adapter_id")!=expected["revision_backend_adapter_id"],"revision backend identity differs");return {"package":manifest,"adapter":adapter}
__all__=["build_backend_adapter","compile_backend_adapter","inspect_backend_adapter","validate_adapter"]
