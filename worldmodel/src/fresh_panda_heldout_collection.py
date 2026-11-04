from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.pinned_panda_push_collection import _collect_arrays,_read_npz,_write_npz
from src.variable_scene_reasoning_contract import canonical
GATE1_ID="feda10460b0ac9e55a9eaaadc32acb6ef1cd5d1019d66f653ebfa88437ad456b";POLICY_SHA256="fcbd4a457a21d893d5b6fdb410d9f438b36b7d88018d266550c77b432b3d677b"
class FreshPandaHeldoutCollectionError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise FreshPandaHeldoutCollectionError("fresh-heldout JSON differs") from error
 if not isinstance(value,dict):raise FreshPandaHeldoutCollectionError("fresh-heldout JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def collect_fresh_panda_heldout(gate1_path:Path,policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 gate1=_load(gate1_path)
 if not(gate1.get("schema")=="worldmodel.round666.fresh-panda-campaign-reset-evidence.v1" and gate1.get("status")=="pass" and gate1.get("evidence_identity")==GATE1_ID and _self_valid(gate1) and gate1.get("fresh_heldout_collection_authorized") is True):raise FreshPandaHeldoutCollectionError("Gate 1 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise FreshPandaHeldoutCollectionError("frozen collection policy differs")
 policy=_load(policy_path)
 if not(policy.get("schema")=="worldmodel.round666.fresh-heldout-collection-policy.v1" and policy.get("status")=="frozen-before-collection" and policy.get("gate1_evidence_identity")==GATE1_ID):raise FreshPandaHeldoutCollectionError("collection policy lineage differs")
 arrays,quality=_collect_arrays(policy);threshold=policy["quality_thresholds"]
 if not(quality["contact_episode_fraction"]>=threshold["minimum_contact_episode_fraction"] and quality["moved_episode_fraction"]>=threshold["minimum_moved_episode_fraction"] and quality["median_cube_displacement_metres"]>=threshold["minimum_median_cube_displacement_metres"] and quality["maximum_initial_cube_position_error_metres"]<=threshold["maximum_initial_cube_position_error_metres"] and quality["terminal_count"]==threshold["terminal_count"]):raise FreshPandaHeldoutCollectionError("fresh-heldout quality threshold failed")
 _write_npz(dataset_path,arrays);certificates={key:{"shape":list(value.shape),"dtype":str(value.dtype),"sha256":hashlib.sha256(value.tobytes(order="C")).hexdigest()} for key,value in arrays.items()};result={"schema":"worldmodel.round666.fresh-heldout-dataset-manifest.v1","status":"fresh_heldout_structured_collection_complete_targets_sealed","gate1_evidence_identity":GATE1_ID,"policy_sha256":POLICY_SHA256,"dataset_path":dataset_path.name,"dataset_bytes":dataset_path.stat().st_size,"dataset_sha256":_sha(dataset_path),"array_certificates":certificates,"quality":quality,"episode_count":48,"transition_count":3072,"seed_first":int(arrays["seed"][0]),"seed_last":int(arrays["seed"][-1]),"visual_observations":False,"rendering_performed":False,"heldout_targets_opened":False,"inference_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["fresh_heldout_dataset_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();manifest_path.parent.mkdir(parents=True,exist_ok=True);manifest_path.write_bytes(canonical(result));return result
def verify_fresh_panda_heldout(gate1_path:Path,policy_path:Path,dataset_path:Path,manifest_path:Path)->dict[str,Any]:
 manifest=_load(manifest_path);unsigned=dict(manifest);receipt=unsigned.pop("fresh_heldout_dataset_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(unsigned)).hexdigest() or manifest.get("gate1_evidence_identity")!=GATE1_ID or manifest.get("policy_sha256")!=POLICY_SHA256 or manifest.get("dataset_sha256")!=_sha(dataset_path):raise FreshPandaHeldoutCollectionError("fresh-heldout manifest differs")
 arrays=_read_npz(dataset_path);policy=_load(policy_path)
 for key,spec in policy["arrays"].items():
  value=arrays[key];cert=manifest["array_certificates"][key]
  if list(value.shape)!=spec["shape"] or str(value.dtype)!=spec["dtype"] or hashlib.sha256(value.tobytes(order="C")).hexdigest()!=cert["sha256"]:raise FreshPandaHeldoutCollectionError("fresh-heldout array differs")
 if not(np.isfinite(arrays["state"]).all() and np.isfinite(arrays["action"]).all() and np.array_equal(arrays["seed"],np.arange(666000,666048)) and arrays["done"][:,:-1].sum()==0 and arrays["done"][:,-1].all()):raise FreshPandaHeldoutCollectionError("fresh-heldout values differ")
 return manifest
__all__=["FreshPandaHeldoutCollectionError","collect_fresh_panda_heldout","verify_fresh_panda_heldout"]
