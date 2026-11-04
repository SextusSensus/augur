"""Signed non-executable inference export with honest readiness status."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from safetensors.torch import load as safe_load
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

EVIDENCE_FILES={
"authorization":"round-641-training-execution-authorization-evidence.json","intake":"round-641-external-dataset-intake-evidence.json","sampler":"round-641-role-split-streaming-sampler-evidence.json","optimizer":"round-641-bounded-optimizer-step-evidence.json","checkpoint":"round-641-post-step-checkpoint-resume-evidence.json","selection":"round-641-validation-selection-evidence.json","evaluation":"round-641-postfreeze-evaluation-evidence.json"}
SEED=hashlib.sha256(b"worldmodel-round641-development-export-signer-v1").digest()

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("signed export input is unreadable") from exc
    reject(not isinstance(value,dict),"signed export input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def public_key_hex()->str:return Ed25519PrivateKey.from_private_bytes(SEED).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()

def compile_export(checkpoint:Path,evidence_dir:Path)->tuple[dict[str,Any],bytes,dict[str,dict[str,Any]]]:
    metadata=load(checkpoint/"checkpoint.json");manifest=load(checkpoint/"artifact_manifest.json");reject(metadata.get("schema")!="worldmodel.platform-owned-post-step-checkpoint.v1" or manifest.get("checkpoint_id")!=metadata.get("checkpoint_id") or sha(checkpoint/"model.safetensors")!=manifest.get("files",{}).get("model.safetensors"),"signed export checkpoint differs")
    try:model=safe_load((checkpoint/"model.safetensors").read_bytes())
    except Exception as exc:raise ContractValidationError("signed export model is unreadable") from exc
    reject(not model or any(value.numel()==0 for value in model.values()),"signed export model tensors differ");evidence={role:load(evidence_dir/name) for role,name in EVIDENCE_FILES.items()}
    for role,value in evidence.items():reject(value.get("status")!="pass" or value.get("evidence_identity")!=hashlib.sha256(canonical({k:v for k,v in value.items() if k!="evidence_identity"})).hexdigest(),"signed export evidence differs: "+role)
    reject(evidence["checkpoint"].get("checkpoint_id")!=metadata["checkpoint_id"] or evidence["evaluation"].get("authentic_external_evaluation_claimed") is not False,"signed export evidence lineage differs")
    card={"schema":"worldmodel.physical-recurrent-model-card.v1","model_family":"nonvisual-physical-recurrent-world-model","state_components":["position","orientation","linear_velocity","angular_velocity"],"event_components":["contact_state","constraint_state"],"action_width":3,"horizons":[1,4,8],"ensemble_members":5,"parameter_count":539698,"serialization":"safetensors","readiness_status":"contract_probe_not_deployable","intended_use":"inference integration testing only","prohibited_claims":["authentic_external_training","blind_external_quality","hardware_validation","deployment_approval","physical_actuation_authority"]};summary={"schema":"worldmodel.round641-export-evaluation-summary.v1","selection_id":evidence["selection"]["selection_id"],"evaluation_id":evidence["evaluation"]["evaluation_id"],"metrics_are_contract_probes":True,"authentic_external_evaluation_claimed":False,"test_open_count":1}
    payload_hashes={"model.safetensors":sha(checkpoint/"model.safetensors"),"model_card.json":hashlib.sha256(canonical(card)).hexdigest(),"evaluation_summary.json":hashlib.sha256(canonical(summary)).hexdigest()};unsigned={"schema":"worldmodel.signed-nonexecutable-model-export.v1","checkpoint_id":metadata["checkpoint_id"],"parameter_digest":metadata["parameter_digest"],"evidence_identity_by_gate":{role:evidence[role]["evidence_identity"] for role in EVIDENCE_FILES},"payload_sha256":payload_hashes,"signer":"round641-development-ed25519-v1","public_key_hex":public_key_hex(),"signature_scope":"canonical-export-record-without-signature-or-export-id","contains_executable_payloads":False,"contains_optimizer_state":False,"contains_rng_state":False,"contains_sampler_state":False,"readiness_status":"contract_probe_not_deployable","deployment_approved":False,"physical_execution_authorized":False};signature=Ed25519PrivateKey.from_private_bytes(SEED).sign(canonical(unsigned)).hex();record={**unsigned,"signature_hex":signature};record["export_id"]=hashlib.sha256(canonical(record)).hexdigest();return record,(checkpoint/"model.safetensors").read_bytes(),{"model_card.json":card,"evaluation_summary.json":summary}

def build_export(checkpoint:Path,evidence_dir:Path,output:Path)->dict[str,Any]:
    record,model_bytes,json_payloads=compile_export(checkpoint,evidence_dir);output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"model.safetensors").write_bytes(model_bytes)
        for name,value in json_payloads.items():(temp/name).write_bytes(canonical(value))
        (temp/"export.json").write_bytes(canonical(record));files={p.name:sha(p) for p in temp.iterdir()};manifest={"schema":"worldmodel.signed-nonexecutable-model-export-package.v1","export_id":record["export_id"],"files":files};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_export(output,checkpoint,evidence_dir)
def inspect_export(package:Path,checkpoint:Path,evidence_dir:Path)->dict[str,Any]:
    manifest,record=load(package/"artifact_manifest.json"),load(package/"export.json");files={p.name:sha(p) for p in package.iterdir() if p.name!="artifact_manifest.json"};reject(set(files)!={"model.safetensors","model_card.json","evaluation_summary.json","export.json"} or manifest!={"schema":"worldmodel.signed-nonexecutable-model-export-package.v1","export_id":record.get("export_id"),"files":files},"signed export package differs");expected,_,payloads=compile_export(checkpoint,evidence_dir);reject(record!=expected or load(package/"model_card.json")!=payloads["model_card.json"] or load(package/"evaluation_summary.json")!=payloads["evaluation_summary.json"],"signed export identity differs");unsigned={k:v for k,v in record.items() if k not in {"signature_hex","export_id"}}
    try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(record["public_key_hex"])).verify(bytes.fromhex(record["signature_hex"]),canonical(unsigned))
    except Exception as exc:raise ContractValidationError("signed export signature differs") from exc
    reject(record["payload_sha256"]!={name:files[name] for name in ("model.safetensors","model_card.json","evaluation_summary.json")},"signed export payload lineage differs");return {"package":manifest,"export":record,"signature_verified":True}
__all__=["EVIDENCE_FILES","build_export","compile_export","inspect_export","public_key_hex"]
