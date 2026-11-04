from __future__ import annotations
import base64,hashlib,json,math
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE6_EVIDENCE="77fcd38266e1ecb036973b5e1ee2f155e3772ae4e0fda30d4a27e9d05be06268"
CAMPAIGN_RECEIPT="3e53cef9edbc60fbb2281508b43403c9523140bd4d6e6e860437f743bb37ce6f"
CAMPAIGN_FINGERPRINT="67fd04ec981c55d5f830189ac68b61f5050691d8ef12ecce851afa6e188b6ee1"
AUTHORITY={"training_evidence_intake_permitted":True,"production_trust_activated":False,"training_execution_permitted":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class TrustedTrainingRunIntakeError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise TrustedTrainingRunIntakeError(label+" fields differ")
 return v
def digest(v:Any,label:str)->str:
 if not isinstance(v,str) or len(v)!=64:raise TrustedTrainingRunIntakeError(label+" differs")
 try:int(v,16)
 except ValueError as exc:raise TrustedTrainingRunIntakeError(label+" differs") from exc
 return v
def file_identity(path:Path,expected_hash:str,expected_size:int,label:str)->bytes:
 raw=path.read_bytes()
 if not isinstance(expected_size,int) or expected_size<=0 or len(raw)!=expected_size or hashlib.sha256(raw).hexdigest()!=expected_hash:raise TrustedTrainingRunIntakeError(label+" payload differs")
 return raw
def upstream(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round644.anti-fixture-provenance-witness-chain-evidence.v1" or value.get("gate")!=6 or value.get("status")!="pass" or stored!=GATE6_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("production_trust_activated") is not False or value.get("fixture_promotion_permitted") is not False:raise TrustedTrainingRunIntakeError("Gate 6 evidence differs")
 return value
def compile_trusted_training_run_intake(gate6_path:Path,manifest_path:Path,signature_path:Path,checkpoint_path:Path,optimizer_path:Path,metrics_path:Path)->dict[str,Any]:
 gate6=upstream(gate6_path);manifest=json.loads(manifest_path.read_text(encoding="utf-8"));signature=json.loads(signature_path.read_text(encoding="utf-8"));exact(manifest,{"schema","gate6_evidence_identity","provenance_witness_chain_receipt_id","remote_environment_attestation_receipt_id","campaign_key_activation_request_receipt_id","run_id","dataset_sha256","training_config_sha256","workload_sha256","steps_completed","samples_consumed","checkpoint","optimizer_state","metrics","campaign_owner","signing_key_id","signing_public_key_base64","signing_fingerprint_sha256","requested_external_root_quorum","external_root_attestations","evidence_origin","authority"},"training run manifest")
 if manifest["schema"]!="worldmodel.trusted-external-training-run-manifest.v1" or manifest["gate6_evidence_identity"]!=GATE6_EVIDENCE or manifest["provenance_witness_chain_receipt_id"]!=gate6["provenance_witness_chain_receipt_id"] or manifest["remote_environment_attestation_receipt_id"]!="63f2018e7e05888cf889aba2f1d84b563fe94b18baa6ee1548915e2f310365cc" or manifest["campaign_key_activation_request_receipt_id"]!=CAMPAIGN_RECEIPT:raise TrustedTrainingRunIntakeError("training run lineage differs")
 for field in ("run_id","campaign_owner","signing_key_id"):
  if not isinstance(manifest[field],str) or not manifest[field]:raise TrustedTrainingRunIntakeError("training run identity differs")
 for field in ("dataset_sha256","training_config_sha256","workload_sha256"):digest(manifest[field],field)
 if manifest["campaign_owner"]!="external-company" or manifest["steps_completed"]!=8 or manifest["samples_consumed"]!=64 or manifest["requested_external_root_quorum"]!=2 or manifest["external_root_attestations"]!=[] or manifest["evidence_origin"]!="repository_fixture" or manifest["authority"]!=AUTHORITY:raise TrustedTrainingRunIntakeError("training run trust boundary differs")
 try:key=base64.b64decode(manifest["signing_public_key_base64"],validate=True)
 except Exception as exc:raise TrustedTrainingRunIntakeError("campaign signing key differs") from exc
 if len(key)!=32 or manifest["signing_fingerprint_sha256"]!=CAMPAIGN_FINGERPRINT or manifest["signing_fingerprint_sha256"]!=hashlib.sha256(key).hexdigest():raise TrustedTrainingRunIntakeError("campaign signing fingerprint differs")
 payloads=[]
 for descriptor,label,path in ((manifest["checkpoint"],"checkpoint",checkpoint_path),(manifest["optimizer_state"],"optimizer",optimizer_path),(manifest["metrics"],"metrics",metrics_path)):
  exact(descriptor,{"sha256","size_bytes","media_type"},label+" descriptor");digest(descriptor["sha256"],label+" digest");payloads.append(file_identity(path,descriptor["sha256"],descriptor["size_bytes"],label))
 if manifest["checkpoint"]["media_type"]!="application/octet-stream" or manifest["optimizer_state"]["media_type"]!="application/json" or manifest["metrics"]["media_type"]!="application/json":raise TrustedTrainingRunIntakeError("payload media type differs")
 optimizer=json.loads(payloads[1]);metrics=json.loads(payloads[2]);exact(optimizer,{"schema","run_id","step","samples_consumed","checkpoint_sha256"},"optimizer state");exact(metrics,{"schema","run_id","steps_completed","samples_consumed","losses"},"metrics")
 if optimizer!={"schema":"worldmodel.fixture-optimizer-state.v1","run_id":manifest["run_id"],"step":8,"samples_consumed":64,"checkpoint_sha256":manifest["checkpoint"]["sha256"]}:raise TrustedTrainingRunIntakeError("optimizer counters differ")
 losses=metrics["losses"]
 if metrics["schema"]!="worldmodel.fixture-training-metrics.v1" or metrics["run_id"]!=manifest["run_id"] or metrics["steps_completed"]!=8 or metrics["samples_consumed"]!=64 or not isinstance(losses,list) or len(losses)!=8 or not all(isinstance(x,(int,float)) and math.isfinite(x) and x>=0 for x in losses) or losses[-1]>=losses[0]:raise TrustedTrainingRunIntakeError("metric counters or values differ")
 exact(signature,{"schema","algorithm","key_id","key_owner","signed_manifest_sha256","signature_base64","external_root_attestations_verified","production_trusted"},"training run signature")
 if signature["schema"]!="worldmodel.trusted-external-training-run-signature.v1" or signature["algorithm"]!="Ed25519" or signature["key_id"]!=manifest["signing_key_id"] or signature["key_owner"]!=manifest["campaign_owner"] or signature["signed_manifest_sha256"]!=hashlib.sha256(manifest_path.read_bytes()).hexdigest() or signature["external_root_attestations_verified"]!=0 or signature["production_trusted"] is not False:raise TrustedTrainingRunIntakeError("training run signature boundary differs")
 try:Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(signature["signature_base64"],validate=True),manifest_path.read_bytes())
 except Exception as exc:raise TrustedTrainingRunIntakeError("training run signature invalid") from exc
 out={"schema":"worldmodel.trusted-external-training-run-intake-receipt.v1","status":"fixture_training_run_integrity_verified_not_trusted","gate6_evidence_identity":GATE6_EVIDENCE,"provenance_witness_chain_receipt_id":gate6["provenance_witness_chain_receipt_id"],"run_id":manifest["run_id"],"campaign_owner":manifest["campaign_owner"],"steps_completed":8,"samples_consumed":64,"payloads_verified":3,"checkpoint_sha256":manifest["checkpoint"]["sha256"],"optimizer_counters_verified":True,"metrics_counters_verified":True,"signature_verified":True,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"trusted_external_training_run_accepted":False,"authentic_training_runs_accepted":0,"training_executed_by_repository":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["trusted_training_run_intake_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
