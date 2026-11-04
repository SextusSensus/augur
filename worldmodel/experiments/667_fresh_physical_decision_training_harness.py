from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-667-fresh-physical-decision-training-calibration.json";MODELS=ROOT/"data/round667-models";RECEIPT="31830c129fe2965bb58069fa29d953ad6b42b01ca4acbfb2c6d00a93878ffe71";GATE7_ID="8f48f8e12c1701f0c8cc5f17d74ff7139e2bf787f23c7d34e961d3a81c2aa266";EXPECTED={"bounded_gated_hybrid":"ca310f9aa3ec8462f594f76cb23ca373c9cc1a29fa39989bbc6a0e32d9b965bd","ungated_hybrid":"06a307f8a7c8bb3b1091ac0be8ef2e8875b50e496fd7dbc86aa379023a3dd862","learned_only":"2f5ed29ac44ee6586e0fc4673de577e4bc011458101b5ff8b17ba6151cdfb676","state_only":"6a7fc65898a40f24f522fe951715744742c9e07d65ea820b3e38ed49e8ae10ef"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 r=json.loads(RESULT.read_text());paths=tuple(MODELS/r["checkpoints"][name]["path"] for name in EXPECTED);linear=MODELS/r["linear_residual_artifact"]["path"];inputs=(RESULT,*paths,linear);before={str(p):sha(p) for p in inputs};checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate7_execution_authorization_is_exact",r["gate7_evidence_identity"]==GATE7_ID)
 check("training_calibration_receipt_is_exact",r["training_calibration_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("training_calibration_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("four_models_were_trained",r["models_trained"]==4 and set(r["checkpoints"])==set(EXPECTED))
 check("runtime_optimizer_total_is_exact",r["optimizer_steps_completed_runtime"]==4800)
 check("each_model_completed_1200_runtime_steps",all(r["training_losses"][name]["optimizer_steps_completed"]==1200 for name in EXPECTED))
 check("all_training_losses_decreased",all(r["training_losses"][name]["final_minibatch_total_loss"]<r["training_losses"][name]["first_minibatch_total_loss"] for name in EXPECTED))
 check("bounded_gate_is_finite_and_nontrivial",0<r["training_losses"]["bounded_gated_hybrid"]["final_minibatch_gate_mean"]<1)
 check("checkpoint_hashes_are_exact",{name:r["checkpoints"][name]["sha256"] for name in EXPECTED}==EXPECTED)
 check("checkpoint_files_match_certificates",all(sha(MODELS/r["checkpoints"][name]["path"])==EXPECTED[name] for name in EXPECTED))
 check("linear_baseline_is_content_addressed",sha(linear)==r["linear_residual_artifact"]["sha256"]=="9536e5c0e15318edfaa922d44165314951a2971f594bfcac38f759ee2b92fdaf")
 check("all_checkpoints_preceded_calibration",r["checkpoint_hashes_finalized_before_calibration"])
 check("calibration_commitment_and_coverage_are_valid",r["calibration"]["target_commitment"]=="d3d4667eafaf4fc39e881230666814fa56c3e4d3a45b1bcd31fd04d1d8b4a512" and r["calibration"]["episode_count"]==48 and r["calibration"]["empirical_episode_coverage"]>=.9)
 check("no_retry_or_checkpoint_selection_occurred",r["retry_count"]==0 and not r["checkpoint_selection_performed"])
 check("only_calibration_is_open_and_no_authority_exists",r["calibration_targets_opened"] and not r["prediction_heldout_targets_opened"] and not r["stress_targets_opened"] and not r["model_selections_executed"] and not r["decision_outcomes_materialized"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g8-") as temp:
  root=Path(temp);models=root/MODELS.name;result=root/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"train_and_calibrate_fresh_physical_decision.py"),"--output-dir",str(models),"--output",str(result)],cwd=ROOT,capture_output=True,text=True,timeout=180);check("full_training_replay_is_byte_identical_and_inputs_immutable",run.returncode==0 and result.read_bytes()==RESULT.read_bytes() and all((models/path.name).read_bytes()==path.read_bytes() for path in (*paths,linear)) and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-training-evidence.v1","round":667,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"training_calibration_receipt_id":RECEIPT,"optimizer_steps_completed_runtime":4800,"calibration_empirical_episode_coverage":r["calibration"]["empirical_episode_coverage"],"calibration_targets_opened":True,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-training-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
