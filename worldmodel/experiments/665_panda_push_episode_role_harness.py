from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.panda_push_episode_roles import PandaPushEpisodeRoleError,commit_panda_push_episode_roles
from src.variable_scene_reasoning_contract import canonical
GATE2=ROOT/"data/round-665-panda-push-collection-evidence.json";POLICY=ROOT/"specs/round665_gate3_panda_push_episode_role_policy.json";DATASET=ROOT/"data/round-665-panda-push-trajectories.npz";GATE2_ID="a4e49141cd43d333cf80da5e8047f27ae43beaa25d8ab259013b51711d0e3ca0";POLICY_SHA="5bd124d3565c414a60d5d7d876a601ec296b9b171d6db0fbe68d2f3de79233c9"
def build(gate2=GATE2,policy=POLICY,dataset=DATASET):return commit_panda_push_episode_roles(gate2,policy,dataset)
def refused(fn):
 try:fn();return False
 except (PandaPushEpisodeRoleError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(GATE2,POLICY,DATASET);before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate2_collection_evidence_is_exact",r["gate2_evidence_identity"]==GATE2_ID)
 check("frozen_role_policy_is_exact",r["policy_sha256"]==POLICY_SHA)
 check("exact_dataset_is_bound",r["dataset_sha256"]=="4dca483f44a54bb46c93e9c3ff2ed14ab6876ea905915fe573c0c0027bad7c8c")
 check("only_reset_goal_and_seed_fields_are_read",r["source_fields_read"]==["initial_cube","goal","seed"])
 check("stress_selection_uses_inputs_only",r["stress_selected_from_reset_goal_inputs_only"])
 check("train_role_has_192_episodes",r["role_certificates"]["train"]["count"]==192)
 check("calibration_role_has_48_episodes",r["role_certificates"]["calibration"]["count"]==48)
 check("heldout_role_has_48_episodes",r["role_certificates"]["heldout"]["count"]==48)
 check("stress_role_has_32_episodes",r["role_certificates"]["stress"]["count"]==32)
 ids=[set(row["episode_ids"]) for row in r["role_certificates"].values()];check("roles_are_pairwise_episode_disjoint",all(not ids[i]&ids[j] for i in range(4) for j in range(i+1,4)))
 check("all_320_episode_ids_are_covered_once",r["all_episode_ids_covered_once"] and set.union(*ids)==set(range(320)))
 expected=json.loads(POLICY.read_text())["expected_role_id_sha256"];check("all_role_id_hashes_match_precommitment",all(r["role_certificates"][name]["episode_ids_sha256"]==value for name,value in expected.items()))
 check("future_horizons_are_frozen_before_targets",r["future_horizons"]==[1,5,10])
 unsigned=dict(r);receipt=unsigned.pop("episode_role_commitment_receipt_id");check("complete_role_commitment_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm665-g3-") as temporary:
  root=Path(temporary);out=root/"roles.json";run=subprocess.run([sys.executable,str(ROOT/"commit_panda_push_episode_roles.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"policy.json";value=json.loads(POLICY.read_text());value["status"]="mutable";mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_and_mutations_fail_closed",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and refused(lambda:build(policy=mutated)))
 check("commitment_opens_no_targets_inference_training_or_authority",not r["prediction_targets_materialized"] and not r["calibration_targets_opened"] and not r["heldout_targets_opened"] and not r["stress_targets_opened"] and not r["inference_executed"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round665.panda-push-episode-role-evidence.v1","round":665,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate2_evidence_identity":GATE2_ID,"episode_role_commitment_receipt_id":receipt,"role_counts":{k:v["count"] for k,v in r["role_certificates"].items()},"prediction_targets_materialized":False,"test_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-665-panda-push-episode-role-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
