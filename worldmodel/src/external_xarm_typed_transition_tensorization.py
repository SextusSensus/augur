from __future__ import annotations
import hashlib, json, math
from pathlib import Path
from typing import Any
from src.external_xarm_episode_role_commitment import commit_external_xarm_episode_roles
from src.variable_scene_reasoning_contract import canonical

GATE3_EVIDENCE = "3ed80c44752f8d011887862a66d01276b7ac2451c432663f78f4f7c21b6d2ae8"
GATE3_RECEIPT = "3cac90e61e39c55cbef2d739a2b3dbe2d42b735a814b9f28abc3b585c891a867"
ROUND661_SEAL = "2e7397211c6cc9defdd625379f48bb2bf31ce7d01fc1a13299095471dcd7886e"
POLICY_SHA256 = "7278b895ffac7d7d046b1c49a4170c8ba4e461c6138e5e91a6d75bdba7e5fdc3"

class ExternalXarmTypedTransitionTensorizationError(ValueError): pass
def _load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error: raise ExternalXarmTypedTransitionTensorizationError("tensor JSON differs") from error
    if not isinstance(value, dict): raise ExternalXarmTypedTransitionTensorizationError("tensor JSON root differs")
    return value
def _verify_identity(path: Path, schema: str, expected: str):
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest(): raise ExternalXarmTypedTransitionTensorizationError("predecessor evidence differs")
    return value
def _save(path: Path, array):
    import numpy as np
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream: np.save(stream, array, allow_pickle=False)
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "shape": list(array.shape), "dtype": str(array.dtype)}
def _wrapped_delta(left, right): return math.atan2(math.sin(right - left), math.cos(right - left))
def _descriptors():
    import numpy as np
    x = np.zeros((28, 8), dtype="<i2"); y = np.zeros((14, 8), dtype="<i2")
    for component, index in enumerate(range(0, 3)): x[index] = [1, 1, 5, 1, 4, 1, component, 3]
    for component, index in enumerate(range(3, 6)): x[index] = [1, 1, 6, 3, 4, 2, component, 3]
    for component, index in enumerate(range(14, 17)): x[index] = [1, 2, 11, 1, 4, 1, component, 3]
    for component, index in enumerate(range(17, 20)): x[index] = [1, 2, 12, 3, 4, 2, component, 3]
    x[20] = [1, 2, 13, 5, 3, 1, 0, 4]; y[:6] = x[:6]
    return x, y

