from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.external_droid_task_role_commitment import commit_external_droid_task_roles
from src.variable_scene_reasoning_contract import canonical

GATE3_EVIDENCE = "0d2c2ecaa76be32160a03f09fa54dbcc6d4385b94b6646baf6aa7d5ce91e5a93"
GATE3_RECEIPT = "a224dcc81b0cd1324e0b588ad14177711210365e6e38065755b3831f956b38e1"
ROUND659_SEAL = "d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e"
ROUND659_TENSOR_EVIDENCE = "50a16820bb28ce9e35598cd6a30ebfa08c16628e146ce55971c2cd78f4bce4fa"
POLICY_SHA256 = "4c42bfb28e6bb4e957830fb71baefd25fd1e8cb4c6541ce68d7c7467fc434038"


class SharedTypedTransitionTensorizationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SharedTypedTransitionTensorizationError("tensorization JSON input differs") from error
    if not isinstance(value, dict):
        raise SharedTypedTransitionTensorizationError("tensorization JSON root differs")
    return value


def _verify_identity(path: Path, schema: str, key: str, expected: str) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise SharedTypedTransitionTensorizationError("predecessor evidence differs")
    return value


def _save_npy(path: Path, array) -> dict[str, Any]:
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        np.save(stream, array, allow_pickle=False)
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "shape": list(array.shape), "dtype": str(array.dtype)}


def _descriptor(embodiment: str):
    import numpy as np

    # fields: valid, channel, semantic, unit, frame, topology, component, body
    x = np.zeros((28, 8), dtype="<i2")
    y = np.zeros((14, 8), dtype="<i2")
    if embodiment == "aloha":
        for channel, offset in ((1, 0), (2, 14)):
            for index in range(14):
                gripper = index in (6, 13)
                semantic = (2 if channel == 1 else 4) if gripper else (1 if channel == 1 else 3)
                frame = 3 if gripper else 1
                component = index % 7
                body = 1 if index < 7 else 2
                x[offset + index] = [1, channel, semantic, 1, frame, 1, component, body]
        y[:] = x[:14]
    elif embodiment == "droid":
        rows = [
            (range(0, 3), 1, 5, 2, 2, 1, 3),
            (range(3, 6), 1, 6, 3, 2, 2, 3),
            (range(6, 7), 1, 7, 4, 3, 1, 4),
            (range(14, 17), 2, 8, 5, 2, 1, 3),
            (range(17, 20), 2, 9, 5, 2, 1, 3),
            (range(20, 21), 2, 10, 6, 3, 1, 4),
        ]
        for indices, channel, semantic, unit, frame, topology, body in rows:
            for component, index in enumerate(indices):
                x[index] = [1, channel, semantic, unit, frame, topology, component, body]
        y[:7] = x[:7]
    else:
        raise SharedTypedTransitionTensorizationError("unknown embodiment descriptor")
    return x, y


def _wrapped_delta(left: float, right: float) -> float:
    return math.atan2(math.sin(right - left), math.cos(right - left))


