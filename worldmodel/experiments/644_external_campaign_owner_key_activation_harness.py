from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_campaign_owner_key_activation import CampaignKeyActivationError,canonical,compile_campaign_key_activation
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-644-external-evidence-trust-policy-evidence.json";request=json.loads((ROOT/"examples/round644_external_trust/campaign-owner-key-activation-request.json").read_text(encoding="utf-8"));key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round644-campaign-owner-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);request.update({"trust_policy_receipt_id":"f7f3b749b925c1c81308889e8936a762e5de7cc17c0a77b0551462df47d98291","request_id":"round644-campaign-owner-key-request","subject_owner":"external-company","key_id":"external-company-development-signing-key","public_key_base64":base64.b64encode(public).decode(),"fingerprint_sha256":hashlib.sha256(public).hexdigest(),"issued_at_utc":"2026-08-19T17:00:00Z","expires_at_utc":"2027-08-19T17:00:00Z","proof_nonce":"round644-campaign-key-proof-nonce"})
 with tempfile.TemporaryDirectory(prefix="wm644-g2-") as temporary:
  root=Path(temporary);request_path=root/"request.json";proof_path=root/"proof.json"
  def write_signed(value):
   request_path.write_bytes(canonical(value));proof={"schema":"worldmodel.campaign-owner-key-proof.v1","algorithm":"Ed25519","key_id":value["key_id"],"key_owner":value["subject_owner"],"signed_request_sha256":hashlib.sha256(request_path.read_bytes()).hexdigest(),"signature_base64":base64.b64encode(key.sign(request_path.read_bytes())).decode(),"production_trusted":False};proof_path.write_bytes(canonical(proof))
  def rejected(value):
   write_signed(value)
   try:compile_campaign_key_activation(gate1,request_path,proof_path)
   except (CampaignKeyActivationError,OSError,ValueError):return True
   return False
  write_signed(request);receipt=compile_campaign_key_activation(gate1,request_path,proof_path)
  check("proof_of_possession_verified",receipt["status"]=="campaign_owner_key_activation_requested_unanchored" and receipt["proof_of_possession_verified"])
  check("gate1_policy_lineage_bound",receipt["gate1_evidence_identity"]==request["gate1_evidence_identity"] and receipt["trust_policy_receipt_id"]==request["trust_policy_receipt_id"])
  check("campaign_role_and_owner_bound",receipt["role"]=="campaign_owner" and receipt["subject_owner"]=="external-company")
  check("key_fingerprint_bound",receipt["fingerprint_sha256"]==hashlib.sha256(public).hexdigest())
  check("two_root_quorum_unfulfilled",receipt["requested_external_root_quorum"]==2 and receipt["external_root_attestations_verified"]==0)
  check("fixture_not_production_trusted",receipt["repository_fixture_only"] and not receipt["production_trust_activated"])
  check("zero_execution_and_authority",not receipt["authentic_external_evidence_accepted"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["physical_execution_authorized"])
  output=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_campaign_owner_key_activation.py"),"--gate1-evidence",str(gate1),"--request",str(request_path),"--proof",str(proof_path),"--output",str(output)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(output.read_text())["campaign_key_activation_request_receipt_id"]==receipt["campaign_key_activation_request_receipt_id"] and compile_campaign_key_activation(gate1,request_path,proof_path)["campaign_key_activation_request_receipt_id"]==receipt["campaign_key_activation_request_receipt_id"])
  changed=copy.deepcopy(request);changed["gate1_evidence_identity"]="0"*64;check("gate1_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["role"]="independent_evaluator";check("role_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["fingerprint_sha256"]="0"*64;check("fingerprint_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["requested_external_root_quorum"]=1;check("quorum_reduction_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["external_root_attestations"]=[{"fake":True}];check("fabricated_root_attestation_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["evidence_origin"]="external";check("fixture_origin_relabel_rejected",rejected(changed))
  changed=copy.deepcopy(request);changed["authority"]["training_permitted"]=True;check("training_authority_escalation_rejected",rejected(changed))
  write_signed(request);proof=json.loads(proof_path.read_text());proof["signature_base64"]=base64.b64encode(b"x"*64).decode();proof_path.write_bytes(canonical(proof))
  try:compile_campaign_key_activation(gate1,request_path,proof_path);bad=False
  except CampaignKeyActivationError:bad=True
  check("proof_signature_tamper_rejected",bad)
  passed=sum(item["passed"] for item in checks);evidence={"schema":"worldmodel.round644.external-campaign-owner-key-activation-evidence.v1","round":644,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"campaign_key_activation_request_receipt_id":receipt["campaign_key_activation_request_receipt_id"],"trust_policy_receipt_id":receipt["trust_policy_receipt_id"],"subject_owner":receipt["subject_owner"],"fingerprint_sha256":receipt["fingerprint_sha256"],"proof_of_possession_verified":True,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authentic_external_evidence_accepted":False,"training_executed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-external-campaign-owner-key-activation-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
