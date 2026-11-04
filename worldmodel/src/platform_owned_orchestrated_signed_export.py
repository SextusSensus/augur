"""Evidence-bound signed inference export and honest terminal job status."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from safetensors.torch import load as safe_load

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
from .platform_owned_bounded_optimizer_step import RUNTIME

SEED = hashlib.sha256(b"worldmodel-round642-development-export-signer-v1").digest()
EXPORT_FILES = {"model.safetensors", "architecture.json", "inference-runtime.json", "calibration.json", "evaluation-summary.json", "model-card.json", "export.json"}


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def sha_bytes(value: bytes) -> str: return hashlib.sha256(value).hexdigest()
def public_key_hex() -> str: return Ed25519PrivateKey.from_private_bytes(SEED).public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()


def compile_export(package: Path, result: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, bytes], dict[str, Any]]:
    selection, evaluation, loop = result["selection"], result["evaluation"], result["loop"]; model_bytes = (package / "validation/selected-model.safetensors").read_bytes()
    try: tensors = safe_load(model_bytes)
    except Exception as exc: raise ContractValidationError("orchestrated export model is unreadable") from exc
    reject(sum(value.numel() for value in tensors.values()) != 539698 or any(value.numel() == 0 for value in tensors.values()), "orchestrated export model tensors differ")
    architecture = (package / "training/architecture.json").read_bytes(); calibration = canonical(evaluation["calibration"]); summary = canonical({"schema": "worldmodel.round642-export-evaluation-summary.v1", "selection_id": selection["selection_id"], "evaluation_id": evaluation["evaluation_id"], "metrics": evaluation["metrics"], "metrics_are_contract_probes": True, "authentic_external_evaluation_accepted": False, "test_open_count": 1})
    card = canonical({"schema": "worldmodel.physical-recurrent-model-card.v2", "model_family": "nonvisual-physical-recurrent-world-model", "state_components": ["position", "orientation", "linear_velocity", "angular_velocity"], "event_components": ["contact_state", "constraint_state"], "action_width": 3, "horizons": [1, 4, 8], "ensemble_members": 5, "parameter_count": 539698, "serialization": "safetensors", "readiness_status": "contract_probe_not_deployable", "intended_use": "offline inference integration testing only", "prohibited_claims": ["authentic_external_training", "blind_external_quality", "hardware_validation", "deployment_approval", "physical_actuation_authority"]})
    runtime = canonical({"schema": "worldmodel.physical-recurrent-inference-runtime.v1", **RUNTIME, "optimizer_state_required": False, "sampler_state_required": False, "rng_state_required": False})
    payloads = {"model.safetensors": model_bytes, "architecture.json": architecture, "inference-runtime.json": runtime, "calibration.json": calibration, "evaluation-summary.json": summary, "model-card.json": card}
    checkpoint_ids = loop["checkpoint_ids"]; evidence = {"preflight": result["preflight"]["preflight_id"], "authorization": result["authorization"]["authorization_id"], "intake": result["intake"]["intake_id"], "sampler": result["sampler"]["plan"]["sampler_plan_id"], "training_loop": loop["loop_id"], "final_training_checkpoint": checkpoint_ids[-1], "selection": selection["selection_id"], "selected_checkpoint": selection["selected_checkpoint_id"], "calibration": evaluation["calibration"]["calibration_id"], "blind_prediction_set": evaluation["prediction_set"]["prediction_set_id"], "target_opening": evaluation["opening"]["opening_id"], "evaluation": evaluation["evaluation_id"]}
    reject(selection["selected_checkpoint_id"] not in checkpoint_ids and selection["selected_checkpoint_sequence"] != 0, "orchestrated export selected checkpoint differs")
    unsigned = {"schema": "worldmodel.orchestrated-signed-inference-export.v1", "model_family": "nonvisual-physical-recurrent-world-model", "selected_checkpoint_id": selection["selected_checkpoint_id"], "selected_parameter_digest": selection["selected_parameter_digest"], "evidence_identity_by_stage": evidence, "payload_sha256": {name: sha_bytes(value) for name, value in payloads.items()}, "signer": "round642-development-ed25519-v1", "public_key_hex": public_key_hex(), "signature_scope": "canonical-export-record-without-signature-or-export-id", "contains_executable_payloads": False, "contains_optimizer_state": False, "contains_rng_state": False, "contains_sampler_state": False, "readiness_status": "contract_probe_not_deployable", "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; signature = Ed25519PrivateKey.from_private_bytes(SEED).sign(canonical(unsigned)).hex(); record = {**unsigned, "signature_hex": signature}; record["export_id"] = hashlib.sha256(canonical(record)).hexdigest()
    terminal = {"schema": "worldmodel.platform-owned-training-job-terminal-status.v1", "job_id": result["preflight"]["job_id"], "preflight_id": result["preflight"]["preflight_id"], "export_id": record["export_id"], "status": "completed_contract_probe_not_deployable", "orchestration_completed": True, "implementation_journey_accepted": True, "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "learned_quality_accepted": False, "hardware_validation_accepted": False, "deployment_approved": False, "physical_execution_authorized": False, "remaining_evidence": ["authentic_external_dataset_training", "independent_heldout_evaluation", "real_hardware_safety_validation", "deployment_authority"]}; terminal["terminal_status_id"] = hashlib.sha256(canonical(terminal)).hexdigest(); return record, payloads, terminal


def materialize_export(package: Path, result: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    from .platform_owned_transactional_orchestrator import tree_hashes
    record, payloads, terminal = compile_export(package, result); directory = package / "export"; directory.mkdir()
    for name, value in payloads.items(): (directory / name).write_bytes(value)
    (directory / "export.json").write_bytes(canonical(record)); manifest = {"schema": "worldmodel.orchestrated-signed-inference-export-package.v1", "export_id": record["export_id"], "files": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in directory.iterdir()}}; (directory / "artifact_manifest.json").write_bytes(canonical(manifest)); (package / "terminal-status.json").write_bytes(canonical(terminal)); return record, terminal


def inspect_export_payload(package: Path, result: Mapping[str, Any]) -> dict[str, Any]:
    from .platform_owned_multistep_training_loop import load
    directory = package / "export"; manifest, record = load(directory / "artifact_manifest.json"), load(directory / "export.json"); files = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in directory.iterdir() if path.name != "artifact_manifest.json"}; reject(set(files) != EXPORT_FILES or manifest != {"schema": "worldmodel.orchestrated-signed-inference-export-package.v1", "export_id": record.get("export_id"), "files": files}, "orchestrated export package differs")
    expected, payloads, terminal = compile_export(package, result); reject(record != expected or any((directory / name).read_bytes() != value for name, value in payloads.items()), "orchestrated export recomputation differs")
    unsigned = {key: value for key, value in record.items() if key not in {"signature_hex", "export_id"}}
    try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(record["public_key_hex"])).verify(bytes.fromhex(record["signature_hex"]), canonical(unsigned))
    except Exception as exc: raise ContractValidationError("orchestrated export signature differs") from exc
    reject(load(package / "terminal-status.json") != terminal, "orchestrated export terminal status differs"); return {"export": record, "export_package": manifest, "terminal_status": terminal, "signature_verified": True}


def inspect_signed_export_transaction(package: Path, job_path: Path, compiled: Mapping[str, Any]) -> dict[str, Any]:
    from .platform_owned_frozen_blind_evaluation import inspect_frozen_blind_evaluation_transaction
    result = inspect_frozen_blind_evaluation_transaction(package, job_path, compiled, allow_downstream=True); journal = result["journal"]; exported = inspect_export_payload(package, result); record, terminal = exported["export"], exported["terminal_status"]
    reject(journal.get("completed_stages") != ["authorize", "intake", "sample_and_train", "validate_and_select", "calibrate", "blind_test", "export", "finalize"] or journal.get("next_stage") is not None or journal.get("status") != "completed_contract_probe_not_deployable", "orchestrated export lifecycle differs")
    events = journal.get("events", []); reject(len(events) != 8, "orchestrated export event count differs"); previous = events[5]["event_hash"]
    for index, (stage, input_id, output_id) in enumerate((("export", result["evaluation"]["evaluation_id"], record["export_id"]), ("finalize", record["export_id"], terminal["terminal_status_id"])), 6):
        item = events[index]; reject(item.get("index") != index or item.get("stage") != stage or item.get("input_identity") != input_id or item.get("output_identity") != output_id or item.get("previous_event_hash") != previous or item.get("status") != "committed" or item.get("event_hash") != hashlib.sha256(canonical({key: value for key, value in item.items() if key != "event_hash"})).hexdigest(), "orchestrated export event differs"); previous = item["event_hash"]
    reject(journal.get("export_id") != record["export_id"] or journal.get("terminal_status_id") != terminal["terminal_status_id"] or journal.get("deployment_approved") is not False or journal.get("physical_execution_authorized") is not False, "orchestrated export journal differs"); return {**result, **exported}


__all__ = ["EXPORT_FILES", "compile_export", "inspect_export_payload", "inspect_signed_export_transaction", "materialize_export", "public_key_hex"]
