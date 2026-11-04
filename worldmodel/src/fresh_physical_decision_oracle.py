from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_typed_transitions import _write
from src.pinned_panda_push_collection import _observe
from src.variable_scene_reasoning_contract import canonical
GATE12_ID="bb6cd21ef4218ffacadab4f1218c43a3d2a8975c76ed03a328f0b640a9547788"
class FreshPhysicalDecisionOracleError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionOracleError("oracle JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def execute_fresh_physical_decision_oracle(gate13_path:Path,gate12_path:Path,selections_path:Path,inputs_path:Path,prereg_path:Path,outcomes_path:Path,output_path:Path)->dict[str,Any]:
 gate13=_load(gate13_path);gate12=_load(gate12_path);selections=_load(selections_path);prereg=_load(prereg_path)
 if not(gate12.get("schema")=="worldmodel.round667.prediction-blind-evaluation-evidence.v1" and gate12.get("status")=="pass" and gate12.get("evidence_identity")==GATE12_ID and _self_valid(gate12)):raise FreshPhysicalDecisionOracleError("Gate 12 evidence differs")
 if not(gate13.get("schema")=="worldmodel.round667.decision-oracle-authorization-evidence.v1" and gate13.get("status")=="pass" and gate13.get("gate12_evidence_identity")==GATE12_ID and gate13.get("oracle_source_sha256")==_sha(Path(__file__)) and _self_valid(gate13)):raise FreshPhysicalDecisionOracleError("Gate 13 authorization differs")
 if selections.get("selection_receipt_id")!=gate13.get("selection_receipt_id") or not selections.get("selection_artifact_frozen_before_simulator_oracle") or selections.get("decision_outcomes_materialized") or _sha(inputs_path)!="af0b122e25dbf188b4b2ecd01469cd77f83805320118f9bffe6afaee2330692f":raise FreshPhysicalDecisionOracleError("sealed selection lineage differs")
 try:import pybullet as bullet;import pybullet_data
 except ImportError as error:raise FreshPhysicalDecisionOracleError("PyBullet unavailable") from error
 with np.load(inputs_path,allow_pickle=False) as source:decision_state=np.asarray(source["decision_state"],np.float64);prefix=np.asarray(source["replay_prefix"],np.float64);candidates=np.asarray(source["candidate_action_sequences"],np.float64);seeds=np.asarray(source["episode_seed"],np.int64)
 scenes,candidate_count,horizon,_=candidates.shape;final_cube=np.empty((scenes,candidate_count,3),np.float64);goals=np.empty((scenes,3),np.float64);prefix_error=np.empty((scenes,candidate_count),np.float64);client=bullet.connect(bullet.DIRECT)
 if client<0:raise FreshPhysicalDecisionOracleError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=client);orientation=bullet.getQuaternionFromEuler([np.pi,0.,0.]);joints=list(range(7));forces=[87.,87.,87.,87.,12.,12.,12.]
  for scene,seed in enumerate(seeds):
   for candidate_index in range(candidate_count):
    rng=np.random.default_rng(int(seed));bullet.resetSimulation(physicsClientId=client);bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1,numSolverIterations=100,physicsClientId=client);bullet.setTimeStep(1/240,physicsClientId=client);bullet.setGravity(0,0,-9.81,physicsClientId=client);bullet.loadURDF("plane.urdf",physicsClientId=client);robot=bullet.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=client);cube_requested=np.array([rng.uniform(.52,.58),rng.uniform(-.08,.08),.025]);goal=cube_requested+np.array([rng.uniform(.10,.16),rng.uniform(-.05,.05),0.]);cube=bullet.loadURDF("cube_small.urdf",cube_requested.tolist(),physicsClientId=client);bullet.changeDynamics(cube,-1,lateralFriction=.6,rollingFriction=.001,spinningFriction=.001,physicsClientId=client)
    for joint,value in enumerate([0.,-.3,0.,-2.2,0.,2.,.8]):bullet.resetJointState(robot,joint,value,physicsClientId=client)
    start=np.array([cube_requested[0]-.09,cube_requested[1],.035]);ik=bullet.calculateInverseKinematics(robot,11,start.tolist(),orientation,maxNumIterations=200,residualThreshold=1e-8,physicsClientId=client)
    for joint in joints:bullet.resetJointState(robot,joint,ik[joint],physicsClientId=client)
    for joint in (9,10):bullet.resetJointState(robot,joint,0.,physicsClientId=client)
    for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=0,physicsClientId=client)
    bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.,0.],forces=[20.,20.],physicsClientId=client)
    for _ in range(120):bullet.stepSimulation(physicsClientId=client)
    for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=1,physicsClientId=client)
    bullet.performCollisionDetection(physicsClientId=client)
    for action in prefix[scene]:
     eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4]);desired=eef+action;ik=bullet.calculateInverseKinematics(robot,11,desired.tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.,0.],forces=[20.,20.],physicsClientId=client)
     for _ in range(12):bullet.stepSimulation(physicsClientId=client)
    replayed=_observe(bullet,client,robot,cube,goal);prefix_error[scene,candidate_index]=np.max(np.abs(replayed-decision_state[scene]))
    for action in candidates[scene,candidate_index]:
     eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4]);desired=eef+action;ik=bullet.calculateInverseKinematics(robot,11,desired.tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.,0.],forces=[20.,20.],physicsClientId=client)
     for _ in range(12):bullet.stepSimulation(physicsClientId=client)
    final_cube[scene,candidate_index]=bullet.getBasePositionAndOrientation(cube,physicsClientId=client)[0];goals[scene]=goal
 finally:bullet.disconnect(client)
 if float(prefix_error.max())>1e-9:raise FreshPhysicalDecisionOracleError("prefix replay differs")
 distance=np.linalg.norm(final_cube[:,:,:2]-goals[:,None,:2],axis=2);bounds=prereg["decision"]["constraint"];violation=(final_cube[:,:,0]<bounds["cube_x_bounds_metres"][0])|(final_cube[:,:,0]>bounds["cube_x_bounds_metres"][1])|(final_cube[:,:,1]<bounds["cube_y_bounds_metres"][0])|(final_cube[:,:,1]>bounds["cube_y_bounds_metres"][1])|(final_cube[:,:,2]<bounds["cube_z_bounds_metres"][0])|(final_cube[:,:,2]>bounds["cube_z_bounds_metres"][1]);artifact=_write(outcomes_path,{"final_cube":final_cube,"goal":goals,"goal_distance":distance,"constraint_violation":violation,"episode_seed":seeds,"prefix_replay_max_abs_error":prefix_error},["final_cube","goal","goal_distance","constraint_violation","episode_seed","prefix_replay_max_abs_error"]);oracle=np.min(distance,axis=1);metrics={}
 for name,selected_values in selections["selections"].items():
  selected=np.asarray(selected_values,np.int64);values=distance[np.arange(scenes),selected];violations=violation[np.arange(scenes),selected];metrics[name]={"mean_realized_goal_distance":float(values.mean()),"success_rate":float(np.mean(values<=prereg["decision"]["success_goal_distance_metres"])),"constraint_violation_rate":float(violations.mean()),"mean_regret_to_oracle":float(np.mean(values-oracle)),"selected_outcome_sha256":hashlib.sha256(values.astype("<f8").tobytes()).hexdigest()}
 a=prereg["acceptance"];g=metrics["bounded_gated_hybrid"];analytic=metrics["analytic_prior"];learned=metrics["learned_only"];criteria={"gated_vs_analytic_goal_distance":g["mean_realized_goal_distance"]<=a["decision_gated_vs_analytic_goal_distance_ratio_max"]*analytic["mean_realized_goal_distance"],"gated_vs_learned_goal_distance":g["mean_realized_goal_distance"]<=a["decision_gated_vs_learned_goal_distance_ratio_max"]*learned["mean_realized_goal_distance"],"gated_success_advantage":g["success_rate"]>=max(analytic["success_rate"],learned["success_rate"])+a["decision_gated_success_rate_minimum_advantage"],"gated_constraint_excess":g["constraint_violation_rate"]<=analytic["constraint_violation_rate"]+a["decision_gated_constraint_violation_maximum_excess"],"gated_vs_analytic_regret":g["mean_regret_to_oracle"]<=a["decision_gated_vs_analytic_regret_ratio_max"]*analytic["mean_regret_to_oracle"]};accepted=all(criteria.values());result={"schema":"worldmodel.round667.fresh-physical-decision-oracle.v1","status":"decision_branch_accepted" if accepted else "decision_branch_negative","gate13_evidence_identity":gate13["evidence_identity"],"selection_receipt_id":selections["selection_receipt_id"],"outcome_artifact":artifact,"scene_count":scenes,"candidate_count":candidate_count,"simulator_outcome_count":scenes*candidate_count,"maximum_prefix_replay_abs_error":float(prefix_error.max()),"metrics":metrics,"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"accepted":accepted,"prediction_heldout_targets_opened":True,"stress_targets_opened":True,"decision_outcomes_materialized":True,"decision_outcomes_opened":True,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["decision_oracle_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FreshPhysicalDecisionOracleError","execute_fresh_physical_decision_oracle"]
