from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.remote_execution_environment_attestation import RemoteEnvironmentAttestationError,canonical,compile_remote_environment_attestation
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate4=ROOT/"data/round-644-external-hardware-safety-key-activation-evidence.json";policy=json.loads((ROOT/"examples/round644_external_trust/remote-environment-attestation-policy.json").read_text());att=json.loads((ROOT/"examples/round644_external_trust/remote-environment-attestation.json").read_text());key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round644-environment-attestor-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
 workload=hashlib.sha256(b"round644-frozen-training-workload").hexdigest();image=hashlib.sha256(b"round644-container-image").hexdigest();runtime=hashlib.sha256(b"round644-accelerator-runtime").hexdigest()
 policy.update({"policy_id":"round644-remote-environment-policy","expected_workload_sha256":workload,"allowed_image_sha256":[image],"allowed_runtime_sha256":[runtime],"required_nonce":"round644-environment-challenge-nonce","attestor_owner":"fixture-compute-provider","attestor_key_id":"fixture-environment-attestor-key","attestor_public_key_base64":base64.b64encode(public).decode(),"attestor_fingerprint_sha256":hashlib.sha256(public).hexdigest()})
 att.update({"policy_id":policy["policy_id"],"attestation_id":"round644-environment-attestation","provider":"fixture-cloud","region":"fixture-region-1","instance_id":"fixture-instance-001","workload_sha256":workload,"image_sha256":image,"runtime_sha256":runtime,"accelerator":"fixture-accelerator","issued_at_utc":"2026-08-19T20:00:00Z","verified_at_utc":"2026-08-19T20:04:59Z","nonce":policy["required_nonce"]})
 with tempfile.TemporaryDirectory(prefix="wm644-g5-") as temporary:
  root=Path(temporary);policy_path=root/"policy.json";att_path=root/"attestation.json";sig_path=root/"signature.json";policy_path.write_bytes(canonical(policy))
  def sign(value):
   att_path.write_bytes(canonical(value));sig={"schema":"worldmodel.remote-environment-attestation-signature.v1","algorithm":"Ed25519","key_id":policy["attestor_key_id"],"key_owner":policy["attestor_owner"],"signed_attestation_sha256":hashlib.sha256(att_path.read_bytes()).hexdigest(),"signature_base64":base64.b64encode(key.sign(att_path.read_bytes())).decode(),"hardware_rooted":False,"production_trusted":False};sig_path.write_bytes(canonical(sig))
  def rejected(value):
   sign(value)
   try:compile_remote_environment_attestation(gate4,policy_path,att_path,sig_path)
   except (RemoteEnvironmentAttestationError,OSError,ValueError):return True
   return False
  sign(att);receipt=compile_remote_environment_attestation(gate4,policy_path,att_path,sig_path)
  check("gate4_lineage_bound",receipt["gate4_evidence_identity"]==policy["gate4_evidence_identity"])
  check("workload_image_runtime_measured",receipt["measurements_verified"])
  check("fresh_nonce_bound",receipt["freshness_verified"] and receipt["nonce_verified"])
  check("fixture_signature_verified",receipt["signature_verified"])
  check("no_hardware_quote_or_production_trust",not receipt["hardware_quote_verified"] and not receipt["production_trust_activated"])
  check("zero_execution_authority",receipt["training_runs_performed"]==0 and not receipt["hardware_dispatch_performed"] and not receipt["physical_execution_authorized"])
  check("fixture_not_authentic",receipt["repository_fixture_only"] and not receipt["authentic_remote_execution_attestation_accepted"])
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_remote_execution_environment_attestation.py"),"--gate4-evidence",str(gate4),"--policy",str(policy_path),"--attestation",str(att_path),"--signature",str(sig_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["remote_environment_attestation_receipt_id"]==receipt["remote_environment_attestation_receipt_id"])
  changed=copy.deepcopy(att);changed["gate4_evidence_identity"]="0"*64;check("lineage_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(att);changed["workload_sha256"]="0"*64;check("workload_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(att);changed["image_sha256"]="0"*64;check("image_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(att);changed["nonce"]="replay";check("nonce_replay_rejected",rejected(changed))
  changed=copy.deepcopy(att);changed["verified_at_utc"]="2026-08-19T20:05:01Z";check("stale_attestation_rejected",rejected(changed))
  changed=copy.deepcopy(att);changed["network_mode"]="open";check("network_relaxation_rejected",rejected(changed))
  changed=copy.deepcopy(att);changed["hardware_quote_present"]=True;changed["hardware_quote_format"]="fabricated";check("fabricated_hardware_quote_rejected",rejected(changed))
  sign(att);sig=json.loads(sig_path.read_text());sig["signature_base64"]=base64.b64encode(b"x"*64).decode();sig_path.write_bytes(canonical(sig))
  try:compile_remote_environment_attestation(gate4,policy_path,att_path,sig_path);bad=False
  except RemoteEnvironmentAttestationError:bad=True
  check("signature_tamper_rejected",bad)
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round644.remote-execution-environment-attestation-evidence.v1","round":644,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"remote_environment_attestation_receipt_id":receipt["remote_environment_attestation_receipt_id"],"gate4_evidence_identity":receipt["gate4_evidence_identity"],"measurements_verified":True,"freshness_verified":True,"nonce_verified":True,"fixture_signature_verified":True,"hardware_quote_verified":False,"production_trust_activated":False,"repository_fixture_only":True,"authentic_remote_execution_attestation_accepted":False,"training_runs_performed":0,"hardware_dispatch_performed":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-remote-execution-environment-attestation-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
