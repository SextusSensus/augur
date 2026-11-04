"""Input-only protected scene materialization without candidate outcome execution."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from .panda_push_typed_transitions import _write
from .pinned_panda_push_collection import _observe
from .train_only_decision_dataset import _history_feature
from .train_only_decision_feasibility import _candidate_sequences
from .variable_scene_reasoning_contract import canonical
class ProtectedDecisionInputError(ValueError):pass
ROLE_ORDER=("context_calibration","nominal_decision_heldout","latent_shift_decision_heldout","stress")
def _valid(v):u=dict(v);i=u.pop("evidence_identity",None);return i==hashlib.sha256(canonical(u)).hexdigest()
def _parameters(role:str,local:int,seed:int)->tuple[float,float,float]:
 rng=np.random.default_rng(seed+669000000)
 if role=="context_calibration":friction=(.18,.55,.92)[local%3];mass=.22;side=.05
 elif role=="nominal_decision_heldout":friction=float(rng.uniform(.18,.92));mass=.22;side=.05
 elif role=="latent_shift_decision_heldout":friction=float(rng.uniform(.08,.14) if local<48 else rng.uniform(1.02,1.15));mass=.22;side=.05
 else:friction=float(rng.uniform(.08,.14) if local%2==0 else rng.uniform(1.02,1.15));mass=float(rng.uniform(.14,.32));side=float(rng.uniform(.06,.10))
 return friction,mass,side
def execute(training_evidence_path:Path,commitment_path:Path,policy_path:Path,dataset_path:Path,output_path:Path)->dict[str,Any]:
 training=json.loads(training_evidence_path.read_text());commitment=json.loads(commitment_path.read_text());policy=json.loads(policy_path.read_text())
 if not _valid(training) or training.get("status")!="pass" or not training.get("protected_inputs_materialized") is False:raise ProtectedDecisionInputError("final training evidence differs")
 body=dict(commitment);receipt=body.pop("protected_role_commitment_id",None)
 if receipt!=hashlib.sha256(canonical(body)).hexdigest() or receipt!=policy["protected_role_commitment_id"]:raise ProtectedDecisionInputError("role commitment differs")
 try:import pybullet as bullet;import pybullet_data
 except ImportError as error:raise ProtectedDecisionInputError("PyBullet unavailable") from error
 seeds=[];role_codes=[];locals_=[]
 for code,name in enumerate(ROLE_ORDER):
  row=commitment["roles"][name]
  for local,seed in enumerate(range(row["seed_first"],row["seed_last"]+1)):seeds.append(seed);role_codes.append(code);locals_.append(local)
 seeds=np.asarray(seeds,np.int64);role_codes=np.asarray(role_codes,np.int64);scenes=len(seeds);history=np.empty((scenes,4,28),np.float64);state=np.empty((scenes,13),np.float64);goal_array=np.empty((scenes,3),np.float64);candidates=np.empty((scenes,16,80,3),np.float64)
 client=bullet.connect(bullet.DIRECT)
 if client<0:raise ProtectedDecisionInputError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=client);orientation=bullet.getQuaternionFromEuler([np.pi,0.,0.]);joints=list(range(7));forces=[87.,87.,87.,87.,12.,12.,12.]
  for scene,seed in enumerate(seeds):
   role=ROLE_ORDER[int(role_codes[scene])];local=locals_[scene];friction,mass,side=_parameters(role,local,int(seed));rng=np.random.default_rng(int(seed));bullet.resetSimulation(physicsClientId=client);bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1,numSolverIterations=100,physicsClientId=client);bullet.setTimeStep(1/240,physicsClientId=client);bullet.setGravity(0,0,-9.81,physicsClientId=client);bullet.loadURDF("plane.urdf",physicsClientId=client);robot=bullet.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=client);cube_requested=np.array([rng.uniform(.52,.58),rng.uniform(-.08,.08),side/2]);goal=cube_requested+np.array([rng.uniform(.10,.16),rng.uniform(-.05,.05),0.]);cube=bullet.loadURDF("cube_small.urdf",cube_requested.tolist(),globalScaling=side/.05,physicsClientId=client);bullet.changeDynamics(cube,-1,mass=mass,lateralFriction=friction,rollingFriction=.001,spinningFriction=.001,physicsClientId=client)
   for joint,value in enumerate([0.,-.3,0.,-2.2,0.,2.,.8]):bullet.resetJointState(robot,joint,value,physicsClientId=client)
   start=np.array([cube_requested[0]-.09,cube_requested[1],.035]);ik=bullet.calculateInverseKinematics(robot,11,start.tolist(),orientation,maxNumIterations=200,residualThreshold=1e-8,physicsClientId=client)
   for joint in joints:bullet.resetJointState(robot,joint,ik[joint],physicsClientId=client)
   for joint in (9,10):bullet.resetJointState(robot,joint,0.,physicsClientId=client)
   for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=0,physicsClientId=client)
   bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.,0.],forces=[20.,20.],physicsClientId=client)
   for _ in range(120):bullet.stepSimulation(physicsClientId=client)
   for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=1,physicsClientId=client)
   bullet.performCollisionDetection(physicsClientId=client)
   for probe in range(4):
    action=np.array([.018,.0015 if probe%2==0 else -.0015,0.]);eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4]);ik=bullet.calculateInverseKinematics(robot,11,(eef+action).tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joints,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client)
    for _ in range(15):bullet.stepSimulation(physicsClientId=client)
    history[scene,probe]=_history_feature(bullet,client,robot,cube,action)
   state[scene]=_observe(bullet,client,robot,cube,goal);goal_array[scene]=goal;candidates[scene]=_candidate_sequences(goal-state[scene,3:6],80)
 finally:bullet.disconnect(client)
 artifact=_write(dataset_path,{"episode_seed":seeds,"role_code":role_codes,"history":history,"decision_state":state,"goal":goal_array,"candidate_action_sequences":candidates},["episode_seed","role_code","history","decision_state","goal","candidate_action_sequences"]);counts={ROLE_ORDER[i]:int(np.sum(role_codes==i)) for i in range(4)};result={"schema":"worldmodel.round669.protected-decision-inputs.v1","round":669,"gate":7,"status":"input_only_materialized","final_training_evidence_identity":training["evidence_identity"],"protected_role_commitment_id":receipt,"role_code_mapping":{name:i for i,name in enumerate(ROLE_ORDER)},"role_counts":counts,"scene_count":scenes,"artifact":artifact,"structured_nonvisual_only":True,"hidden_physical_parameters_in_model_input":False,"candidate_outcomes_materialized":False,"calibration_targets_opened":False,"protected_decision_outcomes_opened":False,"inference_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["protected_input_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["ProtectedDecisionInputError","ROLE_ORDER","_parameters","execute"]
