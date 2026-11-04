from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE = "fd93eee88594539391607293078cc102621a8f8367ea687ada4d6d48986a3ee0"
POLICY_SHA256 = "4f98088847387a1929852a8b52ac4df8e77ef9d7c181aafdf027154cb7bca112"


class ExternalAlohaInsertionTrajectoryAuditError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaInsertionTrajectoryAuditError("audit JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaInsertionTrajectoryAuditError("audit JSON root differs")
    return value


def _verify_gate1(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    valid = (
        value.get("schema") == "worldmodel.round660.external-insertion-source-evidence.v1"
        and value.get("round") == 660
        and value.get("gate") == 1
        and value.get("status") == "pass"
        and value.get("checks_passed") == value.get("checks_total") == 16
        and stored == GATE1_EVIDENCE
        and stored == hashlib.sha256(canonical(unsigned)).hexdigest()
    )
    if not valid:
        raise ExternalAlohaInsertionTrajectoryAuditError("Gate 1 evidence differs")
    return value


def audit_external_aloha_insertion_trajectories(
    gate1_path: Path, policy_path: Path, cache_root: Path
) -> dict[str, Any]:
    gate1 = _verify_gate1(gate1_path)
    policy = _load(policy_path)
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    except OSError as error:
        raise ExternalAlohaInsertionTrajectoryAuditError("trajectory audit policy unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise ExternalAlohaInsertionTrajectoryAuditError("frozen trajectory audit policy bytes differ")
    if not (
        policy.get("schema") == "worldmodel.round660.insertion-trajectory-audit-policy.v1"
        and policy.get("status") == "frozen-before-audit"
        and policy.get("gate1_evidence_identity") == gate1["evidence_identity"]
    ):
        raise ExternalAlohaInsertionTrajectoryAuditError("trajectory audit policy differs")
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalAlohaInsertionTrajectoryAuditError("pyarrow is required for publisher Parquet audit") from error

    for relative, expected_hash in policy["required_content_sha256"].items():
        path = cache_root / relative
        try:
            actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise ExternalAlohaInsertionTrajectoryAuditError("publisher audit content unavailable") from error
        if actual_hash != expected_hash:
            raise ExternalAlohaInsertionTrajectoryAuditError("publisher audit content identity differs")

    info = _load(cache_root / "meta/info.json")
    expected = policy["expected"]
    state_feature = info.get("features", {}).get("observation.state", {})
    action_feature = info.get("features", {}).get("action", {})
    state_names = state_feature.get("names", {}).get("motors")
    action_names = action_feature.get("names", {}).get("motors")
    if not (
        info.get("robot_type") == expected["robot_type"]
        and info.get("total_episodes") == expected["episodes"]
        and info.get("total_frames") == expected["frames"]
        and info.get("total_tasks") == 1
        and info.get("fps") == expected["fps"]
        and state_feature.get("shape") == [expected["state_dimension"]]
        and action_feature.get("shape") == [expected["action_dimension"]]
        and state_names == action_names == policy["required_motor_names"]
    ):
        raise ExternalAlohaInsertionTrajectoryAuditError("publisher interface metadata differs")

    shard_paths = [cache_root / f"data/chunk-000/file-{index:03d}.parquet" for index in range(3)]
    tables = [pq.read_table(path) for path in shard_paths]
    if [table.num_rows for table in tables] != expected["shard_rows"]:
        raise ExternalAlohaInsertionTrajectoryAuditError("publisher shard row totals differ")
    required_columns = policy["required_tabular_columns"]
    for table in tables:
        if table.column_names != required_columns or any("image" in name.lower() or "video" in name.lower() for name in table.column_names):
            raise ExternalAlohaInsertionTrajectoryAuditError("tabular column schema differs")
    table = pa.concat_tables(tables)
    if table.num_rows != expected["frames"]:
        raise ExternalAlohaInsertionTrajectoryAuditError("publisher frame total differs")

    states = table["observation.state"].to_pylist()
    actions = table["action"].to_pylist()
    episodes = table["episode_index"].to_pylist()
    frames = table["frame_index"].to_pylist()
    timestamps = table["timestamp"].to_pylist()
    terminals = table["next.done"].to_pylist()
    indices = table["index"].to_pylist()
    tasks = table["task_index"].to_pylist()
    state_min = [math.inf] * expected["state_dimension"]
    state_max = [-math.inf] * expected["state_dimension"]
    action_min = [math.inf] * expected["action_dimension"]
    action_max = [-math.inf] * expected["action_dimension"]
    maximum_timestamp_error = 0.0
    terminal_count = 0
    for row in range(table.num_rows):
        episode, frame = divmod(row, expected["frames_per_episode"])
        state, action = states[row], actions[row]
        values = list(state or []) + list(action or [])
        if len(state or []) != 14 or len(action or []) != 14 or not all(math.isfinite(float(value)) for value in values):
            raise ExternalAlohaInsertionTrajectoryAuditError("state/action vector differs or is nonfinite")
        if episodes[row] != episode or frames[row] != frame or indices[row] != row or tasks[row] != expected["task_index"]:
            raise ExternalAlohaInsertionTrajectoryAuditError("episode, frame, global index, or task continuity differs")
        timestamp_error = abs(float(timestamps[row]) - frame / expected["fps"])
        maximum_timestamp_error = max(maximum_timestamp_error, timestamp_error)
        if timestamp_error > policy["tolerances"]["timestamp_absolute_seconds"]:
            raise ExternalAlohaInsertionTrajectoryAuditError("timestamp continuity differs")
        should_end = frame == expected["frames_per_episode"] - 1
        if bool(terminals[row]) != should_end:
            raise ExternalAlohaInsertionTrajectoryAuditError("terminal placement differs")
        terminal_count += int(bool(terminals[row]))
        for coordinate, value in enumerate(state):
            state_min[coordinate] = min(state_min[coordinate], float(value))
            state_max[coordinate] = max(state_max[coordinate], float(value))
        for coordinate, value in enumerate(action):
            action_min[coordinate] = min(action_min[coordinate], float(value))
            action_max[coordinate] = max(action_max[coordinate], float(value))

    observed_ranges = [[int(table["episode_index"][0].as_py()), int(table["episode_index"][table.num_rows - 1].as_py())] for table in tables]
    if observed_ranges != expected["shard_episode_ranges"]:
        raise ExternalAlohaInsertionTrajectoryAuditError("shard episode boundaries differ")
    episode_table = pq.read_table(cache_root / "meta/episodes/chunk-000/file-000.parquet")
    if episode_table.num_rows != expected["episodes"]:
        raise ExternalAlohaInsertionTrajectoryAuditError("episode metadata row total differs")
    metadata = episode_table.select(["episode_index", "data/file_index", "dataset_from_index", "dataset_to_index", "length", "tasks"]).to_pylist()
    for episode, row in enumerate(metadata):
        expected_file = 0 if episode < 18 else 1 if episode < 36 else 2
        if not (
            row["episode_index"] == episode
            and row["data/file_index"] == expected_file
            and row["dataset_from_index"] == episode * 400
            and row["dataset_to_index"] == (episode + 1) * 400
            and row["length"] == 400
            and row["tasks"] == [expected["task"]]
        ):
            raise ExternalAlohaInsertionTrajectoryAuditError("episode metadata range, shard, or task differs")
    task_rows = pq.read_table(cache_root / "meta/tasks.parquet").to_pylist()
    if task_rows != [{"task_index": 0, "__index_level_0__": expected["task"]}]:
        raise ExternalAlohaInsertionTrajectoryAuditError("task registry differs")

    result: dict[str, Any] = {
        "schema": "worldmodel.round660.insertion-trajectory-audit-certificate.v1",
        "status": "external_insertion_trajectory_schema_and_continuity_verified",
        "gate1_evidence_identity": gate1["evidence_identity"],
        "external_insertion_source_receipt_id": gate1["external_insertion_source_receipt_id"],
        "verified_content_sha256": policy["required_content_sha256"],
        "tabular_columns": required_columns,
        "motor_names": state_names,
        "robot_type": expected["robot_type"],
        "task": expected["task"],
        "data_shard_count": 3,
        "shard_row_counts": expected["shard_rows"],
        "shard_episode_ranges": observed_ranges,
        "episode_count": 50,
        "frame_count": 20000,
        "transition_count": 19950,
        "frames_per_episode": 400,
        "fps": 50,
        "time_step_seconds": 0.02,
        "state_dimension": 14,
        "action_dimension": 14,
        "terminal_count": terminal_count,
        "task_count": 1,
        "maximum_timestamp_error_seconds": maximum_timestamp_error,
        "state_coordinate_minima": state_min,
        "state_coordinate_maxima": state_max,
        "action_coordinate_minima": action_min,
        "action_coordinate_maxima": action_max,
        "all_values_finite": True,
        "global_continuity_across_shards": True,
        "episode_metadata_ranges_match": True,
        "state_action_motor_names_equal": True,
        "round659_interface_names_match": True,
        "visual_tabular_columns_present": False,
        "native_coordinates_only": True,
        "object_state_available": False,
        "contact_state_available": False,
        "prediction_targets_materialized": False,
        "test_targets_opened": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["insertion_trajectory_audit_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaInsertionTrajectoryAuditError", "audit_external_aloha_insertion_trajectories"]