def tensorize_external_xarm_typed_transitions(gate3_evidence_path: Path, gate3_certificate_path: Path, gate2_evidence_path: Path, gate1_evidence_path: Path, gate2_policy_path: Path, gate3_policy_path: Path, round661_seal_path: Path, policy_path: Path, cache_root: Path, bundle_root: Path) -> dict[str, Any]:
    gate3 = _verify_identity(gate3_evidence_path, "worldmodel.round663.external-xarm-episode-role-commitment-evidence.v1", GATE3_EVIDENCE)
    certificate = _load(gate3_certificate_path); unsigned = dict(certificate); receipt = unsigned.pop("xarm_episode_role_commitment_receipt_id", None)
    if certificate.get("schema") != "worldmodel.round663.xarm-episode-role-commitment.v1" or receipt != GATE3_RECEIPT or receipt != hashlib.sha256(canonical(unsigned)).hexdigest(): raise ExternalXarmTypedTransitionTensorizationError("Gate 3 certificate differs")
    replay = commit_external_xarm_episode_roles(gate2_evidence_path, gate1_evidence_path, gate2_policy_path, gate3_policy_path, cache_root)
    if replay["xarm_episode_role_commitment_receipt_id"] != receipt or gate3["xarm_episode_role_commitment_receipt_id"] != receipt: raise ExternalXarmTypedTransitionTensorizationError("Gate 3 replay differs")
    seal = _verify_identity(round661_seal_path, "worldmodel.round661.packaging-regression-seal-evidence.v1", ROUND661_SEAL)
    if not seal.get("seal_gate_closed"): raise ExternalXarmTypedTransitionTensorizationError("Round 661 seal differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256: raise ExternalXarmTypedTransitionTensorizationError("frozen tensor policy differs")
    policy = _load(policy_path)
    if not (policy.get("schema") == "worldmodel.round663.xarm-typed-transition-tensorization-policy.v1" and policy.get("gate3_evidence_identity") == gate3["evidence_identity"] and policy.get("round661_seal_identity") == seal["evidence_identity"]): raise ExternalXarmTypedTransitionTensorizationError("tensor policy lineage differs")
    data_path = cache_root / "data/chunk-000/file-000.parquet"
    if hashlib.sha256(data_path.read_bytes()).hexdigest() != policy["source_content_sha256"]: raise ExternalXarmTypedTransitionTensorizationError("source content differs")
    forbidden = set(policy["forbidden_outputs"])
    if bundle_root.exists() and any(path.name in forbidden for path in bundle_root.iterdir() if path.is_file()): raise ExternalXarmTypedTransitionTensorizationError("forbidden target already exists")
    try:
        import numpy as np
        import pyarrow.parquet as pq
    except ImportError as error: raise ExternalXarmTypedTransitionTensorizationError("numpy and pyarrow are required") from error
    table = pq.read_table(data_path, columns=["observation.state", "action", "task_index"]); states = table["observation.state"].to_pylist(); actions = table["action"].to_pylist(); tasks = table["task_index"].to_pylist()
    episode_meta = pq.read_table(cache_root / "meta/episodes/chunk-000/file-000.parquet", columns=["episode_index", "dataset_from_index", "dataset_to_index"]).to_pylist()
    input_descriptor, target_descriptor = _descriptors(); descriptor_artifacts = [_save(bundle_root / "xarm-input-descriptor.npy", input_descriptor), _save(bundle_root / "xarm-target-descriptor.npy", target_descriptor)]
    role_artifacts = {}; role_names = {"target_train": "xarm-target-train", "calibration": "xarm-calibration", "heldout_episode_test": "xarm-heldout-episode-test", "stress": "xarm-stress"}; availability = [True, True, True, True, True, True, False, False]
    for source_role, output_role in role_names.items():
        inputs, targets, metadata, commitment_inputs, commitment_targets = [], [], [], [], []
        for episode in sorted(certificate["roles"][source_role]["episode_indices"]):
            meta = episode_meta[int(episode)]; start, stop = int(meta["dataset_from_index"]), int(meta["dataset_to_index"])
            for global_index in range(start, stop - 3):
                frame = global_index - start; state = [float(value) for value in states[global_index][:6]]; action = [float(value) for value in actions[global_index]]
                inputs.append(state + [0.0] * 8 + action + [0.0] * 7); metadata.append([3, int(episode), frame])
                commitment_inputs.append({"episode_index": int(episode), "frame_index": frame, "task_index": int(tasks[global_index]), "state_t_pose": states[global_index][:6], "state_availability_mask": availability, "action_t_absolute_pose_gripper": actions[global_index]})
                if source_role == "target_train":
                    future = [float(value) for value in states[global_index + 3][:6]]; residual = [future[index] - state[index] for index in range(6)]
                    for index in range(3, 6): residual[index] = _wrapped_delta(state[index], future[index])
                    targets.append(residual + [0.0] * 8); commitment_targets.append({"episode_index": int(episode), "frame_index": frame, "target_frame_index": frame + 3, "state_tp3_pose": states[global_index + 3][:6]})
        if hashlib.sha256(canonical(commitment_inputs)).hexdigest() != certificate["roles"][source_role]["input_commitment_sha256"]: raise ExternalXarmTypedTransitionTensorizationError("role input commitment differs")
        if source_role == "target_train" and hashlib.sha256(canonical(commitment_targets)).hexdigest() != certificate["roles"][source_role]["target_commitment_sha256"]: raise ExternalXarmTypedTransitionTensorizationError("training target commitment differs")
        if len(inputs) != policy["expected_rows"][source_role]: raise ExternalXarmTypedTransitionTensorizationError("role row count differs")
        artifacts = [_save(bundle_root / f"{output_role}-input-values.npy", np.asarray(inputs, dtype="<f4")), _save(bundle_root / f"{output_role}-metadata.npy", np.asarray(metadata, dtype="<i4"))]
        if source_role == "target_train": artifacts.append(_save(bundle_root / "xarm-target-train-target-residual.npy", np.asarray(targets, dtype="<f4")))
        role_artifacts[source_role] = artifacts
    all_artifacts = descriptor_artifacts + [artifact for artifacts in role_artifacts.values() for artifact in artifacts]; total_bytes = sum(row["bytes"] for row in all_artifacts)
    if total_bytes > policy["resource_bounds"]["maximum_bundle_bytes"] or {row["file"] for row in all_artifacts} & forbidden: raise ExternalXarmTypedTransitionTensorizationError("bundle bound or forbidden output differs")
    result = {"schema": "worldmodel.round663.xarm-typed-transition-tensorization-certificate.v1", "status": "xarm_typed_tensors_materialized_without_calibration_or_test_targets", "gate3_evidence_identity": gate3["evidence_identity"], "xarm_episode_role_commitment_receipt_id": receipt, "round661_seal_identity": seal["evidence_identity"], "shared_layout": policy["shared_layout"], "vocabularies": policy["vocabularies"], "descriptor_fields": policy["descriptor_fields"], "descriptor_artifacts": descriptor_artifacts, "role_artifacts": role_artifacts, "role_row_counts": policy["expected_rows"], "total_transition_rows": sum(policy["expected_rows"].values()), "artifact_count": len(all_artifacts), "bundle_bytes": total_bytes, "xarm_input_valid_slots": 13, "xarm_target_valid_slots": 6, "xarm_coordinates_have_distinct_semantic_and_embodiment_ids": True, "xarm_euler_targets_wrap_aware": True, "padding_masked": True, "all_role_input_commitments_reverified": True, "training_target_commitment_reverified": True, "calibration_target_emitted": False, "heldout_episode_test_target_emitted": False, "stress_target_emitted": False, "test_targets_opened": False, "normalization_executed": False, "inference_executed": False, "training_executed": False, "visual_features_used": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["xarm_typed_transition_tensorization_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest(); return result

__all__ = ["ExternalXarmTypedTransitionTensorizationError", "tensorize_external_xarm_typed_transitions"]
