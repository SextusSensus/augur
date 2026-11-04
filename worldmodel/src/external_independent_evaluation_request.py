from __future__ import annotations
import base64,hashlib,json,math
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE6_EVIDENCE="c19cea7d4f54c02c400846351dd2d5992ca06c0610c9042622da73043c94afc2"
COMPONENTS=["position","orientation","linear_velocity","angular_velocity","contact_state","constraint_state"]
METRICS=["counterfactual_effect","event_brier","long_horizon_drift","shift_robustness","state_rmse","uncertainty_calibration"]
class EvaluationRequestError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise EvaluationRequestError(label+" fields differ")
 return v
def when(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise EvaluationRequestError("evaluation request time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise EvaluationRequestError("evaluation request time differs") from exc
def self_receipt(p:Path,schema:str,id_field:str,status:str)->dict[str,Any]:
 r=json.loads(p.read_text(encoding="utf-8"));identity=r.get(id_field);u=dict(r);u.pop(id_field,None)
 if r.get("schema")!=schema or r.get("status")!=status or identity!=hashlib.sha256(canonical(u)).hexdigest():raise EvaluationRequestError("upstream receipt differs")
 return r
def compile_evaluation_request(run_path:Path,blind_path:Path,request_path:Path,signature_path:Path)->dict[str,Any]:
 run=self_receipt(run_path,"worldmodel.external-run-checkpoint-intake.v1","external_run_intake_id","external_run_structurally_valid_unverified");blind=self_receipt(blind_path,"worldmodel.external-blind-evaluation-reservation-receipt.v1","blind_reservation_receipt_id","blind_reservation_verified_untrusted_external_signer");r=json.loads(request_path.read_text(encoding="utf-8"));s=json.loads(signature_path.read_text(encoding="utf-8"))
 exact(r,{"schema","gate6_evidence_identity","external_run_intake_id","blind_reservation_receipt_id","request_id","evaluator_owner","requested_at_utc","prediction_deadline_utc","checkpoint_sha256","case_ids","prediction_requirements","metric_families","thresholds","commitment_policy","authority"},"evaluation request")
 if r["schema"]!="worldmodel.external-independent-evaluation-request.v1" or r["gate6_evidence_identity"]!=GATE6_EVIDENCE or r["external_run_intake_id"]!=run["external_run_intake_id"] or r["blind_reservation_receipt_id"]!=blind["blind_reservation_receipt_id"]:raise EvaluationRequestError("evaluation request lineage differs")
 if r["evaluator_owner"]!=blind["evaluator_owner"] or r["evaluator_owner"]==run["campaign_owner"] or r["checkpoint_sha256"]!=run["checkpoint_sha256"]:raise EvaluationRequestError("evaluation request ownership or checkpoint differs")
 if not isinstance(r["request_id"],str) or not r["request_id"] or when(r["prediction_deadline_utc"])<=when(r["requested_at_utc"]):raise EvaluationRequestError("evaluation request identity or deadline differs")
 if r["case_ids"]!=blind["case_ids"] or r["case_ids"]!=sorted(r["case_ids"]) or len(r["case_ids"])!=len(set(r["case_ids"])):raise EvaluationRequestError("evaluation request cases differ")
 pred=exact(r["prediction_requirements"],{"state_components","horizons","event_outputs","uncertainty_outputs"},"prediction requirements")
 if pred!={"state_components":COMPONENTS,"horizons":[1,4,8],"event_outputs":["contact_probability","constraint_probability"],"uncertainty_outputs":["epistemic_radius","aleatoric_scale"]}:raise EvaluationRequestError("prediction requirements differ")
 if r["metric_families"]!=METRICS:raise EvaluationRequestError("evaluation metric families differ")
 thresholds=exact(r["thresholds"],{"maximum_state_rmse","maximum_event_brier","maximum_long_horizon_drift_ratio","minimum_calibrated_coverage","minimum_counterfactual_direction_agreement"},"evaluation thresholds")
 if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in thresholds.values()) or thresholds["minimum_calibrated_coverage"]>1 or thresholds["minimum_counterfactual_direction_agreement"]>1:raise EvaluationRequestError("evaluation thresholds differ")
 policy=exact(r["commitment_policy"],{"prediction_commitment_required","targets_open_after_commitment_only","maximum_target_openings","post_opening_model_updates_permitted"},"commitment policy")
 if policy!={"prediction_commitment_required":True,"targets_open_after_commitment_only":True,"maximum_target_openings":1,"post_opening_model_updates_permitted":False}:raise EvaluationRequestError("evaluation commitment policy differs")
 if exact(r["authority"],{"training_permitted","hardware_dispatch_permitted","deployment_approved","physical_execution_authorized"},"evaluation authority")!={"training_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}:raise EvaluationRequestError("evaluation authority differs")
 exact(s,{"schema","algorithm","key_id","key_owner","public_key_base64","signature_base64","signed_request_sha256","production_trusted"},"evaluation request signature")
 if s["schema"]!="worldmodel.external-independent-evaluation-request-signature.v1" or s["algorithm"]!="Ed25519" or s["key_owner"]!=r["evaluator_owner"] or not s["key_id"] or s["signed_request_sha256"]!=sha(request_path) or s["production_trusted"] is not False:raise EvaluationRequestError("evaluation request signer differs")
 try:Ed25519PublicKey.from_public_bytes(base64.b64decode(s["public_key_base64"],validate=True)).verify(base64.b64decode(s["signature_base64"],validate=True),request_path.read_bytes())
 except Exception as exc:raise EvaluationRequestError("evaluation request signature invalid") from exc
 out={"schema":"worldmodel.external-independent-evaluation-request-receipt.v1","status":"independent_evaluation_requested_untrusted_evaluator_key","gate6_evidence_identity":GATE6_EVIDENCE,"external_run_intake_id":run["external_run_intake_id"],"blind_reservation_receipt_id":blind["blind_reservation_receipt_id"],"request_id":r["request_id"],"evaluator_owner":r["evaluator_owner"],"checkpoint_sha256":r["checkpoint_sha256"],"case_ids":r["case_ids"],"prediction_requirements":pred,"metric_families":r["metric_families"],"thresholds":thresholds,"commitment_policy":policy,"signature_verified":True,"production_signer_trusted":False,"predictions_submitted":False,"prediction_commitment_created":False,"target_openings":0,"metrics_computed":False,"actual_external_evaluation_performed":False,"model_updates_performed":0,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["evaluation_request_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
