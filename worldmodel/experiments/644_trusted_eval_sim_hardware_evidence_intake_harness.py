from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.trusted_eval_sim_hardware_evidence_intake import TrustedEvidenceIntakeError,canonical,compile_trusted_evidence_intake
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate7=ROOT/"data/round-644-trusted-external-training-run-intake-evidence.json";bundle=json.loads((ROOT/"examples/round644_external_trust/trusted-eval-sim-hardware-evidence-bundle.json").read_text());run_id="round644-fixture-training-run";docs={"evaluation":{"schema":"worldmodel.fixture-independent-evaluation.v1","run_id":run_id,"blind_cases":32,"horizons":[1,4,8],"state_rmse":.08,"event_f1":.91,"uncertainty_coverage":.94,"thresholds_passed":True},"simulation":{"schema":"worldmodel.fixture-simulation-results.v1","run_id":run_id,"trials":24,"successes":21,"collisions":0,"physics_consistency":.95,"thresholds_passed":True},"hardware":{"schema":"worldmodel.fixture-hardware-results.v1","run_id":run_id,"trials":12,"successes":10,"safety_incidents":0,"emergency_stop_tested":True,"operator_verdict":"fixture_pass","safety_verdict":"fixture_pass"}}
 seeds={"independent_evaluator":b"round644-independent-evaluator-development-key","hardware_operator":b"round644-hardware_operator-development-key","safety_approver":b"round644-safety_approver-development-key"};owners={"independent_evaluator":"independent-lab","hardware_operator":"robot-fleet-operator","safety_approver":"independent-safety-board"};keys={r:Ed25519PrivateKey.from_private_bytes(hashlib.sha256(s).digest()) for r,s in seeds.items()};bundle.update({"bundle_id":"round644-fixture-eval-sim-hardware-bundle","run_id":run_id})
 with tempfile.TemporaryDirectory(prefix="wm644-g8-") as temporary:
  root=Path(temporary);paths={t:root/(t+".json") for t in docs}
  for t,v in docs.items():paths[t].write_bytes(canonical(v));bundle["tracks"][t].update({"sha256":hashlib.sha256(paths[t].read_bytes()).hexdigest(),"size_bytes":len(paths[t].read_bytes())})
  for role,key in keys.items():
   public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);bundle["signers"].append({"role":role,"owner":owners[role],"key_id":role+"-development-signing-key","public_key_base64":base64.b64encode(public).decode(),"fingerprint_sha256":hashlib.sha256(public).hexdigest()})
  assignments=[("evaluation","independent_evaluator"),("simulation","hardware_operator"),("hardware","hardware_operator"),("hardware","safety_approver")];bundle_path=root/"bundle.json";proofs_path=root/"proofs.json"
  def write(value):
   bundle_path.write_bytes(canonical(value));proofs={"schema":"worldmodel.trusted-evidence-track-proofs.v1","proofs":[]}
   for track,role in assignments:
    raw=paths[track].read_bytes();proofs["proofs"].append({"schema":"worldmodel.trusted-evidence-track-proof.v1","algorithm":"Ed25519","track":track,"role":role,"key_id":role+"-development-signing-key","key_owner":owners[role],"signed_payload_sha256":hashlib.sha256(raw).hexdigest(),"signature_base64":base64.b64encode(keys[role].sign(raw)).decode(),"external_root_attestations_verified":0,"production_trusted":False})
   proofs_path.write_bytes(canonical(proofs))
  def rejected(value,proof_mutator=None):
   write(value)
   if proof_mutator:
    p=json.loads(proofs_path.read_text());proof_mutator(p);proofs_path.write_bytes(canonical(p))
   try:compile_trusted_evidence_intake(gate7,bundle_path,proofs_path,paths["evaluation"],paths["simulation"],paths["hardware"])
   except (TrustedEvidenceIntakeError,OSError,ValueError):return True
   return False
  write(bundle);receipt=compile_trusted_evidence_intake(gate7,bundle_path,proofs_path,paths["evaluation"],paths["simulation"],paths["hardware"])
  check("gate7_training_lineage_bound",receipt["gate7_evidence_identity"]==bundle["gate7_evidence_identity"] and receipt["trusted_training_run_intake_receipt_id"]==bundle["trusted_training_run_intake_receipt_id"])
  check("three_direct_payloads_verified",receipt["payloads_verified"]==3)
  check("four_role_assigned_signatures_verified",receipt["signatures_verified"]==4)
  check("role_separation_verified",receipt["role_separation_verified"])
  check("evaluation_fixture_values_bound",receipt["fixture_reported_evaluation_cases"]==32)
  check("simulation_fixture_values_bound",receipt["fixture_reported_simulation_trials"]==24)
  check("hardware_and_safety_fixture_values_bound",receipt["fixture_reported_hardware_trials"]==12 and receipt["fixture_reported_safety_incidents"]==0)
  check("zero_trusted_acceptance_and_authority",not receipt["trusted_evaluation_accepted"] and not receipt["trusted_simulation_accepted"] and not receipt["trusted_hardware_evidence_accepted"] and not receipt["safety_approval_received"] and not receipt["deployment_approved"])
  changed=copy.deepcopy(bundle);changed["gate7_evidence_identity"]="0"*64;check("lineage_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(bundle);changed["tracks"]["evaluation"]["sha256"]="0"*64;check("payload_substitution_rejected",rejected(changed))
  check("evaluation_signer_substitution_rejected",rejected(copy.deepcopy(bundle),lambda p:p["proofs"][0].update({"role":"hardware_operator"})))
  check("missing_safety_countersignature_rejected",rejected(copy.deepcopy(bundle),lambda p:p["proofs"].pop()))
  changed=copy.deepcopy(bundle);changed["signers"][2]["owner"]="robot-fleet-operator";check("owner_collapse_rejected",rejected(changed))
  changed=copy.deepcopy(bundle);changed["external_root_attestations"]=[{"fabricated":True}];check("fabricated_root_attestation_rejected",rejected(changed))
  changed=copy.deepcopy(bundle);changed["evidence_origin"]="external";check("fixture_relabel_rejected",rejected(changed))
  check("signature_tamper_rejected",rejected(copy.deepcopy(bundle),lambda p:p["proofs"][3].update({"signature_base64":base64.b64encode(b"x"*64).decode()})))
  write(bundle)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_trusted_eval_sim_hardware_evidence_intake.py"),"--gate7-evidence",str(gate7),"--bundle",str(bundle_path),"--proofs",str(proofs_path),"--evaluation",str(paths["evaluation"]),"--simulation",str(paths["simulation"]),"--hardware",str(paths["hardware"]),"--output",str(out)],cwd=root,capture_output=True,text=True);check_count=sum(x["passed"] for x in checks)
  evidence={"schema":"worldmodel.round644.trusted-eval-sim-hardware-evidence-intake-evidence.v1","round":644,"gate":8,"status":"pass" if check_count==16 and done.returncode==0 else "fail","checks":checks,"checks_passed":check_count,"checks_total":16,"cli_relocation_verified":done.returncode==0,"trusted_evidence_intake_receipt_id":receipt["trusted_evidence_intake_receipt_id"],"gate7_evidence_identity":receipt["gate7_evidence_identity"],"payloads_verified":3,"signatures_verified":4,"role_separation_verified":True,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"trusted_evaluation_accepted":False,"trusted_simulation_accepted":False,"trusted_hardware_evidence_accepted":False,"authentic_evaluation_cases_accepted":0,"authentic_simulation_trials_accepted":0,"authentic_hardware_trials_accepted":0,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-trusted-eval-sim-hardware-evidence-intake-evidence.json").write_bytes(canonical(evidence))
  if evidence["status"]!="pass":raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
