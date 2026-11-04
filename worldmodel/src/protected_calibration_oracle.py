"""One-time Round 669 calibration-only candidate outcome oracle."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from .panda_push_typed_transitions import _write
from .pinned_panda_push_collection import _observe
from .protected_decision_inputs import _parameters
from .train_only_decision_dataset import _history_feature
from .variable_scene_reasoning_contract import canonical
class ProtectedCalibrationOracleError(ValueError):pass
def _valid(v):u=dict(v);i=u.pop("evidence_identity",None);return i==hashlib.sha256(canonical(u)).hexdigest()
def execute(authorization_path:Path,input_evidence_path:Path,inputs_path:Path,constraint_policy_path:Path,outcomes_path:Path,output_path:Path)->dict[str,Any]:
 auth=json.loads(authorization_path.read_text());evidence=json.loads(input_evidence_path.read_text());constraints=json.loads(constraint_policy_path.read_text())["constraints"]
 if not _valid(auth) or auth.get("status")!="pass" or auth.get("oracle_source_sha256")!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():raise ProtectedCalibrationOracleError("authorization differs")
 if not _valid(evidence) or evidence.get("status")!="pass" or evidence.get("protected_input_receipt_id")!=auth.get("protected_input_receipt_id"):raise ProtectedCalibrationOracleError("input evidence differs")
 with np.load(inputs_path,allow_pickle=False) as source:
  role=np.asarray(source["role_code"],np.int64);mask=role==0;seeds=np.asarray(source["episode_seed"][mask],np.int64);expected_history=np.asarray(source["history"][mask],np.float64);expected_state=np.asarray(source["decision_state"][mask],np.float64);goals=np.asarray(source["goal"][mask],np.float64);candidates=np.asarray(source["candidate_action_sequences"][mask],np.float64)
 if len(seeds)!=72 or np.any(role[~mask]==0):raise ProtectedCalibrationOracleError("calibration role differs")
 try:import pybullet as bullet;import pybullet_data
 except ImportError as error:raise ProtectedCalibrationOracleError("PyBullet unavailable") from error
 scenes,candidate_count,horizon,_=candidates.shape;final=np.empty((scenes,candidate_count,3),np.float64);replay_error=np.empty(scenes,np.float64);client=bullet.connect(bullet.DIRECT)
 if client<0:raise ProtectedCalibrationOracleError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=client);orientation=bullet.getQuaternionFromEuler([np.pi,0.,0.]);joints=list(range(7));forces=[87.,87.,87.,87.,12.,12.,12.]
  for scene,seed in enumerate(seeds):
   friction,mass,side=_parameters("context_calibration",scene,int(seed));rng=np.random.default_rng(int(seed));bullet.resetSimulation(physicsClientId=client);bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1,numSolverIterations=100,physicsClientId=client);bullet.setTimeStep(1/240,physicsClientId=client);bullet.setGravity(0,0,-9.81,physicsClientId=client);bullet.loadURDF("plane.urdf",physicsClientId=client);robot=bullet.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=client);cube_requested=np.array([rng.uniform(.52,.58),rng.uniform(-.08,.08),side/2]);goal=cube_requested+np.array([rng.uniform(.10,.16),rng.uniform(-.05,.05),0.]);cube=bullet.loadURDF("cube_small.urdf",cube_requested.tolist(),globalScaling=side/.05,physicsClientId=client);bullet.changeDynamics(cube,-1,mass=mass,lateralFriction=friction,rollingFriction=.001,spinningFriction=.001,physicsClientId=client)
   for joint,value in enumerate([0.,-.3,0.,-2.2,0.,2.,.8]):bullet.resetJointState(robot,joint,value,physicsClientId=client)
   start=np.array([cube_requested[0]-.09,cube_requested[1],.035]);ik=bullet.calculateInverseKinematics(robot,11,start.tolist(),orientation,maxNumIterations=200,residualThreshold=1e-8,physicsClientId=client)
   for joint in joints:bullet.resetJointState(robot,joint,ik[joint],physicsClientId=client)
   for joint in (9,10):bullet.resetJointState(robot,joint,0.,physicsClientId=client)
   for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=0,physicsClientId=client)
   bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.,0.],forces=[20.,20.],physicsClientId=client)
   for _ in range(120):bullet.stepSimulation(physicsClientId=client)
   for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=1,physicsClientId=client)
   bullet.performCollisionDetection(physicsClientId=client);observed_history=np.empty((4,28),np.float64)
   for probe in range(4):
    action=np.array([.018,.0015 if probe%2==0 else -.0015,0.]);eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4]);ik=bullet.calculateInverseKinematics(robot,11,(eef+action).tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client)
    for _ in range(15):bullet.stepSimulation(physicsClientId=client)
    observed_history[probe]=_history_feature(bullet,client,robot,cube,action)
   observed_state=_observe(bullet,client,robot,cube,goal);replay_error[scene]=max(float(np.max(np.abs(observed_history-expected_history[scene]))),float(np.max(np.abs(observed_state-expected_state[scene]))),float(np.max(np.abs(goal-goals[scene]))));saved=bullet.saveState(physicsClientId=client)
   try:
    for candidate_index,sequence in enumerate(candidates[scene]):
     bullet.restoreState(saved,physicsClientId=client)
     for action in sequence:
      eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4]);ik=bullet.calculateInverseKinematics(robot,11,(eef+action).tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client)
      for _ in range(12):bullet.stepSimulation(physicsClientId=client)
     final[scene,candidate_index]=bullet.getBasePositionAndOrientation(cube,physicsClientId=client)[0]
   finally:bullet.removeState(saved,physicsClientId=client)
 finally:bullet.disconnect(client)
 if float(replay_error.max())>1e-9:raise ProtectedCalibrationOracleError("protected input replay differs")
 distance=np.linalg.norm(final[:,:,:2]-goals[:,None,:2],axis=2);success=distance<=.04;violation=(final[:,:,0]<constraints["cube_x_bounds_metres"][0])|(final[:,:,0]>constraints["cube_x_bounds_metres"][1])|(final[:,:,1]<constraints["cube_y_bounds_metres"][0])|(final[:,:,1]>constraints["cube_y_bounds_metres"][1])|(final[:,:,2]<constraints["cube_z_bounds_metres"][0])|(final[:,:,2]>constraints["cube_z_bounds_metres"][1]);artifact=_write(outcomes_path,{"episode_seed":seeds,"final_cube":final,"goal_distance":distance,"success":success,"constraint_violation":violation,"input_replay_max_abs_error":replay_error},["episode_seed","final_cube","goal_distance","success","constraint_violation","input_replay_max_abs_error"]);result={"schema":"worldmodel.round669.protected-calibration-oracle.v1","round":669,"gate":8,"status":"calibration_outcomes_opened","authorization_evidence_identity":auth["evidence_identity"],"scene_count":scenes,"candidate_count":candidate_count,"candidate_horizon":horizon,"simulator_outcome_count":scenes*candidate_count,"maximum_input_replay_abs_error":float(replay_error.max()),"artifact":artifact,"oracle_success_rate":float(np.mean(np.any(success,axis=1))),"constraint_violation_rate":float(np.mean(violation)),"calibration_targets_opened":True,"nominal_decision_outcomes_opened":False,"latent_shift_decision_outcomes_opened":False,"stress_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["calibration_oracle_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["ProtectedCalibrationOracleError","execute"]
