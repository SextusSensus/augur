from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_physical_decision_analytic_prior import FreshPhysicalDecisionAnalyticPriorError,identify_fresh_physical_decision_analytic_prior
from src.variable_scene_reasoning_contract import canonical
GATE4=ROOT/"data/round-667-fresh-physical-decision-typed-materialization-evidence.json";POLICY=ROOT/"specs/round667_gate5_train_only_analytic_prior_policy.json";TRAIN=ROOT/"data/round667-typed/train_transitions.npz";OUTPUT=ROOT/"data/round-667-fresh-physical-decision-analytic-prior.json";POLICY_SHA="366cefa37c9da8bd99787b54b84e504dbbc4f971499eb612f8d0b94efe69e09b";RECEIPT="56e01828ac3a6bf167830843875b3a88a84205316f2dfe9fe02581196b229162"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(policy=POLICY):return identify_fresh_physical_decision_analytic_prior(GATE4,policy,TRAIN)
def refused(fn):
 try:fn();return False
 except (FreshPhysicalDecisionAnalyticPriorError,ValueError,OSError,KeyError):return True
def main():
 inputs=(GATE4,POLICY,TRAIN,OUTPUT);before={str(p):sha(p) for p in inputs};r=build();checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate4_typed_evidence_is_exact",r["gate4_evidence_identity"]=="312932862ad31a056381acd47f4871be9a3703408fce7a0656f295eeb43a9c79")
 check("frozen_analytic_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("train_artifact_is_exact",r["train_artifact_sha256"]==sha(TRAIN)=="3b564be34ed54cc40d45b4d25c3f92583198e8295fb24e55a9f0be5e581dcf0d")
 check("analytic_prior_receipt_is_exact",r["analytic_prior_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("analytic_prior_receipt_id");check("complete_prior_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("all_12288_train_transitions_were_used",r["training_transition_count"]==12288)
 check("six_parameter_diagonal_prior_is_preserved",r["parameter_count"]==6 and len(r["parameters"]["diagonal_action_gain"])==3 and len(r["parameters"]["diagonal_velocity_retention"])==3)
 check("action_gains_are_physical_and_bounded",all(0<=x<=2 for x in r["parameters"]["diagonal_action_gain"]))
 check("velocity_retentions_are_physical_and_bounded",all(0<=x<=1 for x in r["parameters"]["diagonal_velocity_retention"]))
 check("normalization_has_16_inputs_and_12_residuals",len(r["normalization"]["input_mean"])==len(r["normalization"]["input_std"])==16 and len(r["normalization"]["residual_mean"])==len(r["normalization"]["residual_std"])==12)
 check("normalization_scales_are_strictly_positive",min(r["normalization"]["input_std"])>0 and min(r["normalization"]["residual_std"])>0)
 check("training_metrics_are_finite_and_nonnegative",all(float(v)>=0 for v in r["training_metrics"].values()))
 check("contact_baseline_accuracy_is_recorded",r["training_metrics"]["contact_accuracy"]>.9)
 check("no_protected_role_artifact_was_read",r["protected_role_artifacts_read"]==[] and not r["protected_targets_opened"])
 check("no_decision_outcome_training_or_authority_exists",not r["decision_outcomes_materialized"] and not r["neural_training_executed"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g5-") as temp:
  root=Path(temp);out=root/OUTPUT.name;run=subprocess.run([sys.executable,str(ROOT/"identify_fresh_physical_decision_analytic_prior.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mut=root/"policy.json";v=json.loads(POLICY.read_text());v["train_artifact_sha256"]="0"*64;mut.write_bytes(canonical(v));check("cli_is_deterministic_inputs_immutable_and_train_mutation_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and before=={str(p):sha(p) for p in inputs} and refused(lambda:build(mut)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-analytic-prior-evidence.v1","round":667,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"analytic_prior_receipt_id":RECEIPT,"protected_targets_opened":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-analytic-prior-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
