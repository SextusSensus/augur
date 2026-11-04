from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.pinned_panda_push_collection import ENTRY_ORDER,_collect_arrays,_read_npz,_write_npz
from src.variable_scene_reasoning_contract import canonical
GATE2_ID="5765ea76186f3bca527aba9b5766284505e814582476a1878b6c8325ce72f7b0"
POLICY_SHA256="dadd2697d347bb03317da27d8695320186a0984f5ec3c66035f64a9a3a4609a2"
class FreshPhysicalDecisionCollectionError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionCollectionError("collection JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _segment_policy(policy:dict[str,Any],name:str)->dict[str,Any]:
 row=policy["segments"][name];return {"episodes":row["episodes"],"steps_per_episode":policy["steps_per_episode"],"base_seed":row["base_seed"],"policy":row["policy"],"quality_thresholds":{**policy["quality_thresholds"],"terminal_count":row["episodes"]}}
def collect_fresh_physical_decision_dataset(gate2_path:Path,roles_path:Path,policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 gate2=_load(gate2_path);roles=_load(roles_path);policy=_load(policy_path)
 if not(gate2.get("schema")=="worldmodel.round667.fresh-physical-decision-seed-role-evidence.v1" and gate2.get("status")=="pass" and gate2.get("evidence_identity")==GATE2_ID and _self_valid(gate2)):raise FreshPhysicalDecisionCollectionError("Gate 2 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise FreshPhysicalDecisionCollectionError("frozen collection policy differs")
 if roles.get("seed_role_commitment_receipt_id")!=policy.get("seed_role_commitment_receipt_id") or roles.get("simulator_calls_performed") or roles.get("data_collected"):raise FreshPhysicalDecisionCollectionError("seed-role commitment differs")
 nominal,nominal_quality=_collect_arrays(_segment_policy(policy,"nominal"));stress,stress_quality=_collect_arrays(_segment_policy(policy,"stress"));arrays={key:np.concatenate((nominal[key],stress[key]),axis=0) for key in (x[:-4] for x in ENTRY_ORDER)}
 if not np.array_equal(arrays["seed"],np.arange(667000,667400,dtype=np.int64)):raise FreshPhysicalDecisionCollectionError("collected seed order differs")
 displacement=np.linalg.norm(arrays["state"][:,-1,3:5]-arrays["initial_cube"][:,:2],axis=1);contact=np.max(arrays["state"][:,:,12],axis=1)>0.5;quality={"contact_episode_count":int(contact.sum()),"contact_episode_fraction":float(contact.mean()),"moved_episode_count":int((displacement>=policy["quality_thresholds"]["moved_cube_distance_metres"]).sum()),"moved_episode_fraction":float((displacement>=policy["quality_thresholds"]["moved_cube_distance_metres"]).mean()),"median_cube_displacement_metres":float(np.median(displacement)),"maximum_cube_displacement_metres":float(displacement.max()),"maximum_initial_cube_position_error_metres":float(max(nominal_quality["maximum_initial_cube_position_error_metres"],stress_quality["maximum_initial_cube_position_error_metres"])),"terminal_count":int(arrays["done"].sum())}
 threshold=policy["quality_thresholds"]
 if not(quality["contact_episode_fraction"]>=threshold["minimum_contact_episode_fraction"] and quality["moved_episode_fraction"]>=threshold["minimum_moved_episode_fraction"] and quality["median_cube_displacement_metres"]>=threshold["minimum_median_cube_displacement_metres"] and quality["maximum_initial_cube_position_error_metres"]<=threshold["maximum_initial_cube_position_error_metres"] and quality["terminal_count"]==threshold["terminal_count"]):raise FreshPhysicalDecisionCollectionError("collection quality threshold failed")
 _write_npz(dataset_path,arrays);cert={key:{"shape":list(value.shape),"dtype":str(value.dtype),"sha256":hashlib.sha256(value.tobytes(order="C")).hexdigest()} for key,value in arrays.items()}
 result={"schema":"worldmodel.round667.fresh-physical-decision-dataset-manifest.v1","status":"fresh_structured_collection_complete_protected_targets_sealed","gate2_evidence_identity":GATE2_ID,"seed_role_commitment_receipt_id":roles["seed_role_commitment_receipt_id"],"dataset_path":dataset_path.name,"dataset_bytes":dataset_path.stat().st_size,"dataset_sha256":_sha(dataset_path),"array_certificates":cert,"quality":quality,"segment_quality":{"nominal":nominal_quality,"stress":stress_quality},"episode_count":400,"transition_count":25600,"seed_first":667000,"seed_last":667399,"structured_nonvisual_only":True,"rendering_performed":False,"protected_targets_materialized":True,"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"decision_heldout_targets_opened":False,"stress_targets_opened":False,"training_executed":False,"inference_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["dataset_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();manifest_path.write_bytes(canonical(result));return result
def verify_fresh_physical_decision_dataset(policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 policy=_load(policy_path);manifest=_load(manifest_path);unsigned=dict(manifest);receipt=unsigned.pop("dataset_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(unsigned)).hexdigest() or manifest["dataset_sha256"]!=_sha(dataset_path):raise FreshPhysicalDecisionCollectionError("dataset manifest differs")
 arrays=_read_npz(dataset_path)
 for key,spec in policy["arrays"].items():
  value=arrays[key];certificate=manifest["array_certificates"][key]
  if list(value.shape)!=spec["shape"] or str(value.dtype)!=spec["dtype"] or certificate["sha256"]!=hashlib.sha256(value.tobytes(order="C")).hexdigest():raise FreshPhysicalDecisionCollectionError("dataset array differs")
 if not(np.isfinite(arrays["state"]).all() and np.isfinite(arrays["action"]).all() and np.isfinite(arrays["reward"]).all() and np.array_equal(arrays["seed"],np.arange(667000,667400)) and arrays["done"][:,:-1].sum()==0 and arrays["done"][:,-1].all()):raise FreshPhysicalDecisionCollectionError("dataset values differ")
 return manifest
__all__=["FreshPhysicalDecisionCollectionError","collect_fresh_physical_decision_dataset","verify_fresh_physical_decision_dataset"]
