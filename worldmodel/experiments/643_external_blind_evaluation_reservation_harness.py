from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_blind_evaluation_reservation import BlindReservationError,canonical,compile_blind_reservation

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="wm643-g4-") as td:
  root=Path(td);compute={"schema":"worldmodel.external-compute-execution-envelope.v1","status":"resource_envelope_ready_unverified","resource_envelope_ready":True,"campaign_owner":"external-company","independent_evaluation_owner":"independent-lab","device_allocation_performed":False,"authentic_external_compute_verified":False};compute["compute_envelope_id"]=hashlib.sha256(canonical(compute)).hexdigest();cp=root/"compute.json";cp.write_bytes(canonical(compute))
  r=json.loads((ROOT/"examples/round643_external_campaign/blind-reservation.json").read_text());r.update({"compute_envelope_id":compute["compute_envelope_id"],"evaluator_owner":"independent-lab","blind_test_custodian":"independent-lab","reservation_id":"external-blind-reservation-643","issued_at_utc":"2026-08-19T12:00:00Z","prediction_deadline_utc":"2026-08-20T12:00:00Z"})
  specs=[("case-001","reference-arm-v1","free_motion"),("case-002","reference-arm-v1","contact"),("case-003","reference-mobile-v1","free_motion"),("case-004","reference-mobile-v1","obstacle")]
  r["cases"]=[{"case_id":cid,"embodiment_id":emb,"regime":reg,"input_sha256":hashlib.sha256((cid+"-input").encode()).hexdigest(),"target_commitment_sha256":hashlib.sha256((cid+"-hidden-target").encode()).hexdigest()} for cid,emb,reg in specs]
  rp=root/"reservation.json";sp=root/"signature.json";key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round643-independent-evaluator-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
  def write_signed(value):
   rp.write_bytes(canonical(value));sig={"schema":"worldmodel.external-blind-reservation-signature.v1","algorithm":"Ed25519","key_id":"external-evaluator-owner-attested-key","key_owner":"independent-lab","public_key_base64":base64.b64encode(public).decode(),"signature_base64":base64.b64encode(key.sign(rp.read_bytes())).decode(),"signed_reservation_sha256":hashlib.sha256(rp.read_bytes()).hexdigest(),"production_trusted":False};sp.write_bytes(canonical(sig))
  def rejected(value)->bool:
   write_signed(value)
   try:compile_blind_reservation(cp,rp,sp)
   except (BlindReservationError,OSError,ValueError):return True
   return False
  write_signed(r);record=compile_blind_reservation(cp,rp,sp)
  check("blind_reservation_verified",record["status"]=="blind_reservation_verified_untrusted_external_signer" and record["signature_verified"])
  check("complete_case_coverage",record["case_count"]==4 and record["embodiment_ids"]==["reference-arm-v1","reference-mobile-v1"] and record["regimes"]==["contact","free_motion","obstacle"])
  check("target_commitments_only",len(record["target_commitments"])==4 and all(len(x)==64 for x in record["target_commitments"]))
  check("target_material_absent",not record["targets_included"] and not record["target_paths_disclosed"] and record["target_openings"]==0)
  check("independent_custody",record["evaluator_owner"]==record["blind_test_custodian"]=="independent-lab")
  check("single_opening_reserved",record["maximum_target_openings"]==1)
  check("untrusted_signer_honest",record["signature_verified"] and not record["production_signer_trusted"])
  check("zero_execution",record["optimizer_steps"]==0 and not record["device_allocation_performed"] and not record["authentic_external_evaluation_performed"])
  check("zero_physical_authority",not record["hardware_dispatch_performed"] and not record["physical_execution_authorized"])
  check("deterministic_receipt",compile_blind_reservation(cp,rp,sp)["blind_reservation_receipt_id"]==record["blind_reservation_receipt_id"])
  out=root/"out.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_blind_reservation.py"),"--compute-envelope",str(cp),"--reservation",str(rp),"--signature",str(sp),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation",done.returncode==0 and json.loads(out.read_text())["blind_reservation_receipt_id"]==record["blind_reservation_receipt_id"])
  for name,mutation in (("lineage_substitution_rejected",lambda x:x.update({"compute_envelope_id":"0"*64})),("custody_collapse_rejected",lambda x:x.update({"evaluator_owner":"external-company","blind_test_custodian":"external-company"})),("target_disclosure_rejected",lambda x:x.update({"targets_included":True})),("unknown_target_path_rejected",lambda x:x["cases"][0].update({"target_path":"hidden.json"}))):
   a=copy.deepcopy(r);mutation(a);check(name,rejected(a))
  write_signed(r);sig=json.loads(sp.read_text());sig["signature_base64"]=base64.b64encode(b"0"*64).decode();sp.write_bytes(canonical(sig))
  try:compile_blind_reservation(cp,rp,sp);bad=False
  except BlindReservationError:bad=True
  check("signature_tamper_rejected",bad)
  passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round643.external-blind-evaluation-reservation-evidence.v1","round":643,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"blind_reservation_receipt_id":record["blind_reservation_receipt_id"],"compute_envelope_id":record["compute_envelope_id"],"target_openings":0,"actual_external_evaluation_performed":False,"repository_training_executed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-643-external-blind-evaluation-reservation-evidence.json").write_bytes(canonical(e))
  if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
