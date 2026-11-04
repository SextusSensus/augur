from __future__ import annotations
import base64,hashlib,json,math
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
GATE7_EVIDENCE="679281c8d67bac53a5fedf7185d990a324da9f8002fbe70d58533fe364ae6cff"
GATE7_RECEIPT="b4278c27f957f5f97cadd7561ce59dbf44ac646cc97d41b3739ecf59d818d743"
ROLES={"independent_evaluator":("independent-lab","f1691fca59efa5790d4dae6a7d1bb316e7c0171d800da7b3c7450e1e42d8d308"),"hardware_operator":("robot-fleet-operator","e89c00399389beac5aefebd8e9564c39424df1f679714d5fcac683cf1762b94f"),"safety_approver":("independent-safety-board","89f68ebc57cd93c2282bfd7819c9b60742eb13be000eefa96df17ed431f46d83")}
AUTHORITY={"evidence_intake_permitted":True,"production_trust_activated":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"safety_approval_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class TrustedEvidenceIntakeError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise TrustedEvidenceIntakeError(label+" fields differ")
 return v
def upstream(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text());stored=v.get("evidence_identity");u=dict(v);u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round644.trusted-external-training-run-intake-evidence.v1" or v.get("gate")!=7 or v.get("status")!="pass" or stored!=GATE7_EVIDENCE or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("trusted_external_training_run_accepted") is not False:raise TrustedEvidenceIntakeError("Gate 7 evidence differs")
 return v
def payload(path:Path,descriptor:dict[str,Any],track:str)->dict[str,Any]:
 exact(descriptor,{"sha256","size_bytes","media_type"},track+" descriptor");raw=path.read_bytes()
 if descriptor["media_type"]!="application/json" or not isinstance(descriptor["size_bytes"],int) or descriptor["size_bytes"]<=0 or len(raw)!=descriptor["size_bytes"] or hashlib.sha256(raw).hexdigest()!=descriptor["sha256"]:raise TrustedEvidenceIntakeError(track+" payload differs")
 return json.loads(raw)
def compile_trusted_evidence_intake(gate7_path:Path,bundle_path:Path,proofs_path:Path,evaluation_path:Path,simulation_path:Path,hardware_path:Path)->dict[str,Any]:
 upstream(gate7_path);bundle=json.loads(bundle_path.read_text());proofs=json.loads(proofs_path.read_text());exact(bundle,{"schema","gate7_evidence_identity","trusted_training_run_intake_receipt_id","bundle_id","run_id","tracks","signers","requested_external_root_quorum","external_root_attestations","evidence_origin","authority"},"evidence bundle")
 if bundle["schema"]!="worldmodel.trusted-eval-sim-hardware-evidence-bundle.v1" or bundle["gate7_evidence_identity"]!=GATE7_EVIDENCE or bundle["trusted_training_run_intake_receipt_id"]!=GATE7_RECEIPT or not isinstance(bundle["bundle_id"],str) or not bundle["bundle_id"] or not isinstance(bundle["run_id"],str) or not bundle["run_id"] or bundle["requested_external_root_quorum"]!=2 or bundle["external_root_attestations"]!=[] or bundle["evidence_origin"]!="repository_fixture" or bundle["authority"]!=AUTHORITY:raise TrustedEvidenceIntakeError("evidence bundle boundary differs")
 exact(bundle["tracks"],{"evaluation","simulation","hardware"},"evidence tracks");docs={"evaluation":payload(evaluation_path,bundle["tracks"]["evaluation"],"evaluation"),"simulation":payload(simulation_path,bundle["tracks"]["simulation"],"simulation"),"hardware":payload(hardware_path,bundle["tracks"]["hardware"],"hardware")}
 exact(docs["evaluation"],{"schema","run_id","blind_cases","horizons","state_rmse","event_f1","uncertainty_coverage","thresholds_passed"},"evaluation")
 if docs["evaluation"]!={"schema":"worldmodel.fixture-independent-evaluation.v1","run_id":bundle["run_id"],"blind_cases":32,"horizons":[1,4,8],"state_rmse":0.08,"event_f1":0.91,"uncertainty_coverage":0.94,"thresholds_passed":True}:raise TrustedEvidenceIntakeError("evaluation values differ")
 exact(docs["simulation"],{"schema","run_id","trials","successes","collisions","physics_consistency","thresholds_passed"},"simulation")
 if docs["simulation"]!={"schema":"worldmodel.fixture-simulation-results.v1","run_id":bundle["run_id"],"trials":24,"successes":21,"collisions":0,"physics_consistency":0.95,"thresholds_passed":True}:raise TrustedEvidenceIntakeError("simulation values differ")
 exact(docs["hardware"],{"schema","run_id","trials","successes","safety_incidents","emergency_stop_tested","operator_verdict","safety_verdict"},"hardware")
 if docs["hardware"]!={"schema":"worldmodel.fixture-hardware-results.v1","run_id":bundle["run_id"],"trials":12,"successes":10,"safety_incidents":0,"emergency_stop_tested":True,"operator_verdict":"fixture_pass","safety_verdict":"fixture_pass"}:raise TrustedEvidenceIntakeError("hardware values differ")
 if not isinstance(bundle["signers"],list) or len(bundle["signers"])!=3:raise TrustedEvidenceIntakeError("signers differ")
 keys={}
 for signer in bundle["signers"]:
  exact(signer,{"role","owner","key_id","public_key_base64","fingerprint_sha256"},"signer");role=signer["role"]
  if role not in ROLES or role in keys or (signer["owner"],signer["fingerprint_sha256"])!=ROLES[role]:raise TrustedEvidenceIntakeError("signer identity differs")
  try:key=base64.b64decode(signer["public_key_base64"],validate=True)
  except Exception as exc:raise TrustedEvidenceIntakeError("signer key differs") from exc
  if len(key)!=32 or hashlib.sha256(key).hexdigest()!=signer["fingerprint_sha256"]:raise TrustedEvidenceIntakeError("signer fingerprint differs")
  keys[role]=(signer,key)
 exact(proofs,{"schema","proofs"},"evidence proofs")
 expected={("evaluation","independent_evaluator"),("simulation","hardware_operator"),("hardware","hardware_operator"),("hardware","safety_approver")};seen=set()
 if proofs["schema"]!="worldmodel.trusted-evidence-track-proofs.v1" or not isinstance(proofs["proofs"],list) or len(proofs["proofs"])!=4:raise TrustedEvidenceIntakeError("evidence proofs differ")
 paths={"evaluation":evaluation_path,"simulation":simulation_path,"hardware":hardware_path}
 for proof in proofs["proofs"]:
  exact(proof,{"schema","algorithm","track","role","key_id","key_owner","signed_payload_sha256","signature_base64","external_root_attestations_verified","production_trusted"},"track proof");pair=(proof["track"],proof["role"])
  if pair not in expected or pair in seen:raise TrustedEvidenceIntakeError("track proof assignment differs")
  seen.add(pair);signer,key=keys[proof["role"]];raw=paths[proof["track"]].read_bytes()
  if proof["schema"]!="worldmodel.trusted-evidence-track-proof.v1" or proof["algorithm"]!="Ed25519" or proof["key_id"]!=signer["key_id"] or proof["key_owner"]!=signer["owner"] or proof["signed_payload_sha256"]!=hashlib.sha256(raw).hexdigest() or proof["external_root_attestations_verified"]!=0 or proof["production_trusted"] is not False:raise TrustedEvidenceIntakeError("track proof boundary differs")
  try:Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(proof["signature_base64"],validate=True),raw)
  except Exception as exc:raise TrustedEvidenceIntakeError("track signature invalid") from exc
 out={"schema":"worldmodel.trusted-eval-sim-hardware-evidence-intake-receipt.v1","status":"fixture_tracks_integrity_verified_not_trusted","gate7_evidence_identity":GATE7_EVIDENCE,"trusted_training_run_intake_receipt_id":GATE7_RECEIPT,"bundle_id":bundle["bundle_id"],"run_id":bundle["run_id"],"payloads_verified":3,"signatures_verified":4,"role_separation_verified":True,"fixture_reported_evaluation_cases":32,"fixture_reported_simulation_trials":24,"fixture_reported_hardware_trials":12,"fixture_reported_safety_incidents":0,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"trusted_evaluation_accepted":False,"trusted_simulation_accepted":False,"trusted_hardware_evidence_accepted":False,"authentic_evaluation_cases_accepted":0,"authentic_simulation_trials_accepted":0,"authentic_hardware_trials_accepted":0,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["trusted_evidence_intake_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
