from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE4=ROOT/"data/round-668-structured-collection-evidence.json";DATASET_MANIFEST=ROOT/"data/round-668-feasible-robust-decision-dataset-manifest.json";POLICY=ROOT/"specs/round668_gate5_typed_materialization_policy.json";DATASET=ROOT/"data/round-668-feasible-robust-decision-trajectories.npz";OUTDIR=ROOT/"data/round668-typed";MANIFEST=ROOT/"data/round-668-typed-materialization-manifest.json"
POLICY_SHA="e486769ecf1289e89c9113bdc2f0c744fdba694aa8cf4bccf6312d446c8579f5";RECEIPT="2a81e57990f2516ef827c509c0d21aebda858e3984e46c86952c8bc7089816df"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 result=json.loads(MANIFEST.read_text());artifacts=tuple(OUTDIR/item["path"] for item in result["artifacts"].values());inputs=(GATE4,DATASET_MANIFEST,POLICY,DATASET,MANIFEST,*artifacts);before={str(p):sha(p) for p in inputs};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate4_lineage_is_exact",result["gate4_evidence_identity"]=="cdc204378acd85223ef830baf5e29a81907d4cd018c2ec7e550345542f37d364")
 check("typed_policy_is_exact",result["typed_policy_sha256"]==sha(POLICY)==POLICY_SHA)
 check("typed_receipt_is_exact",result["typed_materialization_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("typed_materialization_receipt_id");check("manifest_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("all_five_artifacts_are_content_addressed",len(artifacts)==5 and all(sha(OUTDIR/item["path"])==item["sha256"] for item in result["artifacts"].values()))
 train=result["artifacts"]["train_transitions"]["arrays"];check("train_transition_tensor_is_exact",result["train_transition_count"]==20480 and train["state"]["shape"]==[20480,13] and train["action"]["shape"]==[20480,3])
 check("role_episode_counts_are_exact",result["role_episode_counts"]=={"train":256,"calibration":64,"prediction_heldout":96,"decision_heldout":96,"stress":64})
 check("prediction_horizons_are_exact",result["prediction_horizons"]==[1,5,10,20])
 check("calibration_inputs_have_64_by_61_windows",result["artifacts"]["calibration_inputs"]["arrays"]["initial_state"]["shape"]==[3904,13])
 check("heldout_inputs_have_96_by_61_windows",result["artifacts"]["prediction_heldout_inputs"]["arrays"]["initial_state"]["shape"]==[5856,13])
 check("stress_inputs_have_64_by_61_windows",result["artifacts"]["stress_inputs"]["arrays"]["initial_state"]["shape"]==[3904,13])
 decision=result["artifacts"]["decision_inputs"]["arrays"];check("decision_inputs_have_96_scenes_16_candidates_80_steps",decision["decision_state"]["shape"]==[96,13] and decision["replay_prefix"]["shape"]==[96,12,3] and decision["candidate_action_sequences"]["shape"]==[96,16,80,3])
 check("protected_target_commitments_are_exact",result["protected_target_commitments"]=={"calibration":"139366c8460fdaf14b39dd7377f50c17524229dc96ea983d9a087154ebc302d3","prediction_heldout":"09cceb63e4c04db56fa8069e3e2004e747e47dc6ba26ebba675e9602b3bf487d","stress":"9088da5baf6307cdf1a814d7aa90700b794156c52aac75bcf2381a82ec2f93f6"})
 check("decision_input_commitment_is_exact",result["decision_input_commitment"]=="a47c5716ef14069f0b881e66985a68d4d93a20bd823f05b70675f0150ca4c318")
 check("protected_targets_outcomes_and_authority_are_closed",result["decision_inputs_opened"] and not any(result[n] for n in ("decision_outcomes_materialized","calibration_targets_opened","prediction_heldout_targets_opened","decision_outcomes_opened","stress_targets_opened","training_performed","inference_performed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g5-") as directory:
  root=Path(directory);outdir=root/OUTDIR.name;manifest=root/MANIFEST.name;run=subprocess.run([sys.executable,str(ROOT/"materialize_feasible_robust_decision_tensors.py"),"--output-dir",str(outdir),"--output",str(manifest)],cwd=ROOT,capture_output=True,text=True,timeout=120);check("full_rematerialization_is_byte_identical_and_inputs_immutable",run.returncode==0 and manifest.read_bytes()==MANIFEST.read_bytes() and all((outdir/path.name).read_bytes()==path.read_bytes() for path in artifacts) and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round668.typed-materialization-evidence.v1","round":668,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"typed_materialization_receipt_id":RECEIPT,"train_transition_count":20480,"decision_scene_count":96,"decision_candidate_count":16,"decision_horizon_steps":80,"protected_targets_opened":False,"decision_outcomes_materialized":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-typed-materialization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
