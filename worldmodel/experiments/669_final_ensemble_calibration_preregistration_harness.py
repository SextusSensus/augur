from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE5=ROOT/"data/round-669-protected-role-commitment-evidence.json";PREREG=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json";EXPECTED="0ebed27b096156057be3494edd3bb20268b85bd2dc957ed53c6a0c35c5c7753d"
def main():
 g=json.loads(GATE5.read_text());p=json.loads(PREREG.read_text());body=dict(g);identity=body.pop("evidence_identity");ensemble=p["final_ensemble"];cal=p["calibration"];policy=p["planning_policy"];accept=p["protected_acceptance"];replay=p["artifact_and_replay"];checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate5_commitment_is_exact",identity==EXPECTED==hashlib.sha256(canonical(body)).hexdigest())
 check("protected_role_commitment_is_bound",p["protected_role_commitment_id"]==g["protected_role_commitment_id"])
 check("three_member_final_ensemble_is_frozen",ensemble["member_count"]==3 and len(set(ensemble["seeds"]))==3)
 check("architecture_and_five_heads_are_frozen",ensemble["hidden_widths"]==[128,128] and len(ensemble["heads"])==5)
 check("optimizer_budget_is_exact",ensemble["optimizer_steps_per_member"]==1000 and ensemble["runtime_optimizer_step_total"]==3000)
 check("checkpoint_precedes_calibration_and_no_retry",ensemble["checkpoint_before_calibration_required"] and ensemble["no_checkpoint_selection_or_retry"])
 check("all_five_training_losses_are_frozen",len(p["loss"])==6 and all(p["loss"][name]>0 for name in ("Gaussian terminal-distance NLL","binary success log loss","binary constraint log loss","pairwise logistic preference","context-regime cross entropy")))
 check("seven_stage_protected_order_is_frozen",len(p["protected_execution_order"])==7 and "train all" in p["protected_execution_order"][0] and "open context-calibration" in p["protected_execution_order"][2] and "open those three" in p["protected_execution_order"][5])
 check("calibration_role_and_finite_sample_coverage_are_frozen",cal["role"]=="context_calibration" and cal["episode_count"]==72 and cal["finite_sample_split_conformal"] and cal["trajectory_distance_coverage"]==.9)
 check("all_six_trust_signals_are_frozen",len(policy["learned_eligible_if"])==6)
 check("planning_level_fallback_and_abstention_are_explicit","analytic selector" in policy["fallback"] and "every analytic candidate violates" in policy["abstain"] and policy["policy_level_gate_not_coordinate_residual_gate"])
 check("choices_must_precede_protected_outcomes",policy["all_choices_frozen_before_protected_decision_outcomes"])
 check("six_baselines_are_frozen",len(p["baselines"])==6 and "oracle" in p["baselines"])
 check("twelve_thresholds_and_conjunctive_policy_are_frozen",len(accept)==13 and accept["all_requirements_conjunctive"])
 check("separate_artifacts_full_replay_and_failure_preservation_are_required",all(replay.values()))
 check("claim_boundary_withholds_hardware_safety_deployment_and_execution",all(any(term in claim for claim in p["claim_boundary"]["not_claimed"]) for term in ("real-hardware","safety","deployment","physical execution")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.final-ensemble-calibration-preregistration-evidence.v1","round":669,"gate":6,"stage":"preregistration","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"preregistration_sha256":hashlib.sha256(PREREG.read_bytes()).hexdigest(),"optimizer_steps_authorized":3000,"protected_roles_assigned":True,"protected_targets_materialized":False,"protected_outcomes_materialized":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-final-ensemble-calibration-preregistration-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
