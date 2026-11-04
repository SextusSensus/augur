from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_panda_heldout_collection import verify_fresh_panda_heldout
from src.variable_scene_reasoning_contract import canonical
GATE1=ROOT/"data/round-666-fresh-panda-campaign-reset-evidence.json";POLICY=ROOT/"specs/round666_gate2_fresh_heldout_collection_policy.json";DATASET=ROOT/"data/round-666-fresh-heldout-trajectories.npz";MANIFEST=ROOT/"data/round-666-fresh-heldout-dataset-manifest.json";GATE1_ID="feda10460b0ac9e55a9eaaadc32acb6ef1cd5d1019d66f653ebfa88437ad456b";POLICY_SHA="fcbd4a457a21d893d5b6fdb410d9f438b36b7d88018d266550c77b432b3d677b"
def main()->int:
 inputs=(GATE1,POLICY,DATASET,MANIFEST);before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=verify_fresh_panda_heldout(GATE1,POLICY,DATASET,MANIFEST);checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate1_fresh_campaign_evidence_is_exact",r["gate1_evidence_identity"]==GATE1_ID)
 check("frozen_collection_policy_is_exact",r["policy_sha256"]==POLICY_SHA)
 check("fresh_archive_is_content_addressed",r["dataset_bytes"]==233517 and r["dataset_sha256"]=="cd2dd0344d83c7e37264efaecac1e09b0c76b2f4d0eedcbb42297c0fd90df171")
 check("seven_array_certificates_are_complete",len(r["array_certificates"])==7)
 check("state_shape_is_48_by_65_by_13",r["array_certificates"]["state"]["shape"]==[48,65,13])
 check("action_shape_is_48_by_64_by_3",r["array_certificates"]["action"]["shape"]==[48,64,3])
 check("seed_range_is_exact",r["seed_first"]==666000 and r["seed_last"]==666047)
 check("episode_and_transition_counts_are_exact",r["episode_count"]==48 and r["transition_count"]==3072)
 check("all_fresh_episodes_have_contact",r["quality"]["contact_episode_count"]==48 and r["quality"]["contact_episode_fraction"]==1.0)
 check("all_fresh_episodes_move_beyond_threshold",r["quality"]["moved_episode_count"]==48 and r["quality"]["moved_episode_fraction"]==1.0)
 check("median_and_maximum_displacement_are_bounded",r["quality"]["median_cube_displacement_metres"]>=0.04 and r["quality"]["maximum_cube_displacement_metres"]<0.18)
 check("reset_error_is_below_threshold",r["quality"]["maximum_initial_cube_position_error_metres"]<=0.0005)
 check("one_terminal_per_episode_is_present",r["quality"]["terminal_count"]==48)
 check("collection_is_structured_and_nonvisual",not r["visual_observations"] and not r["rendering_performed"])
 unsigned=dict(r);receipt=unsigned.pop("fresh_heldout_dataset_receipt_id");check("complete_manifest_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm666-g2-") as temporary:
  root=Path(temporary);dataset=root/"round-666-fresh-heldout-trajectories.npz";manifest=root/"manifest.json";run=subprocess.run([sys.executable,str(ROOT/"collect_fresh_panda_heldout.py"),"--dataset",str(dataset),"--manifest",str(manifest)],cwd=ROOT,capture_output=True,text=True,timeout=120);check("full_recollection_is_byte_identical_inputs_immutable_and_targets_closed",run.returncode==0 and dataset.read_bytes()==DATASET.read_bytes() and json.loads(manifest.read_text())==r and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and not r["heldout_targets_opened"] and not r["inference_executed"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round666.fresh-panda-heldout-collection-evidence.v1","round":666,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate1_evidence_identity":GATE1_ID,"fresh_heldout_dataset_receipt_id":receipt,"dataset_sha256":r["dataset_sha256"],"episode_count":48,"transition_count":3072,"heldout_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-666-fresh-panda-heldout-collection-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
