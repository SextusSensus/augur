"""Evaluator-owned, target-hidden challenge issuance for external evidence."""
from __future__ import annotations
import base64,hashlib,json,shutil,tempfile
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
from typing import Any,Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from .contracts import ContractValidationError

SEED=hashlib.sha256(b"worldmodel-round637-development-independent-evaluator-key-v1").digest()
CASE_FIELDS={"case_id","embodiment_id","stratum","input_path","input_sha256","target_path","target_sha256"}
POLICY_FIELDS={"schema","evaluator_id","evaluator_class","challenge_id","candidate_submission_id","issued_at","prediction_deadline","cases","authority"}
AUTHORITY={"targets_may_be_disclosed":False,"training_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}

def canonical(value:Any)->bytes:
 return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("blind challenge JSON is unreadable") from exc
 reject(not isinstance(value,dict),"blind challenge JSON root differs");return value
def parse_time(value:Any)->datetime:
 reject(not isinstance(value,str) or not value.endswith("Z"),"challenge time differs")
 try:return datetime.fromisoformat(value[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise ContractValidationError("challenge time differs") from exc
def safe_file(workspace:Path,relative_value:Any,expected_sha:Any,label:str)->Path:
 reject(not isinstance(relative_value,str) or not isinstance(expected_sha,str) or len(expected_sha)!=64,label+" receipt differs");relative=PurePosixPath(relative_value);reject(relative.is_absolute() or ".." in relative.parts,label+" path escapes workspace");path=workspace/Path(relative_value);reject(not path.is_file() or sha(path)!=expected_sha,label+" content differs");return path
def validate_policy(raw:Mapping[str,Any],workspace:Path,predecessor_package:Path)->dict[str,Any]:
 reject(not isinstance(raw,Mapping) or set(raw)!=POLICY_FIELDS or raw.get("schema")!="worldmodel.evaluator-blind-challenge-policy.v1","blind challenge policy differs");reject(raw.get("evaluator_class")!="development-fixture" or not isinstance(raw.get("evaluator_id"),str) or not raw["evaluator_id"] or not isinstance(raw.get("challenge_id"),str) or not raw["challenge_id"],"evaluator identity differs");reject(raw.get("authority")!=AUTHORITY,"blind challenge authority differs");issued=parse_time(raw["issued_at"]);deadline=parse_time(raw["prediction_deadline"]);reject(deadline<=issued,"prediction deadline differs")
 predecessor=load(predecessor_package/"submission.json");reject(raw.get("candidate_submission_id")!=predecessor.get("submission_id"),"candidate submission lineage differs");rows=raw.get("cases");reject(not isinstance(rows,list) or len(rows)<4,"blind challenge population differs");case_ids=[];pairs=set();strata=set();embodiments=set()
 for row in rows:
  reject(not isinstance(row,Mapping) or set(row)!=CASE_FIELDS,"blind challenge case differs");reject(any(not isinstance(row[name],str) or not row[name] for name in ("case_id","embodiment_id","stratum")),"blind challenge case identity differs");input_path=safe_file(workspace,row["input_path"],row["input_sha256"],"challenge input");target_path=safe_file(workspace,row["target_path"],row["target_sha256"],"challenge target");reject(input_path==target_path or row["input_sha256"]==row["target_sha256"],"input and target separation differs");case_ids.append(row["case_id"]);pairs.add((row["embodiment_id"],row["stratum"]));strata.add(row["stratum"]);embodiments.add(row["embodiment_id"])
 reject(case_ids!=sorted(case_ids) or len(case_ids)!=len(set(case_ids)),"challenge case ordering or uniqueness differs");reject(strata!={"free_motion","contact","obstacle"} or embodiments!={"reference-arm-v1","reference-mobile-v1"},"challenge stratum coverage differs");reject(("reference-arm-v1","free_motion") not in pairs or ("reference-mobile-v1","free_motion") not in pairs,"challenge embodiment coverage differs");return dict(raw)
def build_evaluator_blind_challenge(policy_path:Path,workspace:Path,predecessor_package:Path,output:Path)->dict[str,Any]:
 policy=validate_policy(load(policy_path),workspace,predecessor_package);key=Ed25519PrivateKey.from_private_bytes(SEED);public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);cases=[]
 for row in policy["cases"]:
  cases.append({"case_id":row["case_id"],"embodiment_id":row["embodiment_id"],"stratum":row["stratum"],"input_file":"inputs/"+row["case_id"]+".json","input_sha256":row["input_sha256"],"target_commitment_sha256":row["target_sha256"]})
 challenge={"schema":"worldmodel.evaluator-blind-challenge.v1","evaluator_id":policy["evaluator_id"],"evaluator_class":policy["evaluator_class"],"challenge_id":policy["challenge_id"],"candidate_submission_id":policy["candidate_submission_id"],"issued_at":policy["issued_at"],"prediction_deadline":policy["prediction_deadline"],"cases":cases,"case_count":len(cases),"strata":sorted({row["stratum"] for row in cases}),"embodiment_ids":sorted({row["embodiment_id"] for row in cases}),"targets_included":False,"target_paths_disclosed":False,"fixture_evidence_only":True,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};challenge["challenge_receipt"]=hashlib.sha256(canonical(challenge)).hexdigest()
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"inputs").mkdir();(temp/"challenge.json").write_bytes(canonical(challenge))
  for source,row in zip(policy["cases"],cases):shutil.copyfile(workspace/source["input_path"],temp/row["input_file"])
  signature={"schema":"worldmodel.ed25519-evaluator-challenge-signature.v1","algorithm":"Ed25519","key_id":"round637-development-independent-evaluator-key","key_class":"development-fixture","production_trusted":False,"public_key_base64":base64.b64encode(public).decode(),"signed_file":"challenge.json","signed_file_sha256":sha(temp/"challenge.json"),"signature_base64":base64.b64encode(key.sign((temp/"challenge.json").read_bytes())).decode()};(temp/"signature.json").write_bytes(canonical(signature));files={path.relative_to(temp).as_posix():sha(path) for path in sorted(temp.rglob("*")) if path.is_file()};manifest={"schema":"worldmodel.evaluator-blind-challenge-manifest.v1","challenge_receipt":challenge["challenge_receipt"],"files":files};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_evaluator_blind_challenge(output)
def inspect_evaluator_blind_challenge(package:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");challenge=load(package/"challenge.json");signature=load(package/"signature.json");expected_files={"challenge.json","signature.json",*{row["input_file"] for row in challenge.get("cases",[])}};reject(manifest.get("schema")!="worldmodel.evaluator-blind-challenge-manifest.v1" or set(manifest.get("files",{}))!=expected_files or any(not (package/name).is_file() or sha(package/name)!=digest for name,digest in manifest.get("files",{}).items()),"blind challenge package receipt differs");scientific={k:v for k,v in challenge.items() if k!="challenge_receipt"};reject(challenge.get("challenge_receipt")!=hashlib.sha256(canonical(scientific)).hexdigest() or manifest.get("challenge_receipt")!=challenge.get("challenge_receipt"),"blind challenge identity differs");reject(challenge.get("targets_included") is not False or challenge.get("target_paths_disclosed") is not False or any("target_path" in row for row in challenge.get("cases",[])),"target disclosure differs");reject(signature.get("key_id")!="round637-development-independent-evaluator-key" or signature.get("key_class")!="development-fixture" or signature.get("production_trusted") is not False or signature.get("signed_file_sha256")!=sha(package/"challenge.json"),"evaluator trust differs")
 expected_public=Ed25519PrivateKey.from_private_bytes(SEED).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);reject(base64.b64decode(signature.get("public_key_base64",""))!=expected_public,"evaluator public key differs")
 try:Ed25519PublicKey.from_public_bytes(expected_public).verify(base64.b64decode(signature["signature_base64"],validate=True),(package/"challenge.json").read_bytes())
 except Exception as exc:raise ContractValidationError("evaluator challenge signature is invalid") from exc
 for row in challenge["cases"]:reject(sha(package/row["input_file"])!=row["input_sha256"],"issued challenge input differs")
 reject(any(challenge.get(name) is not False for name in ("actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")),"blind challenge authority differs");return {"manifest":manifest,"challenge":challenge,"signature":signature}

__all__=["build_evaluator_blind_challenge","inspect_evaluator_blind_challenge","validate_policy"]
