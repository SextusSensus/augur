"""One-time protected candidate outcomes after Round 669 choices are frozen."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from .panda_push_typed_transitions import _write
from .pinned_panda_push_collection import _observe
from .protected_decision_inputs import ROLE_ORDER,_parameters
from .train_only_decision_dataset import _history_feature
from .variable_scene_reasoning_contract import canonical
class ProtectedDecisionOracleError(ValueError):pass
def _valid(v):u=dict(v);i=u.pop("evidence_identity",None);return i==hashlib.sha256(canonical(u)).hexdigest()
def execute(authorization_path:Path,gate9_path:Path,inputs_path:Path,constraint_policy_path:Path,outcomes_path:Path,output_path:Path)->dict[str,Any]:
 auth=json.loads(authorization_path.read_text());gate9=json.loads(gate9_path.read_text());constraints=json.loads(constraint_policy_path.read_text())["constraints"]
 if not _valid(auth) or auth.get("status")!="pass" or auth.get("oracle_source_sha256")!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():raise ProtectedDecisionOracleError("authorization differs")
 if not _valid(gate9) or gate9.get("status")!="pass" or gate9.get("calibrated_planning_gate_receipt_id")!=auth.get("calibrated_planning_gate_receipt_id") or not gate9.get("choices_frozen"):raise ProtectedDecisionOracleError("frozen choices differ")
 with np.load(inputs_path,allow_pickle=False) as source:
  role_all=np.asarray(source["role_code"],np.int64);mask=role_all>0;seeds=np.asarray(source["episode_seed"][mask],np.int64);roles=np.asarray(role_all[mask],np.int64);expected_history=np.asarray(source["history"][mask],np.float64);expected_state=np.asarray(source["decision_state"][mask],np.float64);goals=np.asarray(source["goal"][mask],np.float64);candidates=np.asarray(source["candidate_action_sequences"][mask],np.float64)
 if len(seeds)!=256 or np.bincount(roles,minlength=4).tolist()!=[0,96,96,64]:raise ProtectedDecisionOracleError("protected decision roles differ")
 try:import pybullet as bullet;import pybullet_data
 except ImportError as error:raise ProtectedDecisionOracleError("PyBullet unavailable") from error
 scenes,candidate_count,horizon,_=candidates.shape;final=np.empty((scenes,candidate_count,3),np.float64);replay_error=np.empty(scenes,np.float64);role_local=np.zeros(4,np.int64);client=bullet.connect(bullet.DIRECT)
 if client<0:raise ProtectedDecisionOracleError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=client);orientation=bullet.getQuaternionFromEuler([np.pi,0.,0.]);joints=list(range(7));forces=[87.,87.,87.,87.,12.,12.,12.]
  for scene,seed in enumerate(seeds):
   code=int(roles[scene]);local=int(role_local[code]);role_local[code]+=1;role=ROLE_ORDER[code];friction,mass,side=_parameters(role,local,int(seed));rng=np.random.default_rng(int(seed));bullet.resetSimulation(physicsClientId=client);bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1,numSolverIterations=100,physicsClientId=client);bullet.setTimeStep(1/240,physicsClientId=client);bullet.setGravity(0,0,-9.81,physicsClientId=client);bullet.loadURDF("plane.urdf",physicsClientId=client);robot=bullet.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=client);cube_requested=np.array([rng.uniform(.52,.58),rng.uniform(-.08,.08),side/2]);goal=cube_requested+np.array([rng.uniform(.10,.16),rng.uniform(-.05,.05),0.]);cube=bullet.loadURDF("cube_small.urdf",cube_requested.tolist(),globalScaling=side/.05,physicsClientId=client);bullet.changeDynamics(cube,-1,mass=mass,lateralFriction=friction,rollingFriction=.001,spinningFriction=.001,physicsClientId=client)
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
 if float(replay_error.max())>1e-9:raise ProtectedDecisionOracleError("protected input replay differs")
 distance=np.linalg.norm(final[:,:,:2]-goals[:,None,:2],axis=2);success=distance<=.04;violation=(final[:,:,0]<constraints["cube_x_bounds_metres"][0])|(final[:,:,0]>constraints["cube_x_bounds_metres"][1])|(final[:,:,1]<constraints["cube_y_bounds_metres"][0])|(final[:,:,1]>constraints["cube_y_bounds_metres"][1])|(final[:,:,2]<constraints["cube_z_bounds_metres"][0])|(final[:,:,2]>constraints["cube_z_bounds_metres"][1]);artifact=_write(outcomes_path,{"episode_seed":seeds,"role_code":roles,"final_cube":final,"goal_distance":distance,"success":success,"constraint_violation":violation,"input_replay_max_abs_error":replay_error},["episode_seed","role_code","final_cube","goal_distance","success","constraint_violation","input_replay_max_abs_error"]);result={"schema":"worldmodel.round669.protected-decision-oracle.v1","round":669,"gate":10,"status":"protected_decision_outcomes_opened","authorization_evidence_identity":auth["evidence_identity"],"role_counts":{"nominal_decision_heldout":96,"latent_shift_decision_heldout":96,"stress":64},"scene_count":scenes,"candidate_count":candidate_count,"candidate_horizon":horizon,"simulator_outcome_count":scenes*candidate_count,"maximum_input_replay_abs_error":float(replay_error.max()),"artifact":artifact,"role_oracle_success_rate":{ROLE_ORDER[c]:float(np.mean(np.any(success[roles==c],axis=1))) for c in (1,2,3)},"role_constraint_violation_rate":{ROLE_ORDER[c]:float(np.mean(violation[roles==c])) for c in (1,2,3)},"choices_were_frozen_before_outcomes":True,"calibration_targets_opened":True,"nominal_decision_outcomes_opened":True,"latent_shift_decision_outcomes_opened":True,"stress_outcomes_opened":True,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["protected_decision_oracle_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["ProtectedDecisionOracleError","execute"]
