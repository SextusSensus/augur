from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.panda_push_analytic_prior import PandaPushAnalyticPriorError,analytic_predict,identify_panda_push_analytic_prior
from src.variable_scene_reasoning_contract import canonical
GATE4=ROOT/"data/round-665-panda-push-typed-transition-evidence.json";POLICY=ROOT/"specs/round665_gate5_panda_push_analytic_prior_policy.json";TRAIN=ROOT/"data/round665-panda-push-typed/train_transitions.npz";GATE4_ID="28dd792dfc3a26bcf26efd99f00c97177ad38b6b2c073a275e06b8734b57dd58";POLICY_SHA="ea45393e854f7041d29675cc2db24e940206305b7631528e8ca1c53b82855712"
def build(gate4=GATE4,policy=POLICY,train=TRAIN):return identify_panda_push_analytic_prior(gate4,policy,train)
def refused(fn):
 try:fn();return False
 except (PandaPushAnalyticPriorError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(GATE4,POLICY,TRAIN);before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate4_typed_transition_evidence_is_exact",r["gate4_evidence_identity"]==GATE4_ID)
 check("frozen_identification_policy_is_exact",r["policy_sha256"]==POLICY_SHA)
 check("exact_training_artifact_is_bound",r["training_artifact_sha256"]=="c180072e4c033417f262b0390d38695a2b71b6d19b6f6754cc92a6ab2efc9466")
 check("only_192_train_episodes_and_12288_transitions_are_used",r["training_episode_count"]==192 and r["training_transition_count"]==12288 and r["protected_role_artifacts_read"]==[])
 gain=np.asarray(r["parameters"]["diagonal_action_gain"]);ret=np.asarray(r["parameters"]["diagonal_velocity_retention"]);check("three_bounded_diagonal_action_gains_are_identified",gain.shape==(3,) and np.all((gain>=0)&(gain<=1.5)))
 check("three_bounded_diagonal_velocity_retentions_are_identified",ret.shape==(3,) and np.all((ret>=-.25)&(ret<=1.25)))
 check("prior_has_six_parameters_without_bias_or_cross_axis_terms",r["parameter_count"]==6 and r["bias_terms"]==0 and r["cross_axis_terms"]==0)
 check("eef_cube_goal_and_contact_equations_are_explicit",set(r["equations"])=={"eef_next","cube_position_next","cube_velocity_next","goal_next","contact_next"})
 check("input_and_residual_normalization_shapes_are_exact",len(r["normalization"]["input_mean"])==len(r["normalization"]["input_std"])==16 and len(r["normalization"]["residual_mean"])==len(r["normalization"]["residual_std"])==12 and min(r["normalization"]["input_std"])>=1e-8 and min(r["normalization"]["residual_std"])>=1e-8)
 metrics=r["training_metrics"];check("all_required_training_metrics_are_finite",set(metrics)=={"continuous_rmse","eef_position_rmse","cube_position_rmse","cube_velocity_rmse","goal_invariance_rmse","contact_accuracy","residual_target_scale"} and all(np.isfinite(list(metrics.values()))))
 check("goal_invariance_is_exact",metrics["goal_invariance_rmse"]==0.0)
 check("analytic_prior_is_nontrivial_and_contact_baseline_is_reported",metrics["continuous_rmse"]>0 and 0<=metrics["contact_accuracy"]<=1)
 with np.load(TRAIN,allow_pickle=False) as train:
  state=train["state"][:8];action=train["action"][:8];base,_=analytic_predict(state,action,gain,ret);changed,_=analytic_predict(state,action+np.array([1e-3,0,0]),gain,ret);check("action_intervention_changes_only_causal_eef_prediction_directly",np.all(changed[:,0]>base[:,0]) and np.array_equal(changed[:,1:],base[:,1:]))
 unsigned=dict(r);receipt=unsigned.pop("analytic_prior_receipt_id");check("complete_analytic_prior_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm665-g5-") as temporary:
  root=Path(temporary);out=root/"prior.json";run=subprocess.run([sys.executable,str(ROOT/"identify_panda_push_analytic_prior.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"policy.json";value=json.loads(POLICY.read_text());value["status"]="mutable";mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_and_mutations_fail_closed",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and refused(lambda:build(policy=mutated)))
 check("identification_opens_no_protected_targets_neural_training_or_authority",not r["calibration_targets_opened"] and not r["heldout_targets_opened"] and not r["stress_targets_opened"] and not r["neural_training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round665.panda-push-analytic-prior-evidence.v1","round":665,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate4_evidence_identity":GATE4_ID,"analytic_prior_receipt_id":receipt,"parameters":r["parameters"],"training_metrics":metrics,"protected_role_artifacts_read":[],"calibration_targets_opened":False,"heldout_targets_opened":False,"stress_targets_opened":False,"neural_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-665-panda-push-analytic-prior-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
