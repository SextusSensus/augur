from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from src.variable_scene_reasoning_contract import canonical

PREDECESSOR="c809ed1024fa4aaf5259566db0bb1421212a4d57fadeecacec6cd05d4ebe1cfb"
CONTRACT_SHA256="c9849fb12bd6dbd846fb5718327c3e5a0f6756daf42bd2507313090b7b506521"
VISUAL_EXTENSIONS={".mp4",".avi",".mov",".mkv",".webm",".jpg",".jpeg",".png"}

class VirtualXarmPushSourceError(ValueError):pass
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise VirtualXarmPushSourceError("JSON differs") from error
 if not isinstance(value,dict):raise VirtualXarmPushSourceError("JSON root differs")
 return value

def verify_virtual_xarm_push_source(predecessor_path:Path,contract_path:Path,cache_root:Path)->dict[str,Any]:
 predecessor=_load(predecessor_path);unsigned=dict(predecessor);identity=unsigned.pop("evidence_identity",None)
 if not(predecessor.get("schema")=="worldmodel.round663.packaging-regression-seal-evidence.v1" and predecessor.get("seal_gate_closed") is True and predecessor.get("implementation_verdict")=="real_xarm_cross_embodiment_heldout_rejected_result_round_sealed" and identity==PREDECESSOR==hashlib.sha256(canonical(unsigned)).hexdigest()):raise VirtualXarmPushSourceError("Round 663 seal differs")
 if _sha(contract_path)!=CONTRACT_SHA256:raise VirtualXarmPushSourceError("frozen source contract differs")
 contract=_load(contract_path)
 if contract.get("schema")!="worldmodel.round664.virtual-xarm-push-source-contract.v1" or contract["predecessor"]["evidence_identity"]!=identity:raise VirtualXarmPushSourceError("contract lineage differs")
 expected={row["path"]:row for row in contract["required_files"]};actual={p.relative_to(cache_root).as_posix():p for p in cache_root.rglob("*") if p.is_file()}
 if set(actual)!=set(expected):raise VirtualXarmPushSourceError("cache file set differs")
 artifacts=[]
 for name,row in expected.items():
  path=actual[name]
  if name.startswith(tuple(contract["forbidden"]["path_prefixes"])) or path.suffix.lower() in VISUAL_EXTENSIONS:raise VirtualXarmPushSourceError("visual artifact exists")
  if path.stat().st_size!=row["bytes"] or _sha(path)!=row["sha256"]:raise VirtualXarmPushSourceError("artifact identity differs")
  artifacts.append(dict(row))
 info=_load(cache_root/"meta/info.json");features=info.get("features",{});state=features.get("observation.state",{});action=features.get("action",{});videos=sorted(k for k,v in features.items() if v.get("dtype")=="video");wanted=contract["expected"]
 if not(info.get("robot_type")==contract["dataset"]["publisher_robot_type_field"] and info.get("total_episodes")==wanted["total_episodes"] and info.get("total_frames")==wanted["total_frames"] and info.get("total_tasks")==wanted["total_tasks"] and info.get("fps")==wanted["fps"] and state.get("shape")==[wanted["state_dimension"]] and action.get("shape")==[wanted["action_dimension"]] and len(videos)==wanted["video_stream_count_in_publisher_schema"]):raise VirtualXarmPushSourceError("publisher metadata differs")
 frame=pd.read_parquet(cache_root/"data/chunk-000/file-000.parquet");required={"observation.state","action","episode_index","frame_index","timestamp","next.reward","next.done","index","task_index"}
 if set(frame.columns)!=required or len(frame)!=wanted["total_frames"]:raise VirtualXarmPushSourceError("structured columns differ")
 states=np.stack(frame["observation.state"]);actions=np.stack(frame["action"]);episode_sizes=frame.groupby("episode_index",sort=True).size().to_numpy();terminals=frame["next.done"].to_numpy(dtype=bool);indices=frame["index"].to_numpy();timestamps_ok=all(np.allclose(group["timestamp"].to_numpy(),np.arange(len(group))/wanted["fps"],rtol=0,atol=1e-6) for _,group in frame.groupby("episode_index",sort=True))
 if not(states.shape==(wanted["total_frames"],wanted["state_dimension"]) and actions.shape==(wanted["total_frames"],wanted["action_dimension"]) and np.isfinite(states).all() and np.isfinite(actions).all() and np.all(episode_sizes==wanted["frames_per_episode"]) and int(terminals.sum())==wanted["terminal_count"] and np.array_equal(indices,np.arange(len(frame))) and timestamps_ok):raise VirtualXarmPushSourceError("trajectory structure differs")
 tasks=pd.read_parquet(cache_root/"meta/tasks.parquet")
 if list(tasks.index)!=["Push the cube onto the target."] or tasks["task_index"].tolist()!=[0]:raise VirtualXarmPushSourceError("task differs")
 result={"schema":"worldmodel.round664.virtual-xarm-push-source-certificate.v1","status":"immutable_virtual_structured_source_verified_semantics_pending","predecessor_evidence_identity":identity,"dataset_id":contract["dataset"]["id"],"dataset_revision":contract["dataset"]["revision"],"dataset_license":contract["dataset"]["license"],"dataset_public":True,"dataset_gated":False,"collection_domain":contract["dataset"]["collection_domain"],"hardware_evidence":False,"publisher_robot_type_field":info["robot_type"],"primary_provenance":contract["primary_provenance"],"artifact_certificates":artifacts,"publisher_file_count":len(artifacts),"publisher_bytes_verified":sum(row["bytes"] for row in artifacts),"data_shard_count":1,"publisher_episode_count":int(frame["episode_index"].nunique()),"publisher_frame_count":len(frame),"publisher_task_count":int(frame["task_index"].nunique()),"frames_per_episode":int(episode_sizes[0]),"fps":info["fps"],"state_dimension":states.shape[1],"action_dimension":actions.shape[1],"terminal_count":int(terminals.sum()),"global_index_contiguous":True,"timestamps_valid":True,"all_values_finite":True,"publisher_video_stream_count":len(videos),"video_files_downloaded":0,"visual_processing_performed":False,"semantic_qualification_required":True,"semantic_qualification_completed":False,"semantic_training_eligible":False,"episode_roles_assigned":False,"targets_materialized":False,"inference_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["virtual_xarm_push_source_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

__all__=["VirtualXarmPushSourceError","verify_virtual_xarm_push_source"]
