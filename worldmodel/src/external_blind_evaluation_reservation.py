from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE3_EVIDENCE="6dabe80bb215a09c711973e5797d69527032a924bed8d37e8271a7c562a3c5f7"
class BlindReservationError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise BlindReservationError(label+" fields differ")
 return v
def time(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise BlindReservationError("reservation time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise BlindReservationError("reservation time differs") from exc
def inspect_compute(p:Path)->dict[str,Any]:
 r=json.loads(p.read_text(encoding="utf-8"));identity=r.get("compute_envelope_id");u=dict(r);u.pop("compute_envelope_id",None)
 if r.get("schema")!="worldmodel.external-compute-execution-envelope.v1" or r.get("status")!="resource_envelope_ready_unverified" or r.get("resource_envelope_ready") is not True or identity!=hashlib.sha256(canonical(u)).hexdigest():raise BlindReservationError("compute envelope receipt differs")
 if r.get("authentic_external_compute_verified") is not False or r.get("device_allocation_performed") is not False:raise BlindReservationError("compute envelope claim differs")
 return r
def compile_blind_reservation(compute_path:Path,reservation_path:Path,signature_path:Path)->dict[str,Any]:
 compute=inspect_compute(compute_path);r=json.loads(reservation_path.read_text(encoding="utf-8"));s=json.loads(signature_path.read_text(encoding="utf-8"))
 exact(r,{"schema","gate3_evidence_identity","compute_envelope_id","evaluator_owner","blind_test_custodian","reservation_id","issued_at_utc","prediction_deadline_utc","cases","targets_included","target_paths_disclosed","maximum_target_openings","authority"},"reservation")
 if r["schema"]!="worldmodel.external-blind-evaluation-reservation.v1" or r["gate3_evidence_identity"]!=GATE3_EVIDENCE or r["compute_envelope_id"]!=compute["compute_envelope_id"]:raise BlindReservationError("reservation lineage differs")
 if r["evaluator_owner"]!=compute["independent_evaluation_owner"] or r["blind_test_custodian"]!=r["evaluator_owner"] or r["evaluator_owner"]==compute["campaign_owner"]:raise BlindReservationError("reservation custody differs")
 if not isinstance(r["reservation_id"],str) or not r["reservation_id"] or time(r["prediction_deadline_utc"])<=time(r["issued_at_utc"]):raise BlindReservationError("reservation identity or deadline differs")
 if r["targets_included"] is not False or r["target_paths_disclosed"] is not False or r["maximum_target_openings"]!=1:raise BlindReservationError("target custody controls differ")
 authority=exact(r["authority"],{"training_permitted","network_access_permitted","hardware_dispatch_permitted","deployment_approved","physical_execution_authorized"},"reservation authority")
 if any(authority.values()):raise BlindReservationError("reservation authority differs")
 cases=r["cases"]
 if not isinstance(cases,list) or len(cases)<4:raise BlindReservationError("reservation cases differ")
 ids=[];emb=set();reg=set()
 for row in cases:
  exact(row,{"case_id","embodiment_id","regime","input_sha256","target_commitment_sha256"},"reservation case")
  if any(not isinstance(row[k],str) or not row[k] for k in row) or any(len(row[k])!=64 for k in ("input_sha256","target_commitment_sha256")) or row["input_sha256"]==row["target_commitment_sha256"]:raise BlindReservationError("reservation case content differs")
  ids.append(row["case_id"]);emb.add(row["embodiment_id"]);reg.add(row["regime"])
 if ids!=sorted(ids) or len(ids)!=len(set(ids)) or emb!={"reference-arm-v1","reference-mobile-v1"} or reg!={"free_motion","contact","obstacle"}:raise BlindReservationError("reservation coverage differs")
 forbidden=("target","target_path","target_file","target_value","targets")
 if any(k in canonical(r).decode().lower() for k in ('"target_path"','"target_file"','"target_value"','"targets"')):raise BlindReservationError("target material disclosed")
 exact(s,{"schema","algorithm","key_id","key_owner","public_key_base64","signature_base64","signed_reservation_sha256","production_trusted"},"reservation signature")
 if s["schema"]!="worldmodel.external-blind-reservation-signature.v1" or s["algorithm"]!="Ed25519" or s["key_owner"]!=r["evaluator_owner"] or not s["key_id"] or s["signed_reservation_sha256"]!=sha(reservation_path) or s["production_trusted"] is not False:raise BlindReservationError("reservation signer differs")
 try:Ed25519PublicKey.from_public_bytes(base64.b64decode(s["public_key_base64"],validate=True)).verify(base64.b64decode(s["signature_base64"],validate=True),reservation_path.read_bytes())
 except Exception as exc:raise BlindReservationError("reservation signature invalid") from exc
 record={"schema":"worldmodel.external-blind-evaluation-reservation-receipt.v1","status":"blind_reservation_verified_untrusted_external_signer","gate3_evidence_identity":GATE3_EVIDENCE,"compute_envelope_id":compute["compute_envelope_id"],"reservation_id":r["reservation_id"],"evaluator_owner":r["evaluator_owner"],"blind_test_custodian":r["blind_test_custodian"],"case_count":len(cases),"case_ids":ids,"embodiment_ids":sorted(emb),"regimes":sorted(reg),"target_commitments":[row["target_commitment_sha256"] for row in cases],"targets_included":False,"target_paths_disclosed":False,"target_openings":0,"maximum_target_openings":1,"signature_verified":True,"production_signer_trusted":False,"optimizer_steps":0,"device_allocation_performed":False,"authentic_external_evaluation_performed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};record["blind_reservation_receipt_id"]=hashlib.sha256(canonical(record)).hexdigest();return record
