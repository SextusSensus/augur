from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_simulator_hardware_evidence_request import EvidenceRequestError,canonical,compile_evidence_request

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="wm643-g8-") as temporary:
  root=Path(temporary);gate7=ROOT/"data/round-643-external-independent-evaluation-request-evidence.json"
  request=json.loads((ROOT/"examples/round643_external_campaign/simulator-hardware-evidence-request.json").read_text(encoding="utf-8"));request.update({"evaluation_request_receipt_id":"de29e091e06c2b672e8772241929ce916c790b5b715494fa88377149ec5c41df","request_id":"round643-simulator-hardware-evidence-001","requested_at_utc":"2026-08-19T15:00:00Z","campaign_owner":"external-company","evaluator_owner":"independent-lab","simulation_operator":"external-simulation-lab","hardware_operator":"robot-facility","safety_approver":"independent-safety-board"});request["evidence_tracks"]["simulation"].update({"simulator_name":"reference-rigid-body-engine","simulator_version":"1.0.0","scenario_ids":["contact-push","free-reach","obstacle-avoid"],"deterministic_seeds":[11,29,47],"timestep_seconds":0.01});request["evidence_tracks"]["hardware"].update({"robot_asset_ids":["reference-arm-a","reference-arm-b"],"minimum_trials_per_scenario":3})
  request_path=root/"request.json";signature_path=root/"signature.json";key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round643-evidence-request-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
  def write_signed(value):
   request_path.write_bytes(canonical(value));signature={"schema":"worldmodel.external-simulator-hardware-evidence-request-signature.v1","algorithm":"Ed25519","key_id":"external-company-development-key","key_owner":"external-company","public_key_base64":base64.b64encode(public).decode(),"signature_base64":base64.b64encode(key.sign(request_path.read_bytes())).decode(),"signed_request_sha256":hashlib.sha256(request_path.read_bytes()).hexdigest(),"production_trusted":False};signature_path.write_bytes(canonical(signature))
  def rejected(value):
   write_signed(value)
   try:compile_evidence_request(gate7,request_path,signature_path)
   except (EvidenceRequestError,OSError,ValueError):return True
   return False
  write_signed(request);receipt=compile_evidence_request(gate7,request_path,signature_path)
  check("request_verified",receipt["status"]=="simulator_hardware_evidence_requested_untrusted_requester_key" and receipt["signature_verified"])
  check("gate7_lineage_bound",receipt["gate7_evidence_identity"]==request["gate7_evidence_identity"] and receipt["evaluation_request_receipt_id"]==request["evaluation_request_receipt_id"])
  check("roles_separated",len({receipt["roles"]["campaign_owner"],receipt["roles"]["evaluator_owner"],receipt["roles"]["hardware_operator"],receipt["roles"]["safety_approver"]})==4)
  check("simulation_evidence_frozen",receipt["evidence_tracks"]["simulation"]["scenario_ids"]==["contact-push","free-reach","obstacle-avoid"] and len(receipt["evidence_tracks"]["simulation"]["required_artifacts"])==6)
  check("hardware_evidence_frozen",receipt["evidence_tracks"]["hardware"]["minimum_trials_per_scenario"]==3 and len(receipt["evidence_tracks"]["hardware"]["required_artifacts"])==9)
  check("request_only_authority",receipt["authority"]["request_only"] and not any(receipt["authority"][name] for name in receipt["authority"] if name!="request_only"))
  check("zero_execution_honest",receipt["simulator_runs_performed"]==0 and receipt["hardware_trials_performed"]==0 and not receipt["hardware_eligible"])
  output=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_simulator_hardware_evidence_request.py"),"--gate7-evidence",str(gate7),"--request",str(request_path),"--signature",str(signature_path),"--output",str(output)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(output.read_text())["evidence_request_receipt_id"]==receipt["evidence_request_receipt_id"] and compile_evidence_request(gate7,request_path,signature_path)["evidence_request_receipt_id"]==receipt["evidence_request_receipt_id"])
  changed=copy.deepcopy(request);changed["safety_approver"]="external-company";check("collapsed_safety_role_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["evidence_tracks"]["simulation"]["required_artifacts"].pop();check("missing_simulation_artifact_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["evidence_tracks"]["simulation"]["timestep_seconds"]=0.2;check("unsafe_timestep_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["evidence_tracks"]["hardware"]["minimum_trials_per_scenario"]=0;check("zero_hardware_trials_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["authority"]["hardware_dispatch_permitted"]=True;check("hardware_authority_escalation_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["preconditions"]["independent_learned_quality_evaluation_passed"]=True;check("fabricated_quality_pass_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["evaluation_request_receipt_id"]="0"*64;check("gate7_receipt_substitution_rejected",rejected(changed))
  write_signed(request);signature=json.loads(signature_path.read_text());signature["signature_base64"]=base64.b64encode(b"x"*64).decode();signature_path.write_bytes(canonical(signature))
  try:compile_evidence_request(gate7,request_path,signature_path);bad=False
  except EvidenceRequestError:bad=True
  check("signature_tamper_rejected",bad)
  passed=sum(item["passed"] for item in checks);evidence={"schema":"worldmodel.round643.external-simulator-hardware-evidence-request-evidence.v1","round":643,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"evidence_request_receipt_id":receipt["evidence_request_receipt_id"],"evaluation_request_receipt_id":receipt["evaluation_request_receipt_id"],"simulator_runs_performed":0,"hardware_trials_performed":0,"learned_quality_evaluation_passed":False,"safety_approval_received":False,"hardware_eligible":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-643-external-simulator-hardware-evidence-request-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
