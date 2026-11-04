"""Immutable prediction commitment for an evaluator-owned blind challenge."""
from __future__ import annotations
import base64,hashlib,json,math,shutil,tempfile
from datetime import datetime,timezone
from pathlib import Path
from typing import Any,Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from .body_conditioned_evaluator_blind_challenge import inspect_evaluator_blind_challenge
from .contracts import ContractValidationError

SEED=hashlib.sha256(b"worldmodel-round637-development-company-prediction-key-v1").digest()
SOURCE_FIELDS={"schema","company_id","run_id","challenge_receipt","candidate_submission_id","checkpoint_id","committed_at","predictions","claims","authority"}
ROW_FIELDS={"case_id","prediction_kind","output"}
CLAIMS={"checkpoint_trained":False,"targets_accessed":False,"external_evaluation_completed":False,"hardware_measured":False,"qualified_for_deployment":False}
AUTHORITY={"replace_after_commit":False,"open_targets_requested":False,"hardware_dispatch_requested":False,"physical_execution_authorized":False}

def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("blind prediction JSON is unreadable") from exc
 reject(not isinstance(value,dict),"blind prediction JSON root differs");return value
def parse_time(value:Any)->datetime:
 reject(not isinstance(value,str) or not value.endswith("Z"),"prediction commitment time differs")
 try:return datetime.fromisoformat(value[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise ContractValidationError("prediction commitment time differs") from exc
def finite_vector(value:Any,size:int)->bool:return isinstance(value,list) and len(value)==size and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(float(x)) for x in value)
def validate_output(case:Mapping[str,Any],output:Any)->None:
 reject(not isinstance(output,Mapping),"prediction output differs")
 if case["embodiment_id"]=="reference-arm-v1":
  reject(set(output)!={"joint_position_rad","joint_velocity_rad_s","contact_probability"} or not finite_vector(output.get("joint_position_rad"),2) or not finite_vector(output.get("joint_velocity_rad_s"),2),"arm prediction output differs");probability=output.get("contact_probability")
 else:
  reject(set(output)!={"base_position_m","base_velocity_m_s","yaw_rad","collision_probability"} or not finite_vector(output.get("base_position_m"),2) or not finite_vector(output.get("base_velocity_m_s"),2) or not isinstance(output.get("yaw_rad"),(int,float)) or isinstance(output.get("yaw_rad"),bool) or not math.isfinite(float(output["yaw_rad"])),"mobile prediction output differs");probability=output.get("collision_probability")
 reject(not isinstance(probability,(int,float)) or isinstance(probability,bool) or not math.isfinite(float(probability)) or not 0<=float(probability)<=1,"prediction probability differs")
def validate_prediction_source(raw:Mapping[str,Any],challenge_package:Path,predecessor_package:Path)->dict[str,Any]:
 reject(not isinstance(raw,Mapping) or set(raw)!=SOURCE_FIELDS or raw.get("schema")!="worldmodel.blind-prediction-source.v1","blind prediction source differs");challenge=inspect_evaluator_blind_challenge(challenge_package)["challenge"];predecessor=load(predecessor_package/"submission.json");reject(raw.get("challenge_receipt")!=challenge["challenge_receipt"] or raw.get("candidate_submission_id")!=challenge["candidate_submission_id"] or raw.get("candidate_submission_id")!=predecessor.get("submission_id") or raw.get("checkpoint_id")!=predecessor.get("checkpoint_id"),"blind prediction lineage differs");reject(raw.get("company_id")!=predecessor.get("company_id") or raw.get("run_id")!=predecessor.get("run_id"),"blind prediction submitter differs");committed=parse_time(raw.get("committed_at"));reject(committed<parse_time(challenge["issued_at"]) or committed>parse_time(challenge["prediction_deadline"]),"prediction commitment outside challenge window");reject(raw.get("claims")!=CLAIMS or raw.get("authority")!=AUTHORITY,"blind prediction claims or authority differ");rows=raw.get("predictions");reject(not isinstance(rows,list) or len(rows)!=challenge["case_count"],"prediction coverage differs");expected={row["case_id"]:row for row in challenge["cases"]};ids=[]
 for row in rows:
  reject(not isinstance(row,Mapping) or set(row)!=ROW_FIELDS or row.get("prediction_kind")!="state_event" or row.get("case_id") not in expected,"prediction row differs");ids.append(row["case_id"]);validate_output(expected[row["case_id"]],row["output"])
 reject(ids!=sorted(expected) or len(ids)!=len(set(ids)),"prediction ordering or uniqueness differs");return dict(raw)
def build_blind_prediction_commitment(source_path:Path,challenge_package:Path,predecessor_package:Path,output:Path)->dict[str,Any]:
 source=validate_prediction_source(load(source_path),challenge_package,predecessor_package);key=Ed25519PrivateKey.from_private_bytes(SEED);public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);rows=[]
 for row in source["predictions"]:rows.append({**row,"prediction_sha256":hashlib.sha256(canonical(row["output"])).hexdigest()})
 commitment={"schema":"worldmodel.blind-prediction-commitment.v1",**{k:source[k] for k in ("company_id","run_id","challenge_receipt","candidate_submission_id","checkpoint_id","committed_at")},"predictions":rows,"prediction_count":len(rows),"claims":source["claims"],"authority":source["authority"],"replacement_for":None,"target_opening_receipt":None,"targets_accessed":False,"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};commitment["prediction_commitment_id"]=hashlib.sha256(canonical(commitment)).hexdigest()
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"prediction_commitment.json").write_bytes(canonical(commitment));signature={"schema":"worldmodel.ed25519-blind-prediction-signature.v1","algorithm":"Ed25519","key_id":"round637-development-company-prediction-key","key_class":"development-fixture","production_trusted":False,"public_key_base64":base64.b64encode(public).decode(),"signed_file":"prediction_commitment.json","signed_file_sha256":sha(temp/"prediction_commitment.json"),"signature_base64":base64.b64encode(key.sign((temp/"prediction_commitment.json").read_bytes())).decode()};(temp/"signature.json").write_bytes(canonical(signature));manifest={"schema":"worldmodel.blind-prediction-commitment-manifest.v1","prediction_commitment_id":commitment["prediction_commitment_id"],"files":{name:sha(temp/name) for name in ("prediction_commitment.json","signature.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_blind_prediction_commitment(output,challenge_package,predecessor_package)
def inspect_blind_prediction_commitment(package:Path,challenge_package:Path,predecessor_package:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");commitment=load(package/"prediction_commitment.json");signature=load(package/"signature.json");names={"prediction_commitment.json","signature.json"};reject(manifest.get("schema")!="worldmodel.blind-prediction-commitment-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"prediction commitment package receipt differs");scientific={k:v for k,v in commitment.items() if k!="prediction_commitment_id"};reject(commitment.get("prediction_commitment_id")!=hashlib.sha256(canonical(scientific)).hexdigest() or manifest.get("prediction_commitment_id")!=commitment.get("prediction_commitment_id"),"prediction commitment identity differs");source={k:commitment[k] for k in ("company_id","run_id","challenge_receipt","candidate_submission_id","checkpoint_id","committed_at","predictions","claims","authority")};source["schema"]="worldmodel.blind-prediction-source.v1";source["predictions"]=[{k:row[k] for k in ROW_FIELDS} for row in commitment["predictions"]];validate_prediction_source(source,challenge_package,predecessor_package);reject(any(row.get("prediction_sha256")!=hashlib.sha256(canonical(row["output"])).hexdigest() for row in commitment["predictions"]),"prediction content receipt differs");reject(commitment.get("replacement_for") is not None or commitment.get("target_opening_receipt") is not None or commitment.get("targets_accessed") is not False,"prediction immutability or blindness differs");reject(any(commitment.get(name) is not False for name in ("actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")),"prediction commitment authority differs");expected_public=Ed25519PrivateKey.from_private_bytes(SEED).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);reject(signature.get("key_id")!="round637-development-company-prediction-key" or signature.get("key_class")!="development-fixture" or signature.get("production_trusted") is not False or signature.get("signed_file_sha256")!=sha(package/"prediction_commitment.json") or base64.b64decode(signature.get("public_key_base64",""))!=expected_public,"prediction signer differs")
 try:Ed25519PublicKey.from_public_bytes(expected_public).verify(base64.b64decode(signature["signature_base64"],validate=True),(package/"prediction_commitment.json").read_bytes())
 except Exception as exc:raise ContractValidationError("prediction commitment signature is invalid") from exc
 return {"manifest":manifest,"commitment":commitment,"signature":signature}

__all__=["build_blind_prediction_commitment","inspect_blind_prediction_commitment","validate_prediction_source"]
