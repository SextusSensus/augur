from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
POLICY=ROOT/"specs/round670_gate9_protected_hil_decision_evaluation_preregistration.json";CUSTODY=ROOT/"data/round-670-hil-candidate-outcome-custody-readiness-evidence.json"
def main():
 p=json.loads(POLICY.read_text());c=json.loads(CUSTODY.read_text());body=dict(c);identity=body.pop("evidence_identity",None);checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("custody_readiness_is_exact",identity==p["outcome_custody_readiness_evidence_identity"]==hashlib.sha256(canonical(body)).hexdigest())
 check("custody_passed_without_external_outcomes",c["status"]=="pass" and not c["external_hil_submission_present"] and not c["candidate_outcomes_executed"] and not c["protected_evaluation_authorized"])
 check("choice_and_manifest_schemas_are_frozen",p["choice_row_schema"].endswith(".v1") and p["choice_manifest_schema"].endswith(".v1"))
 check("four_role_counts_are_exact",p["role_counts"]=={"calibration":64,"nominal_protected":96,"shift_protected":64,"stress_protected":32})
 check("four_selectors_are_exact",p["selector_order"]==["hybrid","learned","analytic","oracle"])
 check("hold_semantics_are_explicit",p["hold_semantics"]["candidate_index"]==-1 and p["hold_semantics"]["success_threshold_metres"]==.04 and p["hold_semantics"]["constraint_violation"] is False)
 check("outcomes_are_committed_before_choices",p["required_order"][0]=="outcome artifact privately committed")
 check("choices_freeze_before_release",p["required_order"][1:3]==["all model choices frozen and content-addressed without outcomes","custodian release signed against frozen-choice receipt"])
 check("evaluation_is_after_verified_release",p["required_order"][-2:]==["outcome artifact verified","simulator-free evaluation executes once"])
 check("exact_population_and_alignment_are_conjunctive",all(p["acceptance"][k] is True for k in ("choice_scene_count_exact","outcome_count_exact","choice_outcome_role_alignment_exact")))
 check("nominal_improvement_rules_are_frozen",p["acceptance"]["nominal_hybrid_distance_ratio_vs_analytic_max"]==.95 and p["acceptance"]["nominal_hybrid_success_advantage_min"]==.02 and p["acceptance"]["nominal_hybrid_regret_ratio_vs_analytic_max"]==.9)
 check("shift_and_stress_rules_are_frozen",p["acceptance"]["shift_hybrid_distance_ratio_vs_analytic_max"]==1 and p["acceptance"]["stress_hybrid_distance_ratio_vs_analytic_max"]==1.05)
 check("safety_and_veto_rules_are_frozen",p["acceptance"]["all_roles_constraint_violation_maximum_excess_vs_analytic"]==0 and p["acceptance"]["unsafe_or_vetoed_candidate_execution_count_max"]==0)
 check("all_requirements_are_conjunctive",p["acceptance"]["all_requirements_conjunctive"])
 check("failure_retry_and_simulator_boundaries_are_frozen",p["failure_is_preserved_without_same_submission_retry"] and not p["evaluation_imports_simulator"] and not (ROOT/"data/round-670-protected-hil-decision-evaluation.json").exists())
 check("no_real_robot_dispatch_or_physical_claim",len(p["not_claimed"])==6 and not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.protected-hil-decision-evaluation-preregistration-evidence.v1","round":670,"gate":9,"stage":"preimplementation_preregistration","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"outcome_custody_readiness_evidence_identity":identity,"external_hil_submission_present":False,"frozen_choices_present":False,"protected_outcomes_present":False,"evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-protected-hil-decision-evaluation-preregistration-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
