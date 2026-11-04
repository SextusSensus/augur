from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
AUTH=ROOT/"data/round-669-value-cross-validation-authorization-evidence.json";RESULT=ROOT/"data/round-669-train-only-value-cross-validation.json";PRED=ROOT/"data/round-669-train-only-value-oof-predictions.npz";CHECKPOINTS=ROOT/"data/round669-value-checkpoints";RECEIPT="2ac99962ef78469bb0aae847c7bc42e5370fb298cbdfedc3987f78df4beeac83";PRED_SHA="b8011e172749bb5fd5cdbd4cdf26a82877570df1463c3e333761ed963f4e487a"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def valid(v):u=dict(v);i=u.pop("evidence_identity",None);return i==hashlib.sha256(canonical(u)).hexdigest()
def main():
 auth=json.loads(AUTH.read_text());result=json.loads(RESULT.read_text());body=dict(result);receipt=body.pop("cross_validation_receipt_id");checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("authorization_is_content_addressed_and_passed",valid(auth) and auth["status"]=="pass")
 check("result_is_content_addressed",receipt==RECEIPT==hashlib.sha256(canonical(body)).hexdigest())
 check("all_6000_optimizer_steps_executed",result["runtime_optimizer_steps"]==6000 and sum(x["steps"] for x in result["training_records"])==6000)
 check("ten_fold_models_are_preserved",len(result["checkpoint_records"])==10 and len(list(CHECKPOINTS.glob("*.npz")))==10)
 check("every_fold_loss_improves",all(x["final_loss"]<x["initial_loss"] for x in result["training_records"]))
 check("oof_prediction_artifact_is_exact",sha(PRED)==PRED_SHA==result["out_of_fold_prediction_artifact"]["sha256"])
 check("history_decision_quality_is_exact",abs(result["metrics"]["history"]["mean_terminal_goal_distance"]-0.010087907795991483)<1e-15 and result["metrics"]["history"]["success_rate"]==1.)
 check("history_beats_analytic_and_rollout_distance",result["metrics"]["history"]["mean_terminal_goal_distance"]<result["metrics"]["analytic"]["mean_terminal_goal_distance"] and result["metrics"]["history"]["mean_terminal_goal_distance"]<result["metrics"]["rollout_distance"]["mean_terminal_goal_distance"])
 check("history_regret_beats_state_only",result["metrics"]["history"]["mean_regret_to_oracle"]<.9*result["metrics"]["state_only"]["mean_regret_to_oracle"])
 check("history_context_is_identified",result["metrics"]["history"]["context_balanced_accuracy"]==1. and result["metrics"]["state_only"]["context_balanced_accuracy"]==1/3)
 check("pairwise_ranking_is_strong",result["metrics"]["history"]["pairwise_ranking_accuracy"]>.96)
 check("all_selectors_are_constraint_compliant",all(row["constraint_violation_rate"]==0 for row in result["metrics"].values()))
 check("all_six_requirements_pass",result["criteria_passed"]==result["criteria_total"]==6 and all(result["qualification_criteria"].values()) and result["accepted"])
 check("protected_roles_remain_unassigned",not result["protected_roles_assigned"] and not result["protected_outcomes_materialized"])
 check("no_learned_hardware_or_deployment_authority",not any(result[name] for name in ("learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 inputs=(AUTH,RESULT,PRED,*sorted(CHECKPOINTS.glob("*.npz")));before={str(p):sha(p) for p in inputs}
 with tempfile.TemporaryDirectory(prefix="wm669-g4-") as d:
  root=Path(d);out=root/RESULT.name;pred=root/PRED.name;cp=root/"checkpoints";run=subprocess.run([sys.executable,str(ROOT/"run_history_conditioned_value_cross_validation.py"),"--checkpoint-dir",str(cp),"--predictions",str(pred),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=300);fresh=sorted(cp.glob("*.npz"));check("full_training_and_oof_replay_is_byte_identical",run.returncode==0 and out.read_bytes()==RESULT.read_bytes() and pred.read_bytes()==PRED.read_bytes() and len(fresh)==10 and all(fresh[i].read_bytes()==sorted(CHECKPOINTS.glob("*.npz"))[i].read_bytes() for i in range(10)) and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.train-only-value-cross-validation-evidence.v1","round":669,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"cross_validation_receipt_id":RECEIPT,"runtime_optimizer_steps":6000,"criteria_passed":6,"criteria_total":6,"train_only_qualified":True,"protected_roles_assigned":False,"protected_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-train-only-value-cross-validation-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
