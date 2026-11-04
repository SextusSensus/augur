from __future__ import annotations
import base64,hashlib,json,math,struct
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE5_EVIDENCE="8d73aec7f6aa37fcb12ee7b68fa4d599d80ffca075eef747e862b0348852e49f";PARAMETERS=539_698
class ExternalRunIntakeError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise ExternalRunIntakeError(label+" fields differ")
 return v
def when(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise ExternalRunIntakeError("run time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise ExternalRunIntakeError("run time differs") from exc
def local(root:Path,value:Any,label:str)->Path:
 if not isinstance(value,str) or not value:raise ExternalRunIntakeError(label+" path missing")
 root=root.resolve();p=(root/value).resolve()
 try:p.relative_to(root)
 except ValueError as exc:raise ExternalRunIntakeError(label+" path escapes workspace") from exc
 if not p.is_file():raise ExternalRunIntakeError(label+" file missing")
 return p
def inspect_authorization(p:Path)->dict[str,Any]:
 r=json.loads(p.read_text(encoding="utf-8"));identity=r.get("execution_authorization_receipt_id");u=dict(r);u.pop("execution_authorization_receipt_id",None)
 if r.get("schema")!="worldmodel.external-signed-execution-authorization-receipt.v1" or r.get("status")!="external_execution_authorized_untrusted_owner_key" or r.get("execution_handoff_ready") is not True or identity!=hashlib.sha256(canonical(u)).hexdigest():raise ExternalRunIntakeError("execution authorization receipt differs")
 if r.get("actual_external_training_executed") is not False or r.get("physical_execution_authorized") is not False:raise ExternalRunIntakeError("execution authorization state differs")
 return r
def inspect_safetensors(path:Path)->tuple[int,int]:
 data=path.read_bytes()
 if len(data)<10:raise ExternalRunIntakeError("checkpoint SafeTensors payload truncated")
 size=struct.unpack("<Q",data[:8])[0]
 if size<=0 or 8+size>len(data):raise ExternalRunIntakeError("checkpoint SafeTensors header differs")
 try:header=json.loads(data[8:8+size].decode("utf-8"))
 except Exception as exc:raise ExternalRunIntakeError("checkpoint SafeTensors header differs") from exc
 if not isinstance(header,dict):raise ExternalRunIntakeError("checkpoint SafeTensors tensors differ")
 payload=len(data)-8-size;count=0;intervals=[]
 widths={"F32":4,"F64":8,"I64":8,"I32":4,"U8":1}
 for name,row in header.items():
  if name=="__metadata__":continue
  if not isinstance(name,str) or not isinstance(row,dict) or set(row)!={"dtype","shape","data_offsets"} or row["dtype"] not in widths or not isinstance(row["shape"],list) or any(not isinstance(x,int) or x<0 for x in row["shape"]):raise ExternalRunIntakeError("checkpoint SafeTensors tensor differs")
  offsets=row["data_offsets"]
  if not isinstance(offsets,list) or len(offsets)!=2 or any(not isinstance(x,int) for x in offsets) or not 0<=offsets[0]<=offsets[1]<=payload:raise ExternalRunIntakeError("checkpoint SafeTensors offsets differ")
  elements=math.prod(row["shape"]);expected=elements*widths[row["dtype"]]
  if offsets[1]-offsets[0]!=expected:raise ExternalRunIntakeError("checkpoint SafeTensors tensor size differs")
  count+=elements;intervals.append(tuple(offsets))
 if sorted(intervals)!=[(a,b) for a,b in sorted(intervals)] or any(b>c for (_,b),(c,_) in zip(sorted(intervals),sorted(intervals)[1:])):raise ExternalRunIntakeError("checkpoint SafeTensors overlap differs")
 return count,len(header)-int("__metadata__" in header)
def compile_external_run_intake(authorization_path:Path,run_path:Path,signature_path:Path)->dict[str,Any]:
 auth=inspect_authorization(authorization_path);r=json.loads(run_path.read_text(encoding="utf-8"));s=json.loads(signature_path.read_text(encoding="utf-8"))
 exact(r,{"schema","gate5_evidence_identity","execution_authorization_receipt_id","run_id","campaign_owner","started_at_utc","completed_at_utc","status","optimizer_steps_completed","training_examples_consumed","checkpoint","optimizer_state","run_log","evidence_origin","authority"},"external run receipt")
 if r["schema"]!="worldmodel.external-training-run-receipt.v1" or r["gate5_evidence_identity"]!=GATE5_EVIDENCE or r["execution_authorization_receipt_id"]!=auth["execution_authorization_receipt_id"]:raise ExternalRunIntakeError("external run lineage differs")
 if r["campaign_owner"]!=auth["campaign_owner"] or not isinstance(r["run_id"],str) or not r["run_id"] or r["status"]!="completed" or when(r["completed_at_utc"])<=when(r["started_at_utc"]):raise ExternalRunIntakeError("external run identity or lifecycle differs")
 if not isinstance(r["optimizer_steps_completed"],int) or not 0<r["optimizer_steps_completed"]<=auth["limits"]["maximum_optimizer_steps"] or not isinstance(r["training_examples_consumed"],int) or r["training_examples_consumed"]<=0:raise ExternalRunIntakeError("external run counters differ")
 if r["evidence_origin"] not in {"external_owner_submission_unverified","repository_fixture"}:raise ExternalRunIntakeError("external run evidence origin differs")
 if exact(r["authority"],{"hardware_dispatch_permitted","deployment_approved","physical_execution_authorized"},"run authority")!={"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}:raise ExternalRunIntakeError("external run authority differs")
 root=run_path.parent;refs=(("checkpoint",{"path","sha256","bytes","format","parameter_count","sequence","parent_checkpoint_id"}),("optimizer_state",{"path","sha256","bytes","format"}),("run_log",{"path","sha256","bytes","format"}))
 files={}
 for label,fields in refs:
  ref=exact(r[label],fields,label);p=local(root,ref["path"],label)
  if ref["sha256"]!=sha(p) or ref["bytes"]!=p.stat().st_size:raise ExternalRunIntakeError(label+" content differs")
  files[label]=p
 checkpoint=r["checkpoint"]
 if checkpoint["format"]!="safetensors" or files["checkpoint"].suffix!=".safetensors" or checkpoint["parameter_count"]!=PARAMETERS or not isinstance(checkpoint["sequence"],int) or checkpoint["sequence"]<1 or not isinstance(checkpoint["parent_checkpoint_id"],str) or not checkpoint["parent_checkpoint_id"]:raise ExternalRunIntakeError("checkpoint lineage differs")
 count,tensors=inspect_safetensors(files["checkpoint"])
 if count!=PARAMETERS or tensors<1:raise ExternalRunIntakeError("checkpoint parameter count differs")
 if r["optimizer_state"]["format"]!="json" or files["optimizer_state"].suffix!=".json" or r["run_log"]["format"]!="jsonl" or files["run_log"].suffix!=".jsonl":raise ExternalRunIntakeError("run artifact format differs")
 try:opt=json.loads(files["optimizer_state"].read_text());logs=[json.loads(x) for x in files["run_log"].read_text().splitlines() if x.strip()]
 except Exception as exc:raise ExternalRunIntakeError("run artifact JSON differs") from exc
 if opt.get("optimizer_steps_completed")!=r["optimizer_steps_completed"] or not logs or logs[-1].get("optimizer_step")!=r["optimizer_steps_completed"]:raise ExternalRunIntakeError("run artifact counters differ")
 exact(s,{"schema","algorithm","key_id","key_owner","public_key_base64","signature_base64","signed_run_receipt_sha256","production_trusted"},"run signature")
 if s["schema"]!="worldmodel.external-training-run-signature.v1" or s["algorithm"]!="Ed25519" or s["key_owner"]!=r["campaign_owner"] or not s["key_id"] or s["signed_run_receipt_sha256"]!=sha(run_path) or s["production_trusted"] is not False:raise ExternalRunIntakeError("run signer differs")
 try:Ed25519PublicKey.from_public_bytes(base64.b64decode(s["public_key_base64"],validate=True)).verify(base64.b64decode(s["signature_base64"],validate=True),run_path.read_bytes())
 except Exception as exc:raise ExternalRunIntakeError("run signature invalid") from exc
 out={"schema":"worldmodel.external-run-checkpoint-intake.v1","status":"external_run_structurally_valid_unverified","gate5_evidence_identity":GATE5_EVIDENCE,"execution_authorization_receipt_id":auth["execution_authorization_receipt_id"],"run_id":r["run_id"],"campaign_owner":r["campaign_owner"],"optimizer_steps_completed":r["optimizer_steps_completed"],"training_examples_consumed":r["training_examples_consumed"],"checkpoint_sha256":checkpoint["sha256"],"checkpoint_parameter_count":count,"checkpoint_tensor_count":tensors,"checkpoint_sequence":checkpoint["sequence"],"parent_checkpoint_id":checkpoint["parent_checkpoint_id"],"optimizer_state_sha256":r["optimizer_state"]["sha256"],"run_log_sha256":r["run_log"]["sha256"],"signature_verified":True,"production_signer_trusted":False,"evidence_origin":r["evidence_origin"],"authentic_external_training_accepted":False,"independent_evaluation_performed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["external_run_intake_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
