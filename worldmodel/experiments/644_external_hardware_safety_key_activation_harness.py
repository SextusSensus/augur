from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_hardware_safety_key_activation import HardwareSafetyKeyActivationError,canonical,compile_hardware_safety_key_activation
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate3=ROOT/"data/round-644-external-evaluator-key-activation-evidence.json";request=json.loads((ROOT/"examples/round644_external_trust/hardware-safety-key-activation-request.json").read_text())
 keys={r:Ed25519PrivateKey.from_private_bytes(hashlib.sha256(("round644-"+r+"-development-key").encode()).digest()) for r in ("hardware_operator","safety_approver")};owners={"hardware_operator":"robot-fleet-operator","safety_approver":"independent-safety-board"}
 request.update({"evaluator_key_activation_request_receipt_id":"7a6b60fe059303b96d97457a78f33f4566edcd385801cdd660ecc5359b3669ef","campaign_key_activation_request_receipt_id":"3e53cef9edbc60fbb2281508b43403c9523140bd4d6e6e860437f743bb37ce6f","trust_policy_receipt_id":"f7f3b749b925c1c81308889e8936a762e5de7cc17c0a77b0551462df47d98291","request_id":"round644-hardware-safety-key-request"})
 for subject in request["subjects"]:
  role=subject["role"];public=keys[role].public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);subject.update({"subject_owner":owners[role],"key_id":role+"-development-signing-key","public_key_base64":base64.b64encode(public).decode(),"fingerprint_sha256":hashlib.sha256(public).hexdigest(),"issued_at_utc":"2026-08-19T19:00:00Z","expires_at_utc":"2027-08-19T19:00:00Z","proof_nonce":"round644-"+role+"-proof-nonce"})
 with tempfile.TemporaryDirectory(prefix="wm644-g4-") as temporary:
  root=Path(temporary);request_path=root/"request.json";proofs_path=root/"proofs.json"
  def write_signed(value):
   request_path.write_bytes(canonical(value));digest=hashlib.sha256(request_path.read_bytes()).hexdigest();proofs={"schema":"worldmodel.hardware-safety-key-proofs.v1","proofs":[]}
   for subject in value["subjects"]:
    role=subject["role"];proofs["proofs"].append({"schema":"worldmodel.role-key-proof.v1","algorithm":"Ed25519","role":role,"key_id":subject["key_id"],"key_owner":subject["subject_owner"],"signed_request_sha256":digest,"signature_base64":base64.b64encode(keys[role].sign(request_path.read_bytes())).decode(),"production_trusted":False})
   proofs_path.write_bytes(canonical(proofs))
  def rejected(value):
   try:write_signed(value);compile_hardware_safety_key_activation(gate3,request_path,proofs_path)
   except (HardwareSafetyKeyActivationError,KeyError,OSError,ValueError):return True
   return False
  write_signed(request);receipt=compile_hardware_safety_key_activation(gate3,request_path,proofs_path)
  check("both_role_proofs_verified",len(receipt["subjects"])==2 and all(x["proof_of_possession_verified"] for x in receipt["subjects"]))
  check("gate3_and_policy_lineage_bound",receipt["gate3_evidence_identity"]==request["gate3_evidence_identity"] and receipt["evaluator_key_activation_request_receipt_id"]==request["evaluator_key_activation_request_receipt_id"] and receipt["trust_policy_receipt_id"]==request["trust_policy_receipt_id"])
  check("roles_exactly_bound",[x["role"] for x in receipt["subjects"]]==["hardware_operator","safety_approver"])
  check("four_owners_pairwise_independent",receipt["owners_pairwise_independent"] and len({receipt["campaign_owner"],receipt["evaluator_owner"]}|{x["subject_owner"] for x in receipt["subjects"]})==4)
  check("both_fingerprints_bound",all(x["fingerprint_sha256"]==request["subjects"][i]["fingerprint_sha256"] for i,x in enumerate(receipt["subjects"])))
  check("two_root_quorum_unfulfilled",receipt["external_root_attestations_verified"]==0 and not receipt["production_trust_activated"])
  check("zero_hardware_and_safety_authority",not receipt["hardware_dispatch_performed"] and not receipt["safety_approval_received"] and not receipt["physical_execution_authorized"])
  output=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_hardware_safety_key_activation.py"),"--gate3-evidence",str(gate3),"--request",str(request_path),"--proofs",str(proofs_path),"--output",str(output)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(output.read_text())["hardware_safety_key_activation_request_receipt_id"]==receipt["hardware_safety_key_activation_request_receipt_id"])
  changed=copy.deepcopy(request);changed["gate3_evidence_identity"]="0"*64;check("gate3_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["subjects"][1]["subject_owner"]="robot-fleet-operator";check("owner_collapse_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["subjects"][0]["role"]="safety_approver";check("role_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["subjects"][0]["fingerprint_sha256"]="0"*64;check("fingerprint_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["requested_external_root_quorum"]=1;check("quorum_reduction_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["authority"]["hardware_dispatch_permitted"]=True;check("hardware_authority_escalation_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["evidence_origin"]="external";check("fixture_origin_relabel_rejected",rejected(changed))
  write_signed(request);proofs=json.loads(proofs_path.read_text());proofs["proofs"][1]["signature_base64"]=base64.b64encode(b"x"*64).decode();proofs_path.write_bytes(canonical(proofs))
  try:compile_hardware_safety_key_activation(gate3,request_path,proofs_path);bad=False
  except HardwareSafetyKeyActivationError:bad=True
  check("either_signature_tamper_rejected",bad)
  passed=sum(x["passed"] for x in checks);subjects={x["role"]:x for x in receipt["subjects"]};evidence={"schema":"worldmodel.round644.external-hardware-safety-key-activation-evidence.v1","round":644,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"hardware_safety_key_activation_request_receipt_id":receipt["hardware_safety_key_activation_request_receipt_id"],"gate3_evidence_identity":receipt["gate3_evidence_identity"],"campaign_owner":receipt["campaign_owner"],"evaluator_owner":receipt["evaluator_owner"],"hardware_operator_owner":subjects["hardware_operator"]["subject_owner"],"safety_approver_owner":subjects["safety_approver"]["subject_owner"],"owners_pairwise_independent":True,"proofs_of_possession_verified":2,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authentic_external_evidence_accepted":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-external-hardware-safety-key-activation-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
