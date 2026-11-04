from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE3_EVIDENCE = "354143d828d59bd01361ec28777ac5d9c3845ca15c0587629c5ffd0925d47dc1"
GATE3_RECEIPT = "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa"
ROUND659_SEAL = "d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e"
POLICY_SHA256 = "83675613c125c9ea21488d8cc339520a8cb5d8eb8e09c8acdf02150e6ab9747d"


class ExternalAlohaInsertionTensorizationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaInsertionTensorizationError("tensorization JSON input differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaInsertionTensorizationError("tensorization JSON root differs")
    return value


def _verify_identity(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise ExternalAlohaInsertionTensorizationError(label + " differs")


def _save_npy(path: Path, array) -> dict[str, Any]:
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        np.save(stream, array, allow_pickle=False)
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "shape": list(array.shape), "dtype": str(array.dtype)}


def _input_commitment(rows: list[tuple[int, int, list[float], list[float]]]) -> str:
    digest = hashlib.sha256()
    for episode, frame, state, action in rows:
        digest.update(struct.pack("<II", episode, frame))
        digest.update(struct.pack("<28f", *(state + action)))
    return digest.hexdigest()


def _verify_frozen_package(package_root: Path, policy: dict[str, Any]) -> dict[str, Any]:
    binding = policy["frozen_zero_shot_package"]
    expected_files = {"manifest.json", *binding["artifact_sha256"].keys()}
    try:
        actual_files = {path.name for path in package_root.iterdir() if path.is_file()}
    except OSError as error:
        raise ExternalAlohaInsertionTensorizationError("frozen package unavailable") from error
    if actual_files != expected_files:
        raise ExternalAlohaInsertionTensorizationError("frozen package file set differs")
    manifest_path = package_root / "manifest.json"
    if hashlib.sha256(manifest_path.read_bytes()).hexdigest() != binding["manifest_sha256"]:
        raise ExternalAlohaInsertionTensorizationError("frozen package manifest differs")
    manifest = _load(manifest_path)
    if not (
        manifest.get("schema") == "worldmodel.round659.learned-aloha-provider-package.v1"
        and manifest.get("package_receipt_id") == binding["package_receipt_id"]
        and manifest.get("authority", {}).get("proposal_only") is True
        and manifest.get("physical_execution_authorized") is False
    ):
        raise ExternalAlohaInsertionTensorizationError("frozen package identity or authority differs")
    for name, expected_hash in binding["artifact_sha256"].items():
        if hashlib.sha256((package_root / name).read_bytes()).hexdigest() != expected_hash:
            raise ExternalAlohaInsertionTensorizationError("frozen package artifact differs")
    interface = _load(package_root / "interface.json")
    if not (
        interface.get("input_features") == ["state_t[14]", "action_t[14]", "action_minus_state[14]"]
        and interface.get("state_dimension") == interface.get("action_dimension") == interface.get("output_dimension") == 14
        and interface.get("modalities", {}).get("structured_state_input") is True
        and interface.get("modalities", {}).get("image_input") is False
        and interface.get("modalities", {}).get("video_input") is False
    ):
        raise ExternalAlohaInsertionTensorizationError("frozen package interface differs")
    return manifest


def tensorize_external_aloha_insertion_roles(
    gate3_evidence_path: Path,
    role_certificate_path: Path,
    round659_seal_path: Path,
    policy_path: Path,
    cache_root: Path,
    package_root: Path,
    bundle_root: Path,
) -> dict[str, Any]:
    gate3 = _load(gate3_evidence_path)
    _verify_identity(gate3, "evidence_identity", GATE3_EVIDENCE, "worldmodel.round660.external-insertion-role-commitment-evidence.v1", "Gate 3 evidence")
    split = _load(role_certificate_path)
    _verify_identity(split, "cross_task_role_commitment_receipt_id", GATE3_RECEIPT, "worldmodel.round660.cross-task-role-commitment-certificate.v1", "role certificate")
    if gate3.get("cross_task_role_commitment_receipt_id") != split["cross_task_role_commitment_receipt_id"]:
        raise ExternalAlohaInsertionTensorizationError("role lineage differs")
    seal = _load(round659_seal_path)
    _verify_identity(seal, "evidence_identity", ROUND659_SEAL, "worldmodel.round659.packaging-regression-seal-evidence.v1", "Round 659 seal")
    if not (seal.get("status") == "pass" and seal.get("seal_gate_closed") is True and seal.get("package_receipt_id") == "5a7ba0d4981ad0d6c401224997af2390f41d71c08208df66d22d3dcaeadec6e9"):
        raise ExternalAlohaInsertionTensorizationError("Round 659 seal status differs")
    try:
        policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    except OSError as error:
        raise ExternalAlohaInsertionTensorizationError("tensorization policy unavailable") from error
    if policy_hash != POLICY_SHA256:
        raise ExternalAlohaInsertionTensorizationError("frozen tensorization policy bytes differ")
    policy = _load(policy_path)
    if not (
        policy.get("schema") == "worldmodel.round660.cross-task-tensorization-policy.v1"
        and policy.get("status") == "frozen-before-tensorization-or-inference"
        and policy.get("gate3_evidence_identity") == gate3["evidence_identity"]
        and policy.get("cross_task_role_commitment_receipt_id") == split["cross_task_role_commitment_receipt_id"]
        and policy.get("round659_seal_identity") == seal["evidence_identity"]
    ):
        raise ExternalAlohaInsertionTensorizationError("tensorization policy differs")
    package_manifest = _verify_frozen_package(package_root, policy)
    try:
        import numpy as np
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as error:
        raise ExternalAlohaInsertionTensorizationError("numpy and pyarrow are required") from error
    data_paths = [cache_root / f"data/chunk-000/file-{index:03d}.parquet" for index in range(3)]
    for path, expected_hash in zip(data_paths, policy["data_content_sha256"]):
        try:
            actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise ExternalAlohaInsertionTensorizationError("tensorization source unavailable") from error
        if actual_hash != expected_hash:
            raise ExternalAlohaInsertionTensorizationError("tensorization source content differs")
    forbidden = set(policy["forbidden_outputs"])
    if bundle_root.exists() and any(path.name in forbidden for path in bundle_root.iterdir() if path.is_file()):
        raise ExternalAlohaInsertionTensorizationError("forbidden test output already exists")
    tables = [pq.read_table(path, columns=["observation.state", "action"]) for path in data_paths]
    table = pa.concat_tables(tables)
    if table.num_rows != 20000:
        raise ExternalAlohaInsertionTensorizationError("tensorization source row count differs")
    states = table["observation.state"].to_pylist()
    actions = table["action"].to_pylist()
    expected_counts = {"independent_calibration": 3990, "zero_shot_test": 7980, "adaptation_train": 4788, "adapted_test": 3192}
    target_roles = {"independent_calibration", "adaptation_train"}
    artifacts: dict[str, Any] = {}
    role_rows: dict[str, int] = {}
    for role in split["role_order"]:
        inputs: list[list[float]] = []
        targets: list[list[float]] = []
        metadata: list[list[int]] = []
        commitment_rows: list[tuple[int, int, list[float], list[float]]] = []
        for episode in split["role_certificates"][role]["episode_ids"]:
            base = episode * 400
            for frame in range(399):
                state = [float(value) for value in states[base + frame]]
                action = [float(value) for value in actions[base + frame]]
                inputs.append(state + action + [a - s for a, s in zip(action, state)])
                metadata.append([episode, frame])
                commitment_rows.append((episode, frame, state, action))
                if role in target_roles:
                    next_state = [float(value) for value in states[base + frame + 1]]
                    targets.append([n - s for n, s in zip(next_state, state)])
        if _input_commitment(commitment_rows) != split["role_certificates"][role]["input_commitment_sha256"]:
            raise ExternalAlohaInsertionTensorizationError("role input commitment differs")
        x = np.asarray(inputs, dtype="<f4")
        m = np.asarray(metadata, dtype="<i4")
        if x.shape != (expected_counts[role], 42) or m.shape != (expected_counts[role], 2):
            raise ExternalAlohaInsertionTensorizationError("role tensor shape differs")
        rows = [_save_npy(bundle_root / f"{role}-input.npy", x), _save_npy(bundle_root / f"{role}-metadata.npy", m)]
        if role in target_roles:
            y = np.asarray(targets, dtype="<f4")
            if y.shape != (expected_counts[role], 14):
                raise ExternalAlohaInsertionTensorizationError("role target shape differs")
            rows.append(_save_npy(bundle_root / f"{role}-target.npy", y))
        artifacts[role] = rows
        role_rows[role] = len(inputs)
    all_files = [row for rows in artifacts.values() for row in rows]
    total_bytes = sum(row["bytes"] for row in all_files)
    if total_bytes > policy["resource_bounds"]["maximum_bundle_bytes"]:
        raise ExternalAlohaInsertionTensorizationError("tensor bundle resource bound exceeded")
    result: dict[str, Any] = {
        "schema": "worldmodel.round660.cross-task-tensorization-certificate.v1",
        "status": "causal_role_tensors_materialized_with_test_targets_sealed",
        "gate3_evidence_identity": gate3["evidence_identity"],
        "cross_task_role_commitment_receipt_id": split["cross_task_role_commitment_receipt_id"],
        "round659_seal_identity": seal["evidence_identity"],
        "frozen_zero_shot_package_receipt_id": package_manifest["package_receipt_id"],
        "frozen_zero_shot_model_sha256": policy["frozen_zero_shot_package"]["artifact_sha256"]["model.safetensors"],
        "frozen_zero_shot_provider_id": package_manifest["provider"]["provider_id"],
        "data_content_sha256": policy["data_content_sha256"],
        "role_row_counts": role_rows,
        "input_dimension": 42,
        "target_dimension": 14,
        "metadata_dimension": 2,
        "input_features": policy["input"]["features"],
        "target_meaning": policy["target"]["meaning"],
        "artifact_certificates": artifacts,
        "artifact_count": len(all_files),
        "bundle_bytes": total_bytes,
        "role_input_commitment_sha256": {role: split["role_certificates"][role]["input_commitment_sha256"] for role in split["role_order"]},
        "frozen_round659_package_is_only_zero_shot_model": True,
        "independent_calibration_target_artifact_emitted": True,
        "adaptation_train_target_artifact_emitted": True,
        "zero_shot_test_target_commitment_sha256": split["role_certificates"]["zero_shot_test"]["target_commitment_sha256"],
        "adapted_test_target_commitment_sha256": split["role_certificates"]["adapted_test"]["target_commitment_sha256"],
        "zero_shot_test_target_artifact_emitted": False,
        "adapted_test_target_artifact_emitted": False,
        "zero_shot_test_targets_opened": False,
        "adapted_test_targets_opened": False,
        "test_metrics_computed": False,
        "normalization_fitted": False,
        "inference_executed": False,
        "training_executed": False,
        "visual_features_used": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["cross_task_tensorization_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaInsertionTensorizationError", "tensorize_external_aloha_insertion_roles"]
