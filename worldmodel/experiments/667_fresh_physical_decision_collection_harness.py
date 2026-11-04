from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_physical_decision_collection import verify_fresh_physical_decision_dataset
from src.variable_scene_reasoning_contract import canonical
GATE2=ROOT/"data/round-667-fresh-physical-decision-seed-role-evidence.json";ROLES=ROOT/"data/round-667-fresh-physical-decision-seed-role-commitment.json";POLICY=ROOT/"specs/round667_gate3_structured_collection_policy.json";DATASET=ROOT/"data/round-667-fresh-physical-decision-trajectories.npz";MANIFEST=ROOT/"data/round-667-fresh-physical-decision-dataset-manifest.json";POLICY_SHA="dadd2697d347bb03317da27d8695320186a0984f5ec3c66035f64a9a3a4609a2";DATASET_SHA="91e825d2d06c464c520837a909bd5aacaa6f2de03893f67fb3f928ce37bb3700";RECEIPT="7e49bb76deaaedda4d2c2cf54032ddda799347625c88469366e8a5a0f2cbc284"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 inputs=(GATE2,ROLES,POLICY,DATASET,MANIFEST);before={str(p):sha(p) for p in inputs};r=verify_fresh_physical_decision_dataset(POLICY,DATASET,MANIFEST);checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate2_seed_role_evidence_is_exact",r["gate2_evidence_identity"]=="5765ea76186f3bca527aba9b5766284505e814582476a1878b6c8325ce72f7b0")
 check("frozen_collection_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("dataset_archive_is_exact",r["dataset_sha256"]==sha(DATASET)==DATASET_SHA and r["dataset_bytes"]==1921053)
 check("dataset_receipt_is_exact",r["dataset_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("dataset_receipt_id");check("complete_manifest_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("seven_array_certificates_are_complete",len(r["array_certificates"])==7)
 check("state_and_action_shapes_are_exact",r["array_certificates"]["state"]["shape"]==[400,65,13] and r["array_certificates"]["action"]["shape"]==[400,64,3])
 check("episode_transition_and_seed_counts_are_exact",r["episode_count"]==400 and r["transition_count"]==25600 and r["seed_first"]==667000 and r["seed_last"]==667399)
 check("every_episode_has_contact",r["quality"]["contact_episode_count"]==400 and r["quality"]["contact_episode_fraction"]==1.0)
 check("every_episode_moves_beyond_threshold",r["quality"]["moved_episode_count"]==400 and r["quality"]["moved_episode_fraction"]==1.0)
 check("displacement_and_reset_quality_are_bounded",r["quality"]["median_cube_displacement_metres"]>=.04 and r["quality"]["maximum_cube_displacement_metres"]<.18 and r["quality"]["maximum_initial_cube_position_error_metres"]<=.0005)
 check("nominal_and_stress_segments_are_complete",r["segment_quality"]["nominal"]["terminal_count"]==368 and r["segment_quality"]["stress"]["terminal_count"]==32)
 check("collection_is_structured_and_nonvisual",r["structured_nonvisual_only"] and not r["rendering_performed"])
 check("protected_targets_are_materialized_but_unopened",r["protected_targets_materialized"] and not r["calibration_targets_opened"] and not r["prediction_heldout_targets_opened"] and not r["decision_heldout_targets_opened"] and not r["stress_targets_opened"])
 check("no_training_inference_or_authority_occurred",not r["training_executed"] and not r["inference_executed"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g3-") as temp:
  root=Path(temp);dataset=root/DATASET.name;manifest=root/MANIFEST.name;run=subprocess.run([sys.executable,str(ROOT/"collect_fresh_physical_decision_dataset.py"),"--dataset",str(dataset),"--manifest",str(manifest)],cwd=ROOT,capture_output=True,text=True,timeout=240);check("full_recollection_is_byte_identical_and_inputs_immutable",run.returncode==0 and dataset.read_bytes()==DATASET.read_bytes() and manifest.read_bytes()==MANIFEST.read_bytes() and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-collection-evidence.v1","round":667,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"dataset_receipt_id":RECEIPT,"episode_count":400,"transition_count":25600,"protected_targets_materialized":True,"protected_targets_opened":False,"training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-collection-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
