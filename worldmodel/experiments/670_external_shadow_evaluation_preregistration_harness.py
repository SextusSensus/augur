from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
POLICY=ROOT/"specs/round670_gate8_9_external_shadow_evaluation_preregistration.json";READINESS=ROOT/"data/round-670-external-auditor-qualification-readiness-evidence.json"
def main():
 p=json.loads(POLICY.read_text());r=json.loads(READINESS.read_text());body=dict(r);identity=body.pop("evidence_identity",None);checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("auditor_role_readiness_is_exact",identity==p["auditor_role_readiness_evidence_identity"]==hashlib.sha256(canonical(body)).hexdigest())
 check("readiness_passed_without_external_claim",r["status"]=="pass" and not r["external_submission_present"] and not r["external_authenticity_proven"] and not r["protected_roles_assigned"])
 check("four_role_counts_are_frozen",p["required_role_counts"]=={"calibration":64,"nominal_protected":96,"shift_protected":64,"stress_protected":32})
 check("execution_order_freezes_choices_before_protected_run",len(p["execution_order"])==6 and "freeze operational thresholds and all protected shadow proposals" in p["execution_order"])
 check("same_submission_retry_is_forbidden","preserve failure without same-submission retry" in p["execution_order"] and p["opened_failure_is_preserved"])
 check("live_shadow_observables_are_explicit",len(p["live_robot_shadow_claim_boundary"]["observable"])==8)
 check("unexecuted_action_outcomes_are_not_claimed",len(p["live_robot_shadow_claim_boundary"]["not_observable"])==4 and p["live_robot_shadow_claim_boundary"]["candidate_outcome_claim_forbidden"])
 check("live_physical_execution_is_forbidden",p["live_robot_shadow_claim_boundary"]["physical_execution_forbidden"])
 check("hil_outcomes_require_verified_branching",len(p["hil_optional_outcome_extension"]["allowed_only_if"])==5)
 check("hil_cannot_authorize_real_execution",p["hil_optional_outcome_extension"]["cannot_authorize_real_robot_physical_execution"])
 check("calibration_cannot_change_model_or_acceptance",not p["calibration"]["model_weights_change"] and not p["calibration"]["candidate_generator_change"] and not p["calibration"]["acceptance_requirements_change"])
 check("calibration_opens_no_outcomes",not p["calibration"]["outcome_targets_opened"])
 check("eleven_operational_acceptance_rules_are_frozen",len([k for k in p["protected_acceptance"] if k!="all_requirements_conjunctive"])==11)
 check("requirements_are_conjunctive",p["protected_acceptance"]["all_requirements_conjunctive"])
 check("repository_fixture_cannot_qualify",p["repository_fixture_cannot_satisfy_protected_evaluation"] and not (ROOT/"data/round-670-external-shadow-protected-evaluation.json").exists())
 check("no_dispatch_deployment_or_physical_authority",not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.external-shadow-evaluation-preregistration-evidence.v1","round":670,"gates":[8,9],"stage":"pre_external_preregistration","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"auditor_role_readiness_evidence_identity":identity,"external_submission_present":False,"protected_roles_assigned":False,"protected_evaluation_performed":False,"candidate_outcome_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-external-shadow-evaluation-preregistration-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