def tensorize_shared_typed_transitions(
    gate3_evidence_path: Path,
    gate3_certificate_path: Path,
    gate1_evidence_path: Path,
    gate2_policy_path: Path,
    gate3_policy_path: Path,
    round659_seal_path: Path,
    round659_tensor_evidence_path: Path,
    round659_split_path: Path,
    policy_path: Path,
    aloha_cache_root: Path,
    droid_cache_root: Path,
    bundle_root: Path,
) -> dict[str, Any]:
    gate3 = _verify_identity(gate3_evidence_path, "worldmodel.round661.external-droid-task-role-commitment-evidence.v1", "evidence_identity", GATE3_EVIDENCE)
    certificate = _load(gate3_certificate_path)
    unsigned_certificate = dict(certificate)
    stored_receipt = unsigned_certificate.pop("droid_task_role_commitment_receipt_id", None)
    if certificate.get("schema") != "worldmodel.round661.droid-task-role-commitment.v1" or stored_receipt != GATE3_RECEIPT or stored_receipt != hashlib.sha256(canonical(unsigned_certificate)).hexdigest():
        raise SharedTypedTransitionTensorizationError("Gate 3 certificate differs")
    replay = commit_external_droid_task_roles(gate3_evidence_path.parent / "round-661-droid-semantic-trajectory-audit-evidence.json", gate1_evidence_path, gate2_policy_path, gate3_policy_path, droid_cache_root)
    if replay["droid_task_role_commitment_receipt_id"] != stored_receipt or gate3["droid_task_role_commitment_receipt_id"] != stored_receipt:
        raise SharedTypedTransitionTensorizationError("Gate 3 replay differs")
    seal = _verify_identity(round659_seal_path, "worldmodel.round659.packaging-regression-seal-evidence.v1", "evidence_identity", ROUND659_SEAL)
    tensor_evidence = _verify_identity(round659_tensor_evidence_path, "worldmodel.round659.external-aloha-tensorization-evidence.v1", "evidence_identity", ROUND659_TENSOR_EVIDENCE)
    split = _load(round659_split_path)
    split_unsigned = dict(split)
    split_receipt = split_unsigned.pop("episode_split_commitment_receipt_id", None)
    if split.get("schema") != "worldmodel.round659.episode-split-commitment-certificate.v1" or split_receipt != "33fe2863a85c9bb8b0db68b71c39d938edbc1b6bf4e09a18c973616a376ea703" or split_receipt != hashlib.sha256(canonical(split_unsigned)).hexdigest():
        raise SharedTypedTransitionTensorizationError("Round 659 split differs")
    if not (seal.get("seal_gate_closed") and tensor_evidence.get("causal_tensorization_receipt_id") == "d10c790e1f5fb05b03f4c3280b9c539f259271c54c35712435edbe4a622b3a9a"):
        raise SharedTypedTransitionTensorizationError("Round 659 lineage differs")

    try:
        if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
            raise SharedTypedTransitionTensorizationError("frozen tensorization policy bytes differ")
    except OSError as error:
        raise SharedTypedTransitionTensorizationError("tensorization policy unavailable") from error
    policy = _load(policy_path)
    if not (policy.get("schema") == "worldmodel.round661.shared-typed-transition-tensorization-policy.v1" and policy.get("gate3_evidence_identity") == gate3["evidence_identity"] and policy.get("round659_seal_identity") == seal["evidence_identity"]):
        raise SharedTypedTransitionTensorizationError("tensorization policy differs")
    aloha_path = aloha_cache_root / "data/chunk-000/file-000.parquet"
    droid_path = droid_cache_root / "data/chunk-000/file-000.parquet"
    for name, path in (("aloha", aloha_path), ("droid", droid_path)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != policy["source_content_sha256"][name]:
            raise SharedTypedTransitionTensorizationError("tensorization source content differs")
    forbidden = set(policy["forbidden_outputs"])
    if bundle_root.exists() and any(path.name in forbidden for path in bundle_root.iterdir() if path.is_file()):
        raise SharedTypedTransitionTensorizationError("forbidden target output already exists")
    try:
        import numpy as np
        import pyarrow.parquet as pq
    except ImportError as error:
        raise SharedTypedTransitionTensorizationError("numpy and pyarrow are required") from error

    artifacts: dict[str, list[dict[str, Any]]] = {}
    descriptor_artifacts: dict[str, list[dict[str, Any]]] = {}
    for name in ("aloha", "droid"):
        input_descriptor, target_descriptor = _descriptor(name)
        descriptor_artifacts[name] = [
            _save_npy(bundle_root / f"{name}-input-descriptor.npy", input_descriptor),
            _save_npy(bundle_root / f"{name}-target-descriptor.npy", target_descriptor),
        ]

    aloha = pq.read_table(aloha_path, columns=["observation.state", "action"])
    aloha_states = aloha["observation.state"].to_pylist()
    aloha_actions = aloha["action"].to_pylist()
    aloha_inputs: list[list[float]] = []
    aloha_targets: list[list[float]] = []
    aloha_metadata: list[list[int]] = []
    for episode in split["role_certificates"]["train"]["episode_ids"]:
        base = int(episode) * 400
        for frame in range(399):
            state = [float(value) for value in aloha_states[base + frame]]
            action = [float(value) for value in aloha_actions[base + frame]]
            next_state = [float(value) for value in aloha_states[base + frame + 1]]
            aloha_inputs.append(state + action)
            aloha_targets.append([right - left for left, right in zip(state, next_state)])
            aloha_metadata.append([1, int(episode), frame])
    if len(aloha_inputs) != policy["expected_rows"]["aloha_source_train"]:
        raise SharedTypedTransitionTensorizationError("ALOHA source row count differs")
    artifacts["aloha_source_train"] = [
        _save_npy(bundle_root / "aloha-source-train-input-values.npy", np.asarray(aloha_inputs, dtype="<f4")),
        _save_npy(bundle_root / "aloha-source-train-metadata.npy", np.asarray(aloha_metadata, dtype="<i4")),
        _save_npy(bundle_root / "aloha-source-train-target-residual.npy", np.asarray(aloha_targets, dtype="<f4")),
    ]

    droid = pq.read_table(droid_path, columns=["observation.state", "action", "task_index"])
    droid_states = droid["observation.state"].to_pylist()
    droid_actions = droid["action"].to_pylist()
    droid_tasks = droid["task_index"].to_pylist()
    episode_meta = pq.read_table(droid_cache_root / "meta/episodes/chunk-000/file-000.parquet", columns=["episode_index", "dataset_from_index", "dataset_to_index"]).to_pylist()
    role_names = {"target_train": "droid_target_train", "calibration": "droid_calibration", "heldout_task_test": "droid_heldout_task_test", "stress": "droid_stress"}
    for source_role, output_role in role_names.items():
        inputs: list[list[float]] = []
        targets: list[list[float]] = []
        metadata: list[list[int]] = []
        commitment_inputs: list[dict[str, Any]] = []
        for episode in certificate["roles"][source_role]["episode_indices"]:
            meta = episode_meta[int(episode)]
            start, stop = int(meta["dataset_from_index"]), int(meta["dataset_to_index"])
            for global_index in range(start, stop - 1):
                frame = global_index - start
                state = [float(value) for value in droid_states[global_index]]
                action = [float(value) for value in droid_actions[global_index]]
                padded = state + [0.0] * 7 + action + [0.0] * 7
                inputs.append(padded)
                metadata.append([2, int(episode), frame])
                commitment_inputs.append({"episode_index": int(episode), "frame_index": frame, "task_index": int(droid_tasks[global_index]), "state_t": droid_states[global_index], "action_t": droid_actions[global_index]})
                if source_role == "target_train":
                    next_state = [float(value) for value in droid_states[global_index + 1]]
                    residual = [next_state[index] - state[index] for index in range(7)]
                    for index in range(3, 6):
                        residual[index] = _wrapped_delta(state[index], next_state[index])
                    targets.append(residual + [0.0] * 7)
        if hashlib.sha256(canonical(commitment_inputs)).hexdigest() != certificate["roles"][source_role]["input_commitment_sha256"]:
            raise SharedTypedTransitionTensorizationError("DROID role input commitment differs")
        if len(inputs) != policy["expected_rows"][output_role]:
            raise SharedTypedTransitionTensorizationError("DROID role row count differs")
        rows = [
            _save_npy(bundle_root / f"{output_role.replace('_', '-')}-input-values.npy", np.asarray(inputs, dtype="<f4")),
            _save_npy(bundle_root / f"{output_role.replace('_', '-')}-metadata.npy", np.asarray(metadata, dtype="<i4")),
        ]
        if source_role == "target_train":
            rows.append(_save_npy(bundle_root / "droid-target-train-target-residual.npy", np.asarray(targets, dtype="<f4")))
        artifacts[output_role] = rows

    all_artifacts = [row for rows in descriptor_artifacts.values() for row in rows] + [row for rows in artifacts.values() for row in rows]
    total_rows = sum(policy["expected_rows"].values())
    total_bytes = sum(row["bytes"] for row in all_artifacts)
    if total_rows > policy["resource_bounds"]["maximum_rows"] or total_bytes > policy["resource_bounds"]["maximum_bundle_bytes"]:
        raise SharedTypedTransitionTensorizationError("tensor bundle resource bound exceeded")
    emitted_names = {row["file"] for row in all_artifacts}
    if emitted_names & forbidden:
        raise SharedTypedTransitionTensorizationError("forbidden target emitted")

    result: dict[str, Any] = {
        "schema": "worldmodel.round661.shared-typed-transition-tensorization-certificate.v1",
        "status": "shared_typed_multiembodiment_tensors_materialized_without_heldout_targets",
        "gate3_evidence_identity": gate3["evidence_identity"],
        "droid_task_role_commitment_receipt_id": stored_receipt,
        "round659_seal_identity": seal["evidence_identity"],
        "round659_split_receipt": split_receipt,
        "shared_layout": policy["shared_layout"],
        "vocabularies": policy["vocabularies"],
        "descriptor_fields": policy["descriptor_fields"],
        "descriptor_artifacts": descriptor_artifacts,
        "role_artifacts": artifacts,
        "role_row_counts": policy["expected_rows"],
        "total_transition_rows": total_rows,
        "artifact_count": len(all_artifacts),
        "bundle_bytes": total_bytes,
        "aloha_input_valid_slots": 28,
        "aloha_target_valid_slots": 14,
        "droid_input_valid_slots": 14,
        "droid_target_valid_slots": 7,
        "unlike_coordinates_have_distinct_semantic_ids": True,
        "droid_euler_targets_wrap_aware": True,
        "padding_masked": True,
        "droid_role_input_commitments_reverified": True,
        "droid_calibration_target_emitted": False,
        "droid_heldout_task_test_target_emitted": False,
        "droid_stress_target_emitted": False,
        "test_targets_opened": False,
        "normalization_executed": False,
        "inference_executed": False,
        "training_executed": False,
        "visual_features_used": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["shared_typed_tensorization_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["SharedTypedTransitionTensorizationError", "tensorize_shared_typed_transitions"]
