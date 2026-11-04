"""Ed25519-verified external training-result ingestion without checkpoint loading."""
from __future__ import annotations

import hashlib
import json
import math
from typing import Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

AUDITS = {
    "sealed_novelty_integration": "independent_sealed_integration_auditor",
    "interface_catastrophic_forgetting": "independent_interface_forgetting_auditor",
    "rollback_qualification": "independent_rollback_auditor",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _verify_signature(public_key_hex: str, signature_hex: str, payload: bytes, label: str) -> None:
    if not _hex(public_key_hex, 64) or not _hex(signature_hex, 128):
        raise ContractValidationError(f"{label} signature encoding is invalid")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex)).verify(bytes.fromhex(signature_hex), payload)
    except (InvalidSignature, ValueError) as exc:
        raise ContractValidationError(f"{label} signature verification failed") from exc


def _validate_upstream(package, authorization, dry_run):
    if not isinstance(package, Mapping) or package.get("schema_version") != "worldmodel-experimental-training-package/1.0" or package.get("package_id") != _identity(package, "package_id"):
        raise ContractValidationError("signed-result package is invalid")
    if not isinstance(authorization, Mapping) or authorization.get("schema_version") != "worldmodel-experimental-training-authorization/1.0" or authorization.get("authorization_id") != _identity(authorization, "authorization_id") or authorization.get("package_id") != package["package_id"]:
        raise ContractValidationError("signed-result authorization is invalid")
    if not isinstance(dry_run, Mapping) or dry_run.get("schema_version") != "worldmodel-experimental-training-dry-run/1.0" or dry_run.get("dry_run_id") != _identity(dry_run, "dry_run_id") or dry_run.get("package_id") != package["package_id"] or dry_run.get("authorization_id") != authorization["authorization_id"] or dry_run.get("ready_for_operator_initiated_training") is not True:
        raise ContractValidationError("signed-result dry run is invalid")


def _registry_entry(registry, entity_id, expected_role):
    if not isinstance(registry, Mapping) or entity_id not in registry:
        raise ContractValidationError("signing entity is absent from trust registry")
    entry = registry[entity_id]
    if not isinstance(entry, Mapping) or set(entry) != {"role", "key_id", "public_key_hex"} or entry["role"] != expected_role or not isinstance(entry["key_id"], str) or not entry["key_id"]:
        raise ContractValidationError("trust-registry role or key identity differs")
    return entry


def _json(payload: bytes, label: str):
    try:
        return json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ContractValidationError(f"{label} is not safe JSON") from exc


