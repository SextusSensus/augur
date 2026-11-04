from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE3=ROOT/"data/round-667-fresh-physical-decision-collection-evidence.json";DATASET_MANIFEST=ROOT/"data/round-667-fresh-physical-decision-dataset-manifest.json";POLICY=ROOT/"specs/round667_gate4_typed_materialization_policy.json";DATASET=ROOT/"data/round-667-fresh-physical-decision-trajectories.npz";OUTDIR=ROOT/"data/round667-typed";MANIFEST=ROOT/"data/round-667-fresh-physical-decision-typed-manifest.json";POLICY_SHA="357fff5ddbf5830b2931ad357950c820bc628450d4b1f10bd6e4297607a96486";RECEIPT="fdb8dd05c5455f307e348710185a3fed6c7e3de85ca5db2cb2f2a561e1a9aa1e"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 r=json.loads(MANIFEST.read_text());artifacts=tuple(OUTDIR/v["path"] for v in r["artifacts"].values());inputs=(GATE3,DATASET_MANIFEST,POLICY,DATASET,MANIFEST,*artifacts);before={str(p):sha(p) for p in inputs};checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate3_collection_evidence_is_exact",r["gate3_evidence_identity"]=="a27f7ef6182c07511c4032b100c29c65b73c7037c880368fa815ff43a3e048a2")
 check("frozen_typed_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("typed_materialization_receipt_is_exact",r["typed_materialization_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("typed_materialization_receipt_id");check("complete_manifest_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("all_five_artifacts_are_content_addressed",len(artifacts)==5 and all(sha(OUTDIR/v["path"])==v["sha256"] for v in r["artifacts"].values()))
 check("train_transition_tensor_is_exact",r["train_transition_count"]==12288 and r["artifacts"]["train_transitions"]["arrays"]["state"]["shape"]==[12288,13] and r["artifacts"]["train_transitions"]["arrays"]["action"]["shape"]==[12288,3])
 check("role_episode_counts_are_exact",r["role_episode_counts"]=={"train":192,"calibration":48,"prediction_heldout":64,"decision_heldout":64,"stress":32})
 check("calibration_inputs_are_48_by_55_windows",r["artifacts"]["calibration_inputs"]["arrays"]["initial_state"]["shape"]==[2640,13])
 check("prediction_heldout_inputs_are_64_by_55_windows",r["artifacts"]["prediction_heldout_inputs"]["arrays"]["initial_state"]["shape"]==[3520,13])
 check("stress_inputs_are_32_by_55_windows",r["artifacts"]["stress_inputs"]["arrays"]["initial_state"]["shape"]==[1760,13])
 d=r["artifacts"]["decision_inputs"]["arrays"];check("decision_inputs_have_64_scenes_nine_candidates_ten_steps",d["decision_state"]["shape"]==[64,13] and d["replay_prefix"]["shape"]==[64,12,3] and d["candidate_action_sequences"]["shape"]==[64,9,10,3])
 check("three_prediction_target_commitments_are_exact",r["protected_target_commitments"]=={"calibration":"d3d4667eafaf4fc39e881230666814fa56c3e4d3a45b1bcd31fd04d1d8b4a512","prediction_heldout":"c0111c11da324533b5a66f7c0668d69e95c80c4e481f5077973200fd0dfb8ee2","stress":"ebcba2ea9db5f4f1a1ba529d861a4cfd87dfb05ccd7e5832203c37c03ba64b60"})
 check("decision_input_commitment_is_exact",r["decision_input_commitment"]=="02892c08294fd50608bd21f237d1e42aafbf51f0232543a9e97f5b8a1eb7284e")
 check("decision_outcomes_do_not_exist",r["decision_inputs_opened"] and not r["decision_outcomes_materialized"] and not r["decision_outcomes_opened"])
 check("protected_targets_training_inference_and_authority_are_closed",not r["calibration_targets_opened"] and not r["prediction_heldout_targets_opened"] and not r["stress_targets_opened"] and not r["training_executed"] and not r["inference_executed"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g4-") as temp:
  root=Path(temp);outdir=root/OUTDIR.name;manifest=root/MANIFEST.name;run=subprocess.run([sys.executable,str(ROOT/"materialize_fresh_physical_decision_tensors.py"),"--output-dir",str(outdir),"--output",str(manifest)],cwd=ROOT,capture_output=True,text=True,timeout=120);check("full_rematerialization_is_byte_identical_and_inputs_immutable",run.returncode==0 and manifest.read_bytes()==MANIFEST.read_bytes() and all((outdir/path.name).read_bytes()==path.read_bytes() for path in artifacts) and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-typed-materialization-evidence.v1","round":667,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"typed_materialization_receipt_id":RECEIPT,"train_transition_count":12288,"decision_scene_count":64,"decision_candidate_count":9,"protected_targets_opened":False,"decision_outcomes_materialized":False,"training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-typed-materialization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
