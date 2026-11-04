from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical


GATE8_EVIDENCE = "a9dd6a4cd050d87f63a513c4d64d8440169c2c3bee5571f4d5904f3dd7128b1d"
GATE8_RECEIPT = "7ebf25caccb874b22b234a659b2d8394554d18b6db5dce9d5db1365f95c764c6"


class TypedMultiEmbodimentProviderPackageError(ValueError):
    pass


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise TypedMultiEmbodimentProviderPackageError(f"invalid JSON: {path}") from error
    if not isinstance(value, dict):
        raise TypedMultiEmbodimentProviderPackageError("JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify(value: dict[str, Any], key: str, expected: str, schema: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise TypedMultiEmbodimentProviderPackageError(f"{schema} differs")


def package_typed_multiembodiment_provider(
    gate8_certificate_path: Path, gate8_evidence_path: Path, gate6_certificate_path: Path,
    gate7_certificate_path: Path, bundle_root: Path, checkpoint_root: Path,
    runtime_source_path: Path, architecture_source_path: Path, output_root: Path,
) -> dict[str, Any]:
    gate8, evidence, gate6, gate7 = map(_json, (gate8_certificate_path, gate8_evidence_path, gate6_certificate_path, gate7_certificate_path))
    _verify(gate8, "heldout_evaluation_receipt_id", GATE8_RECEIPT, "worldmodel.round661.cross-embodiment-heldout-evaluation-certificate.v1")
    _verify(evidence, "evidence_identity", GATE8_EVIDENCE, "worldmodel.round661.cross-embodiment-heldout-evaluation-evidence.v1")
    if gate8.get("heldout_accepted") or not gate8.get("negative_transfer_detected") or gate8.get("retuning_performed"):
        raise TypedMultiEmbodimentProviderPackageError("Gate 8 rejected-candidate boundary differs")
    output_root.mkdir(parents=True, exist_ok=True)
    source_checkpoint = checkpoint_root / "round661-source-conditioned.safetensors"
    adapted_checkpoint = checkpoint_root / "round661-adapted-shared.safetensors"
    expected = {source_checkpoint: gate6["checkpoints"]["conditioned"]["sha256"], adapted_checkpoint: gate7["checkpoints"]["adapted_shared"]["sha256"]}
    if any(_sha(path) != digest for path, digest in expected.items()):
        raise TypedMultiEmbodimentProviderPackageError("provider checkpoint lineage differs")
    copies = {
        "runtime": (runtime_source_path, "provider.py"),
        "architecture": (architecture_source_path, "typed_token_dynamics.py"),
        "aloha_checkpoint": (source_checkpoint, "aloha-source-conditioned.safetensors"),
        "droid_checkpoint": (adapted_checkpoint, "droid-adapted-shared.safetensors"),
    }
    for source, name in copies.values():
        destination = output_root / name
        if destination.exists() and destination.read_bytes() != source.read_bytes():
            raise TypedMultiEmbodimentProviderPackageError(f"existing package artifact differs: {name}")
        if not destination.exists():
            shutil.copyfile(source, destination)
    aloha_descriptor = np.load(bundle_root / "aloha-input-descriptor.npy", allow_pickle=False).astype(int).tolist()
    droid_descriptor = np.load(bundle_root / "droid-input-descriptor.npy", allow_pickle=False).astype(int).tolist()
    aloha_mean = gate6["normalization"]["aloha_input_mean"]
    aloha_std = gate6["normalization"]["aloha_input_std"]
    aloha_target_std = gate6["normalization"]["aloha_target_std"]
    droid_input_scale = [1.0] * 28
    droid_input_scale[3:6] = [3.141592653589793] * 3
    artifacts = {key: {"file": name, "sha256": _sha(output_root / name), "bytes": (output_root / name).stat().st_size} for key, (_, name) in copies.items()}
    manifest: dict[str, Any] = {
        "schema": "worldmodel.round661.typed-multiembodiment-provider.v1",
        "status": "research_candidate_heldout_rejected_proposal_only",
        "gate8_evidence_identity": GATE8_EVIDENCE, "gate8_receipt_id": GATE8_RECEIPT,
        "artifacts": artifacts,
        "embodiments": {
            "aloha_sim_joint": {
                "checkpoint_file": artifacts["aloha_checkpoint"]["file"], "state_dimension": 14, "action_dimension": 14,
                "state_semantics": "publisher_native_named_motor_coordinates", "action_semantics": "publisher_native_named_motor_action",
                "input_center": aloha_mean, "input_scale": aloha_std, "target_scale": aloha_target_std,
                "input_descriptor": aloha_descriptor,
                "evaluation_status": "source_task_model_not_revalidated_in_round661",
                "uncertainty": {"status": "unavailable_for_this_adapter", "formal_coverage_claim": False},
            },
            "droid_real_franka_cartesian": {
                "checkpoint_file": artifacts["droid_checkpoint"]["file"], "state_dimension": 7, "action_dimension": 7,
                "state_semantics": "base_frame_eef_xyz_euler_plus_observed_gripper", "action_semantics": "base_frame_cartesian_velocity_plus_inverted_gripper_command",
                "input_center": [0.0] * 28, "input_scale": droid_input_scale, "target_scale": [0.02, 0.02, 0.02, 0.1, 0.1, 0.1, 0.1],
                "input_descriptor": droid_descriptor,
                "evaluation_status": "heldout_rejected_negative_transfer_vs_target_specialist",
                "uncertainty": {"status": "diagnostic_reference_only", "reference_model": "source_conditioned", "reference_normalized_radius": 2.6409729719161987, "formal_coverage_claim": False, "reason": "no conformal recalibration for adapted model"},
            },
        },
        "heldout_summary": {"adapted_normalized_rmse": gate8["roles"]["droid_heldout_task_test"]["aggregate_one_step"]["adapted_shared"]["normalized_rmse"], "target_scratch_normalized_rmse": gate8["roles"]["droid_heldout_task_test"]["aggregate_one_step"]["target_from_scratch_specialist"]["normalized_rmse"], "heldout_accepted": False, "negative_transfer_detected": True},
        "claim_boundary": {"visual_processing": False, "object_state": False, "contact_state": False, "live_control_evaluated": False, "dispatch_authorized": False, "deployment_authorized": False, "physical_execution_authorized": False},
    }
    manifest["provider_receipt_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    manifest_path = output_root / "manifest.json"
    content = canonical(manifest)
    if manifest_path.exists() and manifest_path.read_bytes() != content:
        raise TypedMultiEmbodimentProviderPackageError("existing provider manifest differs")
    manifest_path.write_bytes(content)
    total_bytes = sum(path.stat().st_size for path in output_root.iterdir() if path.is_file())
    if total_bytes > 1_000_000:
        raise TypedMultiEmbodimentProviderPackageError("provider package exceeds frozen Gate 5 output bound")
    return {"schema": "worldmodel.round661.typed-multiembodiment-provider-package-certificate.v1", "status": manifest["status"], "gate8_evidence_identity": GATE8_EVIDENCE, "provider_receipt_id": manifest["provider_receipt_id"], "package_root": output_root.as_posix(), "file_count": len(list(output_root.glob("*"))), "package_bytes": total_bytes, "artifacts": artifacts, "embodiments": sorted(manifest["embodiments"]), "heldout_accepted": False, "negative_transfer_detected": True, "proposal_only": True, "formal_adapted_coverage_claim": False, "raw_target_artifacts_included": False, "visual_processing_included": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}


__all__ = ["TypedMultiEmbodimentProviderPackageError", "package_typed_multiembodiment_provider"]
