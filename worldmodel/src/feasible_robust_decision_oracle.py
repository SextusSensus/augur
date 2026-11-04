from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.panda_push_typed_transitions import _write
from src.pinned_panda_push_collection import _observe
from src.variable_scene_reasoning_contract import canonical
GATE13_ID="27e8562f5bec3234132f8e35c58b766aa43865776399ceb2b5ff703de63d66ff"
class FeasibleRobustDecisionOracleError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionOracleError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def execute(gate14_path:Path,gate13_path:Path,selections_path:Path,inputs_path:Path,prereg_path:Path,outcomes_path:Path,output_path:Path)->dict:
 gate14=load(gate14_path);gate13=load(gate13_path);selections=load(selections_path);prereg=load(prereg_path)
 if gate13.get("evidence_identity")!=GATE13_ID or gate13.get("status")!="pass" or not valid(gate13):raise FeasibleRobustDecisionOracleError("Gate 13 differs")
 if gate14.get("status")!="pass" or gate14.get("gate13_evidence_identity")!=GATE13_ID or gate14.get("oracle_source_sha256")!=sha(Path(__file__)) or not valid(gate14):raise FeasibleRobustDecisionOracleError("Gate 14 authorization differs")
 if selections.get("selection_receipt_id")!=gate14.get("selection_receipt_id") or not selections.get("selection_artifact_frozen_before_simulator_oracle") or selections.get("decision_outcomes_materialized") or sha(inputs_path)!=gate14.get("decision_input_sha256"):raise FeasibleRobustDecisionOracleError("selection lineage differs")
 try:import pybullet as bullet;import pybullet_data
 except ImportError as error:raise FeasibleRobustDecisionOracleError("PyBullet unavailable") from error
 with np.load(inputs_path,allow_pickle=False) as source:decision_state=np.asarray(source["decision_state"],np.float64);prefix=np.asarray(source["replay_prefix"],np.float64);candidates=np.asarray(source["candidate_action_sequences"],np.float64);seeds=np.asarray(source["episode_seed"],np.int64)
 scenes,candidate_count,horizon,_=candidates.shape;final_cube=np.empty((scenes,candidate_count,3),np.float64);goals=np.empty((scenes,3),np.float64);prefix_error=np.empty((scenes,candidate_count),np.float64);client=bullet.connect(bullet.DIRECT)
 if client<0:raise FeasibleRobustDecisionOracleError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=client);orientation=bullet.getQuaternionFromEuler([np.pi,0.,0.]);joints=list(range(7));forces=[87.,87.,87.,87.,12.,12.,12.]
  for scene,seed in enumerate(seeds):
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
   replayed=_observe(bullet,client,robot,cube,goal);saved=bullet.saveState(physicsClientId=client)
   try:
    for candidate_index in range(candidate_count):
     bullet.restoreState(saved,physicsClientId=client);prefix_error[scene,candidate_index]=np.max(np.abs(replayed-decision_state[scene]))
     for action in candidates[scene,candidate_index]:
      eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4]);desired=eef+action;ik=bullet.calculateInverseKinematics(robot,11,desired.tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.,0.],forces=[20.,20.],physicsClientId=client)
      for _ in range(12):bullet.stepSimulation(physicsClientId=client)
     final_cube[scene,candidate_index]=bullet.getBasePositionAndOrientation(cube,physicsClientId=client)[0]
   finally:bullet.removeState(saved,physicsClientId=client)
   goals[scene]=goal
 finally:bullet.disconnect(client)
 if float(prefix_error.max())>1e-9:raise FeasibleRobustDecisionOracleError("prefix replay differs")
 distance=np.linalg.norm(final_cube[:,:,:2]-goals[:,None,:2],axis=2);bounds=prereg["decision"]["constraint"];violation=(final_cube[:,:,0]<bounds["cube_x_bounds_metres"][0])|(final_cube[:,:,0]>bounds["cube_x_bounds_metres"][1])|(final_cube[:,:,1]<bounds["cube_y_bounds_metres"][0])|(final_cube[:,:,1]>bounds["cube_y_bounds_metres"][1])|(final_cube[:,:,2]<bounds["cube_z_bounds_metres"][0])|(final_cube[:,:,2]>bounds["cube_z_bounds_metres"][1]);artifact=_write(outcomes_path,{"final_cube":final_cube,"goal":goals,"goal_distance":distance,"constraint_violation":violation,"episode_seed":seeds,"prefix_replay_max_abs_error":prefix_error},["final_cube","goal","goal_distance","constraint_violation","episode_seed","prefix_replay_max_abs_error"]);oracle=np.min(distance,axis=1);metrics={}
 for name,selected_values in selections["selections"].items():
  selected=np.asarray(selected_values,np.int64);values=distance[np.arange(scenes),selected];violations=violation[np.arange(scenes),selected];metrics[name]={"mean_realized_goal_distance":float(values.mean()),"success_rate":float(np.mean(values<=prereg["decision"]["success_goal_distance_metres"])),"constraint_violation_rate":float(violations.mean()),"mean_regret_to_oracle":float(np.mean(values-oracle)),"selected_outcome_sha256":hashlib.sha256(values.astype("<f8").tobytes()).hexdigest()}
 a=prereg["acceptance"];vector=metrics["vector_gated_hybrid"];analytic=metrics["analytic_prior"];learned=metrics["learned_only"];random=metrics["random_choice"];criteria={"vector_vs_analytic_goal_distance":vector["mean_realized_goal_distance"]<=a["decision_vector_vs_analytic_goal_distance_ratio_max"]*analytic["mean_realized_goal_distance"],"vector_vs_learned_goal_distance":vector["mean_realized_goal_distance"]<=a["decision_vector_vs_learned_goal_distance_ratio_max"]*learned["mean_realized_goal_distance"],"vector_vs_random_goal_distance":vector["mean_realized_goal_distance"]<=a["decision_vector_vs_random_goal_distance_ratio_max"]*random["mean_realized_goal_distance"],"vector_success_advantage":vector["success_rate"]>=max(analytic["success_rate"],learned["success_rate"],random["success_rate"])+a["decision_vector_success_rate_minimum_advantage"],"vector_constraint_excess":vector["constraint_violation_rate"]<=analytic["constraint_violation_rate"]+a["decision_vector_constraint_violation_maximum_excess"],"vector_vs_analytic_regret":vector["mean_regret_to_oracle"]<=a["decision_vector_vs_analytic_regret_ratio_max"]*analytic["mean_regret_to_oracle"]};accepted=all(criteria.values());result={"schema":"worldmodel.round668.feasible-robust-decision-oracle.v1","status":"decision_branch_accepted" if accepted else "decision_branch_negative","gate14_evidence_identity":gate14["evidence_identity"],"selection_receipt_id":selections["selection_receipt_id"],"outcome_artifact":artifact,"scene_count":scenes,"candidate_count":candidate_count,"candidate_horizon":horizon,"simulator_outcome_count":scenes*candidate_count,"maximum_prefix_replay_abs_error":float(prefix_error.max()),"metrics":metrics,"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"accepted":accepted,"prediction_heldout_targets_opened":True,"stress_targets_opened":True,"decision_outcomes_materialized":True,"decision_outcomes_opened":True,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["decision_oracle_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FeasibleRobustDecisionOracleError","execute"]
