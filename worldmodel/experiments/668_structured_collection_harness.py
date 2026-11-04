from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_collection import verify
from src.fresh_physical_decision_collection import verify_fresh_physical_decision_dataset
from src.variable_scene_reasoning_contract import canonical
GATE3=ROOT/"data/round-668-seed-role-commitment-evidence.json";ROLES=ROOT/"data/round-668-seed-role-commitment.json";POLICY=ROOT/"specs/round668_gate4_structured_collection_policy.json";DATASET=ROOT/"data/round-668-feasible-robust-decision-trajectories.npz";MANIFEST=ROOT/"data/round-668-feasible-robust-decision-dataset-manifest.json"
POLICY_SHA="c5d78f725379a22baeda78701aac84d012091b07b9a9fa3d7d511be029114b85";DATASET_SHA="79e3f5765a70673e1949bba066e381630358e929c06cbb8b8bc41f06aafe2374";RECEIPT="8c76aa0d01dfdbd1aaecebdf013051d48a9d9b8c758f472254a008504fab4777"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 result=verify(POLICY,DATASET,MANIFEST);inputs=(GATE3,ROLES,POLICY,DATASET,MANIFEST);before={str(p):sha(p) for p in inputs};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate3_lineage_is_exact",result["gate3_evidence_identity"]=="d061738954aa183c336815d04df3220479f2f77fbb4beb3d0c0b728d53b016cf")
 check("collection_policy_is_exact",result["collection_policy_sha256"]==sha(POLICY)==POLICY_SHA)
 check("dataset_archive_is_exact",result["dataset_sha256"]==sha(DATASET)==DATASET_SHA and result["dataset_bytes"]==3266957)
 check("dataset_receipt_is_exact",result["dataset_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("dataset_receipt_id");check("manifest_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("seven_array_certificates_are_complete",len(result["array_certificates"])==7)
 check("state_and_action_shapes_are_exact",result["array_certificates"]["state"]["shape"]==[576,81,13] and result["array_certificates"]["action"]["shape"]==[576,80,3])
 check("episode_transition_and_seed_counts_are_exact",result["episode_count"]==576 and result["transition_count"]==46080 and result["seed_first"]==668100 and result["seed_last"]==668675)
 check("every_episode_has_contact",result["quality"]["contact_episode_count"]==576 and result["quality"]["contact_episode_fraction"]==1.)
 check("every_episode_moves_beyond_threshold",result["quality"]["moved_episode_count"]==576 and result["quality"]["moved_episode_fraction"]==1.)
 check("reset_and_displacement_quality_are_bounded",result["quality"]["median_cube_displacement_metres"]>=.04 and result["quality"]["maximum_cube_displacement_metres"]<.20 and result["quality"]["maximum_initial_cube_position_error_metres"]<=.0005)
 check("all_three_segments_are_complete",result["segment_quality"]["train"]["terminal_count"]==256 and result["segment_quality"]["protected_nominal"]["terminal_count"]==256 and result["segment_quality"]["stress"]["terminal_count"]==64)
 check("collection_is_structured_and_nonvisual",result["structured_nonvisual_only"] and not result["rendering_performed"])
 check("protected_targets_are_materialized_but_unopened",result["protected_targets_materialized"] and not any(result[n] for n in ("calibration_targets_opened","prediction_heldout_targets_opened","decision_heldout_targets_opened","stress_targets_opened")))
 check("no_training_inference_or_authority_occurred",not any(result[n] for n in ("training_performed","inference_performed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 old=verify_fresh_physical_decision_dataset(ROOT/"specs/round667_gate3_structured_collection_policy.json",ROOT/"data/round-667-fresh-physical-decision-trajectories.npz",ROOT/"data/round-667-fresh-physical-decision-dataset-manifest.json")
 with tempfile.TemporaryDirectory(prefix="wm668-g4-") as directory:
  root=Path(directory);dataset=root/DATASET.name;manifest=root/MANIFEST.name;run=subprocess.run([sys.executable,str(ROOT/"collect_feasible_robust_decision_dataset.py"),"--dataset",str(dataset),"--manifest",str(manifest)],cwd=ROOT,capture_output=True,text=True,timeout=420);check("full_recollection_is_byte_identical_inputs_immutable_and_round667_compatible",old["dataset_sha256"]=="91e825d2d06c464c520837a909bd5aacaa6f2de03893f67fb3f928ce37bb3700" and run.returncode==0 and dataset.read_bytes()==DATASET.read_bytes() and manifest.read_bytes()==MANIFEST.read_bytes() and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round668.structured-collection-evidence.v1","round":668,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"dataset_receipt_id":RECEIPT,"episode_count":576,"transition_count":46080,"protected_targets_materialized":True,"protected_targets_opened":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-structured-collection-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
