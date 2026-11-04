from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_signed_execution_authorization import ExecutionAuthorizationError,canonical,compile_execution_authorization

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="wm643-g5-") as td:
  root=Path(td);execution={"maximum_optimizer_steps":100000,"microbatch_size":32,"gradient_accumulation_steps":4,"compute_device":"cpu"};compute={"schema":"worldmodel.external-compute-execution-envelope.v1","status":"resource_envelope_ready_unverified","resource_envelope_ready":True,"campaign_owner":"external-company","independent_evaluation_owner":"independent-lab","execution":execution,"device_allocation_performed":False,"authentic_external_compute_verified":False};compute["compute_envelope_id"]=hashlib.sha256(canonical(compute)).hexdigest();cp=root/"compute.json";cp.write_bytes(canonical(compute))
  blind={"schema":"worldmodel.external-blind-evaluation-reservation-receipt.v1","status":"blind_reservation_verified_untrusted_external_signer","compute_envelope_id":compute["compute_envelope_id"],"evaluator_owner":"independent-lab","targets_included":False,"target_openings":0,"actual_external_evaluation_performed":False};blind["blind_reservation_receipt_id"]=hashlib.sha256(canonical(blind)).hexdigest();bp=root/"blind.json";bp.write_bytes(canonical(blind))
  job=json.loads((ROOT/"examples/round642_training_job/job.json").read_text());job["evidence_classification"]="external_candidate";jp=root/"job.json";jp.write_bytes(canonical(job))
  a=json.loads((ROOT/"examples/round643_external_campaign/execution-authorization.json").read_text());a.update({"compute_envelope_id":compute["compute_envelope_id"],"blind_reservation_receipt_id":blind["blind_reservation_receipt_id"],"authorization_id":"external-execution-authorization-643","campaign_owner":"external-company","independent_evaluation_owner":"independent-lab","authorized_at_utc":"2026-08-19T12:00:00Z","expires_at_utc":"2026-08-20T12:00:00Z","limits":execution});a["job"].update({"path":"job.json","sha256":hashlib.sha256(jp.read_bytes()).hexdigest(),"bytes":jp.stat().st_size});a["permissions"].update({"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_prediction_submission":True})
  ap=root/"authorization.json";sp=root/"signature.json";key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round643-external-campaign-owner-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
  def write_signed(value):
   ap.write_bytes(canonical(value));s={"schema":"worldmodel.external-execution-authorization-signature.v1","algorithm":"Ed25519","key_id":"external-owner-attested-key","key_owner":"external-company","public_key_base64":base64.b64encode(public).decode(),"signature_base64":base64.b64encode(key.sign(ap.read_bytes())).decode(),"signed_authorization_sha256":hashlib.sha256(ap.read_bytes()).hexdigest(),"production_trusted":False};sp.write_bytes(canonical(s))
  def rejected(value)->bool:
   write_signed(value)
   try:compile_execution_authorization(cp,bp,ap,sp)
   except (ExecutionAuthorizationError,OSError,ValueError):return True
   return False
  write_signed(a);record=compile_execution_authorization(cp,bp,ap,sp)
  check("signed_external_handoff_ready",record["execution_handoff_ready"] and record["status"]=="external_execution_authorized_untrusted_owner_key")
  check("owner_signature_verified",record["signature_verified"] and record["campaign_owner"]=="external-company")
  check("independent_evaluator_preserved",record["independent_evaluation_owner"]=="independent-lab")
  check("compute_and_blind_lineage",record["compute_envelope_id"]==compute["compute_envelope_id"] and record["blind_reservation_receipt_id"]==blind["blind_reservation_receipt_id"])
  check("exact_external_candidate_job_bound",record["job_sha256"]==hashlib.sha256(jp.read_bytes()).hexdigest() and record["job_bytes"]==jp.stat().st_size)
  check("exact_limits_bound",record["limits"]==execution)
  check("bounded_permissions",record["permissions"]=={"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_prediction_submission":True,"permit_target_access":False})
  check("target_access_denied",record["target_openings"]==0 and not record["permissions"]["permit_target_access"])
  check("zero_execution",record["optimizer_steps"]==record["checkpoint_writes"]==0 and not record["actual_external_training_executed"])
  check("zero_physical_authority",not record["hardware_dispatch_performed"] and not record["deployment_approved"] and not record["physical_execution_authorized"])
  check("untrusted_owner_key_honest",not record["production_signer_trusted"])
  check("deterministic_receipt",compile_execution_authorization(cp,bp,ap,sp)["execution_authorization_receipt_id"]==record["execution_authorization_receipt_id"])
  out=root/"out.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_execution_authorization.py"),"--compute-envelope",str(cp),"--blind-reservation",str(bp),"--authorization",str(ap),"--signature",str(sp),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation",done.returncode==0 and json.loads(out.read_text())["execution_authorization_receipt_id"]==record["execution_authorization_receipt_id"])
  for name,mutation in (("lineage_substitution_rejected",lambda x:x.update({"blind_reservation_receipt_id":"0"*64})),("limit_escalation_rejected",lambda x:x["limits"].update({"maximum_optimizer_steps":100001})),("target_access_escalation_rejected",lambda x:x["permissions"].update({"permit_target_access":True}))):
   changed=copy.deepcopy(a);mutation(changed);check(name,rejected(changed))
  passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round643.external-signed-execution-authorization-evidence.v1","round":643,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"execution_authorization_receipt_id":record["execution_authorization_receipt_id"],"blind_reservation_receipt_id":record["blind_reservation_receipt_id"],"optimizer_steps":0,"checkpoint_writes":0,"actual_external_training_executed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-643-external-signed-execution-authorization-evidence.json").write_bytes(canonical(e))
  if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
