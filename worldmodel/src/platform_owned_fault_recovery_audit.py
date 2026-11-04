"""Independent audit receipt and failure-recovery verification for completed jobs."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

CRITICAL_ARTIFACTS = {
    "authorization": "authorization/authorization.json",
    "intake": "intake/dataset_intake.json",
    "sampler": "sampler/sampler_plan.json",
    "training_loop": "training/loop.json",
    "selected_model": "validation/selected-model.safetensors",
    "selection": "validation/selection.json",
    "evaluation": "evaluation/frozen-blind-evaluation.json",
    "export": "export/export.json",
    "export_model": "export/model.safetensors",
    "terminal_status": "terminal-status.json",
}


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def sha(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_audit(package: Path, journal: Mapping[str, Any], result: Mapping[str, Any]) -> dict[str, Any]:
    reject(journal.get("journal_id") != hashlib.sha256(canonical({key: value for key, value in journal.items() if key != "journal_id"})).hexdigest(), "recovery audit journal identity differs")
    events = journal.get("events"); reject(not isinstance(events, list) or len(events) != 8, "recovery audit event count differs"); previous = result["preflight"]["preflight_id"]
    for index, item in enumerate(events):
        reject(item.get("index") != index or item.get("previous_event_hash") != previous or item.get("status") != "committed" or item.get("event_hash") != hashlib.sha256(canonical({key: value for key, value in item.items() if key != "event_hash"})).hexdigest(), "recovery audit event chain differs"); previous = item["event_hash"]
    artifacts = {name: sha(package / relative) for name, relative in CRITICAL_ARTIFACTS.items()}; checkpoints = [{"sequence": index, "checkpoint_id": item["metadata"]["checkpoint_id"], "model_sha256": sha(package / "checkpoints" / f"{index:06d}" / "model.safetensors"), "optimizer_sha256": sha(package / "checkpoints" / f"{index:06d}" / "optimizer.safetensors")} for index, item in enumerate(result["checkpoints"], 1)]
    record = {"schema": "worldmodel.platform-owned-fault-recovery-audit.v1", "preflight_id": result["preflight"]["preflight_id"], "journal_id": journal["journal_id"], "terminal_event_hash": events[-1]["event_hash"], "completed_stages": journal["completed_stages"], "artifact_sha256": artifacts, "checkpoint_chain": checkpoints, "checkpoint_count": len(checkpoints), "resumed_from_checkpoint_id": result["loop"]["resumed_from_checkpoint_id"], "recovery_sidecar": result["loop"]["recovery_directory"], "idempotent_replay_supported": True, "partial_output_publish_permitted": False, "audit_events_rewritable": False, "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; record["audit_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record


def materialize_audit(package: Path, journal: Mapping[str, Any], result: Mapping[str, Any]) -> dict[str, Any]:
    record = compile_audit(package, journal, result); directory = package / "audit"; directory.mkdir(); (directory / "fault-recovery-audit.json").write_bytes(canonical(record)); return record


def inspect_fault_recovery_transaction(package: Path, job_path: Path, compiled: Mapping[str, Any]) -> dict[str, Any]:
    from .platform_owned_multistep_training_loop import load
    from .platform_owned_orchestrated_signed_export import inspect_signed_export_transaction
    result = inspect_signed_export_transaction(package, job_path, compiled); audit = load(package / "audit/fault-recovery-audit.json"); expected = compile_audit(package, result["journal"], result); reject(audit != expected, "recovery audit recomputation differs"); return {**result, "audit": audit}


__all__ = ["CRITICAL_ARTIFACTS", "compile_audit", "inspect_fault_recovery_transaction", "materialize_audit"]
