from __future__ import annotations
import copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.hardware_shadow_proposal import HardwareShadowProposalError,execute
from src.hardware_telemetry_contract import canonicalize
from src.variable_scene_reasoning_contract import canonical
GATE2=ROOT/"data/round-670-hardware-telemetry-contract-evidence.json";POLICY=ROOT/"specs/round670_gate3_nondispatching_shadow_proposal_policy.json";INPUT=ROOT/"data/round-670-canonical-hardware-shadow-input.json";CAL=ROOT/"data/round-669-calibrated-planning-gate.json";PREREG=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json";CONSTRAINTS=ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json";CHECKPOINTS=ROOT/"data/round669-final-checkpoints";SEALED=ROOT/"data/round-670-hardware-shadow-proposal.json"
def run(input_path,output_path,checkpoints=CHECKPOINTS):return execute(GATE2,POLICY,input_path,CAL,PREREG,CONSTRAINTS,checkpoints,output_path)
def main():
 sealed=json.loads(SEALED.read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="round670-shadow-") as directory:
  temp=Path(directory);replay=run(INPUT,temp/"replay.json");check("proposal_replays_exactly",canonical(replay)==canonical(sealed))
  batch=json.loads((ROOT/"examples/round670_hardware_shadow/repository-fixture-telemetry.json").read_text());batch["frames"][-1]["emergency_stop"]=True;telemetry_policy=json.loads((ROOT/"specs/round670_gate2_hardware_telemetry_contract.json").read_text());held_input=canonicalize(batch,telemetry_policy);held_path=temp/"held-input.json";held_path.write_bytes(canonical(held_input));held=run(held_path,temp/"held-proposal.json");check("emergency_stop_produces_hold",held["decision_mode"]=="hold_required" and held["selected_candidate_index"]==-1 and held["proposed_action_sequence_sha256"] is None and held["proposed_first_cartesian_delta_metres"]==[0.0,0.0,0.0])
  corrupt=dict(json.loads(INPUT.read_text()));corrupt["last_sequence"]=104;corrupt_path=temp/"corrupt.json";corrupt_path.write_bytes(canonical(corrupt));
  try:run(corrupt_path,temp/"bad.json");bad_receipt_rejected=False
  except HardwareShadowProposalError:bad_receipt_rejected=True
  check("corrupt_input_receipt_is_rejected",bad_receipt_rejected)
  altered=temp/"checkpoints";shutil.copytree(CHECKPOINTS,altered);member=altered/"history-member0.npz";member.write_bytes(member.read_bytes()+b"x")
  try:run(INPUT,temp/"tampered.json",altered);tamper_rejected=False
  except HardwareShadowProposalError:tamper_rejected=True
  check("checkpoint_tamper_is_rejected",tamper_rejected)
 check("three_exact_models_are_bound",sealed["model_checkpoint_sha256"]==json.loads(POLICY.read_text())["checkpoint_sha256"])
 check("round669_calibration_is_reused",json.loads(POLICY.read_text())["round669_calibration_receipt_id"]=="ebc1778429a76a65852733b33fb0edeff28634b54b3d58619be547cedea54229")
 check("candidate_population_is_exact",sealed["candidate_count"]==16 and sealed["candidate_horizon"]==80)
 check("fixture_uses_calibrated_fallback",sealed["decision_mode"]=="analytic_shadow_proposal" and not sealed["learned_eligible"])
 check("failed_member_agreement_is_visible",sealed["member_selection_agreement"]==1/3)
 check("proposal_is_bound_to_input",sealed["shadow_input_receipt_id"]=="f721870d578d9f97229e53f132761efa5e824905f339b9f68844ccda5ea984e0" and sealed["input_last_sequence"]==103)
 check("action_sequence_is_content_addressed",len(sealed["proposed_action_sequence_sha256"])==64 and len(sealed["proposed_first_cartesian_delta_metres"])==3)
 check("uncertainty_and_context_are_reported",sealed["selected_total_uncertainty"]>0 and len(sealed["context_probability"])==3 and abs(sum(sealed["context_probability"])-1)<1e-12)
 check("fixture_is_not_external_evidence",not sealed["external_evidence_eligible"])
 check("no_actuator_transport_exists",sealed["proposal_only"] and not sealed["actuator_transport_present"] and not sealed["command_executed"])
 check("latency_acceptance_is_not_invented",not sealed["latency_acceptance_performed"])
 check("no_dispatch_deployment_or_physical_authority",not sealed["hardware_dispatch_performed"] and not sealed["deployment_approved"] and not sealed["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.nondispatching-shadow-proposal-evidence.v1","round":670,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate2_evidence_identity":json.loads(POLICY.read_text())["gate2_evidence_identity"],"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"implementation_sha256":hashlib.sha256((ROOT/"src/hardware_shadow_proposal.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"run_round670_hardware_shadow_proposal.py").read_bytes()).hexdigest(),"hardware_shadow_proposal_receipt_id":sealed["hardware_shadow_proposal_receipt_id"],"decision_mode":sealed["decision_mode"],"external_evidence_eligible":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-nondispatching-shadow-proposal-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
