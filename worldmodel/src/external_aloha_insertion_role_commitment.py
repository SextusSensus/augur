from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE2_EVIDENCE = "f9bba06338a946a3847b3330c87e184368f6b5ddb116f54def3d7815fc454531"
POLICY_SHA256 = "515bfb8782198f05ddf27a1fade771598cbea42056abccd232cc7127ccfc0411"


class ExternalAlohaInsertionRoleCommitmentError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaInsertionRoleCommitmentError("role commitment JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaInsertionRoleCommitmentError("role commitment JSON root differs")
    return value


def _verified_gate2(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if not (
        value.get("schema") == "worldmodel.round660.external-insertion-trajectory-audit-evidence.v1"
        and value.get("round") == 660
        and value.get("gate") == 2
        and value.get("status") == "pass"
        and value.get("checks_passed") == value.get("checks_total") == 16
        and stored == GATE2_EVIDENCE
        and stored == hashlib.sha256(canonical(unsigned)).hexdigest()
    ):
        raise ExternalAlohaInsertionRoleCommitmentError("Gate 2 evidence differs")
    return value


def _digest_rows(rows: list[tuple[int, int, list[float], list[float]]]) -> str:
    digest = hashlib.sha256()
    for episode, frame, first, second in rows:
        digest.update(struct.pack("<II", episode, frame))
        values = first + second
        digest.update(struct.pack("<" + "f" * len(values), *values))
    return digest.hexdigest()


def materialize_external_aloha_insertion_roles(
    gate2_path: Path, policy_path: Path, cache_root: Path
) -> dict[str, Any]:
    gate2 = _verified_gate2(gate2_path)
    try:
        policy_bytes = policy_path.read_bytes()
    except OSError as error:
        raise ExternalAlohaInsertionRoleCommitmentError("role policy unavailable") from error
    if hashlib.sha256(policy_bytes).hexdigest() != POLICY_SHA256:
        raise ExternalAlohaInsertionRoleCommitmentError("frozen role policy bytes differ")
    policy = _load(policy_path)
    if not (
        policy.get("schema") == "worldmodel.round660.cross-task-role-commitment-policy.v1"
        and policy.get("status") == "frozen-before-role-materialization-or-inference"
        and policy.get("gate2_evidence_identity") == gate2["evidence_identity"]
    ):
        raise ExternalAlohaInsertionRoleCommitmentError("role policy differs")
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalAlohaInsertionRoleCommitmentError("pyarrow is required") from error
    paths = [cache_root / f"data/chunk-000/file-{index:03d}.parquet" for index in range(3)]
    for path, expected_hash in zip(paths, policy["data_content_sha256"]):
        try:
            actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise ExternalAlohaInsertionRoleCommitmentError("role source unavailable") from error
        if actual_hash != expected_hash:
            raise ExternalAlohaInsertionRoleCommitmentError("role source content differs")
    tables = [pq.read_table(path, columns=["observation.state", "action", "episode_index", "frame_index"]) for path in paths]
    table = pa.concat_tables(tables)
    if table.num_rows != 20000:
        raise ExternalAlohaInsertionRoleCommitmentError("role source row count differs")
    states = table["observation.state"].to_pylist()
    actions = table["action"].to_pylist()
    episodes = table["episode_index"].to_pylist()
    frames = table["frame_index"].to_pylist()
    revision = policy["dataset_revision"]
    ranked = sorted(range(50), key=lambda episode: hashlib.sha256(f"{revision}:round660:episode:{episode}".encode("utf-8")).hexdigest())
    role_order = policy["assignment"]["role_order"]
    counts = policy["assignment"]["role_counts"]
    roles: dict[str, list[int]] = {}
    cursor = 0
    for role in role_order:
        roles[role] = sorted(ranked[cursor : cursor + counts[role]])
        cursor += counts[role]
    role_sets = [set(roles[role]) for role in role_order]
    if cursor != 50 or any(role_sets[i] & role_sets[j] for i in range(4) for j in range(i + 1, 4)) or set().union(*role_sets) != set(range(50)):
        raise ExternalAlohaInsertionRoleCommitmentError("episode role isolation differs")
    role_certificates: dict[str, Any] = {}
    for role in role_order:
        inputs: list[tuple[int, int, list[float], list[float]]] = []
        targets: list[tuple[int, int, list[float], list[float]]] = []
        for episode in roles[role]:
            base = episode * 400
            for frame in range(399):
                row = base + frame
                if episodes[row] != episode or frames[row] != frame or episodes[row + 1] != episode or frames[row + 1] != frame + 1:
                    raise ExternalAlohaInsertionRoleCommitmentError("role transition ordering differs")
                state = [float(value) for value in states[row]]
                action = [float(value) for value in actions[row]]
                target = [float(value) for value in states[row + 1]]
                if not all(math.isfinite(value) for value in state + action + target):
                    raise ExternalAlohaInsertionRoleCommitmentError("role commitment contains nonfinite value")
                inputs.append((episode, frame, state, action))
                targets.append((episode, frame, target, []))
        ids = roles[role]
        role_certificates[role] = {
            "episode_ids": ids,
            "episode_count": len(ids),
            "transition_count": len(ids) * 399,
            "assignment_sha256": hashlib.sha256(canonical({"role": role, "episode_ids": ids})).hexdigest(),
            "input_commitment_sha256": _digest_rows(inputs),
            "target_commitment_sha256": _digest_rows(targets),
            "target_values_emitted": False,
        }
    result: dict[str, Any] = {
        "schema": "worldmodel.round660.cross-task-role-commitment-certificate.v1",
        "status": "four_episode_disjoint_roles_and_targets_committed",
        "gate2_evidence_identity": gate2["evidence_identity"],
        "insertion_trajectory_audit_receipt_id": gate2["insertion_trajectory_audit_receipt_id"],
        "assignment_algorithm": "sha256-rank-v1",
        "assignment_message": "{dataset_revision}:round660:episode:{episode_index}",
        "dataset_revision": revision,
        "role_order": role_order,
        "role_certificates": role_certificates,
        "independent_calibration_episode_count": 10,
        "zero_shot_test_episode_count": 20,
        "adaptation_train_episode_count": 12,
        "adapted_test_episode_count": 8,
        "independent_calibration_transition_count": 3990,
        "zero_shot_test_transition_count": 7980,
        "adaptation_train_transition_count": 4788,
        "adapted_test_transition_count": 3192,
        "all_episode_count": 50,
        "all_transition_count": 19950,
        "all_roles_episode_disjoint": True,
        "commitment_encoding": "little-endian-float32-v1",
        "targets_accessed_only_to_compute_commitments": True,
        "target_values_emitted": False,
        "metrics_computed": False,
        "public_data_blinding_is_procedural_not_secret": True,
        "independent_evaluator_custody_claimed": False,
        "inference_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["cross_task_role_commitment_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaInsertionRoleCommitmentError", "materialize_external_aloha_insertion_roles"]
