from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.pinned_panda_push_simulator import PinnedPandaPushSimulatorError,verify_pinned_panda_push_simulator
from src.variable_scene_reasoning_contract import canonical
PREDECESSOR=ROOT/"data/round-664-virtual-xarm-push-semantic-lineage-evidence.json";CONTRACT=ROOT/"specs/round665_gate1_pinned_panda_push_simulator_contract.json";CONTRACT_SHA="d344091e062685f313e695f6f92f921a8fc22753cb30520f4c1e653f327eba0f"
def build(predecessor=PREDECESSOR,contract=CONTRACT):return verify_pinned_panda_push_simulator(predecessor,contract)
def refused(fn):
 try:fn();return False
 except (PinnedPandaPushSimulatorError,ValueError,OSError,KeyError):return True
def main()->int:
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (PREDECESSOR,CONTRACT)};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("round664_fail_closed_predecessor_is_exact",r["predecessor_evidence_identity"]=="6187055153e7f54659cc30c10860d1c99e09ad517f78f6a72715ccc1c2cc95b1")
 check("frozen_precollection_contract_is_exact",r["contract_sha256"]==CONTRACT_SHA)
 check("pybullet_version_api_binary_are_pinned",r["runtime"]["version"]=="3.2.7" and r["runtime"]["api_version"]==202010061 and r["runtime"]["binary_sha256"]=="7e2a76cc29aed26eff2d1b7e560eecd4452f610ceb7c396a3684c6cfe0859ce2")
 check("panda_plane_and_cube_assets_are_exact",len(r["assets"])==3 and {x["path"] for x in r["assets"]}=={"franka_panda/panda.urdf","plane.urdf","cube_small.urdf"})
 check("direct_nonvisual_deterministic_runtime_is_required",r["runtime"]["connection_mode"]=="DIRECT" and r["runtime"]["deterministic_overlapping_pairs"]==1 and not r["visual_processing_performed"])
 check("physics_step_action_period_and_rate_are_consistent",r["physics"]["substeps_per_action"]*r["physics"]["fixed_time_step_seconds"]==r["physics"]["action_period_seconds"] and r["physics"]["nominal_rate_hz"]==20)
 check("panda_joint_finger_and_eef_topology_is_typed",r["robot"]["controlled_joint_indices"]==list(range(7)) and r["robot"]["finger_joint_indices"]==[9,10] and r["robot"]["end_effector_link_index"]==11)
 check("three_dimensional_action_order_is_explicit",r["action_semantics"]["dimension"]==3 and r["action_semantics"]["order"]==["eef_delta_x","eef_delta_y","eef_delta_z"])
 check("action_frame_unit_clip_and_controller_are_explicit",r["action_semantics"]["frame"]=="PyBullet world frame" and r["action_semantics"]["unit"]=="metre per action interval" and r["action_semantics"]["component_clip_metres"]==0.006 and "inverse kinematics" in r["action_semantics"]["controller"] and r["robot"]["inverse_kinematics_seed_joint_positions_radians"]==[0.0,-0.3,0.0,-2.2,0.0,2.0,0.8])
 check("thirteen_dimensional_state_order_is_explicit",r["state_semantics"]["dimension"]==13 and len(r["state_semantics"]["order"])==13 and r["state_semantics"]["order"][-1]=="robot_cube_contact")
 check("state_frame_units_and_contact_encoding_are_explicit",r["state_semantics"]["frame"]=="PyBullet world frame" and r["state_semantics"]["position_unit"]=="metre" and r["state_semantics"]["linear_velocity_unit"]=="metre per second" and r["state_semantics"]["contact_encoding"].startswith("0.0"))
 check("episode_count_length_seed_and_policy_are_precommitted",r["collection_contract"]["episodes"]==320 and r["episode_contract"]["steps"]==64 and r["collection_contract"]["base_seed"]==665000 and r["episode_contract"]["policy"].startswith("seeded scripted"))
 check("all_semantic_qualification_dimensions_are_complete",all(r[k] for k in ["state_semantics_complete","action_semantics_complete","frame_semantics_complete","unit_semantics_complete","control_semantics_complete","timing_semantics_complete"]) and r["semantic_training_eligible"] and r["collection_authorized"])
 unsigned=dict(r);receipt=unsigned.pop("pinned_panda_push_simulator_receipt_id");check("complete_simulator_receipt_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm665-g1-") as temporary:
  root=Path(temporary);out=root/"result.json";run=subprocess.run([sys.executable,str(ROOT/"verify_pinned_panda_push_simulator.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"contract.json";value=json.loads(CONTRACT.read_text());value["status"]="mutable";mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_and_mutations_fail_closed",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (PREDECESSOR,CONTRACT)} and refused(lambda:build(contract=mutated)))
 check("qualification_performs_no_collection_split_targets_training_or_authority",not r["split_materialized"] and not r["targets_materialized"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round665.pinned-panda-push-simulator-evidence.v1","round":665,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"predecessor_evidence_identity":r["predecessor_evidence_identity"],"pinned_panda_push_simulator_receipt_id":receipt,"semantic_training_eligible":r["semantic_training_eligible"],"collection_authorized":r["collection_authorized"],"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-665-pinned-panda-push-simulator-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
