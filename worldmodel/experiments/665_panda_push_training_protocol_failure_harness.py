from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.panda_push_training_protocol_failure import PandaPushTrainingProtocolFailureError,audit_panda_push_training_protocol_failure
from src.variable_scene_reasoning_contract import canonical
GATE6=ROOT/"data/round-665-panda-push-hybrid-preregistration-evidence.json";POLICY=ROOT/"specs/round665_gate7_training_protocol_failure_audit_policy.json";SUITE=ROOT/"specs/round665_gate7_invalid_optimizer_suite.py.txt";RESULT=ROOT/"data/round-665-panda-push-training-calibration.json";MODELS=ROOT/"data/round665-panda-push-models";SOURCE=ROOT/"src/panda_push_hybrid_training.py";GATE6_ID="f521293fd89bb3994711b02b0fb2aeb0f2d89129d45435f015da78b8bac42d26";POLICY_SHA="9d5880d179dd18049103c025e43cd79f9396e73f564223c8f89589175dd9a3ee"
def build(policy=POLICY):return audit_panda_push_training_protocol_failure(GATE6,policy,SUITE,RESULT,MODELS,SOURCE)
def refused(fn):
 try:fn();return False
 except (PandaPushTrainingProtocolFailureError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(GATE6,POLICY,SUITE,RESULT,SOURCE)+tuple(sorted(MODELS.glob("*.npz")));before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate6_preregistration_evidence_is_exact",r["gate6_evidence_identity"]==GATE6_ID)
 check("frozen_postincident_audit_policy_is_exact",r["policy_sha256"]==POLICY_SHA)
 check("invalid_trainer_and_result_identities_are_bound",r["invalid_trainer_source_sha256"]=="e64c1336ab97cb0a537776ce92020f03022379a90195e65fcb2a4deea7eab260" and r["invalid_result_sha256"]=="c61d030c4ff5d8e4b51b18bd4c82dcf420146600c927da67117966a5e4544945")
 check("all_three_invalid_checkpoint_identities_are_bound",len(r["invalid_checkpoint_sha256"])==3 and all(len(value)==64 for value in r["invalid_checkpoint_sha256"].values()))
 check("executable_reproduction_places_optimizer_operations_inside_if",r["optimizer_operations_inside_first_minibatch_condition"])
 check("actual_optimizer_steps_are_one_per_model",r["actual_optimizer_steps_per_model"]==1 and r["actual_total_optimizer_steps"]==3)
 check("reported_3000_step_claim_is_contradicted",r["preregistered_total_optimizer_steps"]==r["invalid_result_reported_total_optimizer_steps"]==3000 and r["optimizer_step_claim_contradicted"])
 check("calibration_opening_is_bound_to_exact_commitment",r["calibration_targets_opened"] and r["calibration_target_commitment"]=="77cdc7b4953ad15961b6b8025a48f54bac2b6f01a32e0893d5c994238d817444")
 check("calibration_role_is_declared_contaminated",r["calibration_role_contaminated"])
 check("heldout_and_stress_targets_remain_unopened",not r["heldout_targets_opened"] and not r["stress_targets_opened"])
 check("same_campaign_retry_is_forbidden",not r["same_campaign_retry_authorized"] and r["requires_fresh_campaign"])
 check("corrected_source_is_bound_but_not_executed",r["corrected_trainer_source_sha256"]=="02a7ab587a9084f251bb296eac568e5f958c896583df8344f5fd64e62e25feee" and not r["corrected_training_executed"])
 check("gate7_and_round_continuation_are_false",not r["gate7_passed"] and not r["round_continuation_authorized"])
 check("model_and_provider_claims_are_not_authorized",not r["model_claim_authorized"] and not r["provider_packaging_authorized"])
 unsigned=dict(r);receipt=unsigned.pop("training_protocol_failure_receipt_id");check("complete_failure_certificate_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm665-g7-failure-") as temporary:
  root=Path(temporary);out=root/"failure.json";run=subprocess.run([sys.executable,str(ROOT/"audit_panda_push_training_protocol_failure.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"policy.json";value=json.loads(POLICY.read_text());value["root_cause"]["actual_total_optimizer_steps"]=3000;mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_mutations_fail_and_no_authority_exists",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and refused(lambda:build(policy=mutated)) and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round665.panda-push-training-protocol-failure-evidence.v1","round":665,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate6_evidence_identity":GATE6_ID,"training_protocol_failure_receipt_id":receipt,"scientific_verdict":r["status"],"gate7_passed":False,"round_continuation_authorized":False,"actual_optimizer_steps":3,"invalid_reported_optimizer_steps":3000,"calibration_role_contaminated":True,"heldout_targets_opened":False,"stress_targets_opened":False,"same_campaign_retry_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-665-panda-push-training-protocol-failure-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