def verify_result(
    package: Mapping,
    authorization: Mapping,
    dry_run: Mapping,
    manifest: Mapping,
    manifest_signature_hex: str,
    trust_registry: Mapping,
    artifact_payloads: Mapping[str, bytes],
    accepted_run_ids: set[str],
    verifier: Mapping,
) -> dict:
    _validate_upstream(package, authorization, dry_run)
    if not isinstance(verifier, Mapping) or set(verifier) != {"entity_id", "role"} or verifier.get("role") != "independent_external_result_verifier" or not verifier.get("entity_id"):
        raise ContractValidationError("external result verifier is invalid")
    required = {"schema_version", "package_id", "authorization_id", "dry_run_id", "operator", "seeds", "artifacts", "audits", "training", "run_id"}
    if not isinstance(manifest, Mapping) or set(manifest) != required or manifest.get("schema_version") != "worldmodel-signed-external-training-result/1.0":
        raise ContractValidationError("external result manifest fields differ")
    expected_run = _identity(manifest, "run_id")
    if manifest.get("run_id") != expected_run or manifest["run_id"] in accepted_run_ids:
        raise ContractValidationError("external result run identity is invalid or replayed")
    if manifest["package_id"] != package["package_id"] or manifest["authorization_id"] != authorization["authorization_id"] or manifest["dry_run_id"] != dry_run["dry_run_id"]:
        raise ContractValidationError("external result lineage differs")
    operator = manifest["operator"]
    if not isinstance(operator, Mapping) or set(operator) != {"entity_id", "key_id"} or operator["entity_id"] != dry_run["operator"]["entity_id"]:
        raise ContractValidationError("external result operator differs from dry run")
    operator_entry = _registry_entry(trust_registry, operator["entity_id"], "experimental_training_operator")
    if operator["key_id"] != operator_entry["key_id"]:
        raise ContractValidationError("external result operator key differs")
    _verify_signature(operator_entry["public_key_hex"], manifest_signature_hex, canonical(manifest), "operator manifest")
    expected_seeds = package["recipe"]["content"]["random_seeds"]
    if manifest["seeds"] != expected_seeds:
        raise ContractValidationError("external result seeds are incomplete or reordered")
    training = manifest["training"]
    if training != {"started": True, "completed": True, "network_used": False, "package_modified": False}:
        raise ContractValidationError("external training execution declaration differs")
    expected_roles = {f"checkpoint_seed_{seed}" for seed in expected_seeds} | {f"metrics_seed_{seed}" for seed in expected_seeds} | {f"audit_{name}" for name in AUDITS}
    if not isinstance(manifest["artifacts"], Mapping) or set(manifest["artifacts"]) != expected_roles or not isinstance(artifact_payloads, Mapping) or set(artifact_payloads) != expected_roles:
        raise ContractValidationError("external result artifact roles differ")
    for role in sorted(expected_roles):
        descriptor = manifest["artifacts"][role]
        payload = artifact_payloads[role]
        if not isinstance(payload, bytes) or not isinstance(descriptor, Mapping) or set(descriptor) != {"sha256", "bytes"} or descriptor["sha256"] != hashlib.sha256(payload).hexdigest() or descriptor["bytes"] != len(payload):
            raise ContractValidationError("external result artifact integrity differs")
    for seed in expected_seeds:
        checkpoint = _json(artifact_payloads[f"checkpoint_seed_{seed}"], "checkpoint")
        if not isinstance(checkpoint, Mapping) or set(checkpoint) != {"schema_version", "package_id", "seed", "state_dict"} or checkpoint.get("schema_version") != "worldmodel-safe-json-checkpoint/1.0" or checkpoint.get("package_id") != package["package_id"] or checkpoint.get("seed") != seed or not isinstance(checkpoint.get("state_dict"), Mapping) or not checkpoint["state_dict"]:
            raise ContractValidationError("external safe checkpoint contract differs")
        if not all(isinstance(name, str) and name and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) for name, value in checkpoint["state_dict"].items()):
            raise ContractValidationError("external checkpoint state dictionary is unsafe")
        metrics = _json(artifact_payloads[f"metrics_seed_{seed}"], "training metrics")
        if not isinstance(metrics, Mapping) or set(metrics) != {"schema_version", "package_id", "seed", "epochs_completed", "final_training_loss"} or metrics.get("schema_version") != "worldmodel-external-training-metrics/1.0" or metrics.get("package_id") != package["package_id"] or metrics.get("seed") != seed or metrics.get("epochs_completed") != package["recipe"]["content"]["epochs"] or isinstance(metrics.get("final_training_loss"), bool) or not isinstance(metrics.get("final_training_loss"), (int, float)) or not math.isfinite(metrics["final_training_loss"]) or metrics["final_training_loss"] < 0:
            raise ContractValidationError("external training metrics contract differs")
    auditor_ids = []
    if not isinstance(manifest["audits"], Mapping) or set(manifest["audits"]) != set(AUDITS):
        raise ContractValidationError("external audit signatures differ")
    for audit_name, expected_role in AUDITS.items():
        signature = manifest["audits"][audit_name]
        if not isinstance(signature, Mapping) or set(signature) != {"entity_id", "key_id", "signature_hex"}:
            raise ContractValidationError("external audit signature descriptor differs")
        entry = _registry_entry(trust_registry, signature["entity_id"], expected_role)
        if signature["key_id"] != entry["key_id"] or signature["entity_id"] == operator["entity_id"]:
            raise ContractValidationError("external audit signer identity differs")
        auditor_ids.append(signature["entity_id"])
        payload = artifact_payloads[f"audit_{audit_name}"]
        _verify_signature(entry["public_key_hex"], signature["signature_hex"], payload, audit_name)
        audit = _json(payload, "post-training audit")
        if not isinstance(audit, Mapping) or set(audit) != {"schema_version", "package_id", "audit_name", "accepted", "report_sha256"} or audit.get("schema_version") != "worldmodel-external-post-training-audit/1.0" or audit.get("package_id") != package["package_id"] or audit.get("audit_name") != audit_name or audit.get("accepted") is not True or not _hex(audit.get("report_sha256"), 64):
            raise ContractValidationError("external post-training audit contract differs")
    if len(set(auditor_ids)) != len(AUDITS) or verifier["entity_id"] in set(auditor_ids) | {operator["entity_id"]}:
        raise ContractValidationError("external result authority separation differs")
    result = {"schema_version": "worldmodel-verified-external-training-result/1.0", "run_id": manifest["run_id"], "package_id": package["package_id"], "authorization_id": authorization["authorization_id"], "operator_entity_id": operator["entity_id"], "auditor_entity_ids": sorted(auditor_ids), "verifier": dict(verifier), "artifacts_verified": len(expected_roles), "seeds_verified": len(expected_seeds), "audits_verified": len(AUDITS), "status": "quarantined_verified_result", "checkpoint_loaded": False, "promoted": False, "runtime_active": False, "command_executed": False, "simulation_eligible": False, "hardware_approved": False}
    result["ingestion_id"] = _identity(result, "ingestion_id")
    return result


def load_checkpoint(*_):
    raise ContractValidationError("verified external result remains quarantined; checkpoint loading is forbidden")


__all__ = ["AUDITS", "load_checkpoint", "verify_result"]
