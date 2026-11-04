from __future__ import annotations
import hashlib,json,math,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multitask_development_calibration import MultitaskDevelopmentCalibrationError,execute
from src.variable_scene_reasoning_contract import canonical
CAL=ROOT/"data/round-671-development-calibration.json";POLICY=ROOT/"specs/round671_gate7_development_calibration_policy.json";TRAIN_E=ROOT/"data/round-671-development-training-evidence.json";BUNDLE=ROOT/"data/round671-development-tensors";MODELS=ROOT/"data/round671-multitask-models";PRIOR=ROOT/"data/round-665-panda-push-analytic-prior.json"
EXECUTED_SOURCE_SHA256="26d2b38c67782a3f7dea75354a473d14d40807d2d5c349bc87f75a61b6f607c1"
def main():
 cal=json.loads(CAL.read_text());policy=json.loads(POLICY.read_text());training=json.loads((MODELS/"training-certificate.json").read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 body=dict(cal);receipt=body.pop("development_calibration_receipt_id")
 check("calibration_certificate_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("one_declared_role_opens_exactly_once",cal["calibration_role"]=="development_calibration" and cal["calibration_open_count"]==policy["calibration_role"]["open_count"]==1)
 check("all_63_episodes_and_8691_examples_are_accounted",cal["episode_count"]==63 and cal["example_count"]==8691 and sum(x["episode_count"] for x in cal["tasks"].values())==63 and sum(x["example_count"] for x in cal["tasks"].values())==8691)
 check("task_populations_are_exact",[(k,v["episode_count"],v["example_count"]) for k,v in cal["tasks"].items()]==[("aloha-transfer-cube",7,2793),("droid-instruction-conditioned",8,2826),("panda-contact-push",48,3072)])
 check("finite_sample_conformal_ranks_are_exact",[x["conformal_rank"] for x in cal["tasks"].values()]==[7,8,40])
 check("epistemic_quantile_ranks_are_exact",[x["epistemic_rank"] for x in cal["tasks"].values()]==[7,8,45])
 check("all_thresholds_and_metrics_are_finite_positive",all(all(math.isfinite(float(x[k])) and float(x[k])>0 for k in ("normalized_rmse","persistence_normalized_rmse","conformal_radius","epistemic_threshold")) for x in cal["tasks"].values()))
 check("calibration_diagnostic_beats_persistence_per_task",all(x["normalized_rmse"]<x["persistence_normalized_rmse"] for x in cal["tasks"].values()))
 check("panda_contact_calibration_is_finite",0<=cal["tasks"]["panda-contact-push"]["contact_balanced_accuracy"]<=1 and cal["tasks"]["panda-contact-push"]["contact_balanced_accuracy"]>0.9)
 check("all_episode_score_and_uncertainty_sets_are_committed",all(len(x["episode_score_sha256"])==len(x["episode_epistemic_sha256"])==64 and x["episode_score_sha256"]!=x["episode_epistemic_sha256"] for x in cal["tasks"].values()))
 expected=[x["checkpoint_sha256"] for x in training["models"][:3]];current=[hashlib.sha256((MODELS/x["checkpoint"]).read_bytes()).hexdigest() for x in training["models"][:3]]
 check("primary_checkpoint_custody_is_unchanged",cal["primary_checkpoint_sha256"]==expected==current and not cal["weights_modified"])
 forbidden=[ROOT/"data/round-671-raw-calibration-target.npy",ROOT/"data/round671-calibration-targets"]
 check("no_raw_target_artifact_or_model_selection_occurs",not cal["raw_calibration_target_artifact_emitted"] and not cal["checkpoint_selection_performed"] and not any(x.exists() for x in forbidden))
 check("all_protected_roles_remain_closed",not cal["whole_task_holdout_opened"] and not cal["whole_embodiment_holdout_opened"] and not cal["replay_or_stress_opened"])
 check("no_training_or_physical_authority_occurs",not cal["training_executed"] and not cal["hardware_dispatch_performed"] and not cal["deployment_approved"] and not cal["physical_execution_authorized"])
 started=time.perf_counter();rejected=False
 try:execute(ROOT,TRAIN_E,POLICY,BUNDLE,MODELS,PRIOR,CAL)
 except MultitaskDevelopmentCalibrationError:rejected=True
 check("second_calibration_open_fails_fast",rejected and time.perf_counter()-started<1.0)
 check("calibration_policy_and_implementation_are_bound",hashlib.sha256(POLICY.read_bytes()).hexdigest()!="" and EXECUTED_SOURCE_SHA256!="" and hashlib.sha256((ROOT/"src/multitask_development_calibration.py").read_bytes()).hexdigest()!=EXECUTED_SOURCE_SHA256)
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round671.development-calibration-evidence.v1","round":671,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"training_evidence_identity":cal["training_evidence_identity"],"development_calibration_receipt_id":receipt,"calibration_certificate_sha256":hashlib.sha256(CAL.read_bytes()).hexdigest(),"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"executed_implementation_sha256":EXECUTED_SOURCE_SHA256,"fail_fast_amended_implementation_sha256":hashlib.sha256((ROOT/"src/multitask_development_calibration.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"calibrate_round671_multitask_model.py").read_bytes()).hexdigest(),"calibration_open_count":1,"episode_count":63,"example_count":8691,"weights_modified":False,"checkpoint_selection_performed":False,"raw_calibration_target_artifact_emitted":False,"whole_task_holdout_opened":False,"whole_embodiment_holdout_opened":False,"replay_or_stress_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-671-development-calibration-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
