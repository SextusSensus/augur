from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.pinned_panda_push_collection import ENTRY_ORDER,_collect_arrays,_read_npz,_write_npz
from src.variable_scene_reasoning_contract import canonical
GATE3_ID="d061738954aa183c336815d04df3220479f2f77fbb4beb3d0c0b728d53b016cf"
class FeasibleRobustDecisionCollectionError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionCollectionError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def segment(policy,name):
 row=policy["segments"][name];return {"episodes":row["episodes"],"steps_per_episode":policy["steps_per_episode"],"base_seed":row["base_seed"],"policy":row["policy"],"quality_thresholds":{**policy["quality_thresholds"],"terminal_count":row["episodes"]}}
def collect(gate3_path:Path,roles_path:Path,policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 gate3=load(gate3_path);roles=load(roles_path);policy=load(policy_path)
 if gate3.get("evidence_identity")!=GATE3_ID or gate3.get("status")!="pass" or not valid(gate3):raise FeasibleRobustDecisionCollectionError("Gate 3 differs")
 if roles.get("seed_role_commitment_id")!=policy.get("seed_role_commitment_id") or roles.get("campaign_simulator_calls_performed") or roles.get("campaign_data_collected"):raise FeasibleRobustDecisionCollectionError("role commitment differs")
 parts=[];segment_quality={}
 for name in ("train","protected_nominal","stress"):
  arrays,quality=_collect_arrays(segment(policy,name));parts.append(arrays);segment_quality[name]=quality
 arrays={key:np.concatenate([part[key] for part in parts],axis=0) for key in (entry[:-4] for entry in ENTRY_ORDER)}
 if not np.array_equal(arrays["seed"],np.arange(668100,668676,dtype=np.int64)):raise FeasibleRobustDecisionCollectionError("seed order differs")
 displacement=np.linalg.norm(arrays["state"][:,-1,3:5]-arrays["initial_cube"][:,:2],axis=1);contact=np.max(arrays["state"][:,:,12],axis=1)>.5;threshold=policy["quality_thresholds"]
 quality={"contact_episode_count":int(contact.sum()),"contact_episode_fraction":float(contact.mean()),"moved_episode_count":int((displacement>=threshold["moved_cube_distance_metres"]).sum()),"moved_episode_fraction":float((displacement>=threshold["moved_cube_distance_metres"]).mean()),"median_cube_displacement_metres":float(np.median(displacement)),"maximum_cube_displacement_metres":float(displacement.max()),"maximum_initial_cube_position_error_metres":float(max(row["maximum_initial_cube_position_error_metres"] for row in segment_quality.values())),"terminal_count":int(arrays["done"].sum())}
 if not(quality["contact_episode_fraction"]>=threshold["minimum_contact_episode_fraction"] and quality["moved_episode_fraction"]>=threshold["minimum_moved_episode_fraction"] and quality["median_cube_displacement_metres"]>=threshold["minimum_median_cube_displacement_metres"] and quality["maximum_initial_cube_position_error_metres"]<=threshold["maximum_initial_cube_position_error_metres"] and quality["terminal_count"]==threshold["terminal_count"]):raise FeasibleRobustDecisionCollectionError("quality threshold failed")
 _write_npz(dataset_path,arrays);cert={key:{"shape":list(value.shape),"dtype":str(value.dtype),"sha256":hashlib.sha256(value.tobytes(order="C")).hexdigest()} for key,value in arrays.items()};result={"schema":"worldmodel.round668.structured-dataset-manifest.v1","status":"fresh_structured_collection_complete_protected_targets_sealed","gate3_evidence_identity":GATE3_ID,"seed_role_commitment_id":roles["seed_role_commitment_id"],"collection_policy_sha256":sha(policy_path),"dataset_path":dataset_path.name,"dataset_bytes":dataset_path.stat().st_size,"dataset_sha256":sha(dataset_path),"array_certificates":cert,"quality":quality,"segment_quality":segment_quality,"episode_count":576,"transition_count":46080,"seed_first":668100,"seed_last":668675,"structured_nonvisual_only":True,"rendering_performed":False,"protected_targets_materialized":True,"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"decision_heldout_targets_opened":False,"stress_targets_opened":False,"training_performed":False,"inference_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["dataset_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();manifest_path.write_bytes(canonical(result));return result
def verify(policy_path:Path,dataset_path:Path,manifest_path:Path)->dict:
 policy=load(policy_path);result=load(manifest_path);body=dict(result);receipt=body.pop("dataset_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(body)).hexdigest() or result["dataset_sha256"]!=sha(dataset_path) or result["collection_policy_sha256"]!=sha(policy_path):raise FeasibleRobustDecisionCollectionError("manifest differs")
 arrays=_read_npz(dataset_path)
 for key,spec in policy["arrays"].items():
  value=arrays[key]
  if list(value.shape)!=spec["shape"] or str(value.dtype)!=spec["dtype"] or result["array_certificates"][key]["sha256"]!=hashlib.sha256(value.tobytes(order="C")).hexdigest():raise FeasibleRobustDecisionCollectionError("array differs")
 if not(np.isfinite(arrays["state"]).all() and np.isfinite(arrays["action"]).all() and np.isfinite(arrays["reward"]).all() and np.array_equal(arrays["seed"],np.arange(668100,668676)) and not arrays["done"][:,:-1].any() and arrays["done"][:,-1].all()):raise FeasibleRobustDecisionCollectionError("values differ")
 return result
__all__=["FeasibleRobustDecisionCollectionError","collect","verify"]
