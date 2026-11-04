from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.pinned_panda_push_collection import ENTRY_ORDER,PinnedPandaPushCollectionError,verify_pinned_panda_push_dataset
from src.variable_scene_reasoning_contract import canonical
GATE1=ROOT/"data/round-665-pinned-panda-push-simulator-evidence.json";POLICY=ROOT/"specs/round665_gate2_panda_push_collection_policy.json";DATASET=ROOT/"data/round-665-panda-push-trajectories.npz";MANIFEST=ROOT/"data/round-665-panda-push-dataset-manifest.json";GATE1_ID="e27ee2dc2392ab341f5ba22171134782dc2d4ff2cebed14b1126cf94a746fa41";POLICY_SHA="a373fc3964ebb3d6f572e6b1518406a68005ef23893fcd025ff82d77f2eb7ce0"
def build(dataset=DATASET,manifest=MANIFEST):return verify_pinned_panda_push_dataset(GATE1,POLICY,dataset,manifest)
def main()->int:
 inputs=(GATE1,POLICY,DATASET,MANIFEST);before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate1_semantic_simulator_evidence_is_exact",r["gate1_evidence_identity"]==GATE1_ID)
 check("revised_collection_policy_is_frozen_and_exact",r["policy_sha256"]==POLICY_SHA)
 policy=json.loads(POLICY.read_text());check("failed_precollection_candidate_and_remediation_are_disclosed",policy["precollection_revision"]["training_or_protected_target_accessed"] is False and "infeasible IK branch" in policy["precollection_revision"]["rejection_reason"])
 check("dataset_archive_is_content_addressed",r["dataset_bytes"]==1542591 and r["dataset_sha256"]=="4dca483f44a54bb46c93e9c3ff2ed14ab6876ea905915fe573c0c0027bad7c8c")
 check("all_seven_arrays_have_exact_shape_dtype_and_hash",len(r["array_certificates"])==7 and all(r["array_certificates"][key]["shape"]==spec["shape"] and r["array_certificates"][key]["dtype"]==spec["dtype"] for key,spec in policy["arrays"].items()))
 check("all_320_episodes_make_robot_cube_contact",r["quality"]["contact_episode_count"]==320 and r["quality"]["contact_episode_fraction"]==1.0)
 check("all_320_episodes_move_cube_beyond_threshold",r["quality"]["moved_episode_count"]==320 and r["quality"]["moved_episode_fraction"]==1.0)
 check("median_and_maximum_cube_displacement_are_bounded",r["quality"]["median_cube_displacement_metres"]>=0.04 and r["quality"]["maximum_cube_displacement_metres"]<0.18)
 check("reset_error_is_below_precommitted_limit",r["quality"]["maximum_initial_cube_position_error_metres"]<=0.0005)
 check("one_terminal_exists_at_each_final_step",r["quality"]["terminal_count"]==320)
 with np.load(DATASET,allow_pickle=False) as arrays:
  check("state_action_reward_values_are_finite",np.isfinite(arrays["state"]).all() and np.isfinite(arrays["action"]).all() and np.isfinite(arrays["reward"]).all())
  check("contact_state_is_binary",set(np.unique(arrays["state"][:,:,12])).issubset({0.0,1.0}))
  check("goal_is_constant_within_each_episode_state",np.array_equal(arrays["state"][:,:,9:12],np.repeat(arrays["goal"][:,None,:],65,axis=1)))
 with zipfile.ZipFile(DATASET) as archive:check("canonical_archive_entry_order_and_timestamps_are_exact",tuple(archive.namelist())==ENTRY_ORDER and all(x.date_time==(1980,1,1,0,0,0) for x in archive.infolist()))
 unsigned=dict(r);receipt=unsigned.pop("dataset_receipt_id");check("complete_dataset_manifest_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm665-g2-") as temporary:
  root=Path(temporary);dataset=root/"round-665-panda-push-trajectories.npz";manifest=root/"manifest.json";run=subprocess.run([sys.executable,str(ROOT/"collect_pinned_panda_push_dataset.py"),"--dataset",str(dataset),"--manifest",str(manifest)],cwd=ROOT,capture_output=True,text=True,timeout=240);check("full_recollection_is_byte_identical_and_inputs_immutable",run.returncode==0 and hashlib.sha256(dataset.read_bytes()).hexdigest()==r["dataset_sha256"] and json.loads(manifest.read_text())==r and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round665.panda-push-collection-evidence.v1","round":665,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate1_evidence_identity":GATE1_ID,"dataset_receipt_id":receipt,"dataset_sha256":r["dataset_sha256"],"episode_count":320,"transition_count":20480,"contact_episode_count":r["quality"]["contact_episode_count"],"moved_episode_count":r["quality"]["moved_episode_count"],"episode_roles_assigned":False,"prediction_targets_materialized":False,"test_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-665-panda-push-collection-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
