from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.trusted_external_training_run_intake import TrustedTrainingRunIntakeError,canonical,compile_trusted_training_run_intake
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate6=ROOT/"data/round-644-anti-fixture-provenance-witness-chain-evidence.json";manifest=json.loads((ROOT/"examples/round644_external_trust/trusted-external-training-run-manifest.json").read_text());key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round644-campaign-owner-development-key").digest());public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);run_id="round644-fixture-training-run";checkpoint=b"round644 fixture checkpoint bytes\x00\x01";optimizer=canonical({"schema":"worldmodel.fixture-optimizer-state.v1","run_id":run_id,"step":8,"samples_consumed":64,"checkpoint_sha256":hashlib.sha256(checkpoint).hexdigest()});metrics=canonical({"schema":"worldmodel.fixture-training-metrics.v1","run_id":run_id,"steps_completed":8,"samples_consumed":64,"losses":[1.0,.9,.8,.72,.65,.59,.54,.5]})
 manifest.update({"provenance_witness_chain_receipt_id":"05682b4f2f85eb5f50b9fad11c9eb8bf3646395438d4a2042ae482b1883648e5","run_id":run_id,"dataset_sha256":hashlib.sha256(b"fixture-dataset").hexdigest(),"training_config_sha256":hashlib.sha256(b"fixture-config").hexdigest(),"workload_sha256":hashlib.sha256(b"round644-frozen-training-workload").hexdigest(),"signing_public_key_base64":base64.b64encode(public).decode(),"checkpoint":{"sha256":hashlib.sha256(checkpoint).hexdigest(),"size_bytes":len(checkpoint),"media_type":"application/octet-stream"},"optimizer_state":{"sha256":hashlib.sha256(optimizer).hexdigest(),"size_bytes":len(optimizer),"media_type":"application/json"},"metrics":{"sha256":hashlib.sha256(metrics).hexdigest(),"size_bytes":len(metrics),"media_type":"application/json"}})
 with tempfile.TemporaryDirectory(prefix="wm644-g7-") as temporary:
  root=Path(temporary);manifest_path=root/"manifest.json";signature_path=root/"signature.json";checkpoint_path=root/"checkpoint.bin";optimizer_path=root/"optimizer.json";metrics_path=root/"metrics.json";checkpoint_path.write_bytes(checkpoint);optimizer_path.write_bytes(optimizer);metrics_path.write_bytes(metrics)
  def write_signed(value):
   manifest_path.write_bytes(canonical(value));signature={"schema":"worldmodel.trusted-external-training-run-signature.v1","algorithm":"Ed25519","key_id":value["signing_key_id"],"key_owner":value["campaign_owner"],"signed_manifest_sha256":hashlib.sha256(manifest_path.read_bytes()).hexdigest(),"signature_base64":base64.b64encode(key.sign(manifest_path.read_bytes())).decode(),"external_root_attestations_verified":0,"production_trusted":False};signature_path.write_bytes(canonical(signature))
  def rejected(value):
   write_signed(value)
   try:compile_trusted_training_run_intake(gate6,manifest_path,signature_path,checkpoint_path,optimizer_path,metrics_path)
   except (TrustedTrainingRunIntakeError,OSError,ValueError):return True
   return False
  write_signed(manifest);receipt=compile_trusted_training_run_intake(gate6,manifest_path,signature_path,checkpoint_path,optimizer_path,metrics_path)
  check("gate6_provenance_lineage_bound",receipt["gate6_evidence_identity"]==manifest["gate6_evidence_identity"] and receipt["provenance_witness_chain_receipt_id"]==manifest["provenance_witness_chain_receipt_id"])
  check("three_direct_payloads_verified",receipt["payloads_verified"]==3)
  check("checkpoint_identity_bound",receipt["checkpoint_sha256"]==hashlib.sha256(checkpoint).hexdigest())
  check("optimizer_and_metrics_counters_verified",receipt["optimizer_counters_verified"] and receipt["metrics_counters_verified"] and receipt["steps_completed"]==8 and receipt["samples_consumed"]==64)
  check("campaign_signature_verified",receipt["campaign_owner"]=="external-company" and receipt["signature_verified"])
  check("fixture_not_trusted_external",receipt["repository_fixture_only"] and not receipt["trusted_external_training_run_accepted"] and receipt["authentic_training_runs_accepted"]==0)
  check("zero_repository_execution_authority",not receipt["training_executed_by_repository"] and not receipt["hardware_dispatch_performed"] and not receipt["physical_execution_authorized"])
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_trusted_external_training_run_intake.py"),"--gate6-evidence",str(gate6),"--manifest",str(manifest_path),"--signature",str(signature_path),"--checkpoint",str(checkpoint_path),"--optimizer",str(optimizer_path),"--metrics",str(metrics_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["trusted_training_run_intake_receipt_id"]==receipt["trusted_training_run_intake_receipt_id"])
  changed=copy.deepcopy(manifest);changed["gate6_evidence_identity"]="0"*64;check("lineage_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(manifest);changed["steps_completed"]=9;check("step_counter_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(manifest);changed["checkpoint"]["sha256"]="0"*64;check("checkpoint_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(manifest);changed["campaign_owner"]="someone-else";check("campaign_owner_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(manifest);changed["external_root_attestations"]=[{"fabricated":True}];check("fabricated_root_attestation_rejected",rejected(changed))
  changed=copy.deepcopy(manifest);changed["evidence_origin"]="external";check("fixture_relabel_rejected",rejected(changed))
  changed=copy.deepcopy(manifest);changed["authority"]["training_execution_permitted"]=True;check("execution_authority_escalation_rejected",rejected(changed))
  write_signed(manifest);signature=json.loads(signature_path.read_text());signature["signature_base64"]=base64.b64encode(b"x"*64).decode();signature_path.write_bytes(canonical(signature))
  try:compile_trusted_training_run_intake(gate6,manifest_path,signature_path,checkpoint_path,optimizer_path,metrics_path);bad=False
  except TrustedTrainingRunIntakeError:bad=True
  check("signature_tamper_rejected",bad)
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round644.trusted-external-training-run-intake-evidence.v1","round":644,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"trusted_training_run_intake_receipt_id":receipt["trusted_training_run_intake_receipt_id"],"gate6_evidence_identity":receipt["gate6_evidence_identity"],"payloads_verified":3,"steps_completed":8,"samples_consumed":64,"optimizer_counters_verified":True,"metrics_counters_verified":True,"campaign_signature_verified":True,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"trusted_external_training_run_accepted":False,"authentic_training_runs_accepted":0,"training_executed_by_repository":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-trusted-external-training-run-intake-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
