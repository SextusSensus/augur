"""Evaluator-signed opening of all target trajectories after blind commitment."""
from __future__ import annotations
import base64,hashlib,json,math,shutil,tempfile
from datetime import datetime,timezone
from pathlib import Path
from typing import Any,Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from .body_conditioned_blind_trajectory_commitment import inspect_blind_trajectory_commitment
from .body_conditioned_causal_episode_manifest import canonical,inspect_causal_episode_manifest
from .contracts import ContractValidationError
FIELDS={"schema","benchmark_manifest_identity","trajectory_commitment_id","evaluator_id","opened_at","purpose","authority"};AUTHORITY={"evaluation_only":True,"prediction_replacement_permitted":False,"training_permitted":False,"external_evaluation_claimed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False};SEED=hashlib.sha256(b"worldmodel-round638-development-evaluator-key").digest()
def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("controlled trajectory JSON is unreadable") from exc
    reject(not isinstance(value,dict),"controlled trajectory JSON root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_request(raw:Mapping[str,Any],causal_package:Path,commitment_package:Path)->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.controlled-trajectory-opening-request.v1","controlled trajectory request differs");causal=inspect_causal_episode_manifest(causal_package);commitment=inspect_blind_trajectory_commitment(commitment_package,causal_package)["commitment"]
    reject(raw.get("benchmark_manifest_identity")!=causal["summary"]["manifest_identity"] or raw.get("trajectory_commitment_id")!=commitment["trajectory_commitment_id"],"controlled trajectory lineage differs")
    reject(raw.get("evaluator_id")!="round638-development-independent-evaluator" or raw.get("purpose")!="blind_counterfactual_long_horizon_evaluation" or raw.get("authority")!=AUTHORITY,"controlled trajectory evaluator or authority differs")
    try:opened=datetime.fromisoformat(str(raw.get("opened_at")).replace("Z","+00:00"));committed=datetime.fromisoformat(commitment["committed_at"].replace("Z","+00:00"))
    except ValueError as exc:raise ContractValidationError("controlled trajectory time differs") from exc
    reject(opened.tzinfo is None or opened.astimezone(timezone.utc)<=committed.astimezone(timezone.utc),"targets opened before commitment")
    return dict(raw)
def validate_targets(raw:Mapping[str,Any],causal_package:Path)->list[dict[str,Any]]:
    causal=inspect_causal_episode_manifest(causal_package)["manifest"];reject(set(raw)!={"schema","benchmark_id","cases","authority"} or raw.get("schema")!="worldmodel.hidden-trajectory-target-set.v1" or raw.get("benchmark_id")!=causal["benchmark_id"],"trajectory target set differs");reject(raw.get("authority")!={"fixture_only":True,"external_evaluation_claimed":False,"training_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False},"trajectory target authority differs")
    cases=raw.get("cases");expected={c["case_id"]:c for c in causal["cases"]};reject(not isinstance(cases,list) or len(cases)!=8,"trajectory target coverage differs");seen=set();result=[]
    for case in cases:
        reject(not isinstance(case,Mapping) or set(case)!={"case_id","trajectory"} or case.get("case_id") not in expected or case["case_id"] in seen,"trajectory target case differs");seen.add(case["case_id"]);trajectory=case.get("trajectory");reject(not isinstance(trajectory,list) or [p.get("horizon") for p in trajectory]!=[1,4,8],"trajectory target horizons differ")
        for point in trajectory:
            reject(set(point)!={"horizon","state","contact","constraint"} or not isinstance(point["state"],list) or len(point["state"])!=6 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)) for v in point["state"]) or not isinstance(point["contact"],bool) or not isinstance(point["constraint"],bool),"trajectory target point differs");commitment=expected[case["case_id"]]["target_commitments"][str(point["horizon"])];reject(hashlib.sha256(canonical(point)).hexdigest()!=commitment,"trajectory target commitment differs")
        result.append(dict(case))
    reject(seen!=set(expected),"trajectory target population differs");return result
