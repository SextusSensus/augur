from __future__ import annotations
import hashlib,io,json,zipfile
from pathlib import Path
from typing import Any
import numpy as np
from src.variable_scene_reasoning_contract import canonical

GATE1_ID="e27ee2dc2392ab341f5ba22171134782dc2d4ff2cebed14b1126cf94a746fa41"
POLICY_SHA256="a373fc3964ebb3d6f572e6b1518406a68005ef23893fcd025ff82d77f2eb7ce0"
ENTRY_ORDER=("state.npy","action.npy","reward.npy","done.npy","seed.npy","initial_cube.npy","goal.npy")
class PinnedPandaPushCollectionError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise PinnedPandaPushCollectionError("collection JSON differs") from error
 if not isinstance(value,dict):raise PinnedPandaPushCollectionError("collection JSON root differs")
 return value
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _write_npz(path:Path,arrays:dict[str,np.ndarray])->None:
 path.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
  for entry in ENTRY_ORDER:
   key=entry[:-4];stream=io.BytesIO();np.lib.format.write_array(stream,arrays[key],allow_pickle=False)
   info=zipfile.ZipInfo(entry,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16;archive.writestr(info,stream.getvalue(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
def _read_npz(path:Path)->dict[str,np.ndarray]:
 with zipfile.ZipFile(path,"r") as archive:
  if tuple(archive.namelist())!=ENTRY_ORDER:raise PinnedPandaPushCollectionError("dataset entry order differs")
  return {name[:-4]:np.load(io.BytesIO(archive.read(name)),allow_pickle=False) for name in ENTRY_ORDER}
def _observe(bullet:int,client:int,robot:int,cube:int,goal:np.ndarray)->np.ndarray:
 eef=np.asarray(bullet.getLinkState(robot,11,computeForwardKinematics=True,physicsClientId=client)[4],dtype=np.float64);cube_pos=np.asarray(bullet.getBasePositionAndOrientation(cube,physicsClientId=client)[0],dtype=np.float64);cube_vel=np.asarray(bullet.getBaseVelocity(cube,physicsClientId=client)[0],dtype=np.float64);contact=float(bool(bullet.getContactPoints(bodyA=robot,bodyB=cube,physicsClientId=client)));return np.concatenate((eef,cube_pos,cube_vel,goal,[contact]))
def _collect_arrays(policy:dict[str,Any])->tuple[dict[str,np.ndarray],dict[str,Any]]:
 try:
  import pybullet as bullet
  import pybullet_data
 except ImportError as error:raise PinnedPandaPushCollectionError("PyBullet unavailable") from error
 episodes=policy["episodes"];steps=policy["steps_per_episode"];base_seed=policy["base_seed"];rule=policy["policy"]
 states=np.empty((episodes,steps+1,13),np.float64);actions=np.empty((episodes,steps,3),np.float64);rewards=np.empty((episodes,steps),np.float64);done=np.zeros((episodes,steps),bool);seeds=np.arange(base_seed,base_seed+episodes,dtype=np.int64);initial=np.empty((episodes,3),np.float64);goals=np.empty((episodes,3),np.float64);requested=np.empty((episodes,3),np.float64)
 client=bullet.connect(bullet.DIRECT)
 if client<0:raise PinnedPandaPushCollectionError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=client);orientation=bullet.getQuaternionFromEuler([np.pi,0.0,0.0]);joint_indices=list(range(7));forces=[87.0,87.0,87.0,87.0,12.0,12.0,12.0]
  for episode,seed in enumerate(seeds):
   rng=np.random.default_rng(int(seed));bullet.resetSimulation(physicsClientId=client);bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1,numSolverIterations=100,physicsClientId=client);bullet.setTimeStep(1.0/240.0,physicsClientId=client);bullet.setGravity(0,0,-9.81,physicsClientId=client);bullet.loadURDF("plane.urdf",physicsClientId=client);robot=bullet.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=client)
   cube_requested=np.array([rng.uniform(0.52,0.58),rng.uniform(-0.08,0.08),0.025],np.float64);goal_forward=rule.get("goal_forward_range_metres",[0.10,0.16]);goal_lateral=rule.get("goal_lateral_range_metres",[-0.05,0.05]);goal=cube_requested+np.array([rng.uniform(*goal_forward),rng.uniform(*goal_lateral),0.0]);cube=bullet.loadURDF("cube_small.urdf",cube_requested.tolist(),physicsClientId=client);friction_range=rule.get("lateral_friction_range",[0.6,0.6]);friction=float(friction_range[0]) if friction_range[0]==friction_range[1] else float(rng.uniform(*friction_range));bullet.changeDynamics(cube,-1,lateralFriction=friction,rollingFriction=0.001,spinningFriction=0.001,physicsClientId=client)
   safe_pose=[0.0,-0.3,0.0,-2.2,0.0,2.0,0.8]
   for joint,value in enumerate(safe_pose):bullet.resetJointState(robot,joint,value,physicsClientId=client)
   start=np.array([cube_requested[0]-rule["behind_cube_offset_metres"],cube_requested[1],rule["approach_clearance_metres"]]);ik=bullet.calculateInverseKinematics(robot,11,start.tolist(),orientation,maxNumIterations=200,residualThreshold=1e-8,physicsClientId=client)
   for joint in joint_indices:bullet.resetJointState(robot,joint,ik[joint],physicsClientId=client)
   for joint in (9,10):bullet.resetJointState(robot,joint,0.0,physicsClientId=client)
   for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=0,physicsClientId=client)
   bullet.setJointMotorControlArray(robot,joint_indices,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.0,0.0],forces=[20.0,20.0],physicsClientId=client)
   for _ in range(120):bullet.stepSimulation(physicsClientId=client)
   for link in range(-1,12):bullet.setCollisionFilterPair(robot,cube,link,-1,enableCollision=1,physicsClientId=client)
   bullet.performCollisionDetection(physicsClientId=client)
   actual=np.asarray(bullet.getBasePositionAndOrientation(cube,physicsClientId=client)[0],np.float64);initial[episode]=actual;requested[episode]=cube_requested;goals[episode]=goal;states[episode,0]=_observe(bullet,client,robot,cube,goal)
   for step in range(steps):
    current=states[episode,step];eef=current[:3];cube_pos=current[3:6]
    if step<rule["approach_steps"]:
     fraction=(step+1)/rule["approach_steps"];waypoint=np.array([cube_requested[0]-rule["behind_cube_offset_metres"]*(1-fraction)-0.025*fraction,cube_requested[1],rule["approach_clearance_metres"]])
    else:
     direction=goal[:2]-cube_pos[:2];norm=np.linalg.norm(direction);unit=direction/norm if norm>1e-12 else np.array([1.0,0.0]);waypoint=np.array([goal[0]+rule["push_overshoot_metres"]*unit[0],goal[1]+rule["push_overshoot_metres"]*unit[1],rule["approach_clearance_metres"]])
    noise=np.clip(rng.normal(0.0,rule["exploration_noise_std_metres"],3),-rule["exploration_noise_clip_metres"],rule["exploration_noise_clip_metres"]);noise[2]*=0.25;action=np.clip(waypoint-eef+noise,-rule["action_component_clip_metres"],rule["action_component_clip_metres"]);desired=eef+action;ik=bullet.calculateInverseKinematics(robot,11,desired.tolist(),orientation,maxNumIterations=100,residualThreshold=1e-7,physicsClientId=client);bullet.setJointMotorControlArray(robot,joint_indices,bullet.POSITION_CONTROL,targetPositions=ik[:7],forces=forces,physicsClientId=client);bullet.setJointMotorControlArray(robot,[9,10],bullet.POSITION_CONTROL,targetPositions=[0.0,0.0],forces=[20.0,20.0],physicsClientId=client)
    for _ in range(12):bullet.stepSimulation(physicsClientId=client)
    actions[episode,step]=action;states[episode,step+1]=_observe(bullet,client,robot,cube,goal);rewards[episode,step]=-np.linalg.norm(states[episode,step+1,3:5]-goal[:2])
   done[episode,-1]=True
 finally:bullet.disconnect(client)
 arrays={"state":states,"action":actions,"reward":rewards,"done":done,"seed":seeds,"initial_cube":initial,"goal":goals};displacement=np.linalg.norm(states[:,-1,3:5]-initial[:,:2],axis=1);contact=np.max(states[:,:,12],axis=1)>0.5;quality={"contact_episode_count":int(contact.sum()),"contact_episode_fraction":float(contact.mean()),"moved_episode_count":int((displacement>=policy["quality_thresholds"]["moved_cube_distance_metres"]).sum()),"moved_episode_fraction":float((displacement>=policy["quality_thresholds"]["moved_cube_distance_metres"]).mean()),"median_cube_displacement_metres":float(np.median(displacement)),"maximum_cube_displacement_metres":float(displacement.max()),"maximum_initial_cube_position_error_metres":float(np.max(np.linalg.norm(initial-requested,axis=1))),"terminal_count":int(done.sum())};return arrays,quality
