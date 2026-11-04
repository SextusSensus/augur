from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE = "a066cd7cba486a7cdb5d65d010aee310feb7c06938be5ec8c29a7f649dfddcd0"
POLICY_SHA256 = "290afe1420e2447a2618c624b2f82a9eb63f8e984ad42bdba93d5efd4f5a5239"


class ExternalAlohaTrajectoryAuditError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaTrajectoryAuditError("audit JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaTrajectoryAuditError("audit JSON root differs")
    return value


def _verify_gate1(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if not (value.get("schema") == "worldmodel.round659.external-aloha-source-evidence.v1" and value.get("status") == "pass" and value.get("gate") == 1 and value.get("checks_passed") == 16 and stored == GATE1_EVIDENCE == hashlib.sha256(canonical(unsigned)).hexdigest()):
        raise ExternalAlohaTrajectoryAuditError("Gate 1 evidence differs")
    return value


def audit_external_aloha_trajectories(gate1_path: Path, policy_path: Path, cache_root: Path) -> dict[str, Any]:
    gate1 = _verify_gate1(gate1_path)
    policy = _load(policy_path)
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    except OSError as error:
        raise ExternalAlohaTrajectoryAuditError("trajectory audit policy unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise ExternalAlohaTrajectoryAuditError("frozen trajectory audit policy bytes differ")
    if policy.get("schema") != "worldmodel.round659.aloha-trajectory-audit-policy.v1" or policy.get("status") != "frozen-before-audit" or policy.get("gate1_evidence_identity") != gate1["evidence_identity"]:
        raise ExternalAlohaTrajectoryAuditError("trajectory audit policy differs")
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalAlohaTrajectoryAuditError("pyarrow 21.0.0 is required for publisher Parquet audit") from error
    data_path = cache_root / "data/chunk-000/file-000.parquet"
    episode_path = cache_root / "meta/episodes/chunk-000/file-000.parquet"
    for relative, expected_hash in policy.get("required_content_sha256", {}).items():
        path = cache_root / relative
        try:
            actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise ExternalAlohaTrajectoryAuditError("publisher audit content unavailable") from error
        if actual_hash != expected_hash:
            raise ExternalAlohaTrajectoryAuditError("publisher audit content identity differs")
    table, episode_table = pq.read_table(data_path), pq.read_table(episode_path)
    expected, tolerance = policy["expected"], policy["tolerances"]["timestamp_absolute_seconds"]
    columns = table.column_names
    if columns != policy["required_tabular_columns"] or any("image" in name or "video" in name for name in columns):
        raise ExternalAlohaTrajectoryAuditError("tabular column schema differs")
    if table.num_rows != expected["frames"] or episode_table.num_rows != expected["episodes"]:
        raise ExternalAlohaTrajectoryAuditError("publisher row totals differ")
    states = table["observation.state"].to_pylist(); actions = table["action"].to_pylist()
    episodes = table["episode_index"].to_pylist(); frames = table["frame_index"].to_pylist()
    timestamps = table["timestamp"].to_pylist(); terminals = table["next.done"].to_pylist()
    indices = table["index"].to_pylist(); tasks = table["task_index"].to_pylist()
    state_min = [math.inf] * 14; state_max = [-math.inf] * 14
    action_min = [math.inf] * 14; action_max = [-math.inf] * 14
    maximum_timestamp_error = 0.0
    terminal_count = 0
    for row in range(table.num_rows):
        episode, frame = divmod(row, expected["frames_per_episode"])
        state, action = states[row], actions[row]
        if len(state) != 14 or len(action) != 14 or not all(math.isfinite(float(x)) for x in state + action):
            raise ExternalAlohaTrajectoryAuditError("state/action vector differs or is nonfinite")
        if episodes[row] != episode or frames[row] != frame or indices[row] != row or tasks[row] != expected["task_index"]:
            raise ExternalAlohaTrajectoryAuditError("episode, frame, global index, or task continuity differs")
        timestamp_error = abs(float(timestamps[row]) - frame / expected["fps"])
        maximum_timestamp_error = max(maximum_timestamp_error, timestamp_error)
        if timestamp_error > tolerance:
            raise ExternalAlohaTrajectoryAuditError("timestamp continuity differs")
        should_end = frame == expected["frames_per_episode"] - 1
        if bool(terminals[row]) != should_end:
            raise ExternalAlohaTrajectoryAuditError("terminal placement differs")
        terminal_count += bool(terminals[row])
        for index, value in enumerate(state):
            state_min[index] = min(state_min[index], float(value)); state_max[index] = max(state_max[index], float(value))
        for index, value in enumerate(action):
            action_min[index] = min(action_min[index], float(value)); action_max[index] = max(action_max[index], float(value))
    metadata = episode_table.select(["episode_index", "dataset_from_index", "dataset_to_index", "length", "tasks"]).to_pylist()
    for episode, row in enumerate(metadata):
        if row["episode_index"] != episode or row["dataset_from_index"] != episode * 400 or row["dataset_to_index"] != (episode + 1) * 400 or row["length"] != 400 or row["tasks"] != ["Pick up the cube with the right arm and transfer it to the left arm."]:
            raise ExternalAlohaTrajectoryAuditError("episode metadata range or task differs")
    transition_count = expected["frames"] - expected["episodes"]
    result: dict[str, Any] = {"schema":"worldmodel.round659.aloha-trajectory-audit-certificate.v1","status":"external_trajectory_schema_and_continuity_verified","gate1_evidence_identity":gate1["evidence_identity"],"external_aloha_source_receipt_id":gate1["external_aloha_source_receipt_id"],"data_content_sha256":policy["required_content_sha256"]["data/chunk-000/file-000.parquet"],"episode_metadata_content_sha256":policy["required_content_sha256"]["meta/episodes/chunk-000/file-000.parquet"],"tabular_columns":columns,"episode_count":50,"frame_count":20000,"transition_count":transition_count,"frames_per_episode":400,"fps":50,"time_step_seconds":0.02,"state_dimension":14,"action_dimension":14,"terminal_count":terminal_count,"task_count":1,"maximum_timestamp_error_seconds":maximum_timestamp_error,"state_coordinate_minima":state_min,"state_coordinate_maxima":state_max,"action_coordinate_minima":action_min,"action_coordinate_maxima":action_max,"all_values_finite":True,"episode_metadata_ranges_match":True,"visual_tabular_columns_present":False,"native_coordinates_only":True,"object_state_available":False,"contact_state_available":False,"training_executed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False}
    result["aloha_trajectory_audit_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaTrajectoryAuditError", "audit_external_aloha_trajectories"]