def scientific_opening(request:Mapping[str,Any],targets:list[dict[str,Any]])->dict[str,Any]:
    rows=[{"case_id":case["case_id"],"horizon":point["horizon"],"target_file":f"targets/{case['case_id']}/h{point['horizon']}.json","target_sha256":hashlib.sha256(canonical(point)).hexdigest()} for case in targets for point in case["trajectory"]]
    return {**request,"target_count":len(rows),"targets":rows,"all_commitments_verified":True,"prediction_package_mutated":False,"fixture_only":True,"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
def build_controlled_trajectory_opening(request_path:Path,target_path:Path,causal_package:Path,commitment_package:Path,output:Path)->dict[str,Any]:
    request=validate_request(load(request_path),causal_package,commitment_package);targets=validate_targets(load(target_path),causal_package);opening=scientific_opening(request,targets);opening["trajectory_opening_receipt"]=hashlib.sha256(canonical(opening)).hexdigest();key=Ed25519PrivateKey.from_private_bytes(SEED);public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory)
        for case in targets:
            folder=temp/"targets"/case["case_id"];folder.mkdir(parents=True)
            for point in case["trajectory"]:(folder/f"h{point['horizon']}.json").write_bytes(canonical(point))
        (temp/"opening.json").write_bytes(canonical(opening));signature={"schema":"worldmodel.ed25519-controlled-trajectory-opening-signature.v1","algorithm":"Ed25519","key_id":"round638-development-evaluator-key","key_class":"development-fixture","production_trusted":False,"public_key_base64":base64.b64encode(public).decode(),"signed_file":"opening.json","signed_file_sha256":sha(temp/"opening.json"),"signature_base64":base64.b64encode(key.sign((temp/"opening.json").read_bytes())).decode()};(temp/"signature.json").write_bytes(canonical(signature));files={str(p.relative_to(temp)).replace("\\","/"):sha(p) for p in temp.rglob("*") if p.is_file()};envelope={"schema":"worldmodel.controlled-trajectory-opening-package.v1","trajectory_opening_receipt":opening["trajectory_opening_receipt"],"files":files};(temp/"artifact_manifest.json").write_bytes(canonical(envelope))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_controlled_trajectory_opening(output,request_path,causal_package,commitment_package)
def inspect_controlled_trajectory_opening(package:Path,request_path:Path,causal_package:Path,commitment_package:Path)->dict[str,Any]:
    envelope=load(package/"artifact_manifest.json");opening=load(package/"opening.json");signature=load(package/"signature.json");request=validate_request(load(request_path),causal_package,commitment_package);names={"opening.json","signature.json",*[row["target_file"] for row in opening.get("targets",[])]};reject(envelope.get("schema")!="worldmodel.controlled-trajectory-opening-package.v1" or set(envelope.get("files",{}))!=names or any(sha(package/name)!=envelope["files"][name] for name in names),"controlled trajectory package receipt differs")
    targets=[]
    for case_id in [c["case_id"] for c in inspect_causal_episode_manifest(causal_package)["manifest"]["cases"]]:targets.append({"case_id":case_id,"trajectory":[load(package/f"targets/{case_id}/h{h}.json") for h in (1,4,8)]})
    validate_targets({"schema":"worldmodel.hidden-trajectory-target-set.v1","benchmark_id":"round638-development-counterfactual-long-horizon-v1","cases":targets,"authority":{"fixture_only":True,"external_evaluation_claimed":False,"training_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}},causal_package);expected=scientific_opening(request,targets);identity=hashlib.sha256(canonical(expected)).hexdigest();reject(opening!={**expected,"trajectory_opening_receipt":identity} or envelope.get("trajectory_opening_receipt")!=identity,"controlled trajectory opening identity differs")
    public=Ed25519PrivateKey.from_private_bytes(SEED).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);reject(signature.get("key_id")!="round638-development-evaluator-key" or signature.get("key_class")!="development-fixture" or signature.get("production_trusted") is not False or base64.b64decode(signature.get("public_key_base64",""))!=public or signature.get("signed_file_sha256")!=sha(package/"opening.json"),"controlled trajectory signer differs")
    try:Ed25519PublicKey.from_public_bytes(public).verify(base64.b64decode(signature["signature_base64"],validate=True),(package/"opening.json").read_bytes())
    except Exception as exc:raise ContractValidationError("controlled trajectory signature is invalid") from exc
    return {"package":envelope,"opening":opening,"signature":signature}
__all__=["build_controlled_trajectory_opening","inspect_controlled_trajectory_opening","scientific_opening","validate_request","validate_targets"]
