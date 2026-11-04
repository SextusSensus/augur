from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical


GATE8_EVIDENCE = "2483795776ed02f9329390b35ca2509ee8607173baf8bf8ccd325dd73d937240"
GATE8_RECEIPT = "dd7dcdba0325287e6d5722336cf81195d74ca4c5fdcae2fd6c32dceba694a6c6"
CHECKPOINT_SHA = "d53175267677518eaef92c5f964b14ad1b5e1a99ca4bc7239dc97096588dadd0"


class XArmProposalProviderPackageError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise XArmProposalProviderPackageError(f"invalid JSON: {path}") from error
    if not isinstance(value, dict):
        raise XArmProposalProviderPackageError("JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify(value: dict[str, Any], key: str, expected: str, schema: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise XArmProposalProviderPackageError(f"{schema} differs")


def package_xarm_proposal_provider(
    gate8_certificate_path: Path, gate8_evidence_path: Path, tensor_certificate_path: Path,
    checkpoint_path: Path, descriptor_path: Path, runtime_source_path: Path,
    architecture_source_path: Path, output_root: Path,
) -> dict[str, Any]:
    gate8, evidence, tensor = map(_load, (gate8_certificate_path, gate8_evidence_path, tensor_certificate_path))
    _verify(gate8, "xarm_heldout_evaluation_receipt_id", GATE8_RECEIPT, "worldmodel.round663.xarm-heldout-evaluation-certificate.v1")
    _verify(evidence, "evidence_identity", GATE8_EVIDENCE, "worldmodel.round663.external-xarm-heldout-evaluation-evidence.v1")
    if gate8.get("heldout_accepted") or gate8.get("retuning_performed") or gate8.get("retry_count") != 0:
        raise XArmProposalProviderPackageError("held-out rejection boundary differs")
    criteria = gate8.get("heldout_acceptance_criteria", {})
    if criteria.get("beats_target_train_proportional_servo") is not False or gate8.get("negative_transfer_detected") is not False:
        raise XArmProposalProviderPackageError("held-out diagnosis differs")
    descriptor_row = next(row for row in tensor["descriptor_artifacts"] if row["file"] == "xarm-input-descriptor.npy")
    if _sha(checkpoint_path) != CHECKPOINT_SHA or _sha(descriptor_path) != descriptor_row["sha256"]:
        raise XArmProposalProviderPackageError("checkpoint or descriptor lineage differs")
    output_root.mkdir(parents=True, exist_ok=True)
    copies = {
        "runtime": (runtime_source_path, "provider.py"),
        "architecture": (architecture_source_path, "typed_token_dynamics.py"),
        "checkpoint": (checkpoint_path, "xarm-adapted-shared.safetensors"),
    }
    for source, name in copies.values():
        destination = output_root / name
        if destination.exists() and destination.read_bytes() != source.read_bytes():
            raise XArmProposalProviderPackageError(f"existing package artifact differs: {name}")
        if not destination.exists():
            shutil.copyfile(source, destination)
    artifacts = {name: {"file": target, "sha256": _sha(output_root / target), "bytes": (output_root / target).stat().st_size} for name, (_, target) in copies.items()}
    input_scale = [1.0] * 28
    input_scale[3:6] = [float(np.pi)] * 3
    input_scale[17:20] = [float(np.pi)] * 3
    heldout = gate8["roles"]["heldout_episode_test"]
    one = heldout["aggregate_one_response_step"]
    manifest: dict[str, Any] = {
        "schema": "worldmodel.round663.xarm-proposal-provider.v1",
        "status": "research_candidate_heldout_rejected_proposal_only",
        "gate8_evidence_identity": GATE8_EVIDENCE,
        "gate8_receipt_id": GATE8_RECEIPT,
        "artifacts": artifacts,
        "embodiment": {
            "id": "xarm_real_absolute_pose", "checkpoint_file": artifacts["checkpoint"]["file"],
            "state_dimension": 6, "action_dimension": 7,
            "state_semantics": "publisher_native_eef_xyz_yaw_pitch_roll",
            "action_semantics": "absolute_eef_xyz_yaw_pitch_roll_target_plus_continuous_gripper_command",
            "response_delay_steps": 3, "sample_rate_hz": 10, "input_center": [0.0] * 28,
            "input_scale": input_scale, "target_scale": [0.05, 0.05, 0.05, 0.2, 0.2, 0.2],
            "input_descriptor": np.load(descriptor_path, allow_pickle=False).astype(int).tolist(),
            "uncertainty": {"status": "diagnostic_reference_only", "normalized_radius": gate8["roles"]["heldout_episode_test"]["conformal"]["radius"], "formal_coverage_claim": False, "reason": "radius calibrated on frozen zero-shot model, not recalibrated after adaptation"},
        },
        "heldout_summary": {
            "adapted_normalized_rmse": one["adapted_shared"]["normalized_rmse"],
            "persistence_normalized_rmse": one["persistence"]["normalized_rmse"],
            "target_scratch_normalized_rmse": one["target_from_scratch_specialist"]["normalized_rmse"],
            "target_state_only_normalized_rmse": one["target_state_only_specialist"]["normalized_rmse"],
            "action_permuted_normalized_rmse": one["adapted_action_permuted"]["normalized_rmse"],
            "target_train_proportional_servo_normalized_rmse": one["target_train_proportional_servo"]["normalized_rmse"],
            "adapted_horizon5_normalized_rmse": heldout["rollout"]["5"]["models"]["adapted_shared"]["normalized_rmse"],
            "persistence_horizon5_normalized_rmse": heldout["rollout"]["5"]["models"]["persistence"]["normalized_rmse"],
            "heldout_accepted": False, "negative_transfer_detected": False,
            "rejection_reason": "adapted model did not beat the preregistered target-train proportional-servo baseline",
        },
        "claim_boundary": {"visual_processing": False, "object_state": False, "contact_state": False, "live_control_evaluated": False, "dispatch_authorized": False, "deployment_authorized": False, "physical_execution_authorized": False},
    }
    manifest["provider_receipt_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    manifest_path = output_root / "manifest.json"
    content = canonical(manifest)
    if manifest_path.exists() and manifest_path.read_bytes() != content:
        raise XArmProposalProviderPackageError("existing provider manifest differs")
    manifest_path.write_bytes(content)
    total = sum(path.stat().st_size for path in output_root.iterdir() if path.is_file())
    if total > 250_000:
        raise XArmProposalProviderPackageError("provider exceeds package-size bound")
    return {"schema": "worldmodel.round663.xarm-proposal-provider-package-certificate.v1", "status": manifest["status"], "gate8_evidence_identity": GATE8_EVIDENCE, "provider_receipt_id": manifest["provider_receipt_id"], "package_root": output_root.as_posix(), "file_count": len(list(output_root.glob("*"))), "package_bytes": total, "artifacts": artifacts, "embodiment_id": "xarm_real_absolute_pose", "heldout_accepted": False, "negative_transfer_detected": False, "proposal_only": True, "formal_adapted_coverage_claim": False, "raw_target_artifacts_included": False, "visual_processing_included": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}


__all__ = ["XArmProposalProviderPackageError", "package_xarm_proposal_provider"]
