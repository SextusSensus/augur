from __future__ import annotations
import hashlib, json
from pathlib import Path
from typing import Any
from src.external_xarm_semantic_trajectory_audit import audit_external_xarm_semantic_trajectories
from src.variable_scene_reasoning_contract import canonical

GATE2_EVIDENCE = "bcbd2ee5e10d5f38ec909acd33e024c998ce34f80ab9dab7a598c5175648a17f"
POLICY_SHA256 = "92ab5a539df169ffd0dff4f14bcda96c981a88e86c7123454a26c27a26b8eda6"

class ExternalXarmEpisodeRoleCommitmentError(ValueError): pass

def _load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error: raise ExternalXarmEpisodeRoleCommitmentError("role JSON differs") from error
    if not isinstance(value, dict): raise ExternalXarmEpisodeRoleCommitmentError("role JSON root differs")
    return value

def _verify_gate2(path: Path) -> dict[str, Any]:
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if not (value.get("schema") == "worldmodel.round663.xarm-semantic-trajectory-audit-evidence.v1" and value.get("status") == "pass" and value.get("checks_passed") == value.get("checks_total") == 16 and stored == GATE2_EVIDENCE and stored == hashlib.sha256(canonical(unsigned)).hexdigest() and value.get("semantic_qualification_completed") is True and value.get("semantic_training_eligible") is True and value.get("round_continuation_authorized") is True):
        raise ExternalXarmEpisodeRoleCommitmentError("Gate 2 evidence differs")
    return value

def commit_external_xarm_episode_roles(gate2_evidence_path: Path, gate1_evidence_path: Path, gate2_policy_path: Path, policy_path: Path, cache_root: Path) -> dict[str, Any]:
    gate2 = _verify_gate2(gate2_evidence_path)
    audit = audit_external_xarm_semantic_trajectories(gate1_evidence_path, gate2_policy_path, cache_root)
    if audit["xarm_semantic_trajectory_audit_receipt_id"] != gate2["xarm_semantic_trajectory_audit_receipt_id"]:
        raise ExternalXarmEpisodeRoleCommitmentError("Gate 2 replay differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise ExternalXarmEpisodeRoleCommitmentError("frozen role policy differs")
    policy = _load(policy_path)
    if not (policy.get("schema") == "worldmodel.round663.xarm-episode-role-commitment-policy.v1" and policy.get("gate2_evidence_identity") == gate2["evidence_identity"] and policy["response_horizon"]["steps"] == 3):
        raise ExternalXarmEpisodeRoleCommitmentError("role policy lineage differs")
    try: import pyarrow.parquet as pq
    except ImportError as error: raise ExternalXarmEpisodeRoleCommitmentError("pyarrow is required") from error
    data = pq.read_table(cache_root / "data/chunk-000/file-000.parquet")
    episode_rows = pq.read_table(cache_root / "meta/episodes/chunk-000/file-000.parquet", columns=["episode_index", "dataset_from_index", "dataset_to_index", "tasks", "length"]).to_pylist()
    states, actions = data["observation.state"].to_pylist(), data["action"].to_pylist()
    if len(episode_rows) != 102 or len(states) != 7490 or len(actions) != 7490:
        raise ExternalXarmEpisodeRoleCommitmentError("source cardinality differs")
    salt = policy["assignment"]["salt"]
    ranked = sorted(range(102), key=lambda episode: (hashlib.sha256((salt + str(episode)).encode("utf-8")).hexdigest(), episode))
    role_episodes, cursor = {}, 0
    for role, count in policy["assignment"]["ordered_role_episode_counts"].items():
        role_episodes[role] = ranked[cursor:cursor + int(count)]; cursor += int(count)
    if cursor != 102 or len(set().union(*(set(value) for value in role_episodes.values()))) != 102:
        raise ExternalXarmEpisodeRoleCommitmentError("episode assignment differs")
    availability = [True, True, True, True, True, True, False, False]
    roles, all_keys = {}, set()
    for role, episode_indices in role_episodes.items():
        inputs, targets, frame_count, lengths = [], [], 0, []
        for episode in sorted(episode_indices):
            meta = episode_rows[episode]; start, stop = int(meta["dataset_from_index"]), int(meta["dataset_to_index"]); length = int(meta["length"])
            if int(meta["episode_index"]) != episode or stop - start != length:
                raise ExternalXarmEpisodeRoleCommitmentError("episode metadata differs")
            frame_count += length; lengths.append(length)
            for global_index in range(start, stop - 3):
                frame = global_index - start; key = (episode, frame)
                if key in all_keys: raise ExternalXarmEpisodeRoleCommitmentError("transition assigned twice")
                all_keys.add(key)
                if states[global_index][6:] != [0.0, 0.0] or states[global_index + 3][6:] != [0.0, 0.0]:
                    raise ExternalXarmEpisodeRoleCommitmentError("padding differs")
                inputs.append({"episode_index": episode, "frame_index": frame, "task_index": 0, "state_t_pose": states[global_index][:6], "state_availability_mask": availability, "action_t_absolute_pose_gripper": actions[global_index]})
                targets.append({"episode_index": episode, "frame_index": frame, "target_frame_index": frame + 3, "state_tp3_pose": states[global_index + 3][:6]})
        roles[role] = {"episode_count": len(episode_indices), "frame_count": frame_count, "transition_count": len(inputs), "minimum_episode_length": min(lengths), "maximum_episode_length": max(lengths), "episode_indices": episode_indices, "input_commitment_sha256": hashlib.sha256(canonical(inputs)).hexdigest(), "target_commitment_sha256": hashlib.sha256(canonical(targets)).hexdigest(), "input_artifact_materialized": False, "target_artifact_materialized": False}
    for role, expected in policy["expected"]["roles"].items():
        for field in ("episodes", "frames", "transitions", "minimum_episode_length", "maximum_episode_length"):
            actual = {"episodes": "episode_count", "frames": "frame_count", "transitions": "transition_count"}.get(field, field)
            if roles[role][actual] != expected[field]: raise ExternalXarmEpisodeRoleCommitmentError("role cardinality differs")
    episode_sets = [set(value["episode_indices"]) for value in roles.values()]
    if any(left & right for index, left in enumerate(episode_sets) for right in episode_sets[index + 1:]) or len(all_keys) != 7184:
        raise ExternalXarmEpisodeRoleCommitmentError("role disjointness or coverage differs")
    result = {"schema": "worldmodel.round663.xarm-episode-role-commitment.v1", "status": "episode_disjoint_horizon_three_roles_committed", "gate2_evidence_identity": gate2["evidence_identity"], "xarm_semantic_trajectory_audit_receipt_id": gate2["xarm_semantic_trajectory_audit_receipt_id"], "response_horizon": policy["response_horizon"], "assignment": policy["assignment"], "state_availability_mask": availability, "roles": roles, "task_count": 1, "episode_count": 102, "frame_count": 7490, "transition_count": 7184, "episode_groups_pairwise_disjoint": True, "complete_coverage": True, "terminal_crossing_excluded": True, "inputs_and_targets_committed_separately": True, "unavailable_padding_excluded_from_values": True, "split_materialized": True, "prediction_targets_materialized": False, "test_targets_opened": False, "test_open_count": 0, "visual_processing_performed": False, "inference_executed": False, "training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["xarm_episode_role_commitment_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

__all__ = ["ExternalXarmEpisodeRoleCommitmentError", "commit_external_xarm_episode_roles"]
