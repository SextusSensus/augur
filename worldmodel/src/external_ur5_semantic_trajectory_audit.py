from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE="f4ce5d9f5aacd74e3c0fa5e7a93eb5774ed0953616790af09aa57f096c527025"
POLICY_SHA256="08cdbcb5d9b543e8477aff0b4a211547c188b4447919df3f624b88786fdf69e7"
class ExternalUr5SemanticTrajectoryAuditError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise ExternalUr5SemanticTrajectoryAuditError("audit JSON differs") from error
 if not isinstance(value,dict):raise ExternalUr5SemanticTrajectoryAuditError("audit JSON root differs")
 return value
def _self_valid(value):
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def audit_external_ur5_semantic_trajectories(gate1_path:Path,policy_path:Path,cache_root:Path)->dict[str,Any]:
 try:
  import numpy as np
  import pyarrow.parquet as pq
 except ImportError as error:raise ExternalUr5SemanticTrajectoryAuditError("numpy and pyarrow are required") from error
 gate1=_load(gate1_path)
 if not (gate1.get("schema")=="worldmodel.round662.external-ur5-source-evidence.v1" and gate1.get("status")=="pass" and gate1.get("evidence_identity")==GATE1_EVIDENCE and _self_valid(gate1)):raise ExternalUr5SemanticTrajectoryAuditError("Gate 1 evidence differs")
 if hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA256:raise ExternalUr5SemanticTrajectoryAuditError("frozen audit policy differs")
 policy=_load(policy_path)
 if not (policy.get("schema")=="worldmodel.round662.ur5-semantic-trajectory-audit-policy.v1" and policy.get("status")=="frozen-before-audit" and policy.get("gate1_evidence_identity")==GATE1_EVIDENCE):raise ExternalUr5SemanticTrajectoryAuditError("audit policy lineage differs")
 for relative,expected_hash in policy["required_content_sha256"].items():
  if hashlib.sha256((cache_root/relative).read_bytes()).hexdigest()!=expected_hash:raise ExternalUr5SemanticTrajectoryAuditError("publisher audit content differs")
 provenance=policy["conversion_provenance"];semantics=policy["semantic_contract"]
 if not (provenance["openvla_commit"]=="9423e9cee3c82628603e2521b4122a642a07ff3a" and provenance["transform_source"]["sha256"]=="dfb009cbaa28eb1cc85b3baf41d1d655aee4d7e24118a8088e3b30baa71fd254" and semantics["converted_state_slice"]=="robot_state[:,6:14]" and semantics["quaternion_order"]=="xyzw"):raise ExternalUr5SemanticTrajectoryAuditError("conversion provenance differs")
 info=_load(cache_root/"meta/info.json");expected=policy["expected"]
 if not (info["robot_type"]==expected["robot_type_publisher_field"] and info["total_episodes"]==expected["episodes"] and info["total_frames"]==expected["frames"] and info["total_tasks"]==expected["tasks"] and info["fps"]==expected["fps"] and info["features"]["observation.state"]["shape"]==[8] and info["features"]["action"]["shape"]==[7]):raise ExternalUr5SemanticTrajectoryAuditError("publisher metadata differs")
 table=pq.read_table(cache_root/"data/chunk-000/file-000.parquet");episodes_table=pq.read_table(cache_root/"meta/episodes/chunk-000/file-000.parquet");tasks_table=pq.read_table(cache_root/"meta/tasks.parquet")
 if table.num_rows!=expected["frames"] or table.column_names!=policy["required_tabular_columns"] or any("image" in name.lower() or "video" in name.lower() for name in table.column_names):raise ExternalUr5SemanticTrajectoryAuditError("tabular schema differs")
 if episodes_table.num_rows!=expected["episodes"] or tasks_table.num_rows!=expected["tasks"]:raise ExternalUr5SemanticTrajectoryAuditError("metadata count differs")
 task_registry={int(row["task_index"]):row["__index_level_0__"] for row in tasks_table.to_pylist()}
 if set(task_registry)!=set(range(5)) or len(set(task_registry.values()))!=5:raise ExternalUr5SemanticTrajectoryAuditError("task registry differs")
 states=np.asarray(table["observation.state"].to_pylist(),dtype=np.float64);actions=np.asarray(table["action"].to_pylist(),dtype=np.float64);episode_ids=np.asarray(table["episode_index"],dtype=np.int64);frames=np.asarray(table["frame_index"],dtype=np.int64);timestamps=np.asarray(table["timestamp"],dtype=np.float64);terminals=np.asarray(table["next.done"],dtype=bool);indices=np.asarray(table["index"],dtype=np.int64);task_ids=np.asarray(table["task_index"],dtype=np.int64)
 if states.shape!=(expected["frames"],8) or actions.shape!=(expected["frames"],7) or not np.isfinite(states).all() or not np.isfinite(actions).all():raise ExternalUr5SemanticTrajectoryAuditError("state/action values differ")
 metadata=episodes_table.select(["episode_index","data/chunk_index","data/file_index","dataset_from_index","dataset_to_index","tasks","length"]).to_pylist();cursor=0;lengths=[];translation_deltas=[];translation_actions=[];quaternion_dots=[];max_time_error=0.0;task_episode_counts={name:0 for name in task_registry.values()};task_frame_counts={name:0 for name in task_registry.values()}
 for episode,meta in enumerate(metadata):
  length=int(meta["length"]);start,stop=cursor,cursor+length;lengths.append(length)
  if not (int(meta["episode_index"])==episode and int(meta["data/chunk_index"])==int(meta["data/file_index"])==0 and int(meta["dataset_from_index"])==start and int(meta["dataset_to_index"])==stop and len(meta["tasks"])==1):raise ExternalUr5SemanticTrajectoryAuditError("episode metadata differs")
  task=meta["tasks"][0];task_episode_counts[task]+=1;task_frame_counts[task]+=length
  if not (np.array_equal(episode_ids[start:stop],np.full(length,episode)) and np.array_equal(frames[start:stop],np.arange(length)) and np.array_equal(indices[start:stop],np.arange(start,stop)) and all(task_registry[int(value)]==task for value in task_ids[start:stop])):raise ExternalUr5SemanticTrajectoryAuditError("row continuity differs")
  error=float(np.max(np.abs(timestamps[start:stop]-np.arange(length)/expected["fps"])));max_time_error=max(max_time_error,error)
  if error>policy["tolerances"]["timestamp_absolute_seconds"] or terminals[start:stop].sum()!=1 or not terminals[stop-1] or terminals[start:stop-1].any():raise ExternalUr5SemanticTrajectoryAuditError("time or terminal continuity differs")
  translation_deltas.append(states[start+1:stop,:3]-states[start:stop-1,:3]);translation_actions.append(actions[start:stop-1,:3]);quaternion_dots.append(np.sum(states[start+1:stop,3:7]*states[start:stop-1,3:7],axis=1));cursor=stop
 if cursor!=expected["frames"] or min(lengths)!=expected["episode_length_minimum"] or max(lengths)!=expected["episode_length_maximum"]:raise ExternalUr5SemanticTrajectoryAuditError("coverage or episode length differs")
 qnorm=np.linalg.norm(states[:,3:7],axis=1);qerr=float(np.max(np.abs(qnorm-1)));dots=np.concatenate(quaternion_dots)
 if qerr>policy["tolerances"]["quaternion_norm_absolute"] or float(dots.min())<=0:raise ExternalUr5SemanticTrajectoryAuditError("quaternion topology differs")
 tolerance=policy["tolerances"]["unit_interval"]
 if not set(np.unique(states[:,-1])).issubset({0.0,1.0}) or not set(np.unique(actions[:,-1])).issubset({0.0,1.0}) or states[:,-1].min() < -tolerance or actions[:,-1].max()>1+tolerance:raise ExternalUr5SemanticTrajectoryAuditError("gripper semantics differ")
 delta=np.concatenate(translation_deltas);command=np.concatenate(translation_actions);matrix=np.asarray(policy["frame_consistency_test"]["diagnostic_signed_axis_permutation"],dtype=np.float64);identity_rmse=float(np.sqrt(np.mean((delta-command)**2)));mapped_rmse=float(np.sqrt(np.mean((delta-command@matrix)**2)));corr=np.corrcoef(delta.T,command.T)[:3,3:];test=policy["frame_consistency_test"]
 contradiction=identity_rmse>=test["identity_rmse_minimum"] and mapped_rmse<=test["signed_permutation_rmse_maximum"] and corr[0,1]>=test["required_correlation"]["state_dx_vs_action_dy_minimum"] and corr[1,0]>=test["required_correlation"]["state_dy_vs_action_dx_minimum"] and -corr[2,2]>=test["required_correlation"]["state_dz_vs_negative_action_dz_minimum"]
 if not contradiction:raise ExternalUr5SemanticTrajectoryAuditError("frozen frame contradiction signature differs")
 result={"schema":"worldmodel.round662.ur5-semantic-trajectory-audit-certificate.v1","status":"audit_verified_semantic_training_blocked","gate1_evidence_identity":GATE1_EVIDENCE,"external_ur5_source_receipt_id":gate1["external_ur5_source_receipt_id"],"conversion_provenance":provenance,"semantic_contract":semantics,"episode_count":1000,"frame_count":97939,"transition_count":96939,"task_count":5,"fps":5,"time_step_seconds":0.2,"state_dimension":8,"action_dimension":7,"episode_length_minimum":min(lengths),"episode_length_maximum":max(lengths),"terminal_count":int(terminals.sum()),"maximum_timestamp_error_seconds":max_time_error,"state_coordinate_minima":states.min(axis=0).tolist(),"state_coordinate_maxima":states.max(axis=0).tolist(),"action_coordinate_minima":actions.min(axis=0).tolist(),"action_coordinate_maxima":actions.max(axis=0).tolist(),"maximum_quaternion_norm_error":qerr,"minimum_adjacent_quaternion_dot":float(dots.min()),"task_episode_counts":task_episode_counts,"task_frame_counts":task_frame_counts,"documented_identity_translation_rmse":identity_rmse,"diagnostic_signed_axis_permutation_translation_rmse":mapped_rmse,"translation_delta_action_correlation_matrix":corr.tolist(),"documented_frame_semantics_contradicted_by_trajectory":True,"empirical_axis_repair_authorized":False,"all_values_finite":True,"episode_metadata_ranges_match":True,"episode_tasks_match_registry":True,"semantic_qualification_completed":False,"semantic_training_eligible":False,"round_continuation_authorized":False,"blocking_reason":"documented_shared_robot_base_frame_is_inconsistent_with_observed_signed_axis_permutation_and_no_authoritative_conversion_provenance_resolves_it","visual_processing_performed":False,"prediction_targets_materialized":False,"split_materialized":False,"test_targets_opened":False,"inference_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["ur5_semantic_trajectory_audit_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalUr5SemanticTrajectoryAuditError","audit_external_ur5_semantic_trajectories"]
