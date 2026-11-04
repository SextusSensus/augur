from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

GATE2_EVIDENCE = "854003c991cbedd3b16ead71415cd94cc6f6b7ff6dabf157eb875b951589fb56"
PARAMETERS = 539_698


class ComputeEnvelopeError(ValueError):
    pass


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def exact(value: Any, fields: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != fields: raise ComputeEnvelopeError(f"{label} fields differ")
    return value


def local_file(root: Path, relative: str, label: str) -> Path:
    if not isinstance(relative, str) or not relative: raise ComputeEnvelopeError(f"{label} path missing")
    root = root.resolve(); path = (root / relative).resolve()
    try: path.relative_to(root)
    except ValueError as exc: raise ComputeEnvelopeError(f"{label} path escapes workspace") from exc
    if not path.is_file(): raise ComputeEnvelopeError(f"{label} file missing")
    return path


def sha(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_qualification(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    identity = raw.get("qualification_id"); unsigned = dict(raw); unsigned.pop("qualification_id", None)
    if raw.get("schema") != "worldmodel.external-dataset-semantic-qualification.v1" or raw.get("status") != "qualified_for_external_execution_handoff_unverified" or identity != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise ComputeEnvelopeError("dataset qualification receipt differs")
    if raw.get("authentic_external_evidence_accepted") is not False or raw.get("optimizer_steps") != 0 or raw.get("hardware_dispatch_performed") is not False:
        raise ComputeEnvelopeError("dataset qualification authority differs")
    execution = exact(raw.get("execution"), {"maximum_optimizer_steps", "microbatch_size", "gradient_accumulation_steps", "compute_device"}, "qualified execution")
    return raw


def compile_compute_envelope(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    exact(raw, {"schema", "gate2_evidence_identity", "dataset_qualification_path", "dataset_qualification_sha256", "executor_owner", "resource_provider", "software_lock", "device", "limits", "determinism", "authority"}, "compute envelope")
    if raw["schema"] != "worldmodel.external-compute-envelope.v1" or raw["gate2_evidence_identity"] != GATE2_EVIDENCE: raise ComputeEnvelopeError("compute envelope lineage differs")
    if any(raw["authority"].values()) or set(raw["authority"]) != {"network_access_permitted", "hardware_dispatch_permitted", "deployment_approved", "physical_execution_authorized"}: raise ComputeEnvelopeError("compute envelope authority differs")
    root = path.parent; qualification_path = local_file(root, raw["dataset_qualification_path"], "dataset qualification")
    if raw["dataset_qualification_sha256"] != sha(qualification_path): raise ComputeEnvelopeError("dataset qualification content differs")
    qualification = inspect_qualification(qualification_path); execution = qualification["execution"]
    software = exact(raw["software_lock"], {"path", "sha256"}, "software lock"); software_path = local_file(root, software["path"], "software lock")
    if software["sha256"] != sha(software_path): raise ComputeEnvelopeError("software lock content differs")
    device = exact(raw["device"], {"type", "count", "memory_bytes", "availability_attested_by_owner"}, "device")
    limits = exact(raw["limits"], {"wall_time_seconds", "storage_bytes", "cpu_threads"}, "limits")
    determinism = exact(raw["determinism"], {"seed", "deterministic_algorithms", "precision"}, "determinism")
    if raw["executor_owner"] != qualification["campaign_owner"] or not isinstance(raw["resource_provider"], str) or not raw["resource_provider"].strip(): raise ComputeEnvelopeError("execution ownership differs")
    if device["type"] != execution["compute_device"] or device["type"] not in {"cpu", "cuda"} or not isinstance(device["count"], int) or device["count"] < 1 or device["availability_attested_by_owner"] is not True: raise ComputeEnvelopeError("device declaration differs")
    if determinism["deterministic_algorithms"] is not True or determinism["precision"] not in {"float32", "float64"} or not isinstance(determinism["seed"], int): raise ComputeEnvelopeError("determinism declaration differs")
    if any(not isinstance(limits[key], int) or limits[key] <= 0 for key in limits) or not isinstance(device["memory_bytes"], int): raise ComputeEnvelopeError("resource limits differ")
    parameter_bytes = PARAMETERS * (8 if determinism["precision"] == "float64" else 4)
    training_state_bytes = parameter_bytes * 4
    activation_reserve_bytes = execution["microbatch_size"] * 16 * 1024 * 1024
    minimum_memory_bytes = 256 * 1024 * 1024 + training_state_bytes + activation_reserve_bytes
    minimum_storage_bytes = 64 * 1024 * 1024 + parameter_bytes * 12
    minimum_wall_time_seconds = max(60, execution["maximum_optimizer_steps"] // (20 if device["type"] == "cuda" else 2))
    blockers = []
    if device["memory_bytes"] < minimum_memory_bytes: blockers.append("declared device memory below deterministic estimate")
    if limits["storage_bytes"] < minimum_storage_bytes: blockers.append("declared storage below deterministic estimate")
    if limits["wall_time_seconds"] < minimum_wall_time_seconds: blockers.append("declared wall time below deterministic estimate")
    record = {"schema": "worldmodel.external-compute-execution-envelope.v1", "status": "resource_envelope_ready_unverified" if not blockers else "resource_envelope_blocked", "resource_envelope_ready": not blockers, "gate2_evidence_identity": GATE2_EVIDENCE, "dataset_qualification_id": qualification["qualification_id"], "dataset_qualification_sha256": raw["dataset_qualification_sha256"], "campaign_owner": qualification["campaign_owner"], "independent_evaluation_owner": qualification["independent_evaluation_owner"], "execution": execution, "device": device, "limits": limits, "determinism": determinism, "software_lock_sha256": software["sha256"], "estimated_parameter_bytes": parameter_bytes, "estimated_training_state_bytes": training_state_bytes, "estimated_activation_reserve_bytes": activation_reserve_bytes, "minimum_memory_bytes": minimum_memory_bytes, "minimum_storage_bytes": minimum_storage_bytes, "minimum_wall_time_seconds": minimum_wall_time_seconds, "blockers": blockers, "device_allocation_performed": False, "optimizer_steps": 0, "checkpoint_writes": 0, "authentic_external_compute_verified": False, "hardware_dispatch_performed": False, "physical_execution_authorized": False}
    record["compute_envelope_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record
