from __future__ import annotations
import base64,copy,hashlib,json,struct,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_run_checkpoint_intake import ExternalRunIntakeError,PARAMETERS,canonical,compile_external_run_intake

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="wm643-g6-") as td:
  root=Path(td);limits={"maximum_optimizer_steps":100000,"microbatch_size":32,"gradient_accumulation_steps":4,"compute_device":"cpu"};auth={"schema":"worldmodel.external-signed-execution-authorization-receipt.v1","status":"external_execution_authorized_untrusted_owner_key","execution_handoff_ready":True,"campaign_owner":"external-company","limits":limits,"actual_external_training_executed":False,"physical_execution_authorized":False};auth["execution_authorization_receipt_id"]=hashlib.sha256(canonical(auth)).hexdigest();ap=root/"authorization.json";ap.write_bytes(canonical(auth))
  header=canonical({"model.flat":{"dtype":"F32","shape":[PARAMETERS],"data_offsets":[0,PARAMETERS*4]}});model=struct.pack("<Q",len(header))+header+b"\0"*(PARAMETERS*4);mp=root/"model.safetensors";mp.write_bytes(model)
  optimizer={"schema":"worldmodel.external-optimizer-state.v1","optimizer":"AdamW","optimizer_steps_completed":2,"state_format":"json-nonexecutable"};op=root/"optimizer.json";op.write_bytes(canonical(optimizer))
  lp=root/"run.jsonl";lp.write_text(json.dumps({"optimizer_step":1,"loss":1.0})+"\n"+json.dumps({"optimizer_step":2,"loss":0.8})+"\n",encoding="utf-8")
  r=json.loads((ROOT/"examples/round643_external_campaign/external-run-receipt.json").read_text());r.update({"execution_authorization_receipt_id":auth["execution_authorization_receipt_id"],"run_id":"external-run-643","campaign_owner":"external-company","started_at_utc":"2026-08-19T12:00:00Z","completed_at_utc":"2026-08-19T13:00:00Z","optimizer_steps_completed":2,"training_examples_consumed":256,"evidence_origin":"repository_fixture"})
  r["checkpoint"].update({"path":"model.safetensors","sha256":hashlib.sha256(mp.read_bytes()).hexdigest(),"bytes":mp.stat().st_size,"sequence":2,"parent_checkpoint_id":"initialized-round642-parent"});r["optimizer_state"].update({"path":"optimizer.json","sha256":hashlib.sha256(op.read_bytes()).hexdigest(),"bytes":op.stat().st_size});r["run_log"].update({"path":"run.jsonl","sha256":hashlib.sha256(lp.read_bytes()).hexdigest(),"bytes":lp.stat().st_size})
  rp=root/"run-receipt.json";sp=root/"signature.json";key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round643-external-run-owner-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
  def write_signed(value):
   rp.write_bytes(canonical(value));s={"schema":"worldmodel.external-training-run-signature.v1","algorithm":"Ed25519","key_id":"external-run-owner-attested-key","key_owner":"external-company","public_key_base64":base64.b64encode(public).decode(),"signature_base64":base64.b64encode(key.sign(rp.read_bytes())).decode(),"signed_run_receipt_sha256":hashlib.sha256(rp.read_bytes()).hexdigest(),"production_trusted":False};sp.write_bytes(canonical(s))
  def rejected(value)->bool:
   write_signed(value)
   try:compile_external_run_intake(ap,rp,sp)
   except (ExternalRunIntakeError,OSError,ValueError):return True
   return False
  write_signed(r);record=compile_external_run_intake(ap,rp,sp)
  check("external_run_structurally_valid",record["status"]=="external_run_structurally_valid_unverified")
  check("authorization_lineage_bound",record["execution_authorization_receipt_id"]==auth["execution_authorization_receipt_id"])
  check("bounded_run_counters",record["optimizer_steps_completed"]==2 and record["training_examples_consumed"]==256)
  check("complete_safetensors_checkpoint",record["checkpoint_parameter_count"]==PARAMETERS and record["checkpoint_tensor_count"]==1)
  check("checkpoint_lineage",record["checkpoint_sequence"]==2 and record["parent_checkpoint_id"]=="initialized-round642-parent")
  check("optimizer_and_log_bound",record["optimizer_state_sha256"]==r["optimizer_state"]["sha256"] and record["run_log_sha256"]==r["run_log"]["sha256"])
  check("owner_signature_verified",record["signature_verified"] and record["campaign_owner"]=="external-company")
  check("untrusted_fixture_honest",record["evidence_origin"]=="repository_fixture" and not record["production_signer_trusted"])
  check("no_authentic_promotion",not record["authentic_external_training_accepted"] and not record["independent_evaluation_performed"])
  check("zero_physical_authority",not record["hardware_dispatch_performed"] and not record["physical_execution_authorized"])
  check("deterministic_intake",compile_external_run_intake(ap,rp,sp)["external_run_intake_id"]==record["external_run_intake_id"])
  out=root/"out.json";done=subprocess.run([sys.executable,str(ROOT/"intake_external_training_run.py"),"--authorization",str(ap),"--run",str(rp),"--signature",str(sp),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation",done.returncode==0 and json.loads(out.read_text())["external_run_intake_id"]==record["external_run_intake_id"])
  changed=copy.deepcopy(r);changed["optimizer_steps_completed"]=100001;check("step_escalation_rejected",rejected(changed))
  changed=copy.deepcopy(r);changed["checkpoint"]["parent_checkpoint_id"]="";check("missing_parent_rejected",rejected(changed))
  write_signed(r);original=mp.read_bytes();mp.write_bytes(original[:-1]+b"X")
  try:compile_external_run_intake(ap,rp,sp);bad=False
  except ExternalRunIntakeError:bad=True
  check("checkpoint_tamper_rejected",bad);mp.write_bytes(original)
  write_signed(r);sig=json.loads(sp.read_text());sig["signature_base64"]=base64.b64encode(b"x"*64).decode();sp.write_bytes(canonical(sig))
  try:compile_external_run_intake(ap,rp,sp);bad=False
  except ExternalRunIntakeError:bad=True
  check("signature_tamper_rejected",bad)
  passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round643.external-run-checkpoint-intake-evidence.v1","round":643,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"external_run_intake_id":record["external_run_intake_id"],"checkpoint_sha256":record["checkpoint_sha256"],"checkpoint_parameter_count":record["checkpoint_parameter_count"],"fixture_evidence_only":True,"authentic_external_training_accepted":False,"independent_evaluation_performed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-643-external-run-checkpoint-intake-evidence.json").write_bytes(canonical(e))
  if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
