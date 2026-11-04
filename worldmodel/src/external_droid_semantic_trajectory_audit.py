from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE = "7226324fb472250bfd50baa9a14c5beaad2b8df89d989ca6c6a71e41695bfb68"
POLICY_SHA256 = "6589c861ea9f934ea97b027d1f87110076e8da55a1c2871f2e9420dae15b4af0"


class ExternalDroidSemanticTrajectoryAuditError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalDroidSemanticTrajectoryAuditError("audit JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalDroidSemanticTrajectoryAuditError("audit JSON root differs")
    return value


def _verify_gate1(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if not (
        value.get("schema") == "worldmodel.round661.external-droid-source-evidence.v1"
        and value.get("round") == 661
        and value.get("gate") == 1
        and value.get("status") == "pass"
        and value.get("checks_passed") == value.get("checks_total") == 16
        and stored == GATE1_EVIDENCE
        and stored == hashlib.sha256(canonical(unsigned)).hexdigest()
    ):
        raise ExternalDroidSemanticTrajectoryAuditError("Gate 1 evidence differs")
    return value


def _wrapped_delta(left: float, right: float) -> float:
    return math.atan2(math.sin(right - left), math.cos(right - left))


def audit_external_droid_semantic_trajectories(
    gate1_path: Path, policy_path: Path, cache_root: Path
) -> dict[str, Any]:
    gate1 = _verify_gate1(gate1_path)
    policy = _load(policy_path)
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    except OSError as error:
        raise ExternalDroidSemanticTrajectoryAuditError("semantic audit policy unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise ExternalDroidSemanticTrajectoryAuditError("frozen semantic audit policy bytes differ")
    if not (
        policy.get("schema") == "worldmodel.round661.droid-semantic-trajectory-audit-policy.v1"
        and policy.get("status") == "frozen-before-audit"
        and policy.get("gate1_evidence_identity") == gate1["evidence_identity"]
    ):
        raise ExternalDroidSemanticTrajectoryAuditError("semantic audit policy differs")
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalDroidSemanticTrajectoryAuditError("pyarrow is required for publisher Parquet audit") from error

    for relative, expected_hash in policy["required_content_sha256"].items():
        try:
            actual_hash = hashlib.sha256((cache_root / relative).read_bytes()).hexdigest()
        except OSError as error:
            raise ExternalDroidSemanticTrajectoryAuditError("publisher audit content unavailable") from error
        if actual_hash != expected_hash:
            raise ExternalDroidSemanticTrajectoryAuditError("publisher audit content identity differs")

    expected = policy["expected"]
    semantics = policy["semantic_contract"]
    provenance = policy["historical_conversion_provenance"]
    if not (
        provenance.get("head_commit") == "9f751093bc21d868b9b51fd1efe10c5122b0e54e"
        and provenance.get("original_dataset_commit") == "be34577ac6b71cf193a0e80a6be452c869ccc3d3"
        and len(provenance.get("source_files", {})) == 4
        and semantics.get("exact_conversion")
        == "state=concat(observation.cartesian_position,observation.gripper_position); action=concat(action_dict.cartesian_velocity[:3],action_dict.cartesian_velocity[3:6],1-action_dict.gripper_position)"
        and semantics.get("joint_state_or_action") is False
    ):
        raise ExternalDroidSemanticTrajectoryAuditError("historical conversion lineage differs")

    info = _load(cache_root / "meta/info.json")
    state_feature = info.get("features", {}).get("observation.state", {})
    action_feature = info.get("features", {}).get("action", {})
    if not (
        info.get("robot_type") == expected["robot_type_publisher_field"]
        and info.get("total_episodes") == expected["episodes"]
        and info.get("total_frames") == expected["frames"]
        and info.get("total_tasks") == expected["tasks"]
        and info.get("fps") == expected["fps"]
        and state_feature.get("shape") == [expected["state_dimension"]]
        and action_feature.get("shape") == [expected["action_dimension"]]
    ):
        raise ExternalDroidSemanticTrajectoryAuditError("publisher interface metadata differs")

    table = pq.read_table(cache_root / "data/chunk-000/file-000.parquet")
    if table.num_rows != expected["frames"] or table.column_names != policy["required_tabular_columns"]:
        raise ExternalDroidSemanticTrajectoryAuditError("tabular schema or frame total differs")
    if any("image" in name.lower() or "video" in name.lower() for name in table.column_names):
        raise ExternalDroidSemanticTrajectoryAuditError("visual field entered structured audit")

    episode_table = pq.read_table(cache_root / "meta/episodes/chunk-000/file-000.parquet")
    task_table = pq.read_table(cache_root / "meta/tasks.parquet")
    if episode_table.num_rows != expected["episodes"] or task_table.num_rows != expected["tasks"]:
        raise ExternalDroidSemanticTrajectoryAuditError("episode or task metadata total differs")
    task_registry = {int(row["task_index"]): row["__index_level_0__"] for row in task_table.to_pylist()}
    if set(task_registry) != set(range(expected["tasks"])) or len(set(task_registry.values())) != expected["tasks"]:
        raise ExternalDroidSemanticTrajectoryAuditError("task registry differs")

    states = table["observation.state"].to_pylist()
    actions = table["action"].to_pylist()
    episodes = table["episode_index"].to_pylist()
    frames = table["frame_index"].to_pylist()
    timestamps = table["timestamp"].to_pylist()
    terminals = table["next.done"].to_pylist()
    indices = table["index"].to_pylist()
    task_indices = table["task_index"].to_pylist()
    metadata = episode_table.select(
        ["episode_index", "data/chunk_index", "data/file_index", "dataset_from_index", "dataset_to_index", "tasks", "length"]
    ).to_pylist()

    state_min = [math.inf] * 7
    state_max = [-math.inf] * 7
    action_min = [math.inf] * 7
    action_max = [-math.inf] * 7
    maximum_timestamp_error = 0.0
    maximum_raw_euler_step = 0.0
    maximum_wrapped_euler_step = 0.0
    cursor = 0
    terminal_count = 0
    observed_task_indices: set[int] = set()
    episode_lengths: list[int] = []
    for episode, meta in enumerate(metadata):
        length = int(meta["length"])
        start, stop = cursor, cursor + length
        episode_lengths.append(length)
        if not (
            meta["episode_index"] == episode
            and meta["data/chunk_index"] == 0
            and meta["data/file_index"] == 0
            and meta["dataset_from_index"] == start
            and meta["dataset_to_index"] == stop
            and len(meta["tasks"]) == 1
        ):
            raise ExternalDroidSemanticTrajectoryAuditError("episode metadata range differs")
        expected_task = meta["tasks"][0]
        for row in range(start, stop):
            frame = row - start
            state, action = states[row], actions[row]
            values = list(state or []) + list(action or [])
            if len(state or []) != 7 or len(action or []) != 7 or not all(math.isfinite(float(value)) for value in values):
                raise ExternalDroidSemanticTrajectoryAuditError("state/action vector differs or is nonfinite")
            task_index = int(task_indices[row])
            observed_task_indices.add(task_index)
            if not (
                episodes[row] == episode
                and frames[row] == frame
                and indices[row] == row
                and task_registry.get(task_index) == expected_task
            ):
                raise ExternalDroidSemanticTrajectoryAuditError("episode, frame, index, or task continuity differs")
            timestamp_error = abs(float(timestamps[row]) - frame / expected["fps"])
            maximum_timestamp_error = max(maximum_timestamp_error, timestamp_error)
            if timestamp_error > policy["tolerances"]["timestamp_absolute_seconds"]:
                raise ExternalDroidSemanticTrajectoryAuditError("timestamp continuity differs")
            should_end = frame == length - 1
            if bool(terminals[row]) != should_end:
                raise ExternalDroidSemanticTrajectoryAuditError("terminal placement differs")
            terminal_count += int(bool(terminals[row]))
            if not (-policy["tolerances"]["unit_interval"] <= float(state[6]) <= 1 + policy["tolerances"]["unit_interval"]):
                raise ExternalDroidSemanticTrajectoryAuditError("observed gripper coordinate leaves declared interval")
            if not (-policy["tolerances"]["unit_interval"] <= float(action[6]) <= 1 + policy["tolerances"]["unit_interval"]):
                raise ExternalDroidSemanticTrajectoryAuditError("commanded gripper coordinate leaves declared interval")
            if row > start:
                for coordinate in range(3, 6):
                    raw = abs(float(state[coordinate]) - float(states[row - 1][coordinate]))
                    wrapped = abs(_wrapped_delta(float(states[row - 1][coordinate]), float(state[coordinate])))
                    maximum_raw_euler_step = max(maximum_raw_euler_step, raw)
                    maximum_wrapped_euler_step = max(maximum_wrapped_euler_step, wrapped)
            for coordinate, value in enumerate(state):
                state_min[coordinate] = min(state_min[coordinate], float(value))
                state_max[coordinate] = max(state_max[coordinate], float(value))
            for coordinate, value in enumerate(action):
                action_min[coordinate] = min(action_min[coordinate], float(value))
                action_max[coordinate] = max(action_max[coordinate], float(value))
        cursor = stop

    if cursor != expected["frames"] or observed_task_indices != set(range(expected["tasks"])):
        raise ExternalDroidSemanticTrajectoryAuditError("frame coverage or task coverage differs")
    transitions = sum(length - 1 for length in episode_lengths)
    if transitions != expected["transitions"] or terminal_count != expected["episodes"]:
        raise ExternalDroidSemanticTrajectoryAuditError("transition or terminal total differs")

    result: dict[str, Any] = {
        "schema": "worldmodel.round661.droid-semantic-trajectory-audit-certificate.v1",
        "status": "semantic_and_trajectory_qualification_verified",
        "gate1_evidence_identity": gate1["evidence_identity"],
        "external_droid_source_receipt_id": gate1["external_droid_source_receipt_id"],
        "historical_conversion_provenance": provenance,
        "semantic_contract": semantics,
        "verified_content_sha256": policy["required_content_sha256"],
        "tabular_columns": table.column_names,
        "publisher_robot_type_field": info["robot_type"],
        "physical_platform_provenance": gate1["physical_platform_provenance"],
        "episode_count": expected["episodes"],
        "frame_count": expected["frames"],
        "transition_count": transitions,
        "task_count": expected["tasks"],
        "fps": expected["fps"],
        "time_step_seconds": expected["time_step_seconds"],
        "state_dimension": 7,
        "action_dimension": 7,
        "episode_length_minimum": min(episode_lengths),
        "episode_length_maximum": max(episode_lengths),
        "terminal_count": terminal_count,
        "maximum_timestamp_error_seconds": maximum_timestamp_error,
        "state_coordinate_minima": state_min,
        "state_coordinate_maxima": state_max,
        "action_coordinate_minima": action_min,
        "action_coordinate_maxima": action_max,
        "maximum_raw_euler_step_radians": maximum_raw_euler_step,
        "maximum_wrapped_euler_step_radians": maximum_wrapped_euler_step,
        "all_values_finite": True,
        "episode_metadata_ranges_match": True,
        "episode_tasks_match_registry": True,
        "wrapped_angle_deltas_required": maximum_raw_euler_step > math.pi,
        "semantic_qualification_completed": True,
        "semantic_training_eligible": True,
        "visual_processing_performed": False,
        "prediction_targets_materialized": False,
        "split_materialized": False,
        "test_targets_opened": False,
        "inference_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["droid_semantic_trajectory_audit_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalDroidSemanticTrajectoryAuditError", "audit_external_droid_semantic_trajectories"]
