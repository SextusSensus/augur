from __future__ import annotations
import hashlib,importlib.metadata,json
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical

PREDECESSOR="6187055153e7f54659cc30c10860d1c99e09ad517f78f6a72715ccc1c2cc95b1"
CONTRACT_SHA256="d344091e062685f313e695f6f92f921a8fc22753cb30520f4c1e653f327eba0f"
class PinnedPandaPushSimulatorError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise PinnedPandaPushSimulatorError("simulator JSON differs") from error
 if not isinstance(value,dict):raise PinnedPandaPushSimulatorError("simulator JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def verify_pinned_panda_push_simulator(predecessor_path:Path,contract_path:Path)->dict[str,Any]:
 predecessor=_load(predecessor_path);unsigned=dict(predecessor);identity=unsigned.pop("evidence_identity",None)
 if not(predecessor.get("schema")=="worldmodel.round664.virtual-xarm-push-semantic-lineage-evidence.v1" and predecessor.get("round_continuation_authorized") is False and identity==PREDECESSOR==hashlib.sha256(canonical(unsigned)).hexdigest()):raise PinnedPandaPushSimulatorError("Round 664 stop evidence differs")
 if _sha(contract_path)!=CONTRACT_SHA256:raise PinnedPandaPushSimulatorError("frozen simulator contract differs")
 contract=_load(contract_path)
 if not(contract.get("schema")=="worldmodel.round665.pinned-panda-push-simulator-contract.v1" and contract.get("status")=="frozen-before-collection" and contract["predecessor"]["evidence_identity"]==identity):raise PinnedPandaPushSimulatorError("simulator contract lineage differs")
 try:
  import pybullet as bullet
  import pybullet_data
 except ImportError as error:raise PinnedPandaPushSimulatorError("pinned PyBullet runtime is unavailable") from error
 runtime=contract["runtime"];binary=Path(bullet.__file__);data_root=Path(pybullet_data.getDataPath())
 if not(importlib.metadata.version("pybullet")==runtime["version"] and bullet.getAPIVersion()==runtime["api_version"] and binary.stat().st_size==runtime["binary_bytes"] and _sha(binary)==runtime["binary_sha256"]):raise PinnedPandaPushSimulatorError("PyBullet runtime identity differs")
 assets=[]
 for row in contract["assets"]:
  path=data_root/row["path"]
  if not(path.is_file() and path.stat().st_size==row["bytes"] and _sha(path)==row["sha256"]):raise PinnedPandaPushSimulatorError("simulator asset identity differs")
  assets.append(dict(row))
 client=bullet.connect(bullet.DIRECT)
 if client<0:raise PinnedPandaPushSimulatorError("DIRECT connection failed")
 try:
  bullet.setAdditionalSearchPath(str(data_root),physicsClientId=client);bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1,numSolverIterations=contract["physics"]["solver_iterations"],physicsClientId=client);bullet.setTimeStep(contract["physics"]["fixed_time_step_seconds"],physicsClientId=client);bullet.setGravity(*contract["physics"]["gravity_m_s2"],physicsClientId=client)
  plane=bullet.loadURDF("plane.urdf",physicsClientId=client);robot=bullet.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=client);cube=bullet.loadURDF("cube_small.urdf",[0.55,0.0,0.025],physicsClientId=client)
  if not(plane>=0 and robot>=0 and cube>=0 and bullet.getNumJoints(robot,physicsClientId=client)==12):raise PinnedPandaPushSimulatorError("simulator topology differs")
  link=bullet.getJointInfo(robot,contract["robot"]["end_effector_link_index"],physicsClientId=client)
  if link[1].decode("utf-8")!="panda_grasptarget_hand":raise PinnedPandaPushSimulatorError("end-effector link differs")
 finally:bullet.disconnect(client)
 result={"schema":"worldmodel.round665.pinned-panda-push-simulator-certificate.v1","status":"pinned_semantically_complete_simulator_ready_for_collection","predecessor_evidence_identity":identity,"contract_sha256":CONTRACT_SHA256,"runtime":runtime,"assets":assets,"physics":contract["physics"],"robot":contract["robot"],"action_semantics":contract["action"],"state_semantics":contract["state"],"episode_contract":contract["episode"],"collection_contract":contract["collection"],"state_semantics_complete":True,"action_semantics_complete":True,"frame_semantics_complete":True,"unit_semantics_complete":True,"control_semantics_complete":True,"timing_semantics_complete":True,"semantic_training_eligible":True,"collection_authorized":True,"visual_processing_performed":False,"split_materialized":False,"targets_materialized":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["pinned_panda_push_simulator_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

__all__=["PinnedPandaPushSimulatorError","verify_pinned_panda_push_simulator"]
