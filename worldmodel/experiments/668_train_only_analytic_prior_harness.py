from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_analytic_prior import FeasibleRobustDecisionAnalyticPriorError,identify
from src.variable_scene_reasoning_contract import canonical
GATE5=ROOT/"data/round-668-typed-materialization-evidence.json";POLICY=ROOT/"specs/round668_gate6_train_only_analytic_prior_policy.json";TRAIN=ROOT/"data/round668-typed/train_transitions.npz";OUTPUT=ROOT/"data/round-668-train-only-analytic-prior.json";POLICY_SHA="c110526baa1d1ab4f8540ef42277c964cbed77eb46848a60caf83918b05be16f";RECEIPT="c2139375e9fb8ecf5331abe062f88ff59dd5adc4b4803465880e2e1bde0167bb"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def refused(fn):
 try:fn();return False
 except (FeasibleRobustDecisionAnalyticPriorError,ValueError,KeyError):return True
def main():
 result=json.loads(OUTPUT.read_text());inputs=(GATE5,POLICY,TRAIN,OUTPUT);before={str(p):sha(p) for p in inputs};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate5_lineage_is_exact",result["gate5_evidence_identity"]=="d59d214cbfb1c3ddbd233f2eb898ecdc82b8796b6313475e3f510a62077277f8")
 check("analytic_policy_is_exact",result["analytic_policy_sha256"]==sha(POLICY)==POLICY_SHA)
 check("train_artifact_is_exact",result["train_artifact_sha256"]==sha(TRAIN)=="1ace87e95018f5f0cf8e125ebc6f2904cc83bc82564c2bec80b6459c0de0fbf6")
 check("analytic_receipt_is_exact",result["analytic_prior_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("analytic_prior_receipt_id");check("complete_prior_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("all_20480_train_transitions_were_used",result["training_transition_count"]==20480)
 check("six_parameter_prior_is_preserved",result["parameter_count"]==6 and len(result["parameters"]["diagonal_action_gain"])==3 and len(result["parameters"]["diagonal_velocity_retention"])==3)
 check("action_gains_are_bounded",all(0<=x<=2 for x in result["parameters"]["diagonal_action_gain"]))
 check("velocity_retentions_are_bounded",all(0<=x<=1 for x in result["parameters"]["diagonal_velocity_retention"]))
 check("normalization_dimensions_are_exact",len(result["normalization"]["input_mean"])==len(result["normalization"]["input_std"])==16 and len(result["normalization"]["residual_mean"])==len(result["normalization"]["residual_std"])==12)
 check("normalization_scales_are_positive",min(result["normalization"]["input_std"])>0 and min(result["normalization"]["residual_std"])>0)
 check("training_metrics_are_finite_nonnegative",all(float(value)>=0 for value in result["training_metrics"].values()))
 check("contact_baseline_is_recorded",result["training_metrics"]["contact_accuracy"]>.9)
 check("no_protected_artifact_was_read",result["protected_role_artifacts_read"]==[] and not result["protected_targets_opened"])
 check("no_outcome_training_or_authority_exists",not any(result[n] for n in ("decision_outcomes_materialized","neural_training_executed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g6-") as directory:
  root=Path(directory);out=root/OUTPUT.name;run=subprocess.run([sys.executable,str(ROOT/"identify_feasible_robust_decision_analytic_prior.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);mutated=json.loads(POLICY.read_text());mutated["train_artifact_sha256"]="0"*64;bad=root/"bad.json";bad.write_bytes(canonical(mutated));check("cli_is_byte_identical_inputs_immutable_and_mutation_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and before=={str(p):sha(p) for p in inputs} and refused(lambda:identify(GATE5,bad,TRAIN)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round668.train-only-analytic-prior-evidence.v1","round":668,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"analytic_prior_receipt_id":RECEIPT,"protected_targets_opened":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-train-only-analytic-prior-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
