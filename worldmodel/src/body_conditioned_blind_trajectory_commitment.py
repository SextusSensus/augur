"""Signed target-blind recurrent trajectory commitment for Round 638."""
from __future__ import annotations
import base64, hashlib, json, math, shutil, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from .body_conditioned_causal_episode_manifest import canonical, inspect_causal_episode_manifest
from .contracts import ContractValidationError

FIELDS={"schema","benchmark_manifest_identity","checkpoint_identity","company_id","run_id","committed_at","predictions","authority"}
PREDICTION_FIELDS={"case_id","action_sequence_receipt","trajectory"}
POINT_FIELDS={"horizon","state","contact_probability","constraint_probability","epistemic_radius","aleatoric_scale"}
AUTHORITY={"target_access_claimed":False,"prediction_replacement_permitted":False,"training_permitted":False,"external_evaluation_claimed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
SEED=hashlib.sha256(b"worldmodel-round638-development-company-key").digest()

def reject(condition:bool,message:str)->None:
    if condition: raise ContractValidationError(message)

def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("blind trajectory JSON is unreadable") from exc
    reject(not isinstance(value,dict),"blind trajectory JSON root differs");return value

def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def validate_submission(raw:Mapping[str,Any],causal_package:Path)->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.blind-trajectory-prediction-submission.v1","blind trajectory submission differs")
    causal=inspect_causal_episode_manifest(causal_package);manifest=causal["manifest"];identity=causal["summary"]["manifest_identity"]
    reject(raw.get("benchmark_manifest_identity")!=identity,"blind trajectory benchmark lineage differs")
    for field in ("checkpoint_identity","company_id","run_id"):
        reject(not isinstance(raw.get(field),str) or not raw[field],f"blind trajectory {field} differs")
    try:timestamp=datetime.fromisoformat(str(raw.get("committed_at")).replace("Z","+00:00"))
    except ValueError as exc:raise ContractValidationError("blind trajectory commitment time differs") from exc
    reject(timestamp.tzinfo is None or timestamp.astimezone(timezone.utc).year!=2026,"blind trajectory commitment time differs")
    reject(raw.get("authority")!=AUTHORITY,"blind trajectory authority differs")
    predictions=raw.get("predictions");cases={c["case_id"]:c for c in manifest["cases"]}
    reject(not isinstance(predictions,list) or len(predictions)!=len(cases),"blind trajectory case coverage differs")
    seen:set[str]=set()
    for prediction in predictions:
        reject(not isinstance(prediction,Mapping) or set(prediction)!=PREDICTION_FIELDS,"blind trajectory prediction fields differ")
        case_id=prediction.get("case_id");reject(case_id not in cases or case_id in seen,"blind trajectory case identity differs");seen.add(case_id)
        reject(prediction.get("action_sequence_receipt")!=cases[case_id]["action_sequence_receipt"],"blind trajectory action lineage differs")
        trajectory=prediction.get("trajectory");reject(not isinstance(trajectory,list) or [p.get("horizon") for p in trajectory]!=[1,4,8],"blind trajectory horizon coverage differs")
        for point in trajectory:
            reject(not isinstance(point,Mapping) or set(point)!=POINT_FIELDS,"blind trajectory point fields differ")
            state=point.get("state");reject(not isinstance(state,list) or len(state)!=6 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)) for v in state),"blind trajectory state differs")
            for field in ("contact_probability","constraint_probability"):
                value=point.get(field);reject(isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)) or not 0<=float(value)<=1,f"blind trajectory {field} differs")
            for field in ("epistemic_radius","aleatoric_scale"):
                value=point.get(field);reject(isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)) or float(value)<0,f"blind trajectory {field} differs")
            reject(any("target" in key or "opening" in key for key in point),"blind trajectory target access differs")
    reject(seen!=set(cases),"blind trajectory case population differs")
    return dict(raw)

def scientific_commitment(submission:Mapping[str,Any])->dict[str,Any]:
    return {**submission,"prediction_count":len(submission["predictions"]),"trajectory_point_count":sum(len(p["trajectory"]) for p in submission["predictions"]),"target_bytes_accessed":0,"fixture_only":True,"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}

def build_blind_trajectory_commitment(source:Path,causal_package:Path,output:Path)->dict[str,Any]:
    submission=validate_submission(load(source),causal_package);commitment=scientific_commitment(submission);commitment["trajectory_commitment_id"]=hashlib.sha256(canonical(commitment)).hexdigest();key=Ed25519PrivateKey.from_private_bytes(SEED);public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"trajectory_commitment.json").write_bytes(canonical(commitment));signature={"schema":"worldmodel.ed25519-blind-trajectory-signature.v1","algorithm":"Ed25519","key_id":"round638-development-company-key","key_class":"development-fixture","production_trusted":False,"public_key_base64":base64.b64encode(public).decode(),"signed_file":"trajectory_commitment.json","signed_file_sha256":sha(temp/"trajectory_commitment.json"),"signature_base64":base64.b64encode(key.sign((temp/"trajectory_commitment.json").read_bytes())).decode()};(temp/"signature.json").write_bytes(canonical(signature));manifest={"schema":"worldmodel.blind-trajectory-commitment-package.v1","trajectory_commitment_id":commitment["trajectory_commitment_id"],"files":{name:sha(temp/name) for name in ("trajectory_commitment.json","signature.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_blind_trajectory_commitment(output,causal_package)

def inspect_blind_trajectory_commitment(package:Path,causal_package:Path)->dict[str,Any]:
    envelope=load(package/"artifact_manifest.json");commitment=load(package/"trajectory_commitment.json");signature=load(package/"signature.json");names={"trajectory_commitment.json","signature.json"}
    reject(envelope.get("schema")!="worldmodel.blind-trajectory-commitment-package.v1" or set(envelope.get("files",{}))!=names or any(sha(package/n)!=envelope["files"][n] for n in names),"blind trajectory package receipt differs")
    scientific={k:v for k,v in commitment.items() if k not in {"trajectory_commitment_id","prediction_count","trajectory_point_count","target_bytes_accessed","fixture_only","actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"}}
    validate_submission(scientific,causal_package);expected=scientific_commitment(scientific);identity=hashlib.sha256(canonical(expected)).hexdigest()
    reject(commitment!={**expected,"trajectory_commitment_id":identity} or envelope.get("trajectory_commitment_id")!=identity,"blind trajectory commitment identity differs")
    public=Ed25519PrivateKey.from_private_bytes(SEED).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);reject(signature.get("key_id")!="round638-development-company-key" or signature.get("key_class")!="development-fixture" or signature.get("production_trusted") is not False or base64.b64decode(signature.get("public_key_base64",""))!=public or signature.get("signed_file_sha256")!=sha(package/"trajectory_commitment.json"),"blind trajectory signer differs")
    try:Ed25519PublicKey.from_public_bytes(public).verify(base64.b64decode(signature["signature_base64"],validate=True),(package/"trajectory_commitment.json").read_bytes())
    except Exception as exc:raise ContractValidationError("blind trajectory signature is invalid") from exc
    reject(commitment["target_bytes_accessed"]!=0 or any(commitment[k] is not False for k in ("actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")),"blind trajectory claim boundary differs")
    return {"package":envelope,"commitment":commitment,"signature":signature}

__all__=["build_blind_trajectory_commitment","inspect_blind_trajectory_commitment","scientific_commitment","validate_submission"]