def collect_pinned_panda_push(gate1_path:Path,policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 gate1=_load(gate1_path)
 if not(gate1.get("schema")=="worldmodel.round665.pinned-panda-push-simulator-evidence.v1" and gate1.get("status")=="pass" and gate1.get("evidence_identity")==GATE1_ID and _self_valid(gate1) and gate1.get("collection_authorized") is True):raise PinnedPandaPushCollectionError("Gate 1 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise PinnedPandaPushCollectionError("frozen collection policy differs")
 policy=_load(policy_path)
 if not(policy.get("schema")=="worldmodel.round665.panda-push-collection-policy.v1" and policy.get("status")=="frozen-before-collection" and policy.get("gate1_evidence_identity")==GATE1_ID):raise PinnedPandaPushCollectionError("collection policy lineage differs")
 arrays,quality=_collect_arrays(policy);threshold=policy["quality_thresholds"]
 if not(quality["contact_episode_fraction"]>=threshold["minimum_contact_episode_fraction"] and quality["moved_episode_fraction"]>=threshold["minimum_moved_episode_fraction"] and quality["median_cube_displacement_metres"]>=threshold["minimum_median_cube_displacement_metres"] and quality["maximum_initial_cube_position_error_metres"]<=threshold["maximum_initial_cube_position_error_metres"] and quality["terminal_count"]==threshold["terminal_count"]):raise PinnedPandaPushCollectionError("precommitted collection quality threshold failed")
 _write_npz(dataset_path,arrays);array_certificates={key:{"shape":list(value.shape),"dtype":str(value.dtype),"sha256":hashlib.sha256(value.tobytes(order="C")).hexdigest()} for key,value in arrays.items()};manifest={"schema":"worldmodel.round665.panda-push-dataset-manifest.v1","status":"deterministic_structured_collection_complete","gate1_evidence_identity":GATE1_ID,"policy_sha256":POLICY_SHA256,"dataset_path":dataset_path.name,"dataset_bytes":dataset_path.stat().st_size,"dataset_sha256":_sha(dataset_path),"array_certificates":array_certificates,"quality":quality,"visual_observations":False,"rendering_performed":False,"episode_roles_assigned":False,"prediction_targets_materialized":False,"test_targets_opened":False,"inference_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};manifest["dataset_receipt_id"]=hashlib.sha256(canonical(manifest)).hexdigest();manifest_path.parent.mkdir(parents=True,exist_ok=True);manifest_path.write_bytes(canonical(manifest));return manifest
def verify_pinned_panda_push_dataset(gate1_path:Path,policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 manifest=_load(manifest_path);unsigned=dict(manifest);receipt=unsigned.pop("dataset_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(unsigned)).hexdigest() or manifest.get("gate1_evidence_identity")!=GATE1_ID or manifest.get("policy_sha256")!=POLICY_SHA256 or manifest.get("dataset_sha256")!=_sha(dataset_path) or manifest.get("dataset_bytes")!=dataset_path.stat().st_size:raise PinnedPandaPushCollectionError("dataset manifest differs")
 arrays=_read_npz(dataset_path);policy=_load(policy_path)
 for key,spec in policy["arrays"].items():
  value=arrays[key];cert=manifest["array_certificates"][key]
  if list(value.shape)!=spec["shape"] or str(value.dtype)!=spec["dtype"] or cert["sha256"]!=hashlib.sha256(value.tobytes(order="C")).hexdigest():raise PinnedPandaPushCollectionError("dataset array differs")
 if not(np.isfinite(arrays["state"]).all() and np.isfinite(arrays["action"]).all() and np.isfinite(arrays["reward"]).all() and np.array_equal(arrays["seed"],np.arange(policy["base_seed"],policy["base_seed"]+policy["episodes"])) and arrays["done"][:,:-1].sum()==0 and arrays["done"][:,-1].all()):raise PinnedPandaPushCollectionError("dataset values differ")
 return manifest

__all__=["PinnedPandaPushCollectionError","collect_pinned_panda_push","verify_pinned_panda_push_dataset"]
