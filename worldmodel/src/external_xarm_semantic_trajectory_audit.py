from __future__ import annotations
import hashlib, json
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE = "1518653f21af0b276f9e6a8c33fa11dfe4670225897d80be1a06ed2ace13609d"
POLICY_SHA256 = "23a470e135182fed0421565a332330916024d078fd699a69780e912e6526cbee"

class ExternalXarmSemanticTrajectoryAuditError(ValueError):
    pass

def _load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error: raise ExternalXarmSemanticTrajectoryAuditError("audit JSON differs") from error
    if not isinstance(value, dict): raise ExternalXarmSemanticTrajectoryAuditError("audit JSON root differs")
    return value

def _self_valid(value):
    unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()

def audit_external_xarm_semantic_trajectories(gate1_path: Path, policy_path: Path, cache_root: Path) -> dict[str, Any]:
    try:
        import numpy as np
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalXarmSemanticTrajectoryAuditError("numpy and pyarrow are required") from error
    gate1 = _load(gate1_path)
    if not (gate1.get("schema") == "worldmodel.round663.external-xarm-source-evidence.v1" and gate1.get("status") == "pass" and gate1.get("evidence_identity") == GATE1_EVIDENCE and _self_valid(gate1)):
        raise ExternalXarmSemanticTrajectoryAuditError("Gate 1 evidence differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise ExternalXarmSemanticTrajectoryAuditError("frozen audit policy differs")
    policy = _load(policy_path)
    if not (policy.get("schema") == "worldmodel.round663.xarm-semantic-trajectory-audit-policy.v1" and policy.get("gate1_evidence_identity") == GATE1_EVIDENCE):
        raise ExternalXarmSemanticTrajectoryAuditError("audit policy lineage differs")
    for relative, expected_hash in policy["required_content_sha256"].items():
        if hashlib.sha256((cache_root / relative).read_bytes()).hexdigest() != expected_hash:
            raise ExternalXarmSemanticTrajectoryAuditError("publisher audit content differs")
    provenance, semantics = policy["conversion_provenance"], policy["semantic_contract"]
    if not (provenance["lerobot_commit"] == "9f751093bc21d868b9b51fd1efe10c5122b0e54e" and provenance["configs_source"]["sha256"] == "19d3647c624f3e066faad700b210653396ebae1f1a2f4730a04aaaec58729818" and provenance["formatter_source"]["sha256"] == "f440677b0b04c9c32a6558bfa3b16b194025ef3177044a5b906a4c1988c4fd46" and semantics["converted_state_availability_mask"] == [True, True, True, True, True, True, False, False]):
        raise ExternalXarmSemanticTrajectoryAuditError("conversion provenance differs")
    info, expected = _load(cache_root / "meta/info.json"), policy["expected"]
    if not (info["robot_type"] == expected["robot_type_publisher_field"] and info["total_episodes"] == expected["episodes"] and info["total_frames"] == expected["frames"] and info["total_tasks"] == expected["tasks"] and info["fps"] == expected["fps"] and info["features"]["observation.state"]["shape"] == [8] and info["features"]["action"]["shape"] == [7]):
        raise ExternalXarmSemanticTrajectoryAuditError("publisher metadata differs")
    table = pq.read_table(cache_root / "data/chunk-000/file-000.parquet")
    episodes_table = pq.read_table(cache_root / "meta/episodes/chunk-000/file-000.parquet")
    tasks_table = pq.read_table(cache_root / "meta/tasks.parquet")
    if table.num_rows != expected["frames"] or table.column_names != policy["required_tabular_columns"] or any("image" in name.lower() or "video" in name.lower() for name in table.column_names):
        raise ExternalXarmSemanticTrajectoryAuditError("tabular schema differs")
    if episodes_table.num_rows != expected["episodes"] or tasks_table.num_rows != 1:
        raise ExternalXarmSemanticTrajectoryAuditError("metadata count differs")
    task_rows = tasks_table.to_pylist()
    if task_rows[0]["task_index"] != 0 or task_rows[0]["task"] != expected["task"]:
        raise ExternalXarmSemanticTrajectoryAuditError("task registry differs")
    states = np.asarray(table["observation.state"].to_pylist(), dtype=np.float64)
    actions = np.asarray(table["action"].to_pylist(), dtype=np.float64)
    episode_ids = np.asarray(table["episode_index"], dtype=np.int64)
    frames = np.asarray(table["frame_index"], dtype=np.int64)
    timestamps = np.asarray(table["timestamp"], dtype=np.float64)
    terminals = np.asarray(table["next.done"], dtype=bool)
    indices = np.asarray(table["index"], dtype=np.int64)
    task_ids = np.asarray(table["task_index"], dtype=np.int64)
    if states.shape != (7490, 8) or actions.shape != (7490, 7) or not np.isfinite(states).all() or not np.isfinite(actions).all():
        raise ExternalXarmSemanticTrajectoryAuditError("state/action values differ")
    metadata = episodes_table.select(["episode_index", "data/chunk_index", "data/file_index", "dataset_from_index", "dataset_to_index", "tasks", "length"]).to_pylist()
    cursor, lengths, maximum_timestamp_error = 0, [], 0.0
    episode_ranges = []
    for episode, meta in enumerate(metadata):
        length = int(meta["length"]); start, stop = cursor, cursor + length; lengths.append(length); episode_ranges.append((start, stop))
        if not (int(meta["episode_index"]) == episode and int(meta["data/chunk_index"]) == int(meta["data/file_index"]) == 0 and int(meta["dataset_from_index"]) == start and int(meta["dataset_to_index"]) == stop and meta["tasks"] == [expected["task"]]):
            raise ExternalXarmSemanticTrajectoryAuditError("episode metadata differs")
        if not (np.array_equal(episode_ids[start:stop], np.full(length, episode)) and np.array_equal(frames[start:stop], np.arange(length)) and np.array_equal(indices[start:stop], np.arange(start, stop)) and np.array_equal(task_ids[start:stop], np.zeros(length, dtype=np.int64))):
            raise ExternalXarmSemanticTrajectoryAuditError("row continuity differs")
        time_error = float(np.max(np.abs(timestamps[start:stop] - np.arange(length) / expected["fps"])))
        maximum_timestamp_error = max(maximum_timestamp_error, time_error)
        if time_error > policy["tolerances"]["timestamp_absolute_seconds"] or terminals[start:stop].sum() != 1 or not terminals[stop - 1] or terminals[start:stop - 1].any():
            raise ExternalXarmSemanticTrajectoryAuditError("time or terminal continuity differs")
        cursor = stop
    if cursor != 7490 or min(lengths) != 57 or max(lengths) != 98:
        raise ExternalXarmSemanticTrajectoryAuditError("coverage or episode length differs")
    if not np.all(states[:, 6:] == policy["tolerances"]["padding_absolute"]):
        raise ExternalXarmSemanticTrajectoryAuditError("padding semantics differ")
    tolerance = policy["tolerances"]["gripper_interval"]
    if actions[:, 6].min() < -tolerance or actions[:, 6].max() > 1 + tolerance:
        raise ExternalXarmSemanticTrajectoryAuditError("gripper command differs")
    delay_metrics = {}
    for delay in policy["command_response_test"]["candidate_delay_steps"]:
        differences = []
        for start, stop in episode_ranges:
            state_pose = states[start + delay:stop, :6]
            action_pose = actions[start:stop - delay if delay else stop, :6]
            difference = state_pose - action_pose
            difference[:, 3:] = (difference[:, 3:] + np.pi) % (2 * np.pi) - np.pi
            differences.append(difference)
        difference = np.concatenate(differences)
        delay_metrics[str(delay)] = {"sample_count": int(len(difference)), "pose_rmse": float(np.sqrt(np.mean(difference ** 2))), "pose_mae": float(np.mean(np.abs(difference))), "rmse_per_dimension": np.sqrt(np.mean(difference ** 2, axis=0)).tolist()}
    test = policy["command_response_test"]
    best = min(delay_metrics, key=lambda key: delay_metrics[key]["pose_rmse"])
    improvement = 1 - delay_metrics[best]["pose_rmse"] / delay_metrics["0"]["pose_rmse"]
    response_passes = int(best) == test["required_unique_best_delay_steps"] and delay_metrics[best]["pose_rmse"] <= test["best_delay_all_pose_rmse_maximum"] and delay_metrics["0"]["pose_rmse"] >= test["zero_delay_all_pose_rmse_minimum"] and improvement >= test["best_delay_improvement_over_zero_minimum"] and delay_metrics["2"]["pose_rmse"] >= test["neighbor_delay_2_rmse_minimum"] and delay_metrics["4"]["pose_rmse"] >= test["neighbor_delay_4_rmse_minimum"]
    if not response_passes:
        raise ExternalXarmSemanticTrajectoryAuditError("absolute command response signature differs")
    result = {"schema": "worldmodel.round663.xarm-semantic-trajectory-audit-certificate.v1", "status": "semantic_trajectory_audit_verified_training_eligible", "gate1_evidence_identity": GATE1_EVIDENCE, "external_xarm_source_receipt_id": gate1["external_xarm_source_receipt_id"], "conversion_provenance": provenance, "semantic_contract": semantics, "episode_count": 102, "frame_count": 7490, "transition_count": 7388, "task_count": 1, "fps": 10, "time_step_seconds": 0.1, "state_dimension": 8, "available_state_dimension": 6, "action_dimension": 7, "episode_length_minimum": min(lengths), "episode_length_maximum": max(lengths), "terminal_count": int(terminals.sum()), "maximum_timestamp_error_seconds": maximum_timestamp_error, "state_coordinate_minima": states.min(axis=0).tolist(), "state_coordinate_maxima": states.max(axis=0).tolist(), "action_coordinate_minima": actions.min(axis=0).tolist(), "action_coordinate_maxima": actions.max(axis=0).tolist(), "state_availability_mask": semantics["converted_state_availability_mask"], "padding_columns_exactly_zero": True, "gripper_unique_value_count": int(len(np.unique(actions[:, 6]))), "command_response_delay_metrics": delay_metrics, "best_command_response_delay_steps": int(best), "best_command_response_delay_seconds": int(best) / 10, "best_delay_improvement_over_zero": improvement, "absolute_pose_target_semantics_supported": True, "all_values_finite": True, "episode_metadata_ranges_match": True, "episode_tasks_match_registry": True, "semantic_qualification_completed": True, "semantic_training_eligible": True, "round_continuation_authorized": True, "visual_processing_performed": False, "prediction_targets_materialized": False, "split_materialized": False, "test_targets_opened": False, "inference_executed": False, "training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["xarm_semantic_trajectory_audit_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

__all__ = ["ExternalXarmSemanticTrajectoryAuditError", "audit_external_xarm_semantic_trajectories"]
