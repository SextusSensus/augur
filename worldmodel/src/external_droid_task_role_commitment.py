from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.external_droid_semantic_trajectory_audit import audit_external_droid_semantic_trajectories
from src.variable_scene_reasoning_contract import canonical

GATE2_EVIDENCE = "cf5be1b260ba439430b698a334d90739adf2500c5608b6ef2ee80c6cbceda24f"
POLICY_SHA256 = "2d6101b95d2ff91c428f0b2a4ad50d6e5ebb75ce96924d108b74386802c74bd3"


class ExternalDroidTaskRoleCommitmentError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalDroidTaskRoleCommitmentError("role commitment JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalDroidTaskRoleCommitmentError("role commitment JSON root differs")
    return value


def _verify_gate2(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if not (
        value.get("schema") == "worldmodel.round661.external-droid-semantic-trajectory-audit-evidence.v1"
        and value.get("round") == 661
        and value.get("gate") == 2
        and value.get("status") == "pass"
        and value.get("checks_passed") == value.get("checks_total") == 16
        and stored == GATE2_EVIDENCE
        and stored == hashlib.sha256(canonical(unsigned)).hexdigest()
        and value.get("semantic_qualification_completed") is True
        and value.get("semantic_training_eligible") is True
    ):
        raise ExternalDroidTaskRoleCommitmentError("Gate 2 evidence differs")
    return value


def commit_external_droid_task_roles(
    gate2_evidence_path: Path,
    gate1_evidence_path: Path,
    gate2_policy_path: Path,
    policy_path: Path,
    cache_root: Path,
) -> dict[str, Any]:
    gate2 = _verify_gate2(gate2_evidence_path)
    audit = audit_external_droid_semantic_trajectories(gate1_evidence_path, gate2_policy_path, cache_root)
    if audit["droid_semantic_trajectory_audit_receipt_id"] != gate2["droid_semantic_trajectory_audit_receipt_id"]:
        raise ExternalDroidTaskRoleCommitmentError("Gate 2 certificate replay differs")
    policy = _load(policy_path)
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    except OSError as error:
        raise ExternalDroidTaskRoleCommitmentError("role policy unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise ExternalDroidTaskRoleCommitmentError("frozen role policy bytes differ")
    if not (
        policy.get("schema") == "worldmodel.round661.droid-task-role-commitment-policy.v1"
        and policy.get("status") == "frozen-before-role-materialization"
        and policy.get("gate2_evidence_identity") == gate2["evidence_identity"]
    ):
        raise ExternalDroidTaskRoleCommitmentError("role policy differs")
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalDroidTaskRoleCommitmentError("pyarrow is required for role commitment") from error

    data = pq.read_table(cache_root / "data/chunk-000/file-000.parquet")
    episode_rows = pq.read_table(
        cache_root / "meta/episodes/chunk-000/file-000.parquet",
        columns=["episode_index", "dataset_from_index", "dataset_to_index", "tasks", "length"],
    ).to_pylist()
    task_rows = pq.read_table(cache_root / "meta/tasks.parquet").to_pylist()
    task_to_index = {row["__index_level_0__"]: int(row["task_index"]) for row in task_rows}
    salt = policy["assignment"]["salt"]
    ranked_tasks = sorted(task_to_index, key=lambda task: (hashlib.sha256((salt + task).encode("utf-8")).hexdigest(), task.encode("utf-8")))
    role_task_counts = policy["assignment"]["ordered_role_task_counts"]
    role_tasks: dict[str, list[str]] = {}
    cursor = 0
    for role, count in role_task_counts.items():
        role_tasks[role] = ranked_tasks[cursor : cursor + int(count)]
        cursor += int(count)
    if cursor != len(ranked_tasks) or "" not in role_tasks["stress"]:
        raise ExternalDroidTaskRoleCommitmentError("task ranking or empty-instruction confinement differs")

    states = data["observation.state"].to_pylist()
    actions = data["action"].to_pylist()
    episode_assignment: dict[int, str] = {}
    role_episodes = {role: [] for role in role_tasks}
    role_frames = {role: 0 for role in role_tasks}
    for row in episode_rows:
        task = row["tasks"][0]
        matches = [role for role, tasks in role_tasks.items() if task in tasks]
        if len(matches) != 1:
            raise ExternalDroidTaskRoleCommitmentError("episode task role is not unique")
        role = matches[0]
        episode = int(row["episode_index"])
        episode_assignment[episode] = role
        role_episodes[role].append(episode)
        role_frames[role] += int(row["length"])

    roles: dict[str, Any] = {}
    all_transition_keys: set[tuple[int, int]] = set()
    for role, tasks in role_tasks.items():
        input_records: list[dict[str, Any]] = []
        target_records: list[dict[str, Any]] = []
        for episode in role_episodes[role]:
            meta = episode_rows[episode]
            start, stop = int(meta["dataset_from_index"]), int(meta["dataset_to_index"])
            task_index = task_to_index[meta["tasks"][0]]
            for global_index in range(start, stop - 1):
                frame = global_index - start
                key = (episode, frame)
                if key in all_transition_keys:
                    raise ExternalDroidTaskRoleCommitmentError("transition assigned more than once")
                all_transition_keys.add(key)
                input_records.append({"episode_index": episode, "frame_index": frame, "task_index": task_index, "state_t": states[global_index], "action_t": actions[global_index]})
                target_records.append({"episode_index": episode, "frame_index": frame, "next_state": states[global_index + 1]})
        roles[role] = {
            "task_count": len(tasks),
            "episode_count": len(role_episodes[role]),
            "frame_count": role_frames[role],
            "transition_count": len(input_records),
            "task_indices": [task_to_index[task] for task in tasks],
            "tasks": tasks,
            "episode_indices": role_episodes[role],
            "input_commitment_sha256": hashlib.sha256(canonical(input_records)).hexdigest(),
            "target_commitment_sha256": hashlib.sha256(canonical(target_records)).hexdigest(),
            "input_artifact_materialized": False,
            "target_artifact_materialized": False,
        }

    expected_roles = policy["expected"]["roles"]
    for role, expected in expected_roles.items():
        for field in ("tasks", "episodes", "frames", "transitions"):
            actual_field = {"tasks": "task_count", "episodes": "episode_count", "frames": "frame_count", "transitions": "transition_count"}[field]
            if roles[role][actual_field] != expected[field]:
                raise ExternalDroidTaskRoleCommitmentError("role cardinality differs")
    if len(all_transition_keys) != policy["expected"]["transitions"]:
        raise ExternalDroidTaskRoleCommitmentError("transition coverage differs")
    episode_sets = [set(value["episode_indices"]) for value in roles.values()]
    task_sets = [set(value["task_indices"]) for value in roles.values()]
    if any(left & right for i, left in enumerate(episode_sets) for right in episode_sets[i + 1 :]):
        raise ExternalDroidTaskRoleCommitmentError("episode roles overlap")
    if any(left & right for i, left in enumerate(task_sets) for right in task_sets[i + 1 :]):
        raise ExternalDroidTaskRoleCommitmentError("task roles overlap")

    result: dict[str, Any] = {
        "schema": "worldmodel.round661.droid-task-role-commitment.v1",
        "status": "task_grouped_episode_disjoint_roles_committed",
        "gate2_evidence_identity": gate2["evidence_identity"],
        "droid_semantic_trajectory_audit_receipt_id": gate2["droid_semantic_trajectory_audit_receipt_id"],
        "assignment": policy["assignment"],
        "roles": roles,
        "task_count": 47,
        "episode_count": 100,
        "frame_count": 32212,
        "transition_count": 32112,
        "task_groups_pairwise_disjoint": True,
        "episode_groups_pairwise_disjoint": True,
        "complete_coverage": True,
        "empty_instruction_task_role": "stress",
        "inputs_and_targets_committed_separately": True,
        "split_materialized": True,
        "prediction_targets_materialized": False,
        "test_targets_opened": False,
        "test_open_count": 0,
        "visual_processing_performed": False,
        "inference_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["droid_task_role_commitment_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalDroidTaskRoleCommitmentError", "commit_external_droid_task_roles"]
