"""Ed25519 root certificates, time validity, and signed CRL resolution."""
from __future__ import annotations

import hashlib
from typing import Mapping, Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

CERT_FIELDS = {"schema_version", "serial", "entity_id", "role", "key_id", "public_key_hex", "issuer_root_id", "issuer_key_id", "valid_from", "valid_until"}


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _verify(public_key_hex: str, signature_hex: str, payload: bytes, label: str) -> None:
    if not _hex(public_key_hex, 64) or not _hex(signature_hex, 128):
        raise ContractValidationError(f"{label} signature encoding is invalid")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex)).verify(bytes.fromhex(signature_hex), payload)
    except (InvalidSignature, ValueError) as exc:
        raise ContractValidationError(f"{label} signature verification failed") from exc


def resolve_trust_registry(
    trust_root: Mapping,
    certificates: Sequence[Mapping],
    certificate_signatures: Mapping[str, str],
    crl: Mapping,
    crl_signature_hex: str,
    evaluation_time: int,
    minimum_crl_sequence: int,
    resolver: Mapping,
) -> dict:
    if not isinstance(trust_root, Mapping) or set(trust_root) != {"schema_version", "root_id", "key_id", "public_key_hex"} or trust_root.get("schema_version") != "worldmodel-ed25519-trust-root/1.0" or not trust_root.get("root_id") or not trust_root.get("key_id") or not _hex(trust_root.get("public_key_hex"), 64):
        raise ContractValidationError("trust root is invalid")
    if not isinstance(resolver, Mapping) or set(resolver) != {"entity_id", "role"} or resolver.get("role") != "independent_trust_registry_resolver" or not resolver.get("entity_id"):
        raise ContractValidationError("trust resolver identity is invalid")
    if isinstance(evaluation_time, bool) or not isinstance(evaluation_time, int) or evaluation_time < 0 or isinstance(minimum_crl_sequence, bool) or not isinstance(minimum_crl_sequence, int) or minimum_crl_sequence < 0:
        raise ContractValidationError("trust evaluation time or CRL floor is invalid")
    crl_fields = {"schema_version", "issuer_root_id", "issuer_key_id", "sequence", "issued_at", "next_update", "revoked"}
    if not isinstance(crl, Mapping) or set(crl) != crl_fields or crl.get("schema_version") != "worldmodel-ed25519-crl/1.0" or crl.get("issuer_root_id") != trust_root["root_id"] or crl.get("issuer_key_id") != trust_root["key_id"]:
        raise ContractValidationError("certificate revocation list fields differ")
    if isinstance(crl["sequence"], bool) or not isinstance(crl["sequence"], int) or crl["sequence"] < minimum_crl_sequence or any(isinstance(crl[name], bool) or not isinstance(crl[name], int) for name in ("issued_at", "next_update")) or not crl["issued_at"] <= evaluation_time < crl["next_update"]:
        raise ContractValidationError("certificate revocation list is stale or rolled back")
    if not isinstance(crl["revoked"], list):
        raise ContractValidationError("certificate revocation entries are invalid")
    revoked = set()
    for entry in crl["revoked"]:
        if not isinstance(entry, Mapping) or set(entry) != {"serial", "reason", "revoked_at"} or not isinstance(entry["serial"], str) or not entry["serial"] or not isinstance(entry["reason"], str) or not entry["reason"] or isinstance(entry["revoked_at"], bool) or not isinstance(entry["revoked_at"], int) or entry["serial"] in revoked:
            raise ContractValidationError("certificate revocation entry differs")
        revoked.add(entry["serial"])
    _verify(trust_root["public_key_hex"], crl_signature_hex, canonical(crl), "CRL")
    if not isinstance(certificates, Sequence) or isinstance(certificates, (str, bytes)) or not certificates or not isinstance(certificate_signatures, Mapping):
        raise ContractValidationError("signer certificate collection is invalid")
    registry = {}
    serials = set()
    key_ids = set()
    certificate_audit = []
    for certificate in certificates:
        if not isinstance(certificate, Mapping) or set(certificate) != CERT_FIELDS or certificate.get("schema_version") != "worldmodel-ed25519-role-certificate/1.0":
            raise ContractValidationError("signer certificate fields differ")
        serial = certificate["serial"]
        if not isinstance(serial, str) or not serial or serial in serials or certificate["entity_id"] in registry or certificate["key_id"] in key_ids or not _hex(certificate["public_key_hex"], 64):
            raise ContractValidationError("signer certificate identity duplicates or differs")
        serials.add(serial); key_ids.add(certificate["key_id"])
        if certificate["issuer_root_id"] != trust_root["root_id"] or certificate["issuer_key_id"] != trust_root["key_id"] or not isinstance(certificate["entity_id"], str) or not certificate["entity_id"] or not isinstance(certificate["role"], str) or not certificate["role"]:
            raise ContractValidationError("signer certificate issuer or subject differs")
        if any(isinstance(certificate[name], bool) or not isinstance(certificate[name], int) for name in ("valid_from", "valid_until")) or not certificate["valid_from"] <= evaluation_time < certificate["valid_until"]:
            raise ContractValidationError("signer certificate is expired or not yet valid")
        if serial in revoked:
            raise ContractValidationError("signer certificate is revoked")
        if serial not in certificate_signatures or set(certificate_signatures) != {item["serial"] for item in certificates}:
            raise ContractValidationError("certificate signature set is incomplete")
        _verify(trust_root["public_key_hex"], certificate_signatures[serial], canonical(certificate), f"certificate {serial}")
        registry[certificate["entity_id"]] = {"role": certificate["role"], "key_id": certificate["key_id"], "public_key_hex": certificate["public_key_hex"]}
        certificate_audit.append({"serial": serial, "entity_id": certificate["entity_id"], "valid_at_evaluation": True, "revoked": False})
    result = {"schema_version": "worldmodel-resolved-ed25519-trust-registry/1.0", "root_id": trust_root["root_id"], "crl_sequence": crl["sequence"], "evaluation_time": evaluation_time, "resolver": dict(resolver), "registry": registry, "certificate_audit": certificate_audit, "certificates_resolved": len(registry), "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}
    result["resolution_id"] = hashlib.sha256(canonical(result)).hexdigest()[:16]
    return result


__all__ = ["resolve_trust_registry"]
