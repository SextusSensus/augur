from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE8=ROOT/"data/round-668-training-execution-authorization-evidence.json";RESULT=ROOT/"data/round-668-vector-gated-ensemble-training-calibration.json";CHECKPOINTS=ROOT/"data/round668-checkpoints";RECEIPT="9f4e7ca34cc04a2605c549bc6ee37480d4152f08e9e0cbaedd08b0609f95f5a5"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 result=json.loads(RESULT.read_text());artifacts=tuple(CHECKPOINTS/item["path"] for family in result["checkpoints"].values() for item in family);inputs=(GATE8,RESULT,*artifacts);before={str(p):sha(p) for p in inputs};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate8_authorization_is_exact",result["gate8_evidence_identity"]=="85fee2ff848b0a323316c73547ac66785fddc19b2aa1a54a0ed3ef7076fb8072")
 check("training_receipt_is_exact",result["training_calibration_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("training_calibration_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("five_families_and_fifteen_members_are_present",result["model_family_count"]==5 and result["ensemble_member_count"]==15 and sum(len(value) for value in result["checkpoints"].values())==15)
 check("runtime_optimizer_budget_is_exact",result["optimizer_steps_completed_runtime"]==15000 and all(row["optimizer_steps_completed"]==1000 for family in result["training_losses"].values() for row in family))
 check("all_fifteen_final_losses_improve",all(row["final_minibatch_total_loss"]<row["first_minibatch_total_loss"] for family in result["training_losses"].values() for row in family))
 check("all_losses_and_log_variances_are_finite",all(abs(float(row[key]))<1e100 for family in result["training_losses"].values() for row in family for key in ("first_minibatch_total_loss","final_minibatch_total_loss","final_minibatch_mean_log_variance")))
 vector=result["training_losses"]["vector_gated_hybrid"];check("vector_gate_remains_bounded_and_nontrivial",all(0.05<row["final_minibatch_gate_mean"]<.95 for row in vector))
 scalar=result["training_losses"]["scalar_gated_hybrid"];check("scalar_gate_remains_bounded_and_nontrivial",all(0.05<row["final_minibatch_gate_mean"]<.95 for row in scalar))
 check("all_checkpoint_hashes_are_exact",all(sha(CHECKPOINTS/item["path"])==item["sha256"] for family in result["checkpoints"].values() for item in family))
 check("all_checkpoints_preceded_calibration",result["checkpoint_hashes_finalized_before_calibration"])
 calibration=result["calibration"];check("calibration_population_rank_and_coverage_are_valid",calibration["episode_count"]==64 and calibration["finite_sample_rank"]==59 and calibration["empirical_episode_coverage"]==.921875)
 check("calibration_outputs_are_finite_positive",calibration["conformal_multiplier"]>0 and calibration["abstention_radius_threshold"]>0)
 check("no_retry_or_checkpoint_selection_occurred",result["retry_count"]==0 and not result["checkpoint_selection_performed"])
 check("only_calibration_is_open_and_no_authority_exists",result["calibration_targets_opened"] and not any(result[n] for n in ("prediction_heldout_targets_opened","stress_targets_opened","model_selections_executed","decision_outcomes_materialized","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g9-") as directory:
  root=Path(directory);outdir=root/CHECKPOINTS.name;output=root/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"train_and_calibrate_feasible_robust_decision.py"),"--output-dir",str(outdir),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=900);check("full_training_and_calibration_replay_is_byte_identical_and_inputs_immutable",run.returncode==0 and output.read_bytes()==RESULT.read_bytes() and all((outdir/path.name).read_bytes()==path.read_bytes() for path in artifacts) and before=={str(p):sha(p) for p in inputs})
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.vector-gated-ensemble-training-evidence.v1","round":668,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"training_calibration_receipt_id":RECEIPT,"ensemble_member_count":15,"optimizer_steps_completed_runtime":15000,"calibration_targets_opened":True,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-vector-gated-ensemble-training-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
